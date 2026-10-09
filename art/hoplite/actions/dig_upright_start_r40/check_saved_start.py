"""Read-only saved-pose recheck; same-agent verification, not independent review."""
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

H=Path(__file__).resolve().parent
ROOT=H.parents[3]
A=H.parent
sys.dont_write_bytecode=True
def load(name,p):
    spec=importlib.util.spec_from_file_location(name,p)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def err(M,N):return max(abs(M[i][j]-N[i][j]) for i in range(4) for j in range(4))
def ref(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)}
helpers=load('_r40_geometry',A/'dig_natural_arms_r38/inspect_motion_stow_reference.py')
c,g=helpers.c,helpers.g
source=A/'dig_r20/out/key/p14.blend'
seed=A/'dig_complete_r36_motion/out/initial_both_bind_seed.blend'
candidate=H/'out/upright_start.blend'
build=H/'out/build_start_c.json'
out=H/'out/saved_start_checks.json'
assert not out.exists()
build_doc=json.loads(build.read_bytes())
assert sha(candidate)==build_doc['scene']['sha256']
bpy.ops.wm.open_mainfile(filepath=str(source))
bpy.context.scene.frame_set(16)
rig=bpy.data.objects[g.RIG_NAME]
guard=helpers.BothBindHingeGuard(rig,json.loads(g.KEY.read_bytes()))
assets=c.capture_assets()
skin=lambda r:{s:helpers.crossed(c.evaluated_triangles(['Male_Peasant_Arms'],r,s,distal=True),c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],r)) for s in 'lr'}
source_skin=skin(rig)
bpy.ops.wm.open_mainfile(filepath=str(seed))
bpy.context.scene.frame_set(1)
rig=bpy.data.objects[g.RIG_NAME]
W=rig.matrix_world.copy()
base={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
world={b.name:W @ b.matrix.copy() for b in rig.pose.bones}
T0=bpy.data.objects[helpers.TOOL].matrix_world.copy()
G0={s:T0.inverted() @ world['hand_'+s] for s in 'lr'}
mount=world['spine_02'].inverted() @ bpy.data.objects[helpers.SHIELD].matrix_world
seed_skin=skin(rig)
up=world['spine_03'].to_3x3().col[1].normalized()
P=world['pelvis'].translation.copy()
feet={s:world['foot_'+s] for s in 'lr'}
mid=(feet['l'].translation+feet['r'].translation)*.5
delta=(mid-P)*.65
delta.z=.08
Q=Matrix.Rotation(math.radians(22),4,up.cross(Vector((0,0,1))).normalized())
C=Matrix.Translation(P+delta) @ Q @ Matrix.Translation(-P)
upper={'pelvis'}|{b.name for b in rig.data.bones['pelvis'].children_recursive}
upper-=set('{}_{}'.format(n,s) for s in 'lr' for n in ('thigh','calf','foot','toe'))
bpy.ops.wm.open_mainfile(filepath=str(candidate))
bpy.context.scene.frame_set(1)
rig=bpy.data.objects[g.RIG_NAME]
pb=rig.pose.bones
T=bpy.data.objects[helpers.TOOL].matrix_world.copy()
audit=guard.audit(rig)
fail=[]
def require(name,passed,detail=None):
    if not passed:fail.append({'check':name,'detail':detail})
require('original_unchanged_native_joint_policy',audit['passed'],audit['failures'])
require('original_mesh_rest_UV_weights',c.capture_assets()==assets)
tool_err=err(T,C @ T0)
require('declared_rigid_tool_transform',tool_err<2e-5,tool_err)
grips={s:err(T.inverted() @ W @ pb['hand_'+s].matrix,G0[s]) for s in 'lr'}
feet_err={s:err(W @ pb['foot_'+s].matrix,feet[s]) for s in 'lr'}
require('exact_both_source_grips',max(grips.values())<2e-5,grips)
require('exact_both_planted_soles',max(feet_err.values())<2e-5,feet_err)
rigid_err=max(err(W @ pb[n].matrix,C @ world[n]) for n in upper)
require('rigid_upperbody_no_new_arm_or_finger_pose',rigid_err<2e-5,rigid_err)
shield_err=err((W @ pb['spine_02'].matrix).inverted() @ bpy.data.objects[helpers.SHIELD].matrix_world,mount)
require('same_back_shield_mount',shield_err<2e-5,shield_err)
legs={}
for s in 'lr':
    S,E,F=[(W @ pb[n+'_'+s].matrix).translation for n in ('thigh','calf','foot')]
    flex=math.degrees((E-S).angle(F-E))
    oldS,oldE,oldF=[world[n+'_'+s].translation for n in ('thigh','calf','foot')]
    old_flex=math.degrees((oldE-oldS).angle(oldF-oldE))
    d=(F-S).normalized()
    offset=E-S-d*(E-S).dot(d)
    oldpole=oldE-oldS
    forward=oldpole-d*oldpole.dot(d)
    lengths=[abs((E-S).length-pb['thigh_'+s].bone.length),abs((F-E).length-pb['calf_'+s].bone.length)]
    legs[s]={'knee_flex_deg':flex,'old_knee_flex_deg':old_flex,'original_bend_side_dot':offset.dot(forward),'length_errors_m':lengths}
    require('original_forward_knee_'+s,4<flex<135 and offset.dot(forward)>0,legs[s])
    require('original_unstretched_leg_'+s,max(lengths)<2e-5,lengths)
geometry=helpers.geometry(rig,source_skin,seed_skin)
geometry_passed=not any(geometry[s]['new_skin_faces_vs_original'] for s in 'lr')
geometry_passed=geometry_passed and not any(geometry[s]['full_arm_shield'][k] for s in 'lr' for k in ('crossing','coplanar_overlap','touching','degenerate'))
geometry_passed=geometry_passed and not any(geometry['shield_cuirass']['narrow_phase'][k] for k in ('crossing','coplanar_overlap','touching','degenerate'))
newup=(W @ pb['spine_03'].matrix).to_3x3().col[1].normalized()
report={'schema':'hoplite_r40_saved_static_checks/1','scope':'One reopened native initial pose, same-agent second-pass verification. No independent review, intermediate motion, dynamics or author approval.',
        'candidate':ref(candidate),'source':ref(source),'seed':ref(seed),'build':ref(build),'checker':ref(Path(__file__)),
        'mechanical_passed':not fail,'failures':fail,'native_guard':audit,'grip_errors':grips,'feet_errors':feet_err,'upperbody_rigid_transport_error':rigid_err,'tool_error':tool_err,'shield_mount_error':shield_err,
        'legs':legs,'torso_inclination_old_deg':math.degrees(up.angle(Vector((0,0,1)))),'torso_inclination_new_deg':math.degrees(newup.angle(Vector((0,0,1)))),
        'pelvis_old':list(P),'pelvis_new':list((W @ pb['pelvis'].matrix).translation),'shaft_pitch_deg':math.degrees(math.asin(abs(T.col[2].z))),
        'blade_low_z_m':min((T @ v.co).z for v in bpy.data.objects[helpers.TOOL].data.vertices if v.index>=32),
        'geometry_passed':geometry_passed,'geometry':geometry,'author_approved':False,'installed':False,
        'limitations':['Upper-body rigid transport raises shovel and reduces shaft inclination; shovel placement remains an author-review concern.','Surface checks cover named actual arms/sleeves/coat/shield selections only, not universal collision or skin deformation certification.','Existing left coat contacts are retained, not accepted or waived.']}
out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print('R40_SAVED_CHECK',report['mechanical_passed'],geometry_passed,len(fail),sha(out),flush=True)
