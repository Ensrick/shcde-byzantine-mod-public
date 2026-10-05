"""Small coupled shield-arm tuck/lower on the accepted R87 complete walk."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE.parent/'walk_r87/manifest.json').read_text());assert h.sha(bpy.data.filepath)==m['sha256']
rig=bpy.data.objects[m['rig']];ps=rig.pose.bones;scene=bpy.context.scene
h.c.ac.play(rig,bpy.data.actions[m['action']]);bases=[]
for i in range(129):
 f=1+i*.625;scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();bases.append({n:(p.rotation_quaternion.copy(),p.location.copy(),p.scale.copy()) for n,p in ps.items()})
rig.animation_data_clear();keys={};last={};records=[]
amount=.5
for i,base in enumerate(bases):
 f=1+i*.625
 for n,p in ps.items():p.rotation_quaternion,p.location,p.scale=base[n]
 bpy.context.view_layer.update()
 S,E,W=[ps[n].head.copy() for n in ('upperarm_l','lowerarm_l','hand_l')]
 old={n:ps[n].matrix.to_quaternion() for n in ('upperarm_l','lowerarm_l','hand_l')}
 body=(ps['spine_03'].matrix@ps['spine_03'].bone.matrix_local.inverted()).to_quaternion()
 offset=body@(Vector((0,.045,-.035))*amount);target=W+offset
 guide=E+body@(Vector((0,.02,-.05))*amount);a=(E-S).length;b=(W-E).length;d=(target-S).length;axis=(target-S).normalized()
 assert abs(a-b)+.005<d<a+b-.005,('Unreachable left wrist',f,a,b,d)
 along=(a*a-b*b+d*d)/(2*d);center=S+axis*along;rad=(a*a-along*along)**.5
 pole=guide-center;pole-=axis*pole.dot(axis);assert pole.length>.01;elbow=center+pole.normalized()*rad
 def aim(n,from_vec,to_vec):
  p=ps[n];rot=from_vec.normalized().rotation_difference(to_vec.normalized()).to_matrix()@p.matrix.to_3x3().normalized();p.matrix=Matrix.Translation(p.head)@rot.to_4x4();bpy.context.view_layer.update()
 aim('upperarm_l',E-S,elbow-S)
 assert (ps['lowerarm_l'].head-elbow).length<2e-5
 aim('lowerarm_l',ps['hand_l'].head-ps['lowerarm_l'].head,target-ps['lowerarm_l'].head)
 assert (ps['hand_l'].head-target).length<2e-5
 hand=ps['hand_l'];wrist=hand.head.copy();fore=(wrist-ps['lowerarm_l'].head).normalized();knuckle=(ps['middle_01_l'].head-wrist).normalized()
 hand.matrix=Matrix.Translation(wrist)@(knuckle.rotation_difference(fore).to_matrix()@hand.matrix.to_3x3().normalized()).to_4x4();bpy.context.view_layer.update()
 angles={n:math.degrees(old[n].rotation_difference(ps[n].matrix.to_quaternion()).angle) for n in old}
 assert max(angles.values())<22,('Correction exceeds small scoped rotation',f,angles)
 for n,p in ps.items():
  q=p.rotation_quaternion.copy()
  if n in last:q.make_compatible(last[n])
  last[n]=q.copy()
  for field,vals in [('rotation_quaternion',q),('location',p.location),('scale',p.scale)]:
   for j,v in enumerate(vals):keys.setdefault((f'pose.bones["{n}"].{field}',j),[]).extend((f,float(v)))
 records.append({'frame':f,'wrist_offset':list(wrist-W),'upper_length_error':abs((ps['lowerarm_l'].head-ps['upperarm_l'].head).length-a),'fore_length_error':abs((wrist-ps['lowerarm_l'].head).length-b),'world_rotation_delta_deg':angles})
action=h.c.ac.write_keys('Vanguard_R88_Closer_Lower_Shield_Walk',rig,keys);h.c.ac.play(rig,action)
scene.frame_start=1;scene.frame_end=81;scene.render.fps=60;scene.frame_set(1);bpy.context.view_layer.update()
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-walk-r88');out.mkdir(parents=True,exist_ok=True);dest=out/'vanguard_walk_r88.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
new=dict(m);new.update(scene=str(dest),sha256=h.sha(dest),action=action.name,source_scene=m['scene'],source_sha256=m['sha256'],raw_render_root=str(out),status='Small shield-arm tuck and lower; checks and review pending',author_review='pending',scope='Only left shoulder, elbow and neutral wrist pose adjusted coherently. Entire R87 gait, right sword-arm swing, rigid fittings and appearance preserved.',construction_rows=records,shield_arm_offset_body_axes=[0,.045*amount,-.035*amount],elbow_guide_offset_body_axes=[0,.02*amount,-.05*amount],preview_gifs=[],tuck_amount=amount)
(HERE/'manifest.json').write_text(json.dumps(new,indent=2)+'\n');print('## R88 coupled arm tuck/lower saved',str(dest),flush=True)
print('## Max joint orientation adjustment',max(v for r in records for v in r['world_rotation_delta_deg'].values()),flush=True)
