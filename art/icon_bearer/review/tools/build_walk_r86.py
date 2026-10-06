"""Icon Bearer locomotion, body stage (R86 walk, R87 run): raised standard, drawn sword, current outfit.

The output folder name selects the spec (SPECS below); R86 is reproduced unchanged.

Author direction (2026-10-01): "a one-handed raised-standard walk"; 2026-10-05: "Let's see walk".
Donor: Quaternius UAL1 Walk_Formal_Loop (CC0), layered on the approved R48/R49 alert posture.
Feet locked to a moving ground (Hoplite B3 walk method). The standard stays world-vertical and faces
forward, lifted so its butt clears the ground; the left hand keeps the measured R64 palm mount and may
turn about the round pole (the kit's shaft search). The right hand keeps the drawn sword mount.
Game timing: Bedouin healer walk, 32 samples a 0.8 s cycle (24 frames at 30 fps).

Run headless on a COPY of the protected R85W scene (never the original):
  run_blender.ps1 -Script build_walk_r86.py -Blend D:/CodexArtReviews/icon_bearer_walk_r86/icon_bearer_walk_r86_SOURCE.blend
Writes icon_bearer_walk_r86_BODY.blend + body_receipt.json beside it. Cloth is a separate stage.
"""
import bpy, sys, json, math, hashlib
from pathlib import Path
import numpy as np
from mathutils import Matrix, Vector, Quaternion
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'art/icon_bearer'))
import ib_common as ib
from ib_common import b1, b2, b3

SOURCE = Path('D:/CodexArtReviews/icon_bearer_cape_r85w/icon_bearer_cape_r85w_LOCAL.blend')
SOURCE_SHA = '8bd16e62ba120ec6c61fb2118fc8d3b14308f9ba34b4b79208588dc383032d53'
LIB = ROOT / 'art/shared_humanoid/assets/UAL1_Standard.glb'
LIB_SHA = '69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997'
OUT = Path(bpy.data.filepath).parent
SPECS = {
    # R86 walk (accepted 2026-10-05): healer walk, 32 samples a 0.8 s cycle.
    'icon_bearer_walk_r86': dict(clip='Walk_Formal_Loop', cycle_frames=24, prefix='IB_R86_Walk_', action='IB_R86_Raised_Standard_Walk',
                                 keep={'core': 1.0, 'legs': 1.0, 'spine': 0.7, 'neck': 0.5, 'arm_r': 0.6, 'arm_l': 0.0}, lean=None, arm_r_lift=None),
    # R87 run: the author's approved Hoplite run donor and cadence (Sprint_Loop, 900 ms; B3 jog rejected for bounce).
    'icon_bearer_run_r87': dict(clip='Sprint_Loop', cycle_frames=27, prefix='IB_R87_Run_', action='IB_R87_Raised_Standard_Run',
                                keep={'core': 1.0, 'legs': 1.0, 'spine': 0.6, 'neck': 0.4, 'arm_r': 0.4, 'arm_l': 0.0}, lean=8.0,
                                arm_r_lift=(5.0, 35.0)),   # shoulder, elbow flexion (deg): sword clear of the ground
    # R88 run (author on R87, 2026-10-05: upright body and banner "isn't working"; lean forward; banner at an angle so
    # the butt cannot catch the ground; "Use the sprint animations so it doesn't look like he's frolicking"):
    # Sprint_Loop at its own 0.667 s (20 frames), the donor's sprint posture eased to a 25 deg lean with the eyes
    # up ahead, the standard tipped 30 deg top-forward so the butt trails behind and up.
    'icon_bearer_run_r88': dict(clip='Sprint_Loop', cycle_frames=20, prefix='IB_R88_Run_', action='IB_R88_Leaning_Sprint',
                                keep={'core': 1.0, 'legs': 1.0, 'spine': 1.0, 'neck': 1.0, 'arm_r': 0.15, 'arm_l': 0.0},
                                posture='donor', lean=25.0, gaze=-8.0, tilt=30.0, arm_r_lift=(30.0, 60.0), arm_r_abduct=20.0,   # hand up and out: clear of the knee drive
                                fist_offset=(0.08, 0.0, 0.04)),   # fist 8 cm out, 4 cm up: the tipped pole clears the forearm
}
SPEC = SPECS[OUT.name]; CLIP = SPEC['clip']; PFX = SPEC['prefix']
BODY = OUT / (OUT.name + '_BODY.blend')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(bpy.data.filepath) == SOURCE_SHA and sha(LIB) == LIB_SHA and not BODY.exists()

SAMPLES, CYCLE_FRAMES, CYCLES, LEAD = 32, SPEC['cycle_frames'], 6, 24     # frames a cycle at 30 fps; LEAD = warm-up transition
WALK0 = 1 + LEAD                                          # first walk frame
END = WALK0 + CYCLES * CYCLE_FRAMES
KEEP = SPEC['keep']
FIST = Vector((-0.25, -0.08, -0.04))   # fist from the alert grip: 25 cm in, 8 cm forward, 4 cm down (elbow by the ribs)
SLIDE = 0.32                           # the fist holds the pole 32 cm nearer the butt than the alert grip
SWING_L = 0.12                         # share of the donor's fore-aft hand swing kept on the standard

sc = bpy.context.scene
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
for o in bpy.data.objects:            # nothing may simulate while poses are evaluated
    for m in o.modifiers:
        if m.type == 'CLOTH':
            m.show_viewport = False; m.show_render = False

def play(name):
    ib.b1.ac.play(rig, bpy.data.actions[name])

std = bpy.data.objects['IB_Icon_Standard']; socket = bpy.data.objects['IB_R64_Standard_Palm_Socket']
sword = bpy.data.objects['IB_Spathion']
FAST = ['IB_Mantle_Clasp', 'IB_Mantle_Fastening_-1', 'IB_Mantle_Fastening_1']

# Cloth reference frame: R82 frame 1 is where every current cloth Basis (cape, banners) was captured.
play('IB_R82_Restrained_Forearm_Roll'); sc.frame_set(1); bpy.context.view_layer.update()
mw = rig.matrix_world
ref82 = {'chest': (mw @ rig.pose.bones['spine_03'].matrix).copy(), 'standard': std.matrix_world.copy(),
         'fasteners': {n: bpy.data.objects[n].matrix_world.copy() for n in FAST},
         'basis': {n: pb.matrix_basis.copy() for n, pb in rig.pose.bones.items()}}
fingers82 = {n: rig.pose.bones[n].rotation_quaternion.copy() for n in b1.FINGERS}

# Approved alert posture (R48 motion, R49 accepted): spine chain, arms, fingers, grip and sword mounts.
play('IB_Alert_Vertical_R48'); sc.frame_set(1); bpy.context.view_layer.update()
ctx = b1.Ctx(); rig = ctx.rig; mw = rig.matrix_world
alert = b1.capture(rig)
chain_rot = {b: rig.pose.bones[b].matrix.to_quaternion() for b in b1.UPRIGHT_CHAIN}
arm_q = {n: alert[n][0].copy() for n in b1.BODY if b1.REGION[n] in ('arm_r', 'arm_l')}
S_alert = std.matrix_world.copy(); hand_alert = mw @ rig.pose.bones['hand_l'].matrix
G = hand_alert.inverted() @ S_alert                    # measured R64 palm mount (hand -> standard)
sword_mount = (mw @ rig.pose.bones['hand_r'].matrix).inverted() @ sword.matrix_world
chest_alert = (mw @ rig.pose.bones['spine_03'].matrix).copy()
alert_wrist_l = b2.wrist_bend(ctx, 'l'); alert_gaze = b1.gaze_pitch_deg(rig)
finger_delta = max(math.degrees(fingers82[n].rotation_difference(ctx.finger_pose[n]).angle) for n in b1.FINGERS)
butt_local = min(v.co.z for v in std.data.vertices)    # standard object space, -Z down the pole
def pole_radii(z0, half=0.08):
    r = [math.hypot(v.co.x, v.co.y) for v in std.data.vertices if abs(v.co.z - z0) < half]
    return [round(min(r), 4), round(max(r), 4), len(r)] if r else None
pole_check = {'alert_grip': pole_radii(0.0), 'walk_grip': None}
_orig_socket = b2.palm_socket
b2.palm_socket = lambda side: G.copy() if side == 'l' else _orig_socket(side)

# Donor: fresh import of the registered CC0 library; its new action only.
before_o, before_a = set(bpy.data.objects), set(bpy.data.actions)
bpy.ops.import_scene.gltf(filepath=str(LIB))
new = [o for o in bpy.data.objects if o not in before_o]
for o in new: o.hide_render = True; o.hide_viewport = True
src = next(o for o in new if o.type == 'ARMATURE'); src.name = PFX + 'UAL1_Donor'; src.hide_viewport = False
clip = next(a for a in bpy.data.actions if a not in before_a and (a.name == CLIP or a.name.startswith(CLIP + '.')))
ib.b1.ac.play(src, clip); first, last = (int(round(x)) for x in clip.frame_range)
raw = ib.b1.ac.retarget_action(src, rig, range(first, last + 1), PFX + 'UAL1_' + CLIP + '_Retarget')
src.hide_viewport = True
times = [first + (last - first) * k / SAMPLES for k in range(SAMPLES)]
donor = b1.sample(ctx, raw, times)
seam_deg = b1.pose_angle(b1.sample(ctx, raw, [first])[0], b1.sample(ctx, raw, [last])[0])
ref = donor[b1.closest_to_mean(donor)]
if SPEC.get('posture') == 'donor':      # keep the donor's own spine/neck (its sprint drive); lean eased below
    b1.apply_pose(ctx, ref); pres, upright = {}, {'mode': 'donor posture', 'lean_before': round(b1.lean_deg(rig), 2), 'gaze_before': round(b1.gaze_pitch_deg(rig), 2)}
else:
    pres, upright = b1.upright_full(ctx, ref, chain_rot)
posture = b1.posture_from(ref, pres, arms=arm_q)
layered = [b1.layer(p, ref, posture, KEEP) for p in donor]

def soles(pose):
    b1.apply_pose(ctx, pose); return min(b1.sole_min(ctx, 'l'), b1.sole_min(ctx, 'r'))
dz = b1.CONTACT_Z - float(np.median([soles(p) for p in layered]))
layered = b1.calibrate(ctx, layered, dz)

def ground_speed(poses, plant_height=0.02):            # as art/icon_bearer/ib_walk.py
    rows = []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        rows.append({s: (mw @ rig.pose.bones[f'foot_{s}'].head, b1.sole_min(ctx, s)) for s in 'lr'})
    n = len(rows)
    sp = [rows[(i + 1) % n][s][0].y - rows[i][s][0].y for i in range(n) for s in 'lr'
          if rows[i][s][1] - b1.GROUND_Z < plant_height and rows[(i + 1) % n][s][1] - b1.GROUND_Z < plant_height]
    return float(np.median(sp))
speed = ground_speed(layered)
locked, lock = b1.lock_feet(ctx, layered, step_world=(0.0, speed, 0.0), cyclic=True, ease=3, plant_height=0.02)
if SPEC['lean'] is not None:            # forward lean of the torso (spine only), gaze kept at the alert's
    locked = [b1.set_lean(ctx, p, SPEC['lean'], SPEC.get('gaze', alert_gaze)) for p in locked]
if SPEC['arm_r_lift']:                 # right arm: forward shoulder lift and elbow flexion about the side axis
    def lift(pose):
        b1.apply_pose(ctx, pose)
        if SPEC.get('arm_r_abduct'):   # out to his right (-X): about +Y in armature space
            b1.rotate_local(rig, 'upperarm_r', Vector((0.0, 1.0, 0.0)), math.radians(SPEC['arm_r_abduct']))
        b1.rotate_local(rig, 'upperarm_r', b1.LAT, -math.radians(SPEC['arm_r_lift'][0]))
        b1.rotate_local(rig, 'lowerarm_r', b1.LAT, -math.radians(SPEC['arm_r_lift'][1]))
        return b1.capture(rig)
    locked = [lift(p) for p in locked]

# Standard frames: world-vertical, facing forward, carried by the chest, with a little donor hand swing.
def chest(pose):
    b1.apply_pose(ctx, pose); return mw @ rig.pose.bones['spine_03'].matrix
def point(pose, bone):
    b1.apply_pose(ctx, pose); return mw @ rig.pose.bones[bone].head
grip_local = chest_alert.inverted() @ (S_alert.translation + FIST + Vector(SPEC.get('fist_offset', (0.0, 0.0, 0.0))))
UP_POLE = Matrix.Translation((0.0, 0.0, SLIDE))       # standard origin above the fist (pole axis is local Z)
swing_src = [b1.layer(p, ref, posture, dict(KEEP, arm_l=1.0)) for p in donor]
rel = np.array([-(point(p, 'hand_l') - point(p, 'spine_03')).y for p in swing_src]); rel -= rel.mean()
TILT = Matrix.Rotation(math.radians(SPEC.get('tilt', 0.0)), 4, (1.0, 0.0, 0.0))   # + tips the top forward (-Y)
frames = [Matrix.Translation(chest(p) @ grip_local + Vector((0.0, -SWING_L * float(rel[k]), 0.0))) @ TILT for k, p in enumerate(locked)]
poses, reps, first_pass = ib.smooth_left(ctx, locked, frames)
std_frames = [F @ UP_POLE for F in frames]           # where the standard itself goes

# Per-sample checks on the solved walk.
arms_mesh, hand_masks = ib.vc.hand_masks(ctx)
def overl(a, b):
    if a == 'IB_Icon_Standard' and b == 'Male_Peasant_Arms':   # the gripping left hand is expected contact
        masks = [m for m in arms_mesh.modifiers if m.type == 'MASK']    # check hidden arm skin too (conservative)
        for m in masks: m.show_viewport = False
        bpy.context.view_layer.update()
        n = b2.overlap_count(bpy.data.objects[a], arms_mesh, ~hand_masks['hand_l'])
        for m in masks: m.show_viewport = True
        bpy.context.view_layer.update()
        return n
    return b2.overlap_count(bpy.data.objects[a], bpy.data.objects[b])
rows = []
for k, (p, F, S) in enumerate(zip(poses, frames, std_frames)):
    b1.apply_pose(ctx, p)
    hand = mw @ rig.pose.bones['hand_l'].matrix
    socket_rel = hand.inverted() @ F                    # keyed below so the standard sits exactly at S
    R_rel = G.to_3x3().inverted() @ socket_rel.to_3x3()     # standard frame: the hand's turn about the pole
    roll = math.degrees(math.atan2(R_rel[1][0], R_rel[0][0]))
    pos_err = (socket_rel.translation - G.translation).length
    axis_err = math.degrees((socket_rel.to_3x3() @ Vector((0, 0, 1))).angle(G.to_3x3() @ Vector((0, 0, 1))))
    sw = mw @ rig.pose.bones['hand_r'].matrix @ sword_mount
    tip = min((sw @ Vector((0, 0, z))).z for z in (-0.116, 0.828))
    socket.matrix_world = S; bpy.context.view_layer.update()
    hits = {f'{a}|{b}': overl(a, b) for a, b in [('IB_Spathion', 'Male_Peasant_Legs'), ('IB_Spathion', 'Male_Peasant_Feet'),
            ('IB_Spathion', 'Male_Peasant_Body'), ('IB_Icon_Standard', 'Male_Peasant_Arms'), ('IB_Icon_Standard', 'Male_Peasant_Legs'),
            ('IB_Icon_Standard', 'Male_Peasant_Body'), ('IB_Icon_Standard', 'IB_Varangian_Lamellar_Torso'),
            ('IB_Icon_Standard', 'Byzantine_Padded_Sleeve_L'), ('IB_Icon_Standard', 'IB_Helmet10_shell'), ('IB_Spathion', 'Byzantine_Padded_Sleeve_R'),
            ('IB_Icon_Standard', 'Male_Peasant_Feet'), ('IB_Standard_Ornaments', 'IB_Helmet10_shell'), ('IB_Standard_Ornaments', 'IB_Helmet10_plume'),
            ('IB_Spathion', 'CC0_Head_Only'), ('IB_Spathion', 'IB_Helmet10_shell'), ('IB_Spathion', 'IB_CC0_Black_Beard'), ('IB_Spathion', 'IB_Varangian_Lamellar_Torso')]}
    rows.append({'sample': k, 'wrist_l_deg': round(b2.wrist_bend(ctx, 'l'), 2), 'roll_about_pole_deg': round(roll, 2),
                 'mount_point_error_mm': round(pos_err * 1000, 3), 'mount_axis_error_deg': round(axis_err, 3), 'alert_wrist_l_deg': round(alert_wrist_l, 2),
                 'butt_clearance_mm': round(((S @ Vector((0.0, 0.0, butt_local))).z - b1.GROUND_Z) * 1000, 1),
                 'sword_low_z_m': round(tip, 3), 'overlaps': {h: n for h, n in hits.items() if n},
                 'lowest_mm': b1.lowest_mm(ctx, p)})
print('## R86 samples', json.dumps(rows[:4]), flush=True)

# Keys: LEAD frames from the R82 frame-1 pose (cloth Basis pose) to walk sample 0, then CYCLES loops.
for o in [socket] + [bpy.data.objects[n] for n in FAST]:
    o.rotation_mode = 'QUATERNION'
    if o.animation_data and o.animation_data.action: o.animation_data.action.use_fake_user = True
rig.animation_data.action = None
rkeys, skeys, fkeys = {}, {}, {n: {} for n in FAST}; last = {}
def key_rig(f):
    for n, pb in rig.pose.bones.items():
        q = pb.rotation_quaternion.copy(); q.normalize()
        if n in last: q.make_compatible(last[n])
        last[n] = q.copy()
        for field, vv in (('rotation_quaternion', q), ('location', pb.location), ('scale', pb.scale)):
            for i, v in enumerate(vv): rkeys.setdefault((f'pose.bones["{n}"].{field}', i), []).extend((f, float(v)))
def key_obj(o, store, f):
    for field in ('location', 'rotation_quaternion', 'scale'):
        for i, v in enumerate(getattr(o, field)): store.setdefault((field, i), []).extend((f, float(v)))
def key_followers(f):
    D = (mw @ rig.pose.bones['spine_03'].matrix) @ ref82['chest'].inverted()
    for n in FAST:
        o = bpy.data.objects[n]; o.matrix_world = D @ ref82['fasteners'][n]; key_obj(o, fkeys[n], f)
    key_obj(socket, skeys, f)
def place_socket(S):
    socket.matrix_world = S; bpy.context.view_layer.update()
start = {n: (ref82['basis'][n].to_quaternion(), ref82['basis'][n].to_translation()) for n in b1.BODY}
b1.apply_pose(ctx, poses[0]); S0rel = (mw @ rig.pose.bones['hand_l'].matrix).inverted() @ std_frames[0]
for i in range(LEAD + 1):
    t = i / LEAD; t = t * t * (3 - 2 * t)
    pose = {n: (start[n][0].slerp(poses[0][n][0], t), start[n][1].lerp(poses[0][n][1], t)) for n in b1.BODY}
    b1.apply_pose(ctx, pose)
    for n in b1.FINGERS: rig.pose.bones[n].rotation_quaternion = fingers82[n].slerp(ctx.finger_pose[n], t)
    bpy.context.view_layer.update()
    hand = mw @ rig.pose.bones['hand_l'].matrix         # standard follows the hand; mount eased G -> sample 0
    Grel = Matrix.LocRotScale(G.translation.lerp(S0rel.translation, t), G.to_quaternion().slerp(S0rel.to_quaternion(), t), None)
    place_socket(hand @ Grel)
    key_rig(1 + i); key_followers(1 + i)
for c in range(CYCLES):
    for k in range(SAMPLES):
        if c == 0 and k == 0: continue
        f = WALK0 + c * CYCLE_FRAMES + k * CYCLE_FRAMES / SAMPLES
        b1.apply_pose(ctx, poses[k]); place_socket(std_frames[k]); key_rig(f); key_followers(f)
b1.apply_pose(ctx, poses[0]); place_socket(std_frames[0]); key_rig(END); key_followers(END)
walk = ib.b1.ac.write_keys(SPEC['action'], rig, rkeys); walk.use_fake_user = True
ib.b1.ac.write_keys(PFX + 'Standard_Socket', socket, skeys).use_fake_user = True
for n in FAST: ib.b1.ac.write_keys(PFX + 'Fastener_' + n, bpy.data.objects[n], fkeys[n]).use_fake_user = True
b2.palm_socket = _orig_socket

# Saved-file verification: replay the keyed walk and compare with the solved samples.
ib.b1.ac.play(rig, walk)
err = {'pose': 0.0, 'standard': 0.0, 'sword': 0.0}
for c in (0, CYCLES - 1):
    for k in range(SAMPLES):
        f = WALK0 + c * CYCLE_FRAMES + k * CYCLE_FRAMES / SAMPLES
        sc.frame_set(math.floor(f), subframe=f % 1); bpy.context.view_layer.update()
        err['standard'] = max(err['standard'], float(np.abs(np.array(std.matrix_world) - np.array(std_frames[k])).max()))
        err['sword'] = max(err['sword'], float(np.abs(np.array(mw @ rig.pose.bones['hand_r'].matrix @ sword_mount) - np.array(sword.matrix_world)).max()))
        err['pose'] = max(err['pose'], max(math.degrees(rig.pose.bones[n].rotation_quaternion.rotation_difference(poses[k][n][0]).angle) for n in b1.BODY))
sc.frame_start, sc.frame_end = 1, END; sc.render.fps = 30; sc.frame_set(WALK0)
sc['review_stage'] = OUT.name + ', body stage (no cloth yet)'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(BODY), compress=True)
elbow = b3.elbow_path(ctx, poses, side='l')
rep = {'stage': 'body', 'stem': OUT.name, 'prefix': PFX, 'lean_deg': SPEC['lean'], 'gaze_deg': SPEC.get('gaze'), 'standard_tilt_deg': SPEC.get('tilt', 0.0), 'fist_offset_m': SPEC.get('fist_offset'), 'posture_mode': SPEC.get('posture', 'alert'), 'arm_r_lift_deg': SPEC['arm_r_lift'], 'arm_r_abduct_deg': SPEC.get('arm_r_abduct'), 'source_scene': str(SOURCE), 'source_sha256': SOURCE_SHA, 'body_file': BODY.name, 'body_sha256': sha(BODY),
       'action': walk.name, 'socket_action': PFX + 'Standard_Socket', 'fastener_actions': [PFX + 'Fastener_' + n for n in FAST],
       'frames': {'lead_in': [1, WALK0], 'walk': [WALK0, END], 'cycle_frames': CYCLE_FRAMES, 'cycles': CYCLES, 'samples_per_cycle': SAMPLES, 'fps': 30},
       'donor': {'asset': str(LIB.relative_to(ROOT)), 'sha256': LIB_SHA, 'author': 'Quaternius', 'license': 'CC0 1.0', 'clip': clip.name,
                 'source_frames': [first, last], 'seam_deg': seam_deg, 'keep': KEEP},
       'posture': {'chain_from': 'IB_Alert_Vertical_R48 frame 1', 'upright': upright, 'calibration_dz_m': dz},
       'standard': {'fist_from_alert_m': list(FIST), 'grip_slide_toward_butt_m': SLIDE, 'swing_share': SWING_L, 'orientation': 'world vertical, facing forward (alert rotation)',
                    'mount': 'R64 palm socket; the fist may turn about the pole axis and holds it SLIDE nearer the butt (round pole there)', 'alert_left_wrist_deg': round(alert_wrist_l, 2)},
       'feet': lock, 'stride_per_cycle_m': round(speed * SAMPLES, 3), 'left_elbow': {k: v for k, v in elbow.items() if k != 'step_mm'},
       'left_grip': {'rolls': [r['roll_deg'] for r in reps], 'swivels': [r['swivel_deg'] for r in reps]},
       'finger_delta_r82_vs_r48_deg': finger_delta, 'pole_radius_m_min_max_count': dict(pole_check, walk_grip=pole_radii(-SLIDE)), 'replay_error': err, 'samples': rows,
       'limits': ['Sampled triangle overlaps only (32 samples), not continuous collision.', 'Wrist bend is the kit measure for the left hand (whole rotation vs rest relation); compare with the approved alert value.',
                  'Lead-in frames 1-25 are a cloth warm-up transition, not reviewed motion.', 'No cloth simulated in this stage.']}
(OUT / 'body_receipt.json').write_text(json.dumps(rep, indent=1, default=lambda o: [float(x) for x in o] if hasattr(o, '__len__') else str(o)))
assert sha(SOURCE) == SOURCE_SHA
print('## R86 body saved', rep['body_sha256'], 'replay', err, 'stride', rep['stride_per_cycle_m'], 'feet', lock.get('planted_drift_mm'), flush=True)
