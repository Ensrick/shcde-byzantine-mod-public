"""Fit both complete arms and shovel line together; retain15-frame body cycle."""
import bpy,bmesh,json,sys,math
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(HERE.parent),str(REPO/'art/hoplite/sprites'),str(REPO/'runtime/preview/tools')];sys.dont_write_bytecode=True
import b1_common as b1,b2_common as b2,b3_common,render_sprites as rs
from render_hoplite_b3 import patch_renderer
patch_renderer(rs,b1,b2);ctx=b1.Ctx();ctx.detach();ctx.turntable.rotation_euler.z=0;b2.attach_spear_to_palm(ctx)
cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text());cfg['blocks']['dig_private']={'source':'dig_back_fix_r2/dig.json','action':'SharedHuman_Dig_R2_Phases','extras':'dig'}
poses,meta,full=rs.load_block(cfg,'dig_private');extra=rs.DigExtras(ctx,full,poses);GRIPS={'l':.28,'r':.50}
def hull(obj):
 ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();m=ctx.rig.matrix_world.inverted()@obj.matrix_world;bm=bmesh.new()
 for v in me.vertices:bm.verts.new(m@v.co)
 ev.to_mesh_clear();bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.verts.index_update()
 tree=BVHTree.FromPolygons([v.co.copy() for v in bm.verts],[tuple(v.index for v in f.verts) for f in bm.faces]);bm.free();return tree
def gaps(e,w,tree):
 values=[]
 for t,radius in zip((0,.25,.5,.75,1),(.045,.040,.036,.032,.030)):
  v=Vector(e*(1-t)+w*t);p,n,i,d=tree.find_nearest(v);assert p is not None;values.append((d if (v-p).dot(n)>=0 else -d)-radius)
 return values
def actual_tree(obj,side=None):
 ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();m=ctx.rig.matrix_world.inverted()@obj.matrix_world;verts=[m@v.co for v in me.vertices]
 if side:
  names={g.index:g.name for g in obj.vertex_groups};allowed={f'lowerarm_{side}',f'hand_{side}',*[n for n in names.values() if n.endswith('_'+side) and n.split('_')[0] in ('thumb','index','middle','ring','pinky')]}
  good=[sum(g.weight for g in v.groups if names[g.group] in allowed)>.70 for v in me.vertices];polys=[tuple(p.vertices) for p in me.polygons if all(good[i] for i in p.vertices)]
 else:polys=[tuple(p.vertices) for p in me.polygons]
 ev.to_mesh_clear();assert len(polys)>20;return BVHTree.FromPolygons(verts,polys)
rolls=np.arange(-180,180,10);swivels=np.arange(-180,180,10);rz=np.zeros((len(rolls),3,3));r=np.radians(rolls);rz[:,0,0]=rz[:,1,1]=np.cos(r);rz[:,1,0]=np.sin(r);rz[:,0,1]=-np.sin(r);rz[:,2,2]=1
inv=ctx.rig.matrix_world.inverted();inv_r=b2._np(inv.to_3x3());inv_t=np.array(inv.translation)
def arm(frame,side,tree,board):
 rig=ctx.rig;rest=b2.arm_rest(rig,side);p_rot,p_t=b2._socket_np(side);rots=b2._np(frame.to_3x3())@rz;hand_rot=inv_r@rots@p_rot.T;point=np.array(frame@Vector((0,0,GRIPS[side])));wrist=(point-(rots@p_rot.T@p_t))@inv_r.T+inv_t
 shoulder=np.array(rig.pose.bones['upperarm_'+side].head);pole=Vector((.8 if side=='l' else -.8,-.4,-1));pole=np.array((inv.to_3x3()@pole).normalized())
 c=b2.arm_candidates(rest,shoulder,wrist,hand_rot,pole,b2.torso_frame(ctx),swivels,100,mats=True)
 # Wrist and reach are hard limits. Pose fitting cannot trade them for a gap score.
 valid=(c['wrist_deg']<=30)&(c['short']<.0001)&(np.abs(c['twist'])<=95)&(c['bend']<155)
 if not valid.any():return None
 cost=b2.arm_cost(c,.035,12,twist_range=(-75,75))+5000*c['pen'];cost[~valid]=np.inf
 for idx in np.argsort(cost,axis=None)[:160]:
  i,j=np.unravel_index(idx,cost.shape)
  if not math.isfinite(cost[i,j]):break
  e=shoulder+c['r_up'][i,j][:,1]*rest['a'];w=wrist[i];g=gaps(e,w,tree)
  if min(g)<.002:continue
  if e[2]>shoulder[2]+.025 or w[2]>shoulder[2]+.025:continue
  # Keep the refitted chain in front of the existing back board, including upperarm.
  if min(gaps(e,w,board)+gaps(shoulder,e,board))<.006:continue
  val={'cost':float(cost[i,j]),'r_up':c['r_up'][i,j],'r_lo':c['r_lo'][i,j],'hand_rot':hand_rot[i],'wrist':w,'elbow':e,'wrist_deg':float(c['wrist_deg'][i,j]),'twist':float(c['twist'][i,j]),'roll':float(rolls[i]),'swivel':float(swivels[j]),'gaps':g}
  b2.apply_arm(ctx,side,val)
  if any(actual_tree(bpy.data.objects[n],side).overlap(ACTUAL_TORSO) for n in ('Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+side.upper())):continue
  return val
 return None
seed=json.loads((HERE/'seed.json').read_text());seed_rows=json.loads((HERE/'seed_checks.json').read_text())['rows'];seed_action=seed['actions']['SharedHuman_Dig_R3_Phases']
sets=[];source_frames=[];baseline=[]
for phase,pose in poses.items():
 for n,values in full.get('left_digit_pose_wxyz_per_phase',{}).items():ctx.finger_pose[n]=Quaternion(values[phase-1])
 b1.apply_pose(ctx,pose);extra(phase);tree=hull(bpy.data.objects['Byzantine_Quilted_Cuirass']);ACTUAL_TORSO=actual_tree(bpy.data.objects['Byzantine_Quilted_Cuirass']);board=hull(ctx.props[b2.SHIELD]);source=extra.shovel.matrix_world.copy();source_frames.append(source)
 baseline.append({'phase':phase,'gaps_mm':{s:[v*1000 for v in gaps(np.array(ctx.rig.pose.bones['lowerarm_'+s].head),np.array(ctx.rig.pose.bones['hand_'+s].head),tree)] for s in 'lr'}})
 if phase<=9:
  # Freeze the complete first stroke already checked against actual arm meshes.
  # Only the toss/recovery had remaining distal chest contacts.
  fixed={n:(Quaternion(seed_action['rotation_quaternion'][n][phase-1]),Vector(seed_action.get('location',{}).get(n,[[0,0,0]]*15)[phase-1])) for n in b1.BODY};b1.apply_pose(ctx,fixed)
  m=seed['meta']['objects_armature_space_4x4_row_major']['B3_Shovel'][phase-1];frame=ctx.rig.matrix_world@Matrix([m[j:j+4] for j in range(0,16,4)]);arms={}
  for s in 'lr':
   pb=ctx.rig.pose.bones;a=seed_rows[phase-1]['arms'][s];arms[s]={'cost':0,'r_up':b2._np(pb['upperarm_'+s].matrix.to_3x3()),'r_lo':b2._np(pb['lowerarm_'+s].matrix.to_3x3()),'hand_rot':b2._np(pb['hand_'+s].matrix.to_3x3()),'wrist':np.array(pb['hand_'+s].head),'elbow':np.array(pb['lowerarm_'+s].head),'wrist_deg':a['wrist_deg'],'twist':a['twist_deg'],'roll':a['roll_deg'],'swivel':a['swivel_deg'],'gaps':[v/1000 for v in a['proxy_gaps_mm']]}
  row=seed_rows[phase-1];sets.append([{'cost':0,'frame':frame,'delta':frame@source.inverted(),'pitch':row['pitch_delta_deg'],'offset':row['tip_offset_world_m'],'arms':arms}]);print('FROZEN_STROKE',phase,flush=True);continue
 tip=source@Vector((0,0,full['shovel']['length']));axis=source.to_3x3().col[2].normalized().cross(Vector((0,0,-1))).normalized();states=[]
 def test(pitch,dx,dy,dz):
  delta=Matrix.Translation(tip+Vector((dx,dy,dz)))@Matrix.Rotation(math.radians(pitch),4,axis)@Matrix.Translation(-tip);frame=delta@source
  left=arm(frame,'l',tree,board)
  if left is None:return
  right=arm(frame,'r',tree,board)
  if right is None:return
  a={'l':left,'r':right};cost=sum(v['cost'] for v in a.values())+200*(dx*dx+dy*dy+dz*dz)+.015*pitch*pitch;states.append({'cost':cost,'frame':frame,'delta':delta,'pitch':pitch,'offset':[dx,dy,dz],'arms':a})
 old=seed_rows[phase-1];x,y,z=old['tip_offset_world_m'];p=old['pitch_delta_deg'];test(p,x,y,z)
 if not states:
  for a in (p-7.5,p,p+7.5):
   for b in (x-.05,x,x+.05):
    for c in (y-.05,y,y+.05):
     for d in (z-.05,z,z+.05):test(a,b,c,d)
 if not states:
  for a in (p-15,p,p+15):
   for b in (x-.1,x,x+.1):
    for c in (y-.1,y,y+.1):
     for d in (z-.1,z,z+.1):test(a,b,c,d)
 assert states,f'No valid whole-chain fit phase{phase}'
 states.sort(key=lambda v:v['cost'])
 states.sort(key=lambda v:v['cost']);sets.append(states[:45]);print('FIT_PHASE',phase,len(states),'best',states[0]['offset'],states[0]['pitch'],flush=True)
def trans(a,b):
 def angle(x,y):return abs((x-y+180)%360-180)
 return 6000*np.linalg.norm(np.array(a['offset'])-np.array(b['offset']))**2+.35*(a['pitch']-b['pitch'])**2+sum(2000*np.linalg.norm(a['arms'][s]['elbow']-b['arms'][s]['elbow'])**2+.035*angle(a['arms'][s]['roll'],b['arms'][s]['roll'])**2+.015*angle(a['arms'][s]['twist'],b['arms'][s]['twist'])**2 for s in 'lr')
transitions=[np.array([[trans(a,b) for b in sets[k]] for a in sets[k-1]]) for k in range(1,len(sets))]
closing=np.array([[trans(a,b) for b in sets[0]] for a in sets[-1]])
best=None
for start in range(len(sets[0])):
 values=np.full(len(sets[0]),np.inf);values[start]=sets[0][start]['cost'];backs=[]
 for k in range(1,len(sets)):
  cc=values[:,None]+transitions[k-1];idx=cc.argmin(axis=0);values=cc[idx,np.arange(len(idx))]+[v['cost'] for v in sets[k]];backs.append(idx)
 total=values+closing[:,start];end=int(total.argmin())
 if best is None or total[end]<best[0]:
  path=[end]
  for idx in reversed(backs):path.append(int(idx[path[-1]]))
  best=(float(total[end]),path[::-1])
chosen=[sets[k][j] for k,j in enumerate(best[1])];data=json.loads((HERE.parent/'dig_back_fix_r2/dig.json').read_text());action=data['actions'].pop('SharedHuman_Dig_R2_Phases');data['actions']['SharedHuman_Dig_R3_Phases']=action;rows=[]
for phase,pose in poses.items():
 state=chosen[phase-1];b1.apply_pose(ctx,pose);extra(phase)
 for side in 'lr':b2.apply_arm(ctx,side,state['arms'][side])
 corrected=b1.capture(ctx.rig);row={'phase':phase,'tip_offset_world_m':state['offset'],'pitch_delta_deg':state['pitch'],'arms':{}}
 for side in 'lr':
  a=state['arms'][side];palm=ctx.rig.matrix_world@ctx.rig.pose.bones['hand_'+side].matrix@b2.palm_socket(side);target=state['frame']@Vector((0,0,GRIPS[side]));miss=(palm.translation-target).length*1000;assert miss<.02
  row['arms'][side]={'grip_m':GRIPS[side],'miss_mm':miss,'wrist_deg':a['wrist_deg'],'twist_deg':a['twist'],'roll_deg':a['roll'],'swivel_deg':a['swivel'],'proxy_gaps_mm':[v*1000 for v in a['gaps']]}
  for n in ('upperarm','lowerarm','hand'):
   name=n+'_'+side;action['rotation_quaternion'][name][phase-1]=list(corrected[name][0]);action['location'].setdefault(name,[[0,0,0] for _ in poses])[phase-1]=list(corrected[name][1])
 rows.append(row)
for name,matrices in data['meta']['objects_armature_space_4x4_row_major'].items():
 if name.startswith('B3_'):
  for i,values in enumerate(matrices):
   m=Matrix([values[j:j+4] for j in range(0,16,4)]);m=inv@chosen[i]['delta']@ctx.rig.matrix_world@m;matrices[i]=[v for row in m for v in row]
data['meta']['candidate']='Dig R3 lower grips + whole-chain/tool clearance; pending rendered review; not installed';data['meta']['grip_stations_m_from_handle_top']=GRIPS;data['meta']['source']={'path':'art/hoplite/actions/dig_back_fix_r2/dig.json','sha256':meta['sha256']};data['meta']['tool_fit']={'policy':'fit whole two-arm chains and shaft together; dig blade height retained, lower toss allowed; native phase timing/core/shield retained','rows':[{k:r[k] for k in ('phase','tip_offset_world_m','pitch_delta_deg')} for r in rows]}
(HERE/'dig.json').write_text(json.dumps(data,indent=1)+'\n');report={'source':meta,'grips':GRIPS,'baseline':baseline,'rows':rows,'surface':'conservative closed hull of actual posed cuirass;5 forearm capsule probes per arm per phase','scope':'six arm bones, shovel/soil fit; core/legs/shield/fingers/timing retained','status':'candidate pending equipped render and mesh-contact check','limits':['Capsule proxy clearance is not actual mesh contact certification.','15native held poses; no continuous collision claim.']};(HERE/'build_checks.json').write_text(json.dumps(report,indent=2)+'\n');extra.restore();print('FITTED_R3',flush=True)
