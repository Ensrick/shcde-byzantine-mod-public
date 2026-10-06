"""Icon Bearer R89 idle / R92 thrust, body stage (approved actions, spec by folder): the approved R48 alert motion (R49 "Excellent!") unchanged, prepared for
the current cape and banner cloth (author 2026-10-05 after the R88 run: "Excellent! Next?").

The healer carrier's idle slots 640-895 (32 phases) serve both idle states: state 1 loops 1-32, state 2 (enemy
near) ping-pongs phases 1-9 (art/hoplite/CARRIER_BEDOUIN_HEALER.md). One idle covers both.

Lead-in frames 1-25 ease from the R82 frame-1 pose (every cloth Basis pose) into R48 frame 1; then R48's 120-frame
loop (4 s at 30 fps) repeats CYCLES times with its keys copied exactly. The standard stays on the R64 palm socket
(R48 planted it by the arm solve); the mantle clasp and fastenings follow the chest. Output feeds
bake_walk_cloth_r86.py like the walk and run body stages.

Run headless on a COPY of the protected R85W scene in D:/CodexArtReviews/icon_bearer_idle_r89/.
"""
import bpy, sys, json, math, hashlib
from pathlib import Path
import numpy as np
from mathutils import Matrix
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'art/icon_bearer'))
import ib_common as ib
from ib_common import b1

SOURCE = Path('D:/CodexArtReviews/icon_bearer_cape_r85w/icon_bearer_cape_r85w_LOCAL.blend')
SOURCE_SHA = '8bd16e62ba120ec6c61fb2118fc8d3b14308f9ba34b4b79208588dc383032d53'
OUT = Path(bpy.data.filepath).parent
SPECS = {   # approved actions re-simulated with the current cloth; R89 reproduces unchanged
    'icon_bearer_idle_r89': dict(action='IB_Alert_Vertical_R48', cycles=3, settle=0, hold=0, prefix='IB_R89_Idle_', oneshot=False),
    # R92: the approved R61 thrust ("That's good, now a horizontal swing."), one-shot like the accepted R85W cut:
    # lead-in, 2 s settle at the start pose, the 72-frame action, a 4 s hold for the cloth.
    'icon_bearer_thrust_r92': dict(action='IB_Sword_Stab_R61', cycles=1, settle=60, hold=120, prefix='IB_R92_Thrust_', oneshot=True),
    # R93: the same body; its cloth stage adds the padded sleeves and scabbard as cape colliders (R92's cape went
    # through the sword-arm sleeve for the whole thrust, which the walk and idle never touched).
    'icon_bearer_thrust_r93': dict(action='IB_Sword_Stab_R61', cycles=1, settle=60, hold=120, prefix='IB_R93_Thrust_', oneshot=True),
}
SPEC = SPECS[OUT.name]
BODY = OUT / (OUT.name + '_BODY.blend'); PFX = SPEC['prefix']
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(bpy.data.filepath) == SOURCE_SHA and not BODY.exists()
APPROVED = SPEC['action']; LEAD, CYCLES, SETTLE, HOLD = 24, SPEC['cycles'], SPEC['settle'], SPEC['hold']
sc = bpy.context.scene; rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type == 'CLOTH': m.show_viewport = False; m.show_render = False
std = bpy.data.objects['IB_Icon_Standard']; socket = bpy.data.objects['IB_R64_Standard_Palm_Socket']
FAST = ['IB_Mantle_Clasp', 'IB_Mantle_Fastening_-1', 'IB_Mantle_Fastening_1']
play = lambda name: ib.b1.ac.play(rig, bpy.data.actions[name])

play('IB_R82_Restrained_Forearm_Roll'); sc.frame_set(1); bpy.context.view_layer.update()
chest0 = (rig.matrix_world @ rig.pose.bones['spine_03'].matrix).copy()
fast0 = {n: bpy.data.objects[n].matrix_world.copy() for n in FAST}
start = {n: pb.matrix_basis.copy() for n, pb in rig.pose.bones.items()}
act = bpy.data.actions[APPROVED]; first, last = (int(round(x)) for x in act.frame_range)
CYC = last - first; assert CYC > 0, (first, last)
play(APPROVED); poses = []
for f in range(first, last + 1):
    sc.frame_set(f); bpy.context.view_layer.update()
    poses.append({n: pb.matrix_basis.copy() for n, pb in rig.pose.bones.items()})
seam = max(float(np.abs(np.array(poses[0][n]) - np.array(poses[-1][n])).max()) for n in poses[0])
socket_basis = socket.matrix_basis.copy()

rig.animation_data.action = None
for o in [bpy.data.objects[n] for n in FAST]:
    o.rotation_mode = 'QUATERNION'
    if o.animation_data and o.animation_data.action: o.animation_data.action.use_fake_user = True
rkeys, fkeys, last_q = {}, {n: {} for n in FAST}, {}
def set_pose(basis):
    for n, pb in rig.pose.bones.items(): pb.matrix_basis = basis[n]
    bpy.context.view_layer.update()
def key(f):
    for n, pb in rig.pose.bones.items():
        q = pb.rotation_quaternion.copy(); q.normalize()
        if n in last_q: q.make_compatible(last_q[n])
        last_q[n] = q.copy()
        for field, vv in (('rotation_quaternion', q), ('location', pb.location), ('scale', pb.scale)):
            for i, v in enumerate(vv): rkeys.setdefault((f'pose.bones["{n}"].{field}', i), []).extend((f, float(v)))
    D = (rig.matrix_world @ rig.pose.bones['spine_03'].matrix) @ chest0.inverted()
    for n in FAST:
        o = bpy.data.objects[n]; o.matrix_world = D @ fast0[n]
        for field in ('location', 'rotation_quaternion', 'scale'):
            for i, v in enumerate(getattr(o, field)): fkeys[n].setdefault((field, i), []).extend((f, float(v)))
for i in range(LEAD + 1):
    t = i / LEAD; t = t * t * (3 - 2 * t)
    set_pose({n: Matrix.LocRotScale(start[n].to_translation().lerp(poses[0][n].to_translation(), t),
                                    start[n].to_quaternion().slerp(poses[0][n].to_quaternion(), t), None) for n in start})
    key(1 + i)
if SETTLE:                      # hold the start pose while the cloth settles, then the action
    set_pose(poses[0]); key(1 + LEAD + SETTLE)
WALK0 = 1 + LEAD + SETTLE; END = WALK0 + CYCLES * CYC
for c in range(CYCLES):
    for k in range(1 if c == 0 else 0, CYC):
        set_pose(poses[k]); key(WALK0 + c * CYC + k)
set_pose(poses[CYC]); key(END)
if HOLD:
    END += HOLD; key(END)
idle = ib.b1.ac.write_keys(PFX + 'Approved_R48_Alert', rig, rkeys); idle.use_fake_user = True
for n in FAST: ib.b1.ac.write_keys(PFX + 'Fastener_' + n, bpy.data.objects[n], fkeys[n]).use_fake_user = True
assert socket.matrix_basis == socket_basis

# Saved replay: the copied keys reproduce R48 exactly at every frame of two cycles.
err = 0.0
for c in (0, CYCLES - 1):
    for k in range(CYC):
        sc.frame_set(WALK0 + c * CYC + k); bpy.context.view_layer.update()
        err = max(err, max(float(np.abs(np.array(pb.matrix_basis) - np.array(poses[k][n])).max()) for n, pb in rig.pose.bones.items()))
sc.frame_start, sc.frame_end = 1, END; sc.render.fps = 30; sc.frame_set(WALK0)
sc['review_stage'] = OUT.name + ', body stage (no cloth yet)'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(BODY), compress=True)
rep = {'stage': 'body', 'stem': OUT.name, 'prefix': PFX, 'source_scene': str(SOURCE), 'source_sha256': SOURCE_SHA,
       'body_file': BODY.name, 'body_sha256': sha(BODY), 'action': idle.name, 'approved_motion': APPROVED,
       'approved_motion_seam_max': seam, 'replay_matrix_error_max': err,
       'oneshot': SPEC['oneshot'],
       'frames': {'lead_in': [1, WALK0], 'walk': [WALK0, END], 'cycle_frames': 0 if SPEC['oneshot'] else CYC, 'cycles': CYCLES, 'fps': 30,
                  'review': [WALK0, END], 'action': [WALK0, WALK0 + CYC],
                  'phase_frames': [WALK0 + CYC * i / 23 for i in range(24)]},   # 24 even samples of the action (settle-drag ramp)
       'carrier': 'Bedouin healer idle slots 640-895: state 1 loops phases 1-32, state 2 ping-pongs 1-9; one idle serves both',
       'limits': ['Motion is R48 unchanged (keys copied); only the lead-in is new and it is a cloth warm-up, not reviewed.', 'No cloth in this stage.']}
(OUT / 'body_receipt.json').write_text(json.dumps(rep, indent=1))
assert sha(SOURCE) == SOURCE_SHA
print('## R89 body saved', rep['body_sha256'], 'replay', err, 'seam', seam, flush=True)
