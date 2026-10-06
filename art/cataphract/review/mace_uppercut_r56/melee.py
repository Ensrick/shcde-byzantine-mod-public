"""R56 Cataphract melee: the approved R55b overhand blow, then an uppercut (Knight state 106/107).
Author 2026-10-05, approving R55b: "Excellent, how about an uppercut attack?" Copy of mace_swing_r55/melee.py
(R55b stays the approved candidate); only KEYS change: blow 1 keys 10-31 are R55b's, frame 0 now rises from
the uppercut's high finish, frames 36-68 are the uppercut. Original R55 text follows.

R55 Cataphract melee: two overhand mace blows from the saddle, horse standing (Knight state 106/107).

Carrier (art/hoplite/CARRIER_KNIGHT.md): 18 phases, 4 updates each = 72 frames at 40 fps = 1.8 s, hit
sounds at phases 8 and 17. Blows land at frames 28 and 64.

Source scene: the approved R43 appearance (art/horse/kenchoo_coats/darker_black_r43/receipt.json), the same
seated rider, fists, mace socket, shield carry and guarded right-arm controls as the approved R48 idle and
R52 walk. Horse: its native Idle on the approved idle's 1.8 s body clock (frames 0-30-0, cosine).
Rider: seat rides the horse's Torso2 exactly as R49; torso turn/lean/pitch keys distributed 30/35/35 over
spine_01-03 on top of R49's steadying; head keeps 60 % gaze against the turn and looks at the target at the
blow; right arm ONLY through the guarded native controls (Proximal, Hinge, Twist, End), solved per key to
reach a hand position and mace direction given in the seat frame, then interpolated (periodic Catmull-Rom
on control values) between keys.

Attack clearance profile (right_arm_guard_r1 README: an overhead attack needs its own profile): every
native rest-guard check except "rest elbow too high", plus mace vs rider torso, helmet, shield, saddle, horse
and barding triangle intersections at every frame.

Modes (args after '--'): solve | probe frames=a+b+c | review. Outputs under W.
"""
import bpy, json, math, sys, hashlib, numpy as np
from pathlib import Path
from mathutils import Matrix, Vector, Quaternion
from mathutils.bvhtree import BVHTree

H = Path(__file__).resolve().parent; R = H.parents[3]
W = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/mace_uppercut_r56'); W.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(R / 'art/tools'), str(R / 'art/hoplite/sprites'), str(R / 'art/cataphract/candidates/rear_trim_r7'), str(R / 'art/cataphract/candidates/right_arm_guard_r1'), str(R / 'art/border_rider')]
import common as c, gear_kit as gk, render_sprites as rs, safe_pose, guard, br_common as br
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = args[0] if args else 'solve'
OPT = dict(a.split('=', 1) for a in args[1:] if '=' in a)

ref = json.loads((R / 'art/horse/kenchoo_coats/darker_black_r43/receipt.json').read_text())['actors'][0]
source = R / ref['scene']; assert c.sha(source) == ref['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']; horse = bpy.data.objects['AnimalArmature']
idle = horse.animation_data.action; assert idle.name == 'Idle', idle.name
setup = json.loads(rig['cataphract_arm_guard_setup']); ctl = setup['controls']
# R56c, author 2026-10-05: "we have to explain how wrist and forearm's move. There are two bones in the forearm that
# allow you turn the wrist up more, and you can tilt the wrist very far forward to allow a pointed weapon to almost
# be like an extension of your arm ... with an underhand swing like this his weapon will come up from under nearly
# vertically." Author-directed attack profile, widened to the AAOS normal ranges the repo already cites
# (art/hoplite/actions/dig_r20/README.md, https://goniometer.io/range-of-motion): forearm roll +/-80 (was 50),
# wrist flexion/extension +/-70 (AAOS 80/70; was 25), wrist side tilt radial 20 / ulnar 30 (was 15/15; +Z is the
# ulnar side here: it brings the mace toward the forearm line, axes probe). The native constraints are reset to the
# same bounds so the guard still validates and still enforces them. In memory only; the R43 scene is unchanged.
ATTACK_LIMITS = {'Twist': ([0, -80, 0], [0, 80, 0]), 'End': ([-70, 0, -20], [70, 0, 30])}
for key, (lo, hi) in ATTACK_LIMITS.items():
    setup['limits_deg'][key] = [lo, hi]
    lim_c = rig.pose.bones[ctl[key]].constraints['Cataphract anatomical bounds']
    for axis, a, b in zip('xyz', lo, hi): setattr(lim_c, 'min_' + axis, math.radians(a)); setattr(lim_c, 'max_' + axis, math.radians(b))
rig['cataphract_arm_guard_setup'] = json.dumps(setup)
base = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
orig = {o.name: o.matrix_world.copy() for o in scene.objects}
meshes = {o.name: c.mesh_hash(o) for o in scene.objects if o.type == 'MESH'}
scene.frame_set(0); bpy.context.view_layer.update()
horse0 = horse.matrix_world @ horse.pose.bones['Torso2'].matrix
rig0 = rig.matrix_world.copy()
world0 = {n: rig.matrix_world @ rig.pose.bones[n].matrix for n in ['spine_03', 'Head', 'lowerarm_l', 'upperarm_r']}
S0 = world0['upperarm_r'].translation.copy()
cloth = bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1']; shield = bpy.data.objects['Cataphract_Shield']
mace = bpy.data.objects['Cataphract_Mace']; socket = mace.parent
for m in cloth.modifiers:
    if m.type == 'CLOTH': m.show_viewport = m.show_render = False
# Mace axis in socket space: principal axis of its mesh, pointing to the wider (head) end.
mq = np.array([list(mace.matrix_world @ v.co) for v in mace.data.vertices])
sock = socket.matrix_world.copy(); local = np.array([list(sock.inverted() @ Vector(p)) for p in mq])
ctr = local.mean(0); ax = np.linalg.svd(local - ctr)[2][0]; proj = (local - ctr) @ ax
if np.ptp(local[proj > np.percentile(proj, 85)] @ np.linalg.svd(local - ctr)[2][1]) < np.ptp(local[proj < np.percentile(proj, 15)] @ np.linalg.svd(local - ctr)[2][1]): ax = -ax
MACE_AXIS = Vector(ax.tolist()).normalized(); MACE_HEAD = Vector(local[np.argmax(local @ ax)].tolist())

# ---- timing ----
FRAMES = 72; FPS = 40; HITS = (28, 64)
def horse_frame(f):
    t = (f % FRAMES) / FPS; return 30 * (.5 - .5 * math.cos(2 * math.pi * t / 1.8))

# ---- key poses (seat frame: R = rider right = -X, F = forward = -Y, U = up) ----
def seat_vec(r, f, u): return Vector((-r, -f, u))
# Measured arm (axes probe): shoulder-elbow 0.227 m, elbow-grip 0.237 m, mace 69 deg off the forearm on the thumb
# side (wrist adds +/-15). Each key is a hammer stroke in a vertical plane through the shoulder, turned out to the
# rider's right by `plane` deg: upper arm and forearm angles above the plane's horizontal (elbow flexion = their
# difference, 5-130 allowed), mace at forearm + 69 deg in the same plane.
UPPER, FORE, GRIP = .227, .237, 69
KEYS = [  # frame, name, plane, upper, fore, grip (deg off the forearm, in-plane) or mace direction (R,F,U), torso (yaw, side, pitch), head (yaw, pitch)
    # Blow 1: R55b's approved overhand keys (10-31); frame 0 now rises out of the uppercut's high finish.
    (0,  'rise',     40, 15, 110,  75,                 (-8, -2, -2),  (0, 0)),
    (10, 'chamber',  35, 18, 140,  (.15, -.85, -.50),  (-16, -3, -4), (-2, 0)),
    (19, 'release',  35, 20, 105,  (.10, -.95, .28),   (-4, 1, 4),    (4, -6)),
    (24, 'over',     25, -5, 40,   66,                 (6, 4, 10),    (6, -12)),
    (28, 'impact',   21, -56, -51, 54,                 (12, 5, 15),   (6, -18)),
    (31, 'follow',   38, -60, -53, 56,                 (12, 7, 17),   (8, -18)),
    # Blow 2, uppercut. R56b, author 2026-10-05: "Have the upswing turn the wrist more so it can follow an
    # uppercut path You can turn the elbow in a bit". Near-sagittal plane just outside the right side (15-30
    # deg, was 50-110), elbow by the side at the bottom; the in-plane thumb-side grip makes the mace head lead
    # the rise: forward-down at the bottom, level mid-swing, forward-up at contact, back over the shoulder after.
    # Probe b1/b2: any low key with the elbow by the side (plane 15-50, upper arm -70 to -100) puts the forearm
    # inside the torso outline at the hip and the mace butt in the thigh. R56's low key (elbow out-back, passed)
    # stays; the change is the upswing: the wrist turns the mace head up as the arm comes forward and in.
    # R55b's own curve at frame 34 (r55b_frame34.json), so the approved blow keeps its path through 28-31.
    (34, 'settle',   0, 0, 0,      0,                 (6.9120, 6.3520, 12.3440), (8.6720, -12.3360)),
    # R56e: he leans out of the saddle (5th torso value: pelvis roll, legs held) and through the spine, right
    # collarbone lowered (4th value); the low part of the swing runs in a plane tilted out 20 deg about the forward
    # line, so the fist passes outside the right knee (leg out to x -0.47 m). Grip (g, tau): g deg off the forearm
    # (wrist tilted toward the forearm line, ulnar), thumb side turned tau deg from forward/up toward out. The mace
    # head trails down and back behind the fist (tau 160-165: supinated, upper arm turned out) through the backswing
    # and the pass under, then the forearm rolls (pronates) through thumb-out (tau 100) to thumb-up at contact, so the
    # head comes from behind and below and rises nearly vertically in front of the horse.
    # Probe e4: the pronated route (reach map backswing) passed the thumb inward at the bottom: mace head into the
    # horse and barding (frames 42-52), forearm in the chest outline. Probe e5 (tau 100 at the bottom): no contact,
    # but the mace stuck out sideways (head 1.1 m right of the horse at shoulder height), not hanging under.
    # Probe e6: from the rebound the mace swung out level to the side (head 1.25 m right at shoulder height, frames
    # 38-46) while the forearm turned. 'drop': the arm falls first, the head lagging forward-down by the horse's
    # shoulder, so the turn to trailing happens with the mace hanging low. Probe e7 (tau 20): shaft on the right
    # knee, frames 40-43; tau 45 and the plane tilted out 22.
    (42, 'drop',      (5, 22),  -80, -70,   (42, 45),      (-8, 18, 8, 8, 6), (8, -14)),
    (50, 'backswing', (0, 22),  -120, -110, (42, 160),     (-12, 28, 6, 15, 12), (8, -15)),
    (57, 'under',     (5, 20),  -95, -85,   (40, 165),     (-4, 30, 8, 18, 15), (8, -12)),
    (61, 'rising',    (10, 15), -40, -25,   (42, 120),     (4, 18, 4, 10, 8), (6, -4)),
    (64, 'uppercut',  15, -30, -8,   (.05, .30, .95),   (10, 8, -2, 0), (6, 5)),
    (68, 'finish',    15, 0, 70,     (.05, -.40, .91),  (12, 0, -8, 0), (4, 8)),
]
def stroke(plane, upper, fore, grip=GRIP):
    """plane = yaw (turned out to the right) or (yaw, roll): roll tilts the plane's bottom out to the right about
    its forward line (R56e: the arm swings beside the horse, not straight down through the leg). grip = deg off the
    forearm in the plane, an (R,F,U) mace direction, or (g, tau): g deg off the forearm toward a thumb side turned
    tau deg from the plane's forward/up side toward its outer side (tau 90 = thumb out, 180 = thumb back/down)."""
    yaw, roll = (math.radians(x) for x in (plane if isinstance(plane, (tuple, list)) else (plane, 0)))
    a = seat_vec(math.sin(yaw), math.cos(yaw), 0); up = seat_vec(-math.sin(roll) * math.cos(yaw), math.sin(roll) * math.sin(yaw), math.cos(roll))
    out = seat_vec(math.cos(yaw) * math.cos(roll), -math.sin(yaw) * math.cos(roll), math.sin(roll))
    d = lambda ang: a * math.cos(math.radians(ang)) + up * math.sin(math.radians(ang))
    if isinstance(grip, (tuple, list)) and len(grip) == 2:
        g, tau = (math.radians(x) for x in grip)
        side = d(fore + 90) * math.cos(tau) + out * math.sin(tau); mace_dir = (d(fore) * math.cos(g) + side * math.sin(g)).normalized()
    else: mace_dir = seat_vec(*grip).normalized() if isinstance(grip, (tuple, list)) else d(fore + grip)
    return d(upper) * UPPER, d(upper) * UPPER + d(fore) * FORE, mace_dir

def apply_body(f, torso, head):
    """Horse, seat, R49 steadying, torso keys and head; returns the seat matrix."""
    horse.animation_data.action = idle; scene.frame_set(0); scene.frame_current = 0
    hf = horse_frame(f); scene.frame_set(int(math.floor(hf)), subframe=hf - math.floor(hf)); bpy.context.view_layer.update()
    seat = (horse.matrix_world @ horse.pose.bones['Torso2'].matrix) @ horse0.inverted()
    rig.matrix_world = seat @ rig0
    for n, m in base.items():
        if n not in ctl.values(): rig.pose.bones[n].matrix_basis = m
    bpy.context.view_layer.update()
    steady = seat.to_quaternion().inverted(); counter = Quaternion().slerp(steady, br.STEADY)
    clav = math.radians(torso[3]) if len(torso) > 3 else 0.0
    hip = math.radians(torso[4]) if len(torso) > 4 else 0.0
    if hip:                                    # R56e: lean out of the saddle (pelvis rolls right), legs held where they were
        hq = seat.to_quaternion() @ Quaternion(Vector((0, -1, 0)), hip) @ seat.to_quaternion().inverted()
        for n, dq in [('pelvis', hq), ('thigh_r', hq.inverted()), ('thigh_l', hq.inverted())]:
            b = rig.pose.bones[n]; rot = (rig.matrix_world @ b.matrix).to_quaternion()
            loc, q, sc = base[n].decompose(); b.matrix_basis = Matrix.LocRotScale(loc, q @ (rot.inverted() @ dq @ rot), sc)
            bpy.context.view_layer.update()
    yaw, side, pitch = (math.radians(a) for a in torso[:3])
    turn = Quaternion(Vector((0, 0, 1)), yaw) @ Quaternion(Vector((0, -1, 0)), side) @ Quaternion(Vector((1, 0, 0)), pitch)
    delta = seat.to_quaternion() @ turn @ seat.to_quaternion().inverted() @ counter
    for n, w in [('spine_01', .30), ('spine_02', .35), ('spine_03', .35)]:
        b = rig.pose.bones[n]; rot = (rig.matrix_world @ b.matrix).to_quaternion()
        loc, q, sc = base[n].decompose(); b.matrix_basis = Matrix.LocRotScale(loc, q @ (rot.inverted() @ Quaternion().slerp(delta, w) @ rot), sc)
        bpy.context.view_layer.update()
    if clav:                                   # right collarbone drop: lateral end down about the seat's forward axis
        b = rig.pose.bones['clavicle_r']; rot = (rig.matrix_world @ b.matrix).to_quaternion()
        dq = seat.to_quaternion() @ Quaternion(Vector((0, -1, 0)), clav) @ seat.to_quaternion().inverted()
        loc, q, sc = base['clavicle_r'].decompose(); b.matrix_basis = Matrix.LocRotScale(loc, q @ (rot.inverted() @ dq @ rot), sc)
        bpy.context.view_layer.update()
    hd_now = (rig.matrix_world @ rig.pose.bones['Head'].matrix).to_quaternion()
    keep = world0['Head'].to_quaternion() @ hd_now.inverted()            # back to the rest gaze
    look = seat.to_quaternion() @ Quaternion(Vector((0, 0, 1)), -math.radians(head[0])) @ Quaternion(Vector((1, 0, 0)), -math.radians(head[1])) @ seat.to_quaternion().inverted()
    target = Quaternion().slerp(keep, .6) ; target = look @ target
    for n in ['neck_01', 'Head']:
        b = rig.pose.bones[n]; rot = (rig.matrix_world @ b.matrix).to_quaternion()
        loc, q, sc = base[n].decompose(); b.matrix_basis = Matrix.LocRotScale(loc, q @ (rot.inverted() @ Quaternion().slerp(target, .5) @ rot), sc)
        bpy.context.view_layer.update()
    return seat

def set_arm(v):
    """v = [px, py, pz, flex, twist, ex, ez] in degrees, clamped to the native bounds."""
    lim = setup['limits_deg']; px, py, pz, flex, tw, ex, ez = v
    vals = {'Proximal': (px, py, pz), 'Hinge': (flex - setup['rest_flex_deg'], 0, 0), 'Twist': (0, tw, 0), 'End': (ex, 0, ez)}
    for k, a in vals.items():
        lo, hi = lim[k]; a = tuple(min(max(x, l), h) for x, l, h in zip(a, lo, hi))
        rig.pose.bones[ctl[k]].rotation_euler = tuple(math.radians(x) for x in a)
    bpy.context.view_layer.update()

def clamp(v):
    lim = setup['limits_deg']; lo = [*lim['Proximal'][0], setup['rest_flex_deg'] + lim['Hinge'][0][0], lim['Twist'][0][1], lim['End'][0][0], lim['End'][0][2]]
    hi = [*lim['Proximal'][1], setup['rest_flex_deg'] + lim['Hinge'][1][0], lim['Twist'][1][1], lim['End'][1][0], lim['End'][1][2]]
    return np.minimum(np.maximum(v, lo), hi)

def hand_state():
    m = socket.matrix_world; return m.translation.copy(), (m.to_3x3() @ MACE_AXIS).normalized()

def rest_controls():
    out = []
    for k in ['Proximal', 'Hinge', 'Twist', 'End']:
        e = rig.pose.bones[ctl[k]].rotation_euler; out.append([math.degrees(x) for x in e])
    p, h, t, e = out; return np.array([p[0], p[1], p[2], h[0] + setup['rest_flex_deg'], t[1], e[0], e[2]])

EXTRA_STARTS = []   # every solved/copied key so far + the rest pose: several basins for Nelder-Mead
# R56d, author 2026-10-06: "Now his wrist isn't rotated correctly". R56c's solve rolled the forearm to -80 (pronated,
# palm back/down: negative Twist turns the thumb-side mace inward, axes probe). An underhand swing is supinated:
# palm forward, turning up as it rises. The uppercut keys keep forearm roll on that side.
# R56e, author 2026-10-06: "The wrist has to be turned, in the forearm there are two bones that pass around each
# other and the wrist can tilt far forward thus allowing a swing from below to rise almost vertically while making
# the weapon come from the opposite direction ... He can also lean to the right and lower his right shoulder to allow
# his swing to follow the necessary trajectory for an uppercut." The pronated route (reach map: arm swung back behind
# the hip, roll -20, wrist flexion 35, ulnar 30) passes the thumb inward at the bottom and puts the mace in the horse
# (probe e4). So the turn stays on the supinated side: fully turned up (+80, upper arm turned out) while the head trails
# down and back, rolling back toward +25 as the head comes up from under to the contact.
TWIST_RANGE = {'drop': (-20, 80), 'backswing': (20, 80), 'under': (20, 80), 'rising': (0, 80), 'uppercut': (0, 80), 'finish': (0, 80)}
KEY_NAME = [None]
def solve_key(seat, plane, upper, fore, grip, start):
    S = rig.matrix_world @ rig.pose.bones['upperarm_r'].head      # current shoulder, after the torso pose
    eo, ho, md = stroke(plane, upper, fore, grip)
    target = S + seat.to_3x3() @ ho; etarget = S + seat.to_3x3() @ eo; tdir = (seat.to_3x3() @ md).normalized()
    tr = TWIST_RANGE.get(KEY_NAME[0])
    def clamp_key(v):
        v = clamp(v)
        if tr: v = v.copy(); v[4] = min(max(v[4], tr[0]), tr[1])
        return v
    def cost(v):
        set_arm(clamp_key(v)); p, d = hand_state(); el = rig.matrix_world @ rig.pose.bones['lowerarm_r'].head
        return ((p - target).length / .02) ** 2 + ((el - etarget).length / .03) ** 2 + (math.degrees(d.angle(tdir)) / 8) ** 2 + 1e-4 * float(((v - start) ** 2).sum())
    # Nelder-Mead from several starts.
    best = None
    for s0 in [start, start + np.array([30, 0, 0, 0, 0, 0, 0]), start + np.array([-30, 0, 0, 0, 0, 0, 0]), start + np.array([0, 0, 40, -20, 0, 0, 0]), start + np.array([0, 0, -40, 20, 0, 0, 0])] + EXTRA_STARTS:
        n = 7; simplex = [clamp_key(s0)] + [clamp_key(s0 + np.eye(n)[i] * (15 if i < 4 else 10)) for i in range(n)]
        vals = [cost(x) for x in simplex]
        for it in range(500):
            order = np.argsort(vals); simplex = [simplex[i] for i in order]; vals = [vals[i] for i in order]
            if vals[-1] - vals[0] < 1e-4: break
            cen = np.mean(simplex[:-1], axis=0); xr = clamp_key(cen + (cen - simplex[-1])); fr = cost(xr)
            if fr < vals[0]:
                xe = clamp_key(cen + 2 * (cen - simplex[-1])); fe = cost(xe)
                simplex[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
            elif fr < vals[-2]: simplex[-1], vals[-1] = xr, fr
            else:
                xc = clamp_key(cen + .5 * (simplex[-1] - cen)); fc = cost(xc)
                if fc < vals[-1]: simplex[-1], vals[-1] = xc, fc
                else:
                    simplex = [simplex[0]] + [clamp_key(simplex[0] + .5 * (x - simplex[0])) for x in simplex[1:]]; vals = [vals[0]] + [cost(x) for x in simplex[1:]]
        i = int(np.argmin(vals))
        if best is None or vals[i] < best[1]: best = (simplex[i].copy(), vals[i])
    best = (clamp_key(best[0]), best[1])
    set_arm(best[0]); p, d = hand_state(); el = rig.matrix_world @ rig.pose.bones['lowerarm_r'].head
    return best[0], {'hand_error_m': (p - target).length, 'elbow_error_m': (el - etarget).length, 'mace_angle_error_deg': math.degrees(d.angle(tdir)), 'cost': best[1]}

def catmull(keys, f):
    """Periodic Catmull-Rom over (frame, vector) keys with period FRAMES."""
    fr = [k[0] for k in keys]; n = len(keys); f = f % FRAMES
    i = max(j for j in range(n) if fr[j] <= f) if f >= fr[0] else n - 1
    j = (i + 1) % n; f0 = fr[i]; f1 = fr[j] + (FRAMES if j <= i else 0); ff = f + (FRAMES if f < f0 else 0)
    u = (ff - f0) / (f1 - f0)
    p0 = np.array(keys[(i - 1) % n][1]); p1 = np.array(keys[i][1]); p2 = np.array(keys[j][1]); p3 = np.array(keys[(j + 1) % n][1])
    return .5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)

hidden = []
def fast(on):
    """Hide deforming meshes during the solve so each pose update evaluates only the rig."""
    if on:
        for o in scene.objects:
            if o.type == 'MESH' and not o.hide_viewport and o not in (mace,): o.hide_viewport = True; hidden.append(o)
    else:
        for o in hidden: o.hide_viewport = False
        hidden.clear()
    bpy.context.view_layer.update()

def seat_local(seat, p):
    v = seat.inverted() @ p - S0; return (round(-v.x, 3), round(-v.y, 3), round(v.z, 3))   # (R, F, U)
if MODE == 'axes':
    fast(True); seat = apply_body(0, (0, 0, 0), (0, 0, 0)); r0 = rest_controls()
    def report(label, v):
        set_arm(clamp(v)); p, d = hand_state(); e = rig.matrix_world @ rig.pose.bones['lowerarm_r'].head
        w = rig.matrix_world @ rig.pose.bones['hand_r'].head; fa = (w - e).normalized()
        dl = seat.inverted().to_3x3() @ d
        print('##', label, 'hand', seat_local(seat, p), 'elbow', seat_local(seat, e), 'mace dir (R,F,U)', (round(-dl.x, 2), round(-dl.y, 2), round(dl.z, 2)), 'mace-forearm deg', round(math.degrees(d.angle(fa)), 1), flush=True)
    report('rest ' + str([round(float(x), 1) for x in r0]), r0)
    for i, name in enumerate(['prox_x', 'prox_y', 'prox_z']):
        for val in (-90, -45, 45, 90):
            v = r0.copy(); v[i] = val; report(f'{name}={val}', v)
    for name, i, vals in [('flex', 3, (10, 60, 120)), ('twist', 4, (-50, 50)), ('end_x', 5, (-25, 25)), ('end_z', 6, (-15, 15))]:
        for val in vals:
            v = r0.copy(); v[i] = val; report(f'{name}={val}', v)
    fast(False); sys.exit(0)

def palm_frame(seat):
    """Palm normal (out of the palm), thumb direction and finger direction of the right hand, in seat R,F,U."""
    W_ = rig.matrix_world; pb = rig.pose.bones
    wrist = W_ @ pb['hand_r'].head; mid = W_ @ pb['middle_01_r'].head; idx = W_ @ pb['index_01_r'].head; pk = W_ @ pb['pinky_01_r'].head
    fingers = (mid - wrist).normalized(); across = (idx - pk).normalized()          # pinky -> index (thumb side)
    normal = fingers.cross(across).normalized()
    to_seat = lambda v: (lambda w: (round(-w.x, 2), round(-w.y, 2), round(w.z, 2)))(seat.inverted().to_3x3() @ v)
    return {'palm_normal_RFU': to_seat(normal), 'thumb_side_RFU': to_seat(across), 'fingers_RFU': to_seat(fingers)}
if MODE == 'reach':
    # Reachable mace directions at the bottom key's arm placement: sweep upper-arm rotation (Proximal Y), forearm roll
    # and wrist (End X flexion, End Z side tilt) with the upper arm / elbow held at the key's solved values.
    fast(True); keys_ = {k['name']: k for k in json.loads((H / 'keys.json').read_text(encoding='utf-8'))['keys']}
    k = keys_[OPT.get('key', 'low')]; seat = apply_body(k['frame'], k['torso'], k['head']); base_v = np.array(k['controls'])
    rows = []
    for py_ in range(-75, 76, 25):
        for tw in range(-80, 81, 20):
            for ex in (-70, -35, 0, 35, 70):
                for ez in (-20, 5, 30):
                    v = base_v.copy(); v[1] = py_; v[4] = tw; v[5] = ex; v[6] = ez; set_arm(clamp(v))
                    p_, d = hand_state(); dl = seat.inverted().to_3x3() @ d; pf = palm_frame(seat)
                    rows.append({'prox_y': py_, 'twist': tw, 'flex': ex, 'tilt': ez, 'hand': [round(x, 3) for x in (seat.inverted() @ p_)],
                                 'mace_RFU': [round(-dl.x, 2), round(-dl.y, 2), round(dl.z, 2)], **pf})
    (H / f"reach_{OPT.get('key', 'low')}.json").write_text(json.dumps(rows), encoding='utf-8')
    down_back = sorted(rows, key=lambda r: -(-r['mace_RFU'][1] * .45 - r['mace_RFU'][2] * .89))[:8]
    for r in down_back: print('## reach down-back', r, flush=True)
    down_fwd = sorted(rows, key=lambda r: -(r['mace_RFU'][1] * .4 - r['mace_RFU'][2] * .9))[:4]
    for r in down_fwd: print('## reach down-forward', r, flush=True)
    fast(False); sys.exit(0)
if MODE == 'palm':
    fast(True); keys_ = json.loads((H / 'keys.json').read_text(encoding='utf-8'))['keys']
    seat = apply_body(0, (0, 0, 0), (0, 0, 0)); rc = rest_controls(); set_arm(rc)
    print('## palm rest', [round(float(x), 1) for x in rc], palm_frame(seat), flush=True)
    for k in keys_:
        seat = apply_body(k['frame'], k['torso'], k['head']); set_arm(clamp(np.array(k['controls'])))
        print('## palm', k['name'], 'twist', round(k['controls'][4], 1), 'end', [round(k['controls'][5], 1), round(k['controls'][6], 1)], palm_frame(seat), flush=True)
    fast(False); sys.exit(0)

if MODE == 'solve':
    fast(True); start = rest_controls(); solved = []; EXTRA_STARTS.append(rest_controls())
    approved = {k['name']: k for k in json.loads((H.parent / 'mace_swing_r55/keys.json').read_text(encoding='utf-8'))['keys']}
    KEEP = ('chamber', 'release', 'over', 'impact', 'follow')     # R55b's approved blow 1
    for frame, name, plane, upper, fore, grip, torso, head in KEYS:
        seat = apply_body(frame, torso, head)
        if isinstance(grip, dict):            # explicit, previously verified control values (reach map)
            v = np.array(grip['controls']); start = v; EXTRA_STARTS.append(v.copy())
            solved.append({'frame': frame, 'name': name, 'controls': [float(x) for x in v], 'torso': torso, 'head': head, 'copied_from': 'reach_low.json'})
            print('## key', name, 'explicit controls from the reach map', flush=True); continue
        if name == 'settle':
            v = np.array(json.loads((H / 'r55b_frame34.json').read_text(encoding='utf-8'))['controls'])
            start = np.array(approved['follow']['controls'])   # warm start for the uppercut keys (probe 2 converged from here)
            solved.append({'frame': frame, 'name': name, 'controls': [float(x) for x in v], 'torso': torso, 'head': head, 'copied_from': 'r55b_frame34.json'})
            print('## key settle copied from the approved R55b curve', flush=True); continue
        if name in KEEP:
            a = approved[name]; assert a['frame'] == frame and tuple(a['torso']) == tuple(torso) and tuple(a['head']) == tuple(head), name
            v = np.array(a['controls']); start = v
            solved.append({'frame': frame, 'name': name, 'controls': [float(x) for x in v], 'torso': torso, 'head': head, 'copied_from': 'mace_swing_r55/keys.json (R55b, approved)'}); EXTRA_STARTS.append(v.copy())
            print('## key', name, 'copied from approved R55b', flush=True); continue
        KEY_NAME[0] = name
        if name in TWIST_RANGE:                # starts across upper-arm rotation, forearm roll and wrist (reach map)
            base_s = list(EXTRA_STARTS)[-3:]
            for s in base_s:
                for py_ in (-50, -25, 25, 50):
                    for tw in (-20, 20, 50, 80):
                        q = s.copy(); q[1] = py_; q[4] = tw; q[5] = 35; q[6] = 30; EXTRA_STARTS.append(q)
        v, err = solve_key(seat, plane, upper, fore, grip, start); start = v; EXTRA_STARTS.append(v.copy())
        solved.append({'frame': frame, 'name': name, 'controls': [float(x) for x in v], 'torso': torso, 'head': head, **err})
        print('## key', name, json.dumps({k: round(float(x), 3) for k, x in err.items()}), [round(float(x), 1) for x in v], flush=True)
    fast(False)
    (H / 'keys.json').write_text(json.dumps({'source_scene_sha256': ref['scene_sha256'], 'mace_axis_socket': list(MACE_AXIS), 'keys': solved}, indent=2), encoding='utf-8')
    sys.exit(0)

keys = json.loads((H / 'keys.json').read_text(encoding='utf-8'))['keys']
CTRL = [(k['frame'], k['controls']) for k in keys]; TORSO = [(k['frame'], list(k['torso']) + [0] * (5 - len(k['torso']))) for k in keys]; HEAD = [(k['frame'], k['head']) for k in keys]

CLOTH = None
if 'cloth' in OPT:
    # Solved cape (cape_pbd.py) and plume (plume_chain.py) in world space, 73 samples (loop + endpoint).
    CLOTH = np.load(W / OPT['cloth']); assert CLOTH['cape'].shape[0] == FRAMES + 1 and CLOTH['plume'].shape[0] == FRAMES + 1
    for ob in [cloth, bpy.data.objects['Cataphract_Plume']]:
        mw = ob.matrix_world.copy(); ob.parent = None; ob.matrix_world = Matrix.Identity(4)
        if ob.data.shape_keys: ob.shape_key_clear()
def place_cloth(f):
    for ob, key in [(cloth, 'cape'), (bpy.data.objects['Cataphract_Plume'], 'plume')]:
        ob.data.vertices.foreach_set('co', CLOTH[key][f % FRAMES].ravel()); ob.data.update()

def pose(f):
    seat = apply_body(f, catmull(TORSO, f), catmull(HEAD, f)); set_arm(clamp(catmull(CTRL, f)))
    if CLOTH is not None:
        place_cloth(f); shield.matrix_world = ((rig.matrix_world @ rig.pose.bones['lowerarm_l'].matrix) @ world0['lowerarm_l'].inverted()) @ orig[shield.name]
        bpy.data.objects['Cataphract_Cloak_Brooch'].matrix_world = ((rig.matrix_world @ rig.pose.bones['spine_03'].matrix) @ world0['spine_03'].inverted()) @ orig['Cataphract_Cloak_Brooch']
        bpy.context.view_layer.update(); return seat
    # Rigid carries for the probe (cape and plume physics are a later step).
    head = (rig.matrix_world @ rig.pose.bones['Head'].matrix) @ world0['Head'].inverted()
    chest = (rig.matrix_world @ rig.pose.bones['spine_03'].matrix) @ world0['spine_03'].inverted()
    arm = (rig.matrix_world @ rig.pose.bones['lowerarm_l'].matrix) @ world0['lowerarm_l'].inverted()
    bpy.data.objects['Cataphract_Plume'].matrix_world = head @ orig['Cataphract_Plume']
    bpy.data.objects['Cataphract_Cloak_Brooch'].matrix_world = chest @ orig['Cataphract_Cloak_Brooch']
    shield.matrix_world = arm @ orig[shield.name]; cloth.matrix_world = chest @ orig[cloth.name]
    bpy.context.view_layer.update(); return seat

def tri_tree(ob):
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); me.calc_loop_triangles()
    q = [e.matrix_world @ v.co for v in me.vertices]; t = [tuple(p.vertices) for p in me.loop_triangles]; e.to_mesh_clear()
    return BVHTree.FromPolygons(q, t, all_triangles=True)

CLEAR = {'rider torso': ['Cataphract_Varangian_Torso_R1'], 'helmet': [o.name for o in scene.objects if o.type == 'MESH' and 'helmet' in o.name.lower() and not o.hide_render],
         'shield': ['Cataphract_Shield'], 'horse': ['Kenchoo_Body_CC0_Gaits_PROOF'],
         'barding': [o.name for o in scene.objects if o.type == 'MESH' and 'Quarter_Armor' in o.name and not o.hide_render]}
HANDS = [n for n in ['Cataphract_Varangian_Gloved_Hands_R2'] if n in bpy.data.objects]
def attack_checks(f):
    rep = guard.inspect(rig); fails = [x for x in rep['failures'] if x != 'rest elbow too high']
    mt = tri_tree(mace); hits = {}
    for label, names in CLEAR.items():
        hits[label] = sum(len(mt.overlap(tri_tree(bpy.data.objects[n]))) for n in names if n in bpy.data.objects)
    ht = [tri_tree(bpy.data.objects[n]) for n in HANDS]
    hits['hands vs helmet'] = sum(len(h.overlap(tri_tree(bpy.data.objects[n]))) for h in ht for n in CLEAR['helmet'])
    if CLOTH is not None:
        ct = tri_tree(cloth)
        hits['cape vs lamellar'] = sum(len(ct.overlap(tri_tree(bpy.data.objects[n]))) for n in CLEAR['barding'])
        pl = bpy.data.objects['Cataphract_Plume']; e = pl.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); me.calc_loop_triangles()
        pq = [e.matrix_world @ v.co for v in me.vertices]; pf = [tuple(x.vertices) for x in me.loop_triangles]; e.to_mesh_clear()
        root = Vector(CLOTH['plume'][f % FRAMES][:10].mean(0).tolist())
        pairs = BVHTree.FromPolygons(pq, pf, all_triangles=True).overlap(tri_tree(bpy.data.objects[CLEAR['helmet'][0]]))
        hits['plume vs helmet beyond root'] = len([a for a, b in pairs if ((pq[pf[a][0]] + pq[pf[a][1]] + pq[pf[a][2]]) / 3 - root).length > .04])
    seat = (horse.matrix_world @ horse.pose.bones['Torso2'].matrix) @ horse0.inverted()
    loc = lambda p: [round(x, 3) for x in (seat.inverted() @ p)]
    head_w = socket.matrix_world @ MACE_HEAD
    return {'frame': f, 'arm_guard_failures': fails, 'mace_triangle_pairs': hits, 'elbow_above_shoulder_m': -rep['elbow_below_shoulder_m'],
            'world_rest_frame': {'right_shoulder': loc(rig.matrix_world @ rig.pose.bones['upperarm_r'].head), 'left_shoulder': loc(rig.matrix_world @ rig.pose.bones['upperarm_l'].head),
                                 'hand': loc(socket.matrix_world.translation), 'mace_head': loc(head_w), 'horse_head': loc(horse.matrix_world @ horse.pose.bones['Head'].head)}}

if MODE == 'capture':
    # Inputs for the cape/plume solvers (canter_headwind_r54/cape_pbd.py, plume_chain.py, inputs=<dir>):
    # cape and plume carried by the chest/head (their rest drape), and every collider, at all 72 frames.
    names = {'Horse': ['Kenchoo_Body_CC0_Gaits_PROOF'],
             'Rider': ['Cataphract_Varangian_Torso_R1', 'Cataphract_Varangian_Bracers_Greaves_Boots_R2', 'Cataphract_Varangian_Gloved_Hands_R2'],
             'Helmet': CLEAR['helmet'], 'Saddle': ['Cataphract_R6_Curved_Saddle_Seat', 'Cataphract_R6_Curved_Pommel', 'Cataphract_R6_Curved_Cantle'],
             'Lamellar_Front': ['Cataphract_R6_Front_Quarter_Armor'], 'Lamellar_Hind': ['Cataphract_R7_Hind_Quarter_Armor']}
    for o in [cloth, bpy.data.objects['Cataphract_Plume']] + [bpy.data.objects[n] for n in names['Lamellar_Front'] + names['Lamellar_Hind']]:
        for m in o.modifiers:
            if m.type in ('SUBSURF', 'SOLIDIFY', 'CLOTH'): m.show_viewport = m.show_render = False
    def ev(ob):
        e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
        q = np.array([list(e.matrix_world @ v.co) for v in me.vertices]); f = [list(p.vertices) for p in me.polygons]; e.to_mesh_clear(); return q, f
    data = {'cape': [], 'plume': []}; data.update({'collider_' + k: [] for k in names}); faces = {}
    for f in range(FRAMES):
        pose(f)
        for key, ob in [('cape', cloth), ('plume', bpy.data.objects['Cataphract_Plume'])]:
            q, fa = ev(ob); data[key].append(q); faces.setdefault(key, fa)
        for k, ns in names.items():
            qs, fs, off = [], [], 0
            for n in ns:
                q, fa = ev(bpy.data.objects[n]); qs.append(q); fs += [[i + off for i in row] for row in fa]; off += len(q)
            data['collider_' + k].append(np.concatenate(qs)); faces.setdefault('collider_' + k, fs)
    arr = {k: np.array(v) for k, v in data.items()}
    np.savez_compressed(W / 'capture.npz', **arr)
    (W / 'capture_meta.json').write_text(json.dumps({'period': FRAMES, 'fps': FPS, 'faces': faces, 'sources': names,
        'keys_sha256': hashlib.sha256((H / 'keys.json').read_bytes()).hexdigest(), 'scene_sha256': ref['scene_sha256']}), encoding='utf-8')
    print('## R55 capture', {k: v.shape for k, v in arr.items()}, flush=True); sys.exit(0)

cfg = json.loads((R / 'art/hoplite/sprites/sprite_config.json').read_text()); rs.setup_render(cfg, 12); rs.setup_lights(cfg, 'hoplite-b')
scene.render.threads = 2; scene.render.use_motion_blur = False; scene.render.use_border = False
cam = gk.ensure_camera('Cataphract_Mace_Swing_R55')
VIEWS = {'right': ((0, -.02, 1.35), (1, 0, -.16), 3.6), 'front_right': ((0, -.02, 1.35), (.72, .7, -.24), 3.6),
         'front': ((-.3, -.3, 1.35), (0, 1, -.3), 3.8), 'rear_right': ((-.3, -.2, 1.35), (.6, -.75, -.3), 3.8)}
frames = [int(x) for x in OPT['frames'].split('+')] if 'frames' in OPT else list(range(0, FRAMES, 2))
views = OPT.get('views', '+'.join(VIEWS)).split('+')
out_root = W / OPT.get('out', 'probe' if MODE == 'probe' else 'frames')
checks = []
for f in (range(FRAMES) if MODE == 'review' else frames):
    pose(f); checks.append(attack_checks(f))
    if f in frames:
        for v in views:
            if v.startswith('hand_'):        # close-up on the right forearm and wrist (skin/sleeve deformation)
                tgt = (rig.matrix_world @ rig.pose.bones['lowerarm_r'].tail); d = {'hand_out': (1, .25, -.2), 'hand_front': (.3, 1, -.25)}[v]; o = .55
            else: tgt, d, o = VIEWS[v]
            gk.aim_camera(cam, Vector(tgt), d, o)
            od = out_root / v; od.mkdir(parents=True, exist_ok=True); gk.render_png(cam, od / f'p{f:03d}.png', (640, 640))
        print('## R55 rendered frame', f, json.dumps(checks[-1]), flush=True)
bad = [x for x in checks if x['arm_guard_failures'] or any(x['mace_triangle_pairs'].values())]
(H / f'{MODE}_checks.json' if 'checks' not in OPT else H / OPT['checks']).write_text(json.dumps({'checks': checks, 'frames_with_problems': [x['frame'] for x in bad]}, indent=2), encoding='utf-8')
assert c.sha(source) == ref['scene_sha256']
print('## R55 checks: frames with problems', [x['frame'] for x in bad], flush=True)
