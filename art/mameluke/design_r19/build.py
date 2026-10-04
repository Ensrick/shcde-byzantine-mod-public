"""R19: calibrated one-axis elbow with distributed forearm roll; static review."""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(R/'art/cataphract/candidates/right_arm_guard_r1'),str(R/'art/tools'),str(H.parent/'design_r15')]
import controls,gear_kit as gk,preservation as pv
controls.PREFIX='MAM_R19_';controls.ROT='Mameluke calibrated joint bounds';controls.LOC='Mameluke no joint translation';controls.SCALE='Mameluke no limb stretch'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((H.parent/'design_r18/manifest.json').read_text());src=Path(m['candidate']);assert sha(src)==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.context.view_layer.update()
base=pv.poses();rest={b.name:list(map(list,b.matrix_local)) for b in rig.data.bones};geometry=pv.geometry_snapshot()
# Calibrate from the already restored R16 fist, not the backwards hand bind.
L=rig.pose.bones['lowerarm_l'].matrix.to_3x3().normalized();W=rig.pose.bones['hand_l'].matrix.to_3x3().normalized()
neutral=rig.data.bones['lowerarm_l'].matrix_local.to_3x3()@L.inverted()@W
for n in ('upperarm_l','lowerarm_l','hand_l'):rig.pose.bones[n].matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update()
setup=controls.install(rig,'arm','l',neutral)
u=Vector((.34,-.10,-.935)).normalized();v=Vector((.08,-.94,-.33)).normalized();hinge=u.cross(v).normalized()
ru=rig.data.bones['upperarm_l'].matrix_local.to_3x3().normalized();rl=rig.data.bones['lowerarm_l'].matrix_local.to_3x3().normalized()
bind=ru.col[1].cross(rl.col[1]).normalized()
target=controls.frame(hinge,u)@controls.frame(bind,ru.col[1]).inverted()@ru
prox=rig.pose.bones[setup['controls']['Proximal']]
rest_local=prox.parent.bone.matrix_local.inverted()@prox.bone.matrix_local
desired=target@ru.inverted()@prox.bone.matrix_local.to_3x3()
angles=[math.degrees(a) for a in ((prox.parent.matrix@rest_local).to_3x3().inverted()@desired).to_euler('XYZ')]
flex=math.degrees(u.angle(v));controls.set_pose(rig,setup,proximal=angles,flex=flex,twist=25,end=(0,0,0))
# An elbow is a hinge: refuse sideways rotation, backwards flexion and stretch.
controls.validate(rig,setup)
for n,val in rest.items():assert gk.matrix_error(rig.data.bones[n].matrix_local,Matrix(val))<2e-6,n
for obj,bones in base.items():
 for n,val in bones.items():
  if obj==rig.name and n in setup['originals']:continue
  assert gk.matrix_error(bpy.data.objects[obj].pose.bones[n].matrix_basis,Matrix(val))<2e-6,(obj,n)
now=pv.geometry_snapshot();skin={d['mesh'] for d in setup['skin']}
for n,val in geometry.items():
 if n not in skin:assert now[n]==val,n
rig['mameluke_left_arm_r19']=json.dumps(setup)
rig['mameluke_left_arm_scope']='Static shield-side carry review; bounded hinge + distal twist. Fingers and original bind unchanged; other actions untested.'
bpy.context.preferences.filepaths.save_version=0
dest=H/'_work/Mameluke_Natural_Left_Elbow_R19.blend';dest.parent.mkdir(exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
record={'source':str(src),'source_sha256':sha(src),'candidate':str(dest),'candidate_sha256':sha(dest),'controls_helper':str(R/'art/cataphract/candidates/right_arm_guard_r1/controls.py'),'controls_helper_sha256':sha(R/'art/cataphract/candidates/right_arm_guard_r1/controls.py'),'setup':setup,'original_pose':base,'original_rest':rest,'original_geometry':geometry,'pose_controls':{'shoulder_deg':angles,'flex_deg':flex,'forearm_twist_deg':25,'wrist_deg':[0,0,0]},'neutral_hand_frame':list(map(list,neutral)),'author_review':'pending','shield':'R16 wooden shield remains rejected; hidden only in unsaved review. Seljuk asset identification pending.','coverage':'Static left arm only; no animation, sprite export or game deployment.'}
(H/'manifest.json').write_text(json.dumps(record,indent=2));print('## R19 saved',record['pose_controls'],flush=True)
