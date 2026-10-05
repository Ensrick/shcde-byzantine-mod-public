"""Disposable whole-chain fit against evaluated skin and the equipped torso hull.

An endpoint diagnostic only. No game export, finger changes or limb stretch.
"""
from pathlib import Path
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;sys.path.insert(0,str(ROOT.parent/'fists_r8/aligned'));sys.path.insert(0,str(ROOT))
import left_controls as lc,right_controls as rc,controls,bmesh
from mathutils.bvhtree import BVHTree
data=json.loads((ROOT/'targets_shoulder.json').read_text());assert sha(bpy.data.filepath)==data['body_sha256']
original=rig.animation_data.action;original.use_fake_user=True;draft=original.copy();draft.name='Lord_R15_Exact_Skin_Endpoint_ONLY';draft.use_fake_user=True;ac.play(rig,draft)
scene.frame_set(0);bpy.context.view_layer.update();entry={n:rig.pose.bones[n].matrix_basis.copy() for s in 'lr' for n in data['frames'][0]['arms'][s]['setup']['names'].values()}
sourceW=Matrix(data['frames'][0]['weapon_world_matrix']);sourcepalms={s:bindings.forward_height(rig.matrix_world@rig.pose.bones['hand_'+s].matrix@Vector(data['frames'][0]['arms'][s]['palm_hand_local_m'])) for s in 'lr'}
sockets={s:sourceW.inverted()@v for s,v in sourcepalms.items()};spacing=(sourcepalms['r']-sourcepalms['l']).length
sourcewidth={s:bindings.height_direction(v,rig.matrix_world.to_3x3()@rig.pose.bones['hand_'+s].matrix.to_3x3()@Vector(data['frames'][0]['arms'][s]['palm_axes']['width_hand_local'])) for s,v in sourcepalms.items()}
sign={s:1 if sourcewidth[s].dot(sourcepalms['r']-sourcepalms['l'])>0 else -1 for s in 'lr'}
visibility={o.name:o.hide_viewport for o in bpy.data.objects if o.type=='MESH'}
for n in visibility:bpy.data.objects[n].hide_viewport=n not in ['Male_Peasant_Arms','Lord_R14_Lamellar_Torso']
scene.frame_set(44);bpy.context.view_layer.update();target=data['frames'][-1];modules={'l':lc,'r':rc}
for s,module in modules.items():controls.configure(module,rig,target['arms'][s]['setup'],apply=True,attack_wrist=True)
torso=bpy.data.objects['Lord_R14_Lamellar_Torso'];tv,tt=gk.world_mesh(torso);torso_tree=BVHTree.FromPolygons(tv.tolist(),tt.tolist(),all_triangles=True)
bm=bmesh.new()
for co in tv:bm.verts.new(co)
bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False);bm.normal_update();center=Vector(tv.mean(0));planes=[]
for face in bm.faces:
 normal=face.normal.copy();point=face.verts[0].co
 if normal.dot(center-point)>0:normal.negate()
 planes.append([*normal,-normal.dot(point)])
bm.free();planes=np.array(planes);assert len(planes)>10;torso.hide_viewport=True
skin=bpy.data.objects['Male_Peasant_Arms'];regions={};triangles={}
for s in 'lr':
 groups={g.index for g in skin.vertex_groups if g.name in ['lowerarm_'+s,'hand_'+s,'LORD_R7_TwistSkin' if s=='l' else 'LORD_R8_R_TwistSkin']};assert groups
 regions[s]=np.array([sum(w.weight for w in v.groups if w.group in groups)>.6 for v in skin.data.vertices]);assert np.count_nonzero(regions[s])>50
av,at=gk.world_mesh(skin)
for s in 'lr':triangles[s]=at[np.all(regions[s][at],axis=1)];assert len(triangles[s])>20
# A downward follow-through, informed by the source chop; original sockets stay
# fixed and the model/armor/body action remains the already isolated checkpoint.
q=Quaternion((1,0,0),math.radians(230));goal=sourceW.copy();goal= q.to_matrix().to_4x4()@goal;goal.translation=Vector((.08,-.30,1.26))-goal.to_3x3()@Vector((0,0,.70))
goal_mid=np.array((goal@sockets['l']+goal@sockets['r'])*.5);goal_axis=np.array(goal.col[2].to_3d().normalized())
prior=json.loads((ROOT.parent/'overhead_r13/raised/fit.json').read_text());lo=[];hi=[];seed=[]
for s in 'lr':
 neutral=target['arms'][s]['setup']['neutral_flex_deg'];r=prior[s]['controls']
 lo.extend(np.radians([-90,-120,-120,10-neutral,-90,-40,-15]));hi.extend(np.radians([150,120,120,140-neutral,90,40,15]))
 seed.extend(np.radians([*r['shoulder'],r['flex']-neutral,r['forearm'],r['wrist'][0],r['wrist'][2]]))
lo=np.array(lo);hi=np.array(hi);seed=np.array(seed);count=0;records=[]
def evaluate(x,geometry=True):
 global count
 for i,s in enumerate('lr'):
  names=target['arms'][s]['setup']['names'];v=x[i*7:i*7+7]
  for key,angles in [('Shoulder',v[:3]),('Elbow',(v[3],0,0)),('Forearm',(0,v[4],0)),('Wrist',(v[5],0,v[6]))]:rig.pose.bones[names[key]].rotation_euler=angles
 bpy.context.view_layer.update();count+=1;palms={};widths={};profiles={}
 for s,module in modules.items():
  c=target['arms'][s];palms[s]=bindings.forward_height(rig.matrix_world@rig.pose.bones['hand_'+s].matrix@Vector(c['palm_hand_local_m']))
  widths[s]=bindings.height_direction(palms[s],rig.matrix_world.to_3x3()@rig.pose.bones['hand_'+s].matrix.to_3x3()@Vector(c['palm_axes']['width_hand_local']))
  profiles[s]=module.measure(rig,c['setup'])
 delta=palms['r']-palms['l'];axis=delta.normalized();mid=(palms['l']+palms['r'])*.5
 r=[6000*(delta.length-spacing)];r.extend(120*(np.array(mid)-goal_mid));r.extend(120*(np.array(axis)-goal_axis));r.extend(.8*(x-seed))
 av,_=gk.world_mesh(skin)
 for s in 'lr':
  d=profiles[s];r.extend(900*(np.array(widths[s])-np.array(axis)*sign[s]));r.append(1500*max(0,math.radians(d['actual_glove_to_forearm_deg']-38)))
  out=d['elbow_outside_m'];front=d['elbow_forward_m']
  r.extend([2000*max(0,math.radians(d['upperarm_from_down_deg']-155)),2000*max(0,-.250-out),2000*max(0,out-.33),2000*max(0,-.07-front),2000*max(0,front-.35),2000*max(0,.07-front) if out<0 else 0])
  samples=np.concatenate([av[regions[s]],av[triangles[s]].mean(axis=1)])
  signed=np.max(samples@planes[:,:3].T+planes[:,3],axis=1)
  r.extend(3500*np.maximum(0,.006-signed))
 return np.array(r),{'palms':palms,'axis':axis,'profiles':profiles,'vertices':av}
def fit(start):
 x=np.clip(start,lo+1e-7,hi-1e-7);lam=.05
 for iteration in range(65):
  r,m=evaluate(x);cost=r@r;J=np.column_stack([(evaluate(x+np.eye(14)[i]*1e-4)[0]-r)/1e-4 for i in range(14)])
  H=J.T@J;step=np.linalg.solve(H+np.diag(np.maximum(np.diag(H),1))*lam,-J.T@r);y=np.clip(x+step,lo+1e-7,hi-1e-7);nr,_=evaluate(y)
  if nr@nr<cost:
   if np.linalg.norm(y-x)<1e-7:x=y;break
   x=y;lam=max(1e-6,lam*.5)
  else:lam=min(1e8,lam*5)
  if iteration%10==0:print('## Exact skin fit',iteration,'cost',round(cost,3),'evaluations',count,flush=True)
 return x,float(evaluate(x)[0]@evaluate(x)[0])
probe=json.loads((ROOT/'endpoint_fit.json').read_text())['frames'][-1];start=[]
for s in 'lr':
 r=probe['arms'][s]['controls'];start.extend(np.radians([*r['shoulder'],r['flex']-target['arms'][s]['setup']['neutral_flex_deg'],r['forearm'],r['wrist'][0],r['wrist'][2]]))
x,cost=fit(np.array(start));r,m=evaluate(x);av=m['vertices'];contacts={s:len(BVHTree.FromPolygons(av.tolist(),triangles[s].tolist(),all_triangles=True).overlap(torso_tree)) for s in 'lr'}
angles={s:math.degrees(m['axis'].angle(sourcewidth[s])) for s in 'lr'}
report={'body_sha256':sha(bpy.data.filepath),'cost':cost,'evaluations':count,'forearm_torso_pairs':contacts,'profiles':m['profiles'],'controls_rad':x.tolist(),'scope':'endpoint only; full action and source fitting not established','author_review':'pending'}
(ROOT/'exact_skin_endpoint_report.json').write_text(json.dumps(report,indent=2));print('## Exact skin endpoint',json.dumps(report),flush=True)
# Record failed outcomes too; a solved least-squares problem is not acceptance.
for n,hidden in visibility.items():bpy.data.objects[n].hide_viewport=hidden
for f in [0,44]:
 scene.frame_set(f)
 if f==0:
  for n,M in entry.items():rig.pose.bones[n].matrix_basis=M
 else:evaluate(x)
 for s in 'lr':
  for n in target['arms'][s]['setup']['names'].values():
   for prop in ['location','rotation_euler','scale']:rig.pose.bones[n].keyframe_insert(prop,frame=f)
scene.frame_set(44);evaluate(x);weapon=bpy.data.objects['Lord_Drawn_Spathion'];source_axis=(sourcepalms['r']-sourcepalms['l']).normalized();rot=source_axis.rotation_difference(m['axis']);W=rot.to_matrix().to_4x4()@sourceW;W.translation=(m['palms']['l']+m['palms']['r'])*.5-W.to_3x3()@((sockets['l']+sockets['r'])*.5);weapon.matrix_world=W
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Lord_R15_Exact_Skin_Endpoint_ONLY.blend'),compress=True)
assert not any(contacts.values()),('Actual forearm still intersects armor',contacts)
