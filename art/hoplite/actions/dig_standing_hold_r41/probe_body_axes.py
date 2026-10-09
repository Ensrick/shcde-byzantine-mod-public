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
SEED = A / 'dig_complete_r36_motion/out/initial_both_bind_seed.blend'
KEY = ROOT / 'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
REF = A / 'dig_complete_r36_motion/reference'
OUT = H / 'out/body_axes_probe.json'
DEST = H / 'out/body_axes_probe.blend'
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
        SEED: 'a46cb7f3228d9d4c810eec999160b4e66754b072f1b6b4ed87cdc7eb0c9d2f5b',
        KEY: 'ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6'}
for p, h in pins.items():
    assert sha(p) == h
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
bpy.context.scene.frame_set(16)
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
solver = NativeBothArmSolver(rig, json.loads(KEY.read_bytes()))
c = module('_r40_assets', A / 'dig_arm_push_r26/validate_cycle.py')
assets0 = c.capture_assets()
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
    pole = world[names[1]].translation - world[names[0]].translation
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



R=world['spine_03'].to_3x3().normalized()
B=R@(solver.guard._source_world.to_3x3().normalized()@solver.guard._torso_rest).inverted()@(solver.guard._source_world.to_3x3().normalized()@solver.guard._anatomical_rest)
print('BODYAXES',json.dumps({'torso_bone_y':list(up0),'anatomical_up':list(B.col[2]),'anatomical_front':list(-B.col[1]),'anatomical_left':list(B.col[0]),'pelvis':list(world['pelvis'].translation),'spine03':list(world['spine_03'].translation),'neck':list(world['neck_01'].translation),'points':{n:list(world[n].translation) for n in ['thigh_l','thigh_r','upperarm_l','upperarm_r','lowerarm_l','lowerarm_r','hand_l','hand_r','foot_l','foot_r']},'blade_bounds':[(min(v.co[i] for v in tool.data.vertices),max(v.co[i] for v in tool.data.vertices)) for i in range(3)]}),flush=True)
