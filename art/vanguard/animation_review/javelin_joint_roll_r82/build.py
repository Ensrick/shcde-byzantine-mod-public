"""R82: remove compensating joint roll from carry, lowering and recovery."""
import bpy,json,sys,math,hashlib,numpy as np
from pathlib import Path
from types import SimpleNamespace
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];OUT=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-r82');OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=json.loads((HERE.parent/'javelin_step_followthrough_r81/manifest.json').read_text());assert sha(bpy.data.filepath)==source['sha256']
rig=bpy.data.objects[source['rig']];ps=rig.pose.bones;scene=bpy.context.scene;action=bpy.data.actions[source['action']];ctx=SimpleNamespace(rig=rig)
rest=h.b2.arm_rest(rig,'r');socket=Matrix(source['overhand_socket_hand_local']);samples=[]
for f in range(1,98):
 h.c.ac.play(rig,action);scene.frame_set(f);bpy.context.view_layer.update()
 samples.append({'basis':{n:(p.rotation_quaternion.copy(),p.location.copy(),p.scale.copy()) for n,p in ps.items()},'mat':{n:p.matrix.copy() for n,p in ps.items()}})
def profile(s):
 mat=s['mat'];ch=mat['spine_03'].to_3x3().normalized();up=mat['upperarm_r'].to_3x3().normalized();lo=mat['lowerarm_r'].to_3x3().normalized();hand=mat['hand_r'].to_3x3().normalized()
 hinge=up@rest['up_local'].col[1];bend=math.atan2(up.col[1].cross(lo.col[1]).dot(hinge),up.col[1].dot(lo.col[1]))
 lo0=h.b2._basis(lo.col[1],hinge)@rest['lo_local'].transposed()
 return {'upper':(ch.inverted()@up).to_quaternion(),'bend':bend,'forearm':(lo0.inverted()@lo).to_quaternion(),'wrist':Matrix((rest['C'].T@h.b2._np(lo.inverted()@hand)).tolist()).to_quaternion()}
loaded=profile(samples[17]);release_profile=profile(samples[57]);low=profile(samples[74])
carry=dict(low,bend=math.radians(75),forearm=Quaternion(Vector((0,1,0)),math.radians(45)),wrist=Quaternion((1,0,0,0)))
low=dict(low,forearm=release_profile['forearm'],wrist=Quaternion((1,0,0,0)))
changed={f'pose.bones["{n}"].rotation_quaternion' for n in ('upperarm_r','lowerarm_r','hand_r')}
protected={(c.data_path,c.array_index):[float(v) for p in c.keyframe_points for v in p.co] for c in h.c.ac.channelbag(action).fcurves if c.data_path not in changed}
geometry={n:h.geometry_signature(bpy.data.objects[n]) for n in source['geometry']}
def smooth(t):
 t=max(0,min(1,t));return t*t*(3-2*t)
def apply(a,b,t):
 up=ps['spine_03'].matrix.to_3x3().normalized()@a['upper'].slerp(b['upper'],t).to_matrix();bend=a['bend']+(b['bend']-a['bend'])*t
 hinge=up@rest['up_local'].col[1];lower=Quaternion(hinge,bend)@up.col[1]
 lo=h.b2._basis(lower,hinge)@rest['lo_local'].transposed()@a['forearm'].slerp(b['forearm'],t).to_matrix()
 hand=lo@Matrix(rest['C'].tolist())@a['wrist'].slerp(b['wrist'],t).to_matrix()
 h.b2.apply_arm(ctx,'r',{'r_up':h.b2._np(up),'r_lo':h.b2._np(lo),'hand_rot':h.b2._np(hand)})
rows=[];keys={};last={};flight_start=None;jav=bpy.data.objects['Vanguard_Javelin_Throw'];jav.animation_data_clear();aim=Vector(source['trajectory'])
for f in range(1,98):
 rig.animation_data_clear()
 for n,(q,l,s) in samples[f-1]['basis'].items():ps[n].rotation_quaternion=q;ps[n].location=l;ps[n].scale=s
 bpy.context.view_layer.update()
 if f<18:apply(carry,loaded,smooth((f-1)/17))
 elif f>58:
  if f<=75:apply(release_profile,low,smooth((f-58)/17))
  else:apply(low,carry,smooth((f-75)/22))
 for n,q in source['fingers'].items():ps[n].rotation_quaternion=Quaternion(q)
 bpy.context.view_layer.update();palm=rig.matrix_world@ps['hand_r'].matrix@socket
 if f<58:jav.matrix_world=palm
 else:
  if flight_start is None:flight_start=palm.copy()
  flight=flight_start.copy();dt=(f-58)/40;flight.translation+=aim*(4*dt)+Vector((0,0,-.5*9.81*dt*dt));jav.matrix_world=flight
 jav.hide_render=f>=62
 for prop in ('location','rotation_quaternion','scale','hide_render'):jav.keyframe_insert(prop,frame=f)
 for n,p in ps.items():
  q=p.rotation_quaternion.copy()
  if n in last:q.make_compatible(last[n])
  last[n]=q.copy()
  for field,values in [('rotation_quaternion',q),('location',p.location),('scale',p.scale)]:
   for i,v in enumerate(values):keys.setdefault((f'pose.bones["{n}"].{field}',i),[]).extend((f,v))
 rows.append({'frame':f,'grip':list(palm.translation),'shaft_axis':list(palm.to_3x3().col[2].normalized())})
keys.update(protected)
for c in h.c.ac.channelbag(action).fcurves:
 if c.data_path in changed:
  vals=keys[(c.data_path,c.array_index)]
  for p in c.keyframe_points:
   f=int(p.co.x)
   if 18<=f<=58:vals[(f-1)*2+1]=float(p.co.y)
new=h.c.ac.write_keys('Vanguard_R82_Neutral_Carry_No_Unwind_Throw',rig,keys);h.c.ac.play(rig,new);scene.frame_set(1);bpy.context.view_layer.update()
out=OUT/'vanguard_joint_roll_r82.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
assert all(h.geometry_signature(bpy.data.objects[n])==sig for n,sig in geometry.items())
m={k:source[k] for k in ('appearance_source_scene','appearance_source_sha256','rig','frames','fps','duration_seconds','release_frame','trajectory','motion_source','fingers','overhand_socket_hand_local')}
m.update(scene=str(out),sha256=sha(out),source_scene=source['scene'],source_sha256=source['sha256'],action=new.name,geometry=geometry,rows=rows,raw_render_root=str(OUT),changed_curve_paths=sorted(changed),protected_curve_count=len(protected),status='Neutral carry/no-unwind candidate; saved checks and visual review pending',author_review='pending',installed_in_game=False,pending=['Full action review','Native control migration and sprites after approval'])
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R82 neutral carry throw saved',flush=True)
