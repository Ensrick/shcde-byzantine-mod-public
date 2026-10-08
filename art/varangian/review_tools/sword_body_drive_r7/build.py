"""Committed passing step and distributed native trunk yaw on the frozen R6 cut."""
import bpy, hashlib, json, math
from pathlib import Path
from mathutils import Matrix, Vector
ROOT=Path(__file__).absolute().parents[4]
OUT=ROOT/'art/varangian/review/sword_body_drive_r7'
SOURCE=ROOT/'art/varangian/review/sword_horizontal_speed_r6/Varangian_Sword_Horizontal_Speed_R6.blend'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(SOURCE)=='b60baf19ab51eba5f27b52ec604b4435d69744dad53607012a62e2e33824dcf0'
r=json.loads((SOURCE.parent/'manifest.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
visibility={o.name:o.hide_viewport for o in sc.objects if o.type=='MESH'}
for n in visibility:bpy.data.objects[n].hide_viewport=True
sc.frame_set(25);bpy.context.view_layer.update()
guard={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
ankles={s:rig.pose.bones['foot_'+s].head.copy() for s in ('r','l')}
foot_rot={s:rig.pose.bones['foot_'+s].matrix.to_3x3().to_4x4() for s in ('r','l')}
CUT0,CUT1=r['delivery_frames'];ACTIVE=r['body_active_frames'][1];END=r['frames'][1]
times=[1+i*.125 for i in range(int((END-1)*8)+1)]
source=[]
for t in times:
 sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
 source.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action=bpy.data.actions.new('Varangian_Horizontal_Body_Drive_R7')
props={bpy.data.objects[n]:('hand_r' if n.endswith('Weapon') else ('lowerarm_l' if n.endswith('Shield') else 'spine_03')) for n in r['mounts']}
for o in props:o.animation_data_clear()
def smooth(u):
 u=max(0,min(1,u));return u*u*u*(10-15*u+6*u*u)
def yaw(t):
 if t<=25 or t>=ACTIVE:return 0.
 if t<37:return -12*smooth((t-25)/12)
 if t<CUT0:return -12.
 if t<CUT1:return -12+36*((t-CUT0)/(CUT1-CUT0))**2
 if t<49:
  u=(t-CUT1)/(49-CUT1);m=72/(CUT1-CUT0)*(49-CUT1)
  return (2*u**3-3*u*u+1)*24+(u**3-2*u*u+u)*m+(-2*u**3+3*u*u)*43
 return 43*(1-smooth((t-49)/(ACTIVE-49)))
def rotate_head(n,degrees):
 b=rig.pose.bones[n];p=b.head.copy()
 b.matrix=Matrix.Translation(p)@Matrix.Rotation(math.radians(degrees),4,'Z')@Matrix.Translation(-p)@b.matrix
 bpy.context.view_layer.update()
def aim(n,target):
 b=rig.pose.bones[n];p=b.head.copy();q=(b.tail-p).normalized().rotation_difference((target-p).normalized())
 b.matrix=Matrix.Translation(p)@q.to_matrix().to_4x4()@Matrix.Translation(-p)@b.matrix
 bpy.context.view_layer.update()
def leg(side,target):
 thigh=rig.pose.bones['thigh_'+side];calf=rig.pose.bones['calf_'+side];foot=rig.pose.bones['foot_'+side]
 h,k,a=thigh.head.copy(),calf.head.copy(),foot.head.copy()
 l1,l2=(k-h).length,(a-k).length;d=(target-h).length
 assert abs(l1-l2)+1e-5<d<l1+l2-1e-5,('Unreachable ankle',side,d,l1,l2)
 line=(target-h).normalized();pole=(k-h)-line*(k-h).dot(line)
 assert pole.length>.001,('Ambiguous knee plane',side)
 along=(l1*l1+d*d-l2*l2)/(2*d);height=math.sqrt(max(0,l1*l1-along*along))
 knee=h+along*line+height*pole.normalized()
 aim(thigh.name,knee);aim(calf.name,target)
 foot.matrix=Matrix.Translation(foot.head)@foot_rot[side]
 for n in ('ball_'+side,'ball_leaf_'+side):rig.pose.bones[n].matrix_basis=guard[n]
 bpy.context.view_layer.update()
 miss=(foot.head-target).length
 assert miss<.0001,('Native leg solve missed ankle',side,miss)
 return miss
previous={};prop_previous={};rows=[]
for t,p in zip(times,source):
 for n,m in p.items():rig.pose.bones[n].matrix_basis=m
 bpy.context.view_layer.update();angle=yaw(t);weight=smooth((t-37)/(CUT1-37))*(1-smooth((t-49)/(ACTIVE-49)))
 if 25<t<ACTIVE:
  pelvis=rig.pose.bones['pelvis'];m=pelvis.matrix.copy();m.translation+=Vector((-.035*weight,-.12*weight,-.025*weight));pelvis.matrix=m;bpy.context.view_layer.update()
  for n,w in (('pelvis',.33),('spine_01',.17),('spine_02',.25),('spine_03',.25)):rotate_head(n,angle*w)
  u=smooth((t-37)/8.2);v=smooth((t-49)/(60.5-49));progress=u*(1-v)
  target=ankles['r'].copy()+Vector((-.019*progress,-.615*progress,.07*math.sin(math.pi*u)**2+.06*math.sin(math.pi*v)**2))
  misses={s:leg(s,target if s=='r' else ankles['l']) for s in ('r','l')}
 else:misses={'r':0.,'l':0.}
 for b in rig.pose.bones:
  q=b.rotation_quaternion.copy();q.make_compatible(previous.get(b.name,q));b.rotation_quaternion=q;previous[b.name]=q.copy()
  for path in ('location','rotation_quaternion','scale'):b.keyframe_insert(path,frame=t)
 bpy.context.view_layer.update()
 for o,n in props.items():
  m=turn.matrix_world.inverted()@rig.matrix_world@rig.pose.bones[n].matrix@Matrix(r['mounts'][o.name]);l,q,s=m.decompose();q.make_compatible(prop_previous.get(o.name,q));prop_previous[o.name]=q.copy();o.location=l;o.rotation_quaternion=q;o.scale=s
  for path in ('location','rotation_quaternion','scale'):o.keyframe_insert(path,frame=t)
 if t>=25:rows.append({'frame':t,'added_trunk_yaw_deg':angle,'weight_transfer':weight,'leg_target_errors_m':misses})
for o in [rig]+list(props):
 for fc in o.animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
for n,v in visibility.items():bpy.data.objects[n].hide_viewport=v
sc.frame_start=25;sc.frame_end=END;sc.frame_set(25);sc.render.fps=30;bpy.context.preferences.filepaths.save_version=0
candidate=OUT/'Varangian_Sword_Horizontal_Drive_R7_body.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
for k in ('body_candidate','body_candidate_sha256','time_scale_factor','body_key_step_after_guard'):r.pop(k,None)
r.update(state='PROPOSED_BODY_ONLY',author_review='pending',candidate=candidate.name,candidate_sha256=sha(candidate),action=rig.animation_data.action.name,source_body_r6=SOURCE.relative_to(ROOT).as_posix(),source_body_r6_sha256=sha(SOURCE),body_bake_step=.125,allowed_changes='Committed right passing step, pelvis weight transfer and distributed hip/spine yaw; preserve original arm/wrist/finger local motion, current timing and rigid mounts; fresh cloth.',step_targets={'start_frame':37,'plant_frame':45.2,'return_start':49,'return_end':60.5,'right_stride_m':.615,'right_lift_m':.07,'added_pelvis_forward_m':.12,'left_footprint':'guard25'},added_yaw_distribution={'pelvis':.33,'spine_01':.17,'spine_02':.25,'spine_03':.25})
(OUT/'manifest.json').write_text(json.dumps(r,indent=2));(OUT/'build_checks.json').write_text(json.dumps({'body_sha256':sha(candidate),'source_sha256':sha(SOURCE),'rows':rows,'limits':'Reachable native two-link endpoints and source knee plane; no clinical ROM or continuous contact certification.'},indent=2));print('DRIVE_BODY_READY',sha(candidate),flush=True)
