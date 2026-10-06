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
from mathutils import Matrix, Vector, Quaternion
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
    # R94 (author 2026-10-06 on R93: "I thought we had a straighter thrust? ... the wrist is not tilted forward far
    # enough. The blade should be nearly parallel with the arm. The wrist can tilt pretty far forward for a stab."):
    # (1) the R61 scene's own sword grip, canted 25 degrees toward the forearm inside the unchanged cupped fingers
    # (R58); the R85W scene carries the older cut grip, which made R93's blade rise off the arm. (2) Through the
    # drive and extension the wrist tilts further toward the little-finger side so the blade lies nearly in line
    # with the forearm; it eases in over action frames 18-30, holds to 38 and eases out by 56. (3) With the same
    # weight the whole sword arm lifts 6 degrees at the shoulder, so the aligned blade keeps R61's aim height
    # instead of dropping toward the thigh.
    'icon_bearer_thrust_r94': dict(action='IB_Sword_Stab_R61', cycles=1, settle=60, hold=120, prefix='IB_R94_Thrust_', oneshot=True,
                                   sword_mount='R61', wrist=dict(on=(18, 30), off=(38, 56), target_deg=7.0, arm_raise_deg=6.0)),
}
# IB_Spathion's matrix_basis on hand_r (parent inverse identity) in review/stab_r61/icon_bearer_stab_r61_LOCAL.blend.
SWORD_MOUNTS = {'R61': ((0.9913560748100281, -0.12651529908180237, -0.03474225848913193, -0.0316280722618103),
                        (0.11569767445325851, 0.71815425157547, 0.6861985921859741, 0.05055171251296997),
                        (-0.061864323914051056, -0.6842867732048035, 0.7265840768814087, 0.0019937455654144287),
                        (0.0, 0.0, 0.0, 1.0))}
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
sword = bpy.data.objects['IB_Spathion']; P = rig.pose.bones
if SPEC.get('sword_mount'):
    assert sword.parent_bone == 'hand_r' and not (sword.animation_data and sword.animation_data.action)
    sword.matrix_basis = Matrix(SWORD_MOUNTS[SPEC['sword_mount']])
WR = SPEC.get('wrist'); wrist_report = None
if WR:
    # The blade is the sword's local Z; its tip is the end farther from the grip at the mount origin.
    SZ = [v.co.z for v in sword.data.vertices]; TIP_SIGN = 1.0 if max(SZ) > -min(SZ) else -1.0
    sm = lambda t: (lambda u: u * u * (3 - 2 * u))(min(1.0, max(0.0, t)))
    def weight(k):
        (a, b), (c, d) = WR['on'], WR['off']
        return sm((k - a) / (b - a)) if k < b else (1.0 if k <= c else 1.0 - sm((k - c) / (d - c)))
    def arm_state():
        Mw = rig.matrix_world
        F = (Mw @ P['lowerarm_r'].matrix).col[1].xyz.normalized(); Mh = Mw @ P['hand_r'].matrix
        B = (sword.matrix_world.to_3x3() @ Vector((0, 0, TIP_SIGN))).normalized()
        return F, Mh, B
    # Palm frame in hand-local space at the guard: distal Y, radial axis toward the thumb base, palm normal.
    set_pose(poses[0])
    hinv = P['hand_r'].matrix.inverted()
    rad = (hinv @ P['thumb_01_r'].head) - (hinv @ P['hand_r'].head); rad.y = 0; rad.normalize()
    nrm = Vector((0, 1, 0)).cross(rad).normalized()
    rel0 = (P['lowerarm_r'].matrix.to_quaternion().inverted() @ P['hand_r'].matrix.to_quaternion())
    def wrist_angles():
        rel = P['lowerarm_r'].matrix.to_quaternion().inverted() @ P['hand_r'].matrix.to_quaternion()
        q = rel0.inverted() @ rel; q.normalize()
        tw = Quaternion((q.w, 0, q.y, 0)).normalized() if abs(q.w) + abs(q.y) > 1e-9 else Quaternion()
        sw_q = q @ tw.inverted(); ax, an = sw_q.to_axis_angle(); v = ax * math.degrees(an)
        return round(v.dot(nrm), 2), round(v.dot(rad), 2), round(math.degrees(2 * math.atan2(tw.y, tw.w)), 2)
    rows = []
    for k in range(CYC + 1):
        set_pose(poses[k]); F, Mh, B = arm_state(); before = math.degrees(B.angle(F)); dev0, flex0, tw0 = wrist_angles()
        w = weight(k)
        if w > 0 and WR.get('arm_raise_deg'):
            Mw = rig.matrix_world; Mu = Mw @ P['upperarm_r'].matrix; s0 = Mu.to_translation()
            tipw = sword.matrix_world @ Vector((0, 0, TIP_SIGN * max(abs(z) for z in SZ)))
            ax_r = (tipw - s0).cross(Vector((0, 0, 1))).normalized()
            P['upperarm_r'].matrix = Mw.inverted() @ (Matrix.Translation(s0) @ Matrix.Rotation(math.radians(w * WR['arm_raise_deg']), 4, ax_r) @ Matrix.Translation(-s0) @ Mu)
            bpy.context.view_layer.update()
            poses[k] = dict(poses[k]); poses[k]['upperarm_r'] = P['upperarm_r'].matrix_basis.copy()
            F, Mh, B = arm_state()
        th = w * max(0.0, B.angle(F) - math.radians(WR['target_deg']))
        poses[k] = dict(poses[k])
        if th > 1e-7:
            p = Mh.to_translation(); axis = B.cross(F).normalized()
            P['hand_r'].matrix = rig.matrix_world.inverted() @ (Matrix.Translation(p) @ Matrix.Rotation(th, 4, axis) @ Matrix.Translation(-p) @ Mh)
            bpy.context.view_layer.update()
            poses[k]['hand_r'] = P['hand_r'].matrix_basis.copy()
        F, Mh, B = arm_state(); dev, flex, tw = wrist_angles()
        tip = sword.matrix_world @ Vector((0, 0, TIP_SIGN * max(abs(z) for z in SZ)))
        rows.append({'k': k, 'w': round(w, 3), 'blade_forearm_before': round(before, 2), 'blade_forearm': round(math.degrees(B.angle(F)), 2),
                     'tilt_added': round(math.degrees(th), 2), 'deviation': dev, 'deviation_r61': dev0, 'flexion': flex, 'flexion_r61': flex0,
                     'twist': tw, 'blade_pitch': round(math.degrees(math.asin(max(-1, min(1, B.z)))), 2), 'tip': [round(x, 4) for x in tip]})
    wrist_report = {'target_deg': WR['target_deg'], 'arm_raise_deg': WR.get('arm_raise_deg', 0.0), 'on': WR['on'], 'off': WR['off'], 'tip_sign': TIP_SIGN,
                    'note': 'deviation = palm-normal component of the hand swing vs the forearm, relative to the action guard (frame 0); '
                            'flexion = radial-axis component; signs as measured, the added tilt closes the blade toward the forearm',
                    'rows': rows}
    print('## R94 wrist', json.dumps({k2: [r[k2] for r in rows][::4] for k2 in ('blade_forearm', 'deviation', 'deviation_r61', 'flexion', 'blade_pitch')}), flush=True)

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
       'oneshot': SPEC['oneshot'], 'sword_mount': SPEC.get('sword_mount'), 'wrist': wrist_report,
       'frames': {'lead_in': [1, WALK0], 'walk': [WALK0, END], 'cycle_frames': 0 if SPEC['oneshot'] else CYC, 'cycles': CYCLES, 'fps': 30,
                  'review': [WALK0, END], 'action': [WALK0, WALK0 + CYC],
                  'phase_frames': [WALK0 + CYC * i / 23 for i in range(24)]},   # 24 even samples of the action (settle-drag ramp)
       'carrier': 'Bedouin healer idle slots 640-895: state 1 loops phases 1-32, state 2 ping-pongs 1-9; one idle serves both',
       'limits': ['Motion is R48 unchanged (keys copied); only the lead-in is new and it is a cloth warm-up, not reviewed.', 'No cloth in this stage.']}
(OUT / 'body_receipt.json').write_text(json.dumps(rep, indent=1))
assert sha(SOURCE) == SOURCE_SHA
print('## R89 body saved', rep['body_sha256'], 'replay', err, 'seam', seam, flush=True)
