"""Scoped complete dual-arm celebration on the original R1 body checkpoint."""
import bpy,hashlib,json,math
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_celebrate_r2'
SOURCE=ROOT/'art/varangian/review/sword_celebrate_r1/Varangian_Sword_Celebration_R1_body.blend'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(SOURCE)=='9eed000c414771152c54e2860e7b9cef9ea34b701ba200805c2c3e84a433750a'
r=json.loads((SOURCE.parent/'manifest.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
for o in sc.objects:
 if o.type=='MESH' and 'cloak |' in o.name:o.hide_viewport=True
sc.frame_set(25);bpy.context.view_layer.update();guard={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
def smooth(u):
 u=max(0,min(1,u));return u*u*u*(10-15*u+6*u*u)
def source_time(t):
 if t<=57:return 25+42*smooth((t-25)/32)
 if t<=105:return 67
 return 79+36*smooth((t-105)/40)
times=[1+i*.25 for i in range(577)]
poses=[]
for t in times:
 f=source_time(t);sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 poses.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action=bpy.data.actions.new('Varangian_Sword_Celebration_R2')
props={bpy.data.objects[n]:('hand_r' if n.endswith('Weapon') else ('lowerarm_l' if n.endswith('Shield') else 'spine_03')) for n in r['mounts']}
for o in props:o.animation_data_clear()
def rotate(n,q):
 b=rig.pose.bones[n];p=b.head.copy();b.matrix=Matrix.Translation(p)@q.to_matrix().to_4x4()@Matrix.Translation(-p)@b.matrix;bpy.context.view_layer.update()
previous={};prop_previous={};rows=[]
for t,p in zip(times,poses):
 for n,m in p.items():rig.pose.bones[n].matrix_basis=m
 bpy.context.view_layer.update()
 weight=smooth((t-25)/32) if t<57 else (1 if t<=105 else 1-smooth((t-105)/40))
 # Three complete shoulder/elbow pulses; onset and exit have zero slope.
 u=(t-57)/48;envelope=math.sin(math.pi*u)**2 if 0<u<1 else 0
 phase=2*math.pi*3*u
 wave=envelope*math.sin(phase);lag=envelope*math.sin(phase-.5)
 rotate('spine_02',Quaternion(Vector((0,0,1)),math.radians(3.5*wave)))
 for side,sign in (('r',-1),('l',1)):
  upper=rig.pose.bones['upperarm_'+side];lower=rig.pose.bones['lowerarm_'+side];hand=rig.pose.bones['hand_'+side]
  a,b,c=upper.head.copy(),lower.head.copy(),hand.head.copy()
  axis=(b-a).cross(c-b);assert axis.length>.001
  flex=math.degrees((b-a).angle(c-b))
  desired=65-13*(wave if side=='r' else lag)
  rotate(lower.name,Quaternion(axis.normalized(),math.radians((desired-flex)*weight)))
  a=upper.head.copy();c=hand.head.copy();original=(c-a).normalized()
  # Wide lifted V keeps the real shield and blade away from the helmet.
  destination=Vector((sign*.40,-.10,.42+.075*(wave if side=='r' else lag))).normalized()
  q=original.rotation_difference(destination)
  rotate(upper.name,Quaternion().slerp(q,weight))
 for n in r['original_finger_pose']:rig.pose.bones[n].matrix_basis=guard[n]
 bpy.context.view_layer.update()
 for b in rig.pose.bones:
  assert b.rotation_mode=='QUATERNION'
  if b.name in previous:b.rotation_quaternion.make_compatible(previous[b.name])
  previous[b.name]=b.rotation_quaternion.copy()
  for channel in ('rotation_quaternion','location','scale'):b.keyframe_insert(channel,frame=t)
 for o,n in props.items():
  o.matrix_world=rig.matrix_world@rig.pose.bones[n].matrix@Matrix(r['mounts'][o.name]);o.rotation_mode='QUATERNION'
  if o.name in prop_previous:o.rotation_quaternion.make_compatible(prop_previous[o.name])
  prop_previous[o.name]=o.rotation_quaternion.copy()
  for channel in ('location','rotation_quaternion','scale'):o.keyframe_insert(channel,frame=t)
 if t%30==0:print('KEYED',t,flush=True)
 if t>=25 and t%1==0:rows.append({'frame':t,'joints':{n:list(rig.matrix_world@rig.pose.bones[n].head) for n in ('upperarm_r','lowerarm_r','hand_r','upperarm_l','lowerarm_l','hand_l','Head')}})
for a in [rig.animation_data.action]+[o.animation_data.action for o in props]:
 for fc in a.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
for o in sc.objects:
 if o.type=='MESH' and o.name.startswith('Horizontal Drive R7 cloak | '):o.hide_viewport=o.hide_render
sc.frame_start=25;sc.frame_end=145;sc.frame_set(25);sc.render.fps=30
bpy.context.preferences.filepaths.save_version=0
candidate=OUT/'Varangian_Sword_Celebration_R2_body.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
for k in ('author_review_evidence','author_review_date','author_review_scope','approved_candidate_commit','right_arm_fit','cloth','source_cloak_objects','cloth_collision_objects','frozen_collision_modifiers_disabled','settle_hold_frames'):r.pop(k,None)
r.update(state='PROPOSED_BODY_ONLY',author_review='pending',candidate=candidate.name,candidate_sha256=sha(candidate),body_candidate=candidate.name,body_candidate_sha256=sha(candidate),action=rig.animation_data.action.name,frames=[25,145],body_active_frames=[25,145],phase_frames={'raise':[25,57],'shake':[57,105],'return':[105,145]},previous_proposal=SOURCE.relative_to(ROOT).as_posix(),previous_proposal_sha256=sha(SOURCE),allowed_changes='Both arms raise and shake from native shoulders and elbows, small chest response; preserved feet/fingers/fitted prop mounts/assets and fresh cloth.')
(OUT/'manifest.json').write_text(json.dumps(r,indent=2));(OUT/'authored_joint_observations.json').write_text(json.dumps(rows,indent=2))
print('DUAL_ARM_BODY_READY',r['candidate_sha256'],flush=True)
