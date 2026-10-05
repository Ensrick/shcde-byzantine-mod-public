"""Whole-cycle coupled left-arm correction; original fingers and unit untouched."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE.parent/'ladder_r93/manifest.json').read_text());assert h.sha(bpy.data.filepath)==m['sha256']
rig=bpy.data.objects[m['rig']];ps=rig.pose.bones;scene=bpy.context.scene;source_action=bpy.data.actions[m['action']];h.c.ac.play(rig,source_action)
frames=[1+.75*i for i in range(385)];sources=[]
for f in frames:
 scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 sources.append({n:dict(q=p.rotation_quaternion.copy(),loc=p.location.copy(),scale=p.scale.copy(),matrix=p.matrix.copy()) for n,p in ps.items()})
rig.animation_data_clear();keys={};last={};rows=[]
def basis(y,z):
 y=y.normalized();z=(z-y*z.dot(y)).normalized();return Matrix((y,z,y.cross(z))).transposed()
def angle(a,b):return math.degrees(a.rotation_difference(b).angle)
for f,base in zip(frames,sources):
 for n,p in ps.items():p.rotation_quaternion=base[n]['q'];p.location=base[n]['loc'];p.scale=base[n]['scale']
 bpy.context.view_layer.update()
 S,E,W=[ps[n].head.copy() for n in ('upperarm_l','lowerarm_l','hand_l')]
 body=(ps['spine_03'].matrix@ps['spine_03'].bone.matrix_local.inverted()).to_quaternion();up=body@Vector((0,0,1));out=body@Vector((1,0,0))
 # Keep the grip's rail-side X/Y travel; slide it 8cm lower rather than forcing
 # an elevated endpoint to fit an impossible elbow-down pose.
 target=W-up*.08;a=(E-S).length;b=(W-E).length;reach=target-S;d=reach.length;axis=reach.normalized()
 assert abs(a-b)<d<a+b,('Unreachable left ladder grip',f,d,a,b)
 along=(a*a-b*b+d*d)/(2*d);center=S+axis*along;radius=math.sqrt(a*a-along*along)
 oldpole=(E-(S+(W-S).normalized()*((a*a-b*b+(W-S).length_squared)/(2*(W-S).length)))).normalized()
 pole=oldpole-axis*oldpole.dot(axis);pole.normalize()
 desired=-up+out*.55;desired-=axis*desired.dot(axis);desired.normalize()
 turn=pole.rotation_difference(desired);swing=min(math.radians(60),turn.angle)
 pole=Quaternion(turn.axis,swing)@pole;elbow=center+pole*radius
 oldu=(E-S).normalized();oldf=(W-E).normalized();oldhinge=oldu.cross(oldf).normalized()
 newu=(elbow-S).normalized();newf=(target-elbow).normalized();hinge=newu.cross(newf).normalized()
 ru=basis(newu,hinge)@basis(oldu,oldhinge).transposed()@base['upperarm_l']['matrix'].to_3x3().normalized()
 rl=basis(newf,hinge)@basis(oldf,oldhinge).transposed()@base['lowerarm_l']['matrix'].to_3x3().normalized()
 for n,rot,pos in [('upperarm_l',ru,S),('lowerarm_l',rl,elbow),('hand_l',base['hand_l']['matrix'].to_3x3().normalized(),target)]:
  p=ps[n];p.matrix=Matrix.Translation(pos)@rot.to_4x4();p.location=base[n]['loc'];p.scale=base[n]['scale'];bpy.context.view_layer.update()
 errors=dict(elbow=(ps['lowerarm_l'].head-elbow).length,hand=(ps['hand_l'].head-target).length)
 assert max(errors.values())<.0001,(f,errors)
 local=max((ps[n].rotation_quaternion-base[n]['q']).magnitude for n in ps.keys() if n not in {'upperarm_l','lowerarm_l','hand_l'});assert local<1e-6
 qchanges={n:min(angle(base[n]['q'],ps[n].rotation_quaternion),360-angle(base[n]['q'],ps[n].rotation_quaternion)) for n in ('upperarm_l','lowerarm_l','hand_l')}
 rows.append(dict(frame=f,original_elbow=list(E),new_elbow=list(ps['lowerarm_l'].head),original_hand=list(W),new_hand=list(ps['hand_l'].head),elbow_lowering_m=(E-ps['lowerarm_l'].head).dot(up),grip_lowering_m=(W-ps['hand_l'].head).dot(up),swivel_degrees=math.degrees(swing),joint_delta_degrees=qchanges,endpoint_errors_m=errors))
 for n in ('upperarm_l','lowerarm_l','hand_l'):
  p=ps[n]
  q=p.rotation_quaternion.copy();q.normalize()
  if n in last:q.make_compatible(last[n])
  last[n]=q.copy()
  for prop,v in [('rotation_quaternion',q)]:
   for j,val in enumerate(v):keys.setdefault((f'pose.bones["{n}"].{prop}',j),[]).extend((f,float(val)))
source_action.use_fake_user=True
action=source_action.copy();action.name='Vanguard_R94_Lower_Free_Left_Shoulder_Climb';h.c.ac.replace_keys(action,keys);h.c.ac.play(rig,action);scene.frame_set(1);bpy.context.view_layer.update()
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-ladder-arm-r94/dense_curve_preserved');out.mkdir(parents=True,exist_ok=True);dest=out/'vanguard_ladder_arm_r94.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
new={k:v for k,v in m.items() if k not in ('preview_gifs',)}
new.update(scene=str(dest),sha256=h.sha(dest),source_scene=m['scene'],source_sha256=m['sha256'],source_action=m['action'],action=action.name,raw_render_root=str(out),author_review='pending_lower_left_shoulder',status='Coupled left-arm climb correction; reopened equipment checks and full view review pending.',allowed_body_rotation_edits=['upperarm_l','lowerarm_l','hand_l'],hand_lowering_m=.08,maximum_elbow_swivel_degrees=60)
(HERE/'manifest.json').write_text(json.dumps(new,indent=2)+'\n');(HERE/'construction.json').write_text(json.dumps(dict(sha256=new['sha256'],rows=rows),indent=2)+'\n')
print('## R94 saved',new['sha256'],'elbow lower range',min(r['elbow_lowering_m'] for r in rows),max(r['elbow_lowering_m'] for r in rows),'max deltas',{n:max(r['joint_delta_degrees'][n] for r in rows) for n in qchanges},flush=True)
