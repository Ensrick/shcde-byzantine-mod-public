"""One upright initial stance; fixed soles, original limbs and guarded grasps."""
import hashlib
import importlib.util
import json
import math
import sys
import traceback
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

H = Path(__file__).resolve().parent
ROOT = H.parents[3]
A = H.parent
SOURCE = A / 'dig_r20/out/key/p14.blend'
SEED = H / 'out/reference_pre_lift_m.blend'
KEY = ROOT / 'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
REF = A / 'dig_complete_r36_motion/reference'
OUT = H / 'out/reference_pre_lift_p.json'
DEST = H / 'out/reference_pre_lift_p.blend'
assert not OUT.exists() and not DEST.exists()
sys.dont_write_bytecode = True
sys.path[:0] = [str(REF), str(A / 'dig_straight_down_r39')]
from native_both_arm_solver import NativeBothArmSolver, ArmFitError
from static_fine_arm_selection import select_static_fine

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def module(name, p):
    s = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m

def mat(M):
    return [list(r) for r in M]

def merr(M, N):
    return max(abs(M[i][j] - N[i][j]) for i in range(4) for j in range(4))

pins = {SOURCE: '98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4',
        SEED: '006cc13223e95e37782deb0f60b5f4b61f62ea06230941bba9c3e0ef3a4ff901',
        KEY: 'ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6'}
for p, h in pins.items():
    assert sha(p) == h
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
bpy.context.scene.frame_set(16)
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
solver = NativeBothArmSolver(rig, json.loads(KEY.read_bytes()))
c = module('_r40_assets', A / 'dig_arm_push_r26/validate_cycle.py')
assets0 = c.capture_assets()
bpy.ops.wm.open_mainfile(filepath=str(A/'dig_complete_r36_motion/out/initial_both_bind_seed.blend'))
source_leg_rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];source_leg_W=source_leg_rig.matrix_world
original_knee_pole={side:(source_leg_W@source_leg_rig.pose.bones['calf_'+side].matrix).translation-(source_leg_W@source_leg_rig.pose.bones['thigh_'+side].matrix).translation for side in 'lr'}
bpy.ops.wm.open_mainfile(filepath=str(SEED))
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
pb, W = rig.pose.bones, rig.matrix_world.copy()
tool, shield, soil = [bpy.data.objects[n] for n in
                      ('B3_Shovel', 'Byzantine_Left_Forearm_Shield', 'B3_Soil_Lump')]
for o in (rig, tool, shield, soil):
    o.animation_data_clear()
    if o != rig:
        M = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = M
soil.hide_render = True
solver.bind(rig)
base = {b.name: b.matrix_basis.copy() for b in pb}
world = {b.name: W @ b.matrix.copy() for b in pb}
feet = {s: world['foot_' + s].copy() for s in 'lr'}
T0 = tool.matrix_world.copy()
G0 = {s: T0.inverted() @ world['hand_' + s] for s in 'lr'}
mount = world['spine_02'].inverted() @ shield.matrix_world
rest = {b.name: W @ b.matrix_local for b in rig.data.bones}
rest_head = {b.name: W @ b.head_local for b in rig.data.bones}
up0 = world['spine_03'].to_3x3().col[1].normalized()
vertical = Vector((0, 0, 1))
axis = up0.cross(vertical).normalized()
midfeet = (feet['l'].translation + feet['r'].translation) * .5

def assign(name, M):
    bone = rig.data.bones[name]
    pb[name].matrix_basis = bone.convert_local_to_pose(
        W.inverted() @ M, bone.matrix_local,
        parent_matrix=pb[bone.parent.name].matrix if bone.parent else Matrix(),
        parent_matrix_local=bone.parent.matrix_local if bone.parent else Matrix(),
        invert=True)
    bpy.context.view_layer.update()

def plant(side):
    names = ['thigh_' + side, 'calf_' + side, 'foot_' + side]
    S = (W @ pb[names[0]].matrix).translation.copy()
    F = feet[side].translation.copy()
    Sr, Er, Fr = [rest_head[n] for n in names]
    a, b = (Er - Sr).length, (Fr - Er).length
    d = (F - S).length
    if not abs(a-b) + 1e-5 < d < a+b - 1e-5:
        raise ValueError('Unreachable original-length planted leg ' + side)
    u = (F - S).normalized()
    pole = original_knee_pole[side]
    v = (pole - u * pole.dot(u)).normalized()
    x = (a*a + d*d - b*b) / (2*d)
    E = S + u*x + v*math.sqrt(max(0, a*a-x*x))
    ur, ar = (Er-Sr).normalized(), (Fr-Er).normalized()
    hr = (Sr-Er).cross(Fr-Er).normalized()
    ug, ag = (E-S).normalized(), (F-E).normalized()
    hg = (S-E).cross(F-E).normalized()
    D = Matrix((ug, hg, ug.cross(hg))).transposed() @ Matrix((ur, hr, ur.cross(hr)))
    U = D @ rest[names[0]].to_3x3()
    bend = math.atan2(hg.dot((D @ ar).cross(ag)), (D @ ar).dot(ag))
    L = Matrix.Rotation(bend, 3, hg) @ D @ rest[names[1]].to_3x3()
    for n, R, P in ((names[0], U, S), (names[1], L, E)):
        M = R.to_4x4()
        M.translation = P
        assign(n, M)
    assign(names[2], feet[side])
    flex = math.degrees(ug.angle(ag))
    if not 4 < flex < 135:
        raise ValueError('Original forward-knee interval refused ' + str(flex))
    return {'knee_flex_deg': flex, 'knee_world': list(E),
            'foot_error': merr(W @ pb[names[2]].matrix, feet[side]),
            'leg_segment_length_errors_m': [abs((E-S).length-a), abs((F-E).length-b)],
            'hinge_plane': list(hg), 'knee_on_original_bend_side': (E-(S+u*x)).dot(v) > 0}

def body(raise_m, upright_deg, hip_forward_gain):
    for n, M in base.items():
        pb[n].matrix_basis = M
    bpy.context.view_layer.update()
    P = world['pelvis'].translation.copy()
    delta = (midfeet-P) * hip_forward_gain
    delta.z = raise_m
    Q = Matrix.Rotation(math.radians(upright_deg), 4, axis)
    C = Matrix.Translation(P+delta) @ Q @ Matrix.Translation(-P)
    assign('pelvis', C @ world['pelvis'])
    legs = {s: plant(s) for s in 'lr'}
    shield.matrix_world = W @ pb['spine_02'].matrix @ mount
    return C, legs



# Rigidly lower the checked body/tool4cm, and replant soft-kneed legs in a
# closer, slightly staggered standing base. No arm/hand fitting or motion.
P0=world['pelvis'].translation.copy();P=P0-vertical*.04
assign('pelvis',Matrix.Translation(-vertical*.04)@world['pelvis'])
front=Vector((-.6118825078010559,-.7909486889839172,0));left=vertical.cross(front).normalized()
lengths={s:((rest_head['calf_'+s]-rest_head['thigh_'+s]).length,(rest_head['foot_'+s]-rest_head['calf_'+s]).length) for s in 'lr'}
span={s:math.sqrt(a*a+b*b+2*a*b*math.cos(math.radians(12))) for s,(a,b) in lengths.items()}
newfeet={}
for s in 'lr':
 S=(W@pb['thigh_'+s].matrix).translation.copy();dz=S.z-feet[s].translation.z
 radius=math.sqrt(max(0,span[s]**2-dz**2))
 direction=(front+left*(.15 if s=='l' else -.15)).normalized()
 M=feet[s].copy();M.translation=S+direction*radius;M.translation.z=feet[s].translation.z;newfeet[s]=M
feet=newfeet;legs={s:plant(s) for s in 'lr'}
C=Matrix.Translation(-vertical*.04);tool.matrix_world=C@T0;shield.matrix_world=W@pb['spine_02'].matrix@mount
bpy.context.view_layer.update()
audit=solver.guard.check(rig)
if not audit['passed']:raise ValueError(audit['failures'])
assets=c.capture_assets()
if assets['rest']!=assets0['rest'] or assets['meshes']!=assets0['meshes']:raise ValueError('Original assets changed')
T=tool.matrix_world.copy()
Gerror={s:merr(T.inverted()@W@pb['hand_'+s].matrix,G0[s]) for s in 'lr'}
if max(Gerror.values())>2e-5:raise ValueError('Rigid grasp drift')
upper={'spine_01'}|{b.name for b in rig.data.bones['spine_01'].children_recursive}
rigid_error=max(merr(W@pb[n].matrix,C@world[n]) for n in upper)
if rigid_error>2e-5:raise ValueError('Upper pose changed')
blade_low=min((T@v.co).z for v in tool.data.vertices if v.index>=32)
if not -.05<blade_low<0:raise ValueError('Blade entry refused')
scene=bpy.context.scene;scene.frame_start=scene.frame_end=1;scene.frame_set(1);scene['hoplite_motion_status']='DIAGNOSTIC_VALID_STATIC_CHECKPOINT_ONLY';scene['hoplite_motion_scope']='R41_UNAPPROVED_REFERENCE_PRE_LIFT'
bpy.ops.wm.save_as_mainfile(filepath=str(DEST))
report={'schema':'hoplite_r41_grounded_reference/1','scope':'ONE static pre-lift reference pose; no motion/approval.',
 'source_pins':{p.relative_to(ROOT).as_posix():h for p,h in pins.items()},'script_sha256':sha(__file__),'saved':True,
 'scene':{'path':DEST.relative_to(ROOT).as_posix(),'sha256':sha(DEST)},'winner':{'legs':legs,'feet':{s:mat(feet[s]) for s in 'lr'},'pelvis':list(P),'tool_matrix':mat(T),'declared_G':{s:mat(G0[s]) for s in 'lr'},'shaft_stations':{s:G0[s].translation.z for s in 'lr'},'blade_low_z_m':blade_low},
 'original_guard':audit,'grip_error':Gerror,'rigid_upper_error':rigid_error,'author_approved':False,'installed':False}
OUT.write_text(json.dumps(report,indent=2,default=str)+'\n',encoding='utf-8')
print('REFERENCE_O',True,blade_low,legs,sha(OUT),flush=True)
