"""Native existing sword salute adapted as relative motion on the frozen R7 kit."""
import bpy,hashlib,json,math
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_celebrate_r1'
SOURCE=ROOT/'art/varangian/review/sword_body_drive_r7/Varangian_Sword_Horizontal_Drive_R7.blend'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(SOURCE)=='f51f0acc1f0d2056d8bbe8658f958769a835fdfb226f5dd95a3a177d50ed1520'
r=json.loads((SOURCE.parent/'manifest.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
visibility={o.name:o.hide_viewport for o in sc.objects if o.type=='MESH'}
for n in visibility:bpy.data.objects[n].hide_viewport=True
sc.frame_set(25);bpy.context.view_layer.update();guard={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
ankles={s:rig.pose.bones['foot_'+s].head.copy() for s in ('l','r')}
foot_rot={s:rig.pose.bones['foot_'+s].matrix.to_3x3().to_4x4() for s in ('l','r')}
def aim(n,target):
 b=rig.pose.bones[n];p=b.head.copy();q=(b.tail-p).normalized().rotation_difference((target-p).normalized())
 b.matrix=Matrix.Translation(p)@q.to_matrix().to_4x4()@Matrix.Translation(-p)@b.matrix;bpy.context.view_layer.update()
def plant(s):
 a=rig.pose.bones['thigh_'+s];b=rig.pose.bones['calf_'+s];f=rig.pose.bones['foot_'+s]
 h,k,p=a.head.copy(),b.head.copy(),f.head.copy();target=ankles[s]
 l1,l2=(k-h).length,(p-k).length;d=(target-h).length
 assert abs(l1-l2)+1e-5<d<l1+l2-1e-5,('Unreachable planted ankle',s,d,l1,l2)
 line=(target-h).normalized();pole=k-h-line*(k-h).dot(line);assert pole.length>.001
 along=(l1*l1+d*d-l2*l2)/(2*d);knee=h+along*line+math.sqrt(max(0,l1*l1-along*along))*pole.normalized()
 aim(a.name,knee);aim(b.name,target)
 f.matrix=Matrix.Translation(f.head)@foot_rot[s]
 for n in ('ball_'+s,'ball_leaf_'+s):rig.pose.bones[n].matrix_basis=guard[n]
 bpy.context.view_layer.update();assert (f.head-target).length<.0001
donor=bpy.data.actions['Varangian_Core_Celebrate_SwordShield'];rig.animation_data.action=donor
sc.frame_set(1);bpy.context.view_layer.update();start={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
times=[1+i*.25 for i in range(457)]
source=[]
for t in times:
 f=1+15*max(0,min(1,(t-25)/90));sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 source.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action=bpy.data.actions.new('Varangian_Sword_Celebration_R1')
props={bpy.data.objects[n]:('hand_r' if n.endswith('Weapon') else ('lowerarm_l' if n.endswith('Shield') else 'spine_03')) for n in r['mounts']}
for o in props:o.animation_data_clear()
previous={};prop_previous={}
for t,p in zip(times,source):
 for n,m in p.items():
  b=rig.pose.bones[n]
  b.matrix_basis=guard[n] if n in r['original_finger_pose'] else guard[n]@start[n].inverted()@m
 bpy.context.view_layer.update()
 def smooth(u):
  u=max(0,min(1,u));return u*u*u*(10-15*u+6*u*u)
 weight=smooth((t-25)/42) if t<67 else (1 if t<=79 else 1-smooth((t-79)/36))
 upper=rig.pose.bones['upperarm_r'];pivot=upper.head.copy()
 upper.matrix=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(-50*weight),4,'Z')@Matrix.Translation(-pivot)@upper.matrix
 bpy.context.view_layer.update()
 for side in ('l','r'):plant(side)
 for b in rig.pose.bones:
  if b.rotation_mode=='QUATERNION':
   if b.name in previous:b.rotation_quaternion.make_compatible(previous[b.name])
   previous[b.name]=b.rotation_quaternion.copy();b.keyframe_insert('rotation_quaternion',frame=t)
  else:b.keyframe_insert('rotation_euler',frame=t)
  b.keyframe_insert('location',frame=t);b.keyframe_insert('scale',frame=t)
 for o,n in props.items():
  o.matrix_world=rig.matrix_world@rig.pose.bones[n].matrix@Matrix(r['mounts'][o.name]);o.rotation_mode='QUATERNION'
  if o.name in prop_previous:o.rotation_quaternion.make_compatible(prop_previous[o.name])
  prop_previous[o.name]=o.rotation_quaternion.copy()
  for channel in ('location','rotation_quaternion','scale'):o.keyframe_insert(channel,frame=t)
for a in [rig.animation_data.action]+[o.animation_data.action for o in props]:
 for fc in a.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
for n,v in visibility.items():bpy.data.objects[n].hide_viewport=v
sc.frame_start=25;sc.frame_end=115;sc.frame_set(25);sc.render.fps=30
bpy.context.preferences.filepaths.save_version=0
candidate=OUT/'Varangian_Sword_Celebration_R1_body.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
r={k:v for k,v in r.items() if k in ('protected_mesh_positions','original_finger_pose','mounts','fps')}
r.update(state='PROPOSED_BODY_ONLY',author_review='pending',candidate=candidate.name,candidate_sha256=sha(candidate),body_candidate=candidate.name,body_candidate_sha256=sha(candidate),action=rig.animation_data.action.name,frames=[25,115],body_active_frames=[25,115],source_body_r7=SOURCE.relative_to(ROOT).as_posix(),source_body_r7_sha256=sha(SOURCE),native_salute_source_action=donor.name,allowed_changes='Existing native sword celebration relative body pose adapted onto R7 guard; protect meshes/materials/fingers/rig rest and R7 equipment mounts; fresh cloth.',phase_frames={'raise':[25,67],'hold':[67,79],'return':[79,115]})
r['right_arm_fit']={'method':'World-Z outward transport of complete native right arm about the upper-arm head; original forearm/wrist/finger local relationships retained','max_outward_degrees':50,'raise_frames':[25,67],'hold_frames':[67,79],'return_frames':[79,115]}
for k in ('author_review_evidence','author_review_date','author_review_scope','approved_candidate_commit'):r.pop(k,None)
(OUT/'manifest.json').write_text(json.dumps(r,indent=2));print('CELEBRATION_BODY_READY',r['candidate_sha256'],flush=True)
