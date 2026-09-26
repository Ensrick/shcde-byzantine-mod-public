"""Stage B2 helpers: the equipped Hoplite on the uniform-scale base (headless Blender 4.4).

Builds on b1_common. The base is art/shared_humanoid/candidates/uniform_scale/
Byzantine_Spearman_UniformScale_CANDIDATE.blend: rest pose = the approved standing pose, every scale 1,
spear, shield and helmet bone-parented at their sockets (attachment_frames_uniform.json,
gear_frames_uniform.json).

Right hand: grip-wrap's power grip for the uniform base (power_grip_hand_local.json): the 15 right
finger and thumb rotations held static in every frame (DIGITS), the hand-local shaft socket (PALM, +Z
along the shaft toward the index side, parallel to the knuckle row), the spear's grip socket (GRIP,
slidable along the shaft) and the straight-wrist channel. The author's checks for every frame that
holds the spear: knuckle row parallel to the shaft within 5 deg, wrist within 8 deg of straight in
flexion and deviation (twist and the fist's turn about the shaft are free).

Weapon-led arms (playbook 5.4): a state authors the SPEAR's world frame (the shaft line);
place_spear_line() finds where along the shaft and at what turn around it the fist holds it, and the
elbow swivel and forearm twist, for the straightest wrist (solve_arm). place_shield() does the same for
the left forearm, whose frame carries the strapped shield.
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

import b1_common as b1

sys.path.insert(0, str(b1.ART / "tools"))
import attachment_sockets as sockets  # noqa: E402

UNIFORM = b1.ART / "shared_humanoid" / "candidates" / "uniform_scale"
BASE = UNIFORM / "Byzantine_Spearman_UniformScale_CANDIDATE.blend"
ATTACH = json.loads((UNIFORM / "attachment_frames_uniform.json").read_text(encoding="utf-8"))
GEAR = json.loads((UNIFORM / "gear_frames_uniform.json").read_text(encoding="utf-8"))
GRIP_FILE = b1.ART / "shared_humanoid" / "candidates" / "grip_wrap_solver" / "uniform_neutral_cup" / "power_grip_hand_local.json"
POWER = sockets.load_manifest(GRIP_FILE)
PALM = POWER["body_sockets"]["right_palm_power_grip"]           # on hand_r, +Z along the shaft
GRIP = POWER["prop_sockets"]["spear_main_grip"]                 # spear object space, 1.155 m above the butt
GRIP_HEIGHT = GRIP["translation_m"][2]
DIGITS = {n: Quaternion(q) for n, q in POWER["digit_pose"]["rotation_wxyz"].items()}
WRIST_STRAIGHT = Quaternion(POWER["wrist"]["straight_wrist_channel_wxyz"])   # hand_r channel for a straight wrist
WRIST_REST = Quaternion(POWER["wrist"]["rest_wrist_vs_straight_wxyz"])       # the rest wrist against straight
WRIST_LIMIT, KNUCKLE_LIMIT = 8.0, 5.0
KNUCKLES = ("index_01_r", "pinky_01_r")
PLACEHOLDER_PALM = ATTACH["body_sockets"]["right_palm_shaft_grip"]   # the manifest's socket: left hand mirror
STRAP = GEAR["body_sockets"]["left_forearm_shield_strap"]       # on lowerarm_l
STRAP_PROP = GEAR["prop_sockets"]["shield_strap_center"]        # shield object space, +Y front, +Z up
SPEAR = GRIP["object"]
SHIELD = STRAP_PROP["object"]
DATA = b1.ACTIONS / "b2"
WORK = b1.ACTIONS / "_work" / "b2"
b1.DATA, b1.WORK = DATA, WORK      # a B2 process writes its actions and renders under b2/ and _work/b2/
NATIVE_HELMET_TOP_PX = 84.5       # CARRIER_PIKEMAN.md: Pikeman helmet top 84-85 px above the pivot
FRONT = Vector((0.0, -1.0, 0.0))  # the unit faces -Y in armature and world space at turntable 0
RIGHT = Vector((-1.0, 0.0, 0.0))
UP = Vector((0.0, 0.0, 1.0))


def L(entry):
    q = Quaternion(entry["rotation_wxyz"])
    q.normalize()
    return Matrix.Translation(Vector(entry["translation_m"])) @ q.to_matrix().to_4x4()


# --------------------------------------------------------------------------- spear

def attach_spear_to_palm(ctx, height=None):
    """Give the right hand grip-wrap's static finger pose (every later apply_pose keeps it) and seat the
    spear in the power-grip socket, gripped `height` m above the butt (default: the grip file's 1.155 m).
    A state keeps one grip height throughout, so the spear stays parented to hand_r. Call right after
    b1.Ctx(). Returns how far the spear moved (mm)."""
    rig, spear = ctx.rig, ctx.props[SPEAR]
    if not hasattr(ctx, "placeholder"):          # the approved look, for approved-vs-new strips
        ctx.placeholder = {"fingers": {n: ctx.finger_pose[n].copy() for n in DIGITS},
                           "spear_basis": spear.matrix_basis.copy()}
    for n, q in DIGITS.items():
        ctx.finger_pose[n] = q.copy()
    ctx.detach()
    for pb in rig.pose.bones:
        pb.rotation_quaternion, pb.location = Quaternion(), Vector()
    for n, q in DIGITS.items():
        rig.pose.bones[n].rotation_quaternion = q
    bpy.context.view_layer.update()
    before = spear.matrix_world.translation.copy()
    ctx.grip_height = GRIP_HEIGHT if height is None else height
    spear.matrix_world = spear_world(ctx)
    bpy.context.view_layer.update()
    ctx.power_basis = spear.matrix_basis.copy()
    return round((spear.matrix_world.translation - before).length * 1000, 1)


def grip_local(height=None):
    """The spear's grip socket (spear object space) slid along the shaft to `height` m above the butt;
    the hand-local socket stays valid anywhere along the shaft."""
    m = L(GRIP)
    return m if height is None else Matrix.Translation((0.0, 0.0, height - GRIP_HEIGHT)) @ m


def spear_world(ctx, height=None):
    """The spear's world frame held in the fist at `height` on the shaft (origin at the butt, +Z to the
    tip); by default at the state's grip height (attach_spear_to_palm)."""
    height = getattr(ctx, "grip_height", None) if height is None else height
    return ctx.rig.matrix_world @ ctx.rig.pose.bones["hand_r"].matrix @ L(PALM) @ grip_local(height).inverted()


def spear_points(ctx, frame=None):
    frame = frame or spear_world(ctx)
    length = ctx.props[SPEAR].dimensions.z
    return frame @ Vector((0.0, 0.0, 0.0)), frame @ Vector((0.0, 0.0, length))   # butt, tip


def spear_frame(grip_world, axis, roll_ref, roll_deg=0.0, height=None):
    """Spear world matrix with its grip socket (at `height` on the shaft) at grip_world and +Z along `axis`;
    the roll starts from the reference rotation `roll_ref` (turned minimally onto the axis)."""
    axis = Vector(axis).normalized()
    base = roll_ref.to_quaternion() if isinstance(roll_ref, Matrix) else roll_ref
    turn = (base @ UP).rotation_difference(axis)
    rot = Quaternion(axis, math.radians(roll_deg)) @ turn @ base
    return Matrix.Translation(Vector(grip_world)) @ rot.to_matrix().to_4x4() @ grip_local(height).inverted()


def swing_deg(q, axis=Vector((0.0, 1.0, 0.0))):
    """Angle of q once its twist about `axis` is taken out (swing-twist split), degrees."""
    q = q.normalized()
    v = Vector((q.x, q.y, q.z))
    along = axis * v.dot(axis)
    twist = Quaternion((q.w, along.x, along.y, along.z))
    if twist.magnitude < 1e-9:
        return 180.0
    d = math.degrees((q @ twist.normalized().inverted()).angle)
    return min(d, 360.0 - d)


def wrist_bend(ctx, side="r"):
    """Right hand: flexion and deviation away from the grip file's straight wrist (deg; twist about the
    hand's own axis is free). Left hand: its whole rotation against the forearm's rest relation."""
    rig = ctx.rig
    if side == "r":
        return swing_deg(WRIST_REST @ rig.pose.bones["hand_r"].rotation_quaternion)
    lo, ha = rig.pose.bones[f"lowerarm_{side}"], rig.pose.bones[f"hand_{side}"]
    now = lo.matrix.to_quaternion().inverted() @ ha.matrix.to_quaternion()
    rest = lo.bone.matrix_local.to_quaternion().inverted() @ ha.bone.matrix_local.to_quaternion()
    d = math.degrees(rest.rotation_difference(now).angle)
    return min(d, 360.0 - d)


def knuckle_angle(ctx, spear_matrix_world):
    """Angle between the index-to-pinky knuckle row and the shaft (deg, 0 = parallel)."""
    mw = ctx.rig.matrix_world
    row = (mw @ ctx.rig.pose.bones[KNUCKLES[1]].head) - (mw @ ctx.rig.pose.bones[KNUCKLES[0]].head)
    d = math.degrees(row.angle(spear_matrix_world.to_3x3().col[2]))
    return abs(min(d, 180.0 - d))


def set_chest_pitch(ctx, pose, target, gaze_target=None, split=(0.30, 0.35, 0.35)):
    """Bend spine_01-03 (30/35/35 %) about the side-to-side axis until spine_03's forward tilt is `target`
    degrees (+ forward), then turn the head back to `gaze_target` pitch. Unlike b1.set_lean, which measures
    pelvis to neck, this measures the chest bone itself, so a stance that moves the pelvis (a fighting
    crouch) does not tip the chest forward. Returns the pose."""
    rig = ctx.rig

    def bend(theta):
        b1.apply_pose(ctx, pose)
        for b, w in zip(("spine_01", "spine_02", "spine_03"), split):
            b1.rotate_local(rig, b, b1.LAT, theta * w)
        return b1.sagittal_deg(rig, "spine_03") - target

    theta, _err = b1.secant(bend, 0.0, math.radians(3.0))
    bend(theta)
    out = b1.capture(rig)
    return b1.set_gaze(ctx, out, gaze_target) if gaze_target is not None else out


# --------------------------------------------------------------------------- analytic arm (far from rest)

def _basis(y, h):
    """Rotation matrix with columns y, h and y x h (h made perpendicular to y)."""
    y = Vector(y).normalized()
    h = Vector(h) - y * Vector(h).dot(y)
    h.normalize()
    return Matrix((y, h, y.cross(h))).transposed()


def _np_basis(y, h):
    """_basis over arrays: (..., 3) vectors in, (..., 3, 3) rotation matrices out."""
    y = y / np.linalg.norm(y, axis=-1, keepdims=True)
    h = h - y * np.sum(h * y, axis=-1, keepdims=True)
    h = h / np.linalg.norm(h, axis=-1, keepdims=True)
    return np.stack([y, h, np.cross(y, h)], axis=-1)


def _np(m):
    return np.array([list(row) for row in m], dtype=float)


def arm_rest(rig, side):
    """Rest data for the arm solve: bone lengths, each bone's local frame of (bone axis, elbow hinge), and
    the hand's straight-wrist rotation relative to the forearm: the right hand's is grip-wrap's straight
    channel, the left hand's its rest."""
    bones = rig.data.bones
    up, lo, ha = (bones[f"{n}_{side}"] for n in ("upperarm", "lowerarm", "hand"))
    r_up, r_lo, r_ha = (b.matrix_local.to_3x3().normalized() for b in (up, lo, ha))
    hinge = r_up.col[1].cross(r_lo.col[1]).normalized()
    y = Vector((0.0, 1.0, 0.0))
    lo_to_hand = (r_lo.inverted() @ r_ha).to_quaternion()
    if side == "r":
        lo_to_hand = lo_to_hand @ WRIST_STRAIGHT
    up_local, lo_local = _basis(y, r_up.inverted() @ hinge), _basis(y, r_lo.inverted() @ hinge)
    return {"a": (lo.head_local - up.head_local).length, "b": (ha.head_local - lo.head_local).length,
            "up_local": up_local, "lo_local": lo_local, "lo_to_hand": lo_to_hand,
            "up_local_T": _np(up_local).T, "lo_local_T": _np(lo_local).T, "C": _np(lo_to_hand.to_matrix()),
            "rest_bend": math.degrees(r_up.col[1].angle(r_lo.col[1]))}


def torso_frame(ctx):
    """Armature-space torso (pelvis to neck, with its side-to-side and front-back axes) and head centre."""
    pb = ctx.rig.pose.bones
    base, top = pb["pelvis"].head.copy(), pb["neck_01"].head.copy()
    axis = (top - base).normalized()
    lat = pb["upperarm_l"].head - pb["upperarm_r"].head
    lat = (lat - axis * lat.dot(axis)).normalized()
    return {"base": base, "top": top, "axis": axis, "lat": lat, "dep": axis.cross(lat),
            "head": pb["Head"].head + axis * 0.10}


def body_clearance(torso, points, half=(0.18, 0.16), head_r=0.15):
    """How deep arm centre-line points sit inside the torso (an elliptic cylinder, half-widths `half`
    side-to-side and front-back) or the head (a sphere); 0 when every point is clear."""
    pen = 0.0
    length = (torso["top"] - torso["base"]).length
    for x in points:
        rel = x - torso["base"]
        s = rel.dot(torso["axis"])
        if -0.05 <= s <= length + 0.02:
            q = rel - torso["axis"] * s
            pen += max(0.0, 1.0 - math.hypot(q.dot(torso["lat"]) / half[0], q.dot(torso["dep"]) / half[1]))
        pen += max(0.0, 1.0 - (x - torso["head"]).length / head_r)
    return pen


def _np_clearance(torso, pts, half=(0.18, 0.16), head_r=0.15):
    """body_clearance over arrays: points (..., k, 3), summed over k."""
    base, axis = np.array(torso["base"]), np.array(torso["axis"])
    lat, dep, head = np.array(torso["lat"]), np.array(torso["dep"]), np.array(torso["head"])
    length = float((torso["top"] - torso["base"]).length)
    rel = pts - base
    s = rel @ axis
    q = rel - s[..., None] * axis
    ring = np.maximum(0.0, 1.0 - np.hypot((q @ lat) / half[0], (q @ dep) / half[1]))
    pen = np.where((s >= -0.05) & (s <= length + 0.02), ring, 0.0)
    pen = pen + np.maximum(0.0, 1.0 - np.linalg.norm(pts - head, axis=-1) / head_r)
    return pen.sum(axis=-1)


def arm_candidates(rest, shoulder, wrist, hand_rot, pole, torso, swivels, twist_max=100.0, mats=False):
    """Analytic two-bone arm in armature space for N hand frames (wrist positions (N, 3), rotations
    (N, 3, 3)) and M elbow swivels (deg; 0 points the elbow toward `pole`). The upper arm and forearm meet
    at a hinge elbow (the rest bend plane's normal); the forearm twists about its own axis (pronation):
    the exact best twist within twist_max; the wrist takes what is left, measured from the straight
    wrist (arm_rest). Returns arrays over (N, M): wrist_deg, twist, body penetration (body_clearance),
    elbow bend, the reach shortfall, and with `mats` the bone rotations."""
    a, b = rest["a"], rest["b"]
    shoulder = np.asarray(shoulder, dtype=float)
    dv = wrist - shoulder
    dl = np.linalg.norm(dv, axis=1)
    short = np.maximum(0.0, dl - (a + b - 1e-4))
    d = np.clip(dl, abs(a - b) + 1e-4, a + b - 1e-4)
    u = dv / dl[:, None]
    along = (a * a - b * b + d * d) / (2.0 * d)
    r = np.sqrt(np.maximum(0.0, a * a - along * along))
    p = np.asarray(pole, dtype=float)
    n1 = p[None, :] - u * (u @ p)[:, None]
    small = np.linalg.norm(n1, axis=1) < 1e-6
    if small.any():
        n1[small] = np.cross(u[small], np.array([1.0, 0.0, 0.0]))
    n1 /= np.linalg.norm(n1, axis=1, keepdims=True)
    n2 = np.cross(u, n1)
    sw = np.asarray(swivels, dtype=float)
    s = np.radians(sw)
    e = n1[:, None, :] * np.cos(s)[None, :, None] + n2[:, None, :] * np.sin(s)[None, :, None]
    elbow = shoulder + u[:, None, :] * along[:, None, None] + e * r[:, None, None]
    reach = np.broadcast_to((shoulder + u * d[:, None])[:, None, :], elbow.shape)
    hinge = np.cross(e, u[:, None, :])
    r_lo0 = _np_basis(reach - elbow, hinge) @ rest["lo_local_T"]
    q = np.swapaxes(r_lo0, -1, -2) @ hand_rot[:, None] @ rest["C"].T
    ca, sb = q[..., 0, 0] + q[..., 2, 2], q[..., 0, 2] - q[..., 2, 0]
    twist = np.clip(np.degrees(np.arctan2(sb, ca)), -twist_max, twist_max)
    t = np.radians(twist)
    trace = np.cos(t) * ca + np.sin(t) * sb + q[..., 1, 1]
    out = {"wrist_deg": np.degrees(np.arccos(np.clip((trace - 1.0) / 2.0, -1.0, 1.0))), "twist": twist,
           "pen": _np_clearance(torso, np.stack([elbow, (shoulder + elbow) / 2.0, (elbow + reach) / 2.0, reach],
                                                axis=2)),
           "bend": np.degrees(np.arccos(np.clip(np.sum((elbow - shoulder) * (reach - elbow), axis=-1) / (a * b),
                                                -1.0, 1.0))),
           "short": np.broadcast_to(short[:, None], twist.shape), "swivel": np.broadcast_to(sw[None, :], twist.shape)}
    if mats:
        c, s_ = np.cos(t), np.sin(t)
        ry = np.zeros(t.shape + (3, 3))
        ry[..., 0, 0], ry[..., 0, 2], ry[..., 1, 1], ry[..., 2, 0], ry[..., 2, 2] = c, s_, 1.0, -s_, c
        out["r_up"] = _np_basis(elbow - shoulder, hinge) @ rest["up_local_T"]
        out["r_lo"] = r_lo0 @ ry
    return out


def arm_cost(c, pole_weight=0.15, limit=None, wrist_weight=1.0, over_weight=60.0, twist_range=(-70.0, 70.0)):
    """Cost over arm_candidates' arrays: wrist deg (steeply over `limit`), pole_weight per deg of swivel,
    forearm twist outside twist_range (deg), 300 x body penetration, 1000 per metre out of reach, elbow
    flexion over 150 deg."""
    cost = (wrist_weight * c["wrist_deg"] + pole_weight * np.abs(c["swivel"])
            + np.maximum(0.0, twist_range[0] - c["twist"]) + np.maximum(0.0, c["twist"] - twist_range[1])
            + 300.0 * c["pen"] + 1000.0 * c["short"] + 5.0 * np.maximum(0.0, c["bend"] - 150.0))
    if limit is not None:
        cost = cost + over_weight * np.maximum(0.0, c["wrist_deg"] - limit)
    return cost


def _socket_np(side):
    m = palm_socket(side)
    return _np(m.to_3x3()), np.array(m.translation)


def shaft_frames(axes, rolls, x_refs=None):
    """Socket rotations (K, R, 3, 3): +Z along each axis (K, 3), +X turned by each roll (deg) about it from
    x_refs (K, 3; default: world up made perpendicular, or the unit's front for a near-vertical axis)."""
    axes = np.asarray(axes, dtype=float)
    axes = axes / np.linalg.norm(axes, axis=1, keepdims=True)
    if x_refs is None:
        x_refs = np.where(np.abs(axes[:, 2:3]) < 0.9, np.array([0.0, 0.0, 1.0]), np.array(FRONT))
    x0 = x_refs - axes * np.sum(x_refs * axes, axis=1, keepdims=True)
    x0 /= np.linalg.norm(x0, axis=1, keepdims=True)
    y0 = np.cross(axes, x0)
    r = np.radians(np.asarray(rolls, dtype=float))
    x = x0[:, None, :] * np.cos(r)[None, :, None] + y0[:, None, :] * np.sin(r)[None, :, None]
    z = np.broadcast_to(axes[:, None, :], x.shape)
    return np.stack([x, np.cross(z, x), z], axis=-1)


def axis_cone(axis, cone_deg, step_deg):
    """Axes within cone_deg of `axis` on a grid of two tilts (pitch about the horizontal perpendicular,
    then yaw), step_deg apart; returns (axes (K, 3), deviation deg (K,), tilts (K, 2))."""
    a0 = Vector(axis).normalized()
    e1 = UP.cross(a0)
    e1 = e1.normalized() if e1.length > 1e-6 else Vector((1.0, 0.0, 0.0))
    e2 = a0.cross(e1).normalized()
    n = int(math.floor(cone_deg / step_deg + 1e-9)) if cone_deg > 0 else 0
    axes, devs, tilts = [], [], []
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            t1, t2 = i * step_deg, j * step_deg
            if math.hypot(t1, t2) > cone_deg + 1e-9:
                continue
            a = Quaternion(e2, math.radians(t2)) @ (Quaternion(e1, math.radians(t1)) @ a0)
            axes.append(list(a))
            devs.append(math.degrees(a.angle(a0)))
            tilts.append((t1, t2))
    return np.array(axes), np.array(devs), np.array(tilts, dtype=float)


def _axes_around(axis0, tilt_center, half, step, e_axis):
    """Axes on a tilt grid centred on tilt_center (deg), for the refine stage (same tilt frame as axis_cone)."""
    a0 = Vector(e_axis).normalized()
    e1 = UP.cross(a0)
    e1 = e1.normalized() if e1.length > 1e-6 else Vector((1.0, 0.0, 0.0))
    e2 = a0.cross(e1).normalized()
    out, devs, tilts = [], [], []
    for t1 in np.arange(tilt_center[0] - half, tilt_center[0] + half + 1e-9, step):
        for t2 in np.arange(tilt_center[1] - half, tilt_center[1] + half + 1e-9, step):
            a = Quaternion(e2, math.radians(t2)) @ (Quaternion(e1, math.radians(t1)) @ a0)
            out.append(list(a))
            devs.append(math.degrees(a.angle(a0)))
            tilts.append((t1, t2))
    return np.array(out), np.array(devs), np.array(tilts, dtype=float)


def pitch_yaw(axis, pitch_deg, yaw_deg):
    """`axis` tipped up by pitch_deg (about the horizontal perpendicular to it) and then turned toward the
    unit's left by yaw_deg (about the vertical)."""
    a = Vector(axis).normalized()
    side = UP.cross(a)
    if side.length > 1e-6:
        a = Quaternion(side.normalized(), -math.radians(pitch_deg)) @ a
    return (Quaternion(UP, math.radians(yaw_deg)) @ a).normalized()


def axis_window(axis, pitch=(0.0, 0.0), yaw=(0.0, 0.0), step=2.0):
    """Axes around `axis` on a grid of pitch (+ tip up) and yaw (+ toward the unit's left) offsets within
    the given ranges (deg); returns (axes (K, 3), deviation deg (K,), offsets (K, 2))."""
    a0 = Vector(axis).normalized()
    axes, devs, offs = [], [], []
    for p in np.arange(pitch[0], pitch[1] + 1e-9, step):
        for y in np.arange(yaw[0], yaw[1] + 1e-9, step):
            a = pitch_yaw(a0, p, y)
            axes.append(list(a))
            devs.append(math.degrees(a.angle(a0)))
            offs.append((p, y))
    return np.array(axes), np.array(devs), np.array(offs, dtype=float)


def shaft_search(ctx, side, grip_world, rots, pole, swivels, extra=None, twist_max=100.0, pole_weight=0.15,
                 limit=None, wrist_weight=1.0, twist_range=(-70.0, 70.0)):
    """Best arm for holding a shaft with side's palm socket at the world point grip_world, for N socket
    rotations `rots` (N, 3, 3, world; +Z along the shaft) and the elbow swivels. `extra`: a cost per
    rotation. Nothing is applied. Returns (index of the best rotation, the best candidate's values)."""
    rig = ctx.rig
    rest = arm_rest(rig, side)
    inv = rig.matrix_world.inverted()
    inv_r, inv_t = _np(inv.to_3x3()), np.array(inv.translation)
    shoulder = np.array(rig.pose.bones[f"upperarm_{side}"].head)
    torso = torso_frame(ctx)
    pole_a = np.array((inv.to_3x3() @ Vector(pole)).normalized())
    p_rot, p_t = _socket_np(side)
    rots = np.asarray(rots, dtype=float)
    hand_rot = inv_r @ rots @ p_rot.T                                      # (N, 3, 3) armature
    wrist = (np.asarray(grip_world, dtype=float) - (rots @ p_rot.T @ p_t)) @ inv_r.T + inv_t
    best_cost, best = math.inf, None
    for lo in range(0, len(rots), 600):
        sl = slice(lo, lo + 600)
        c = arm_candidates(rest, shoulder, wrist[sl], hand_rot[sl], pole_a, torso, swivels, twist_max)
        cost = arm_cost(c, pole_weight, limit, wrist_weight, twist_range=twist_range)
        if extra is not None:
            cost = cost + np.asarray(extra, dtype=float)[sl, None]
        i, j = np.unravel_index(int(np.argmin(cost)), cost.shape)
        if cost[i, j] < best_cost:
            best_cost = float(cost[i, j])
            best = (lo + i, float(c["swivel"][i, j]))
    n, swivel = best
    c = arm_candidates(rest, shoulder, wrist[n:n + 1], hand_rot[n:n + 1], pole_a, torso, [swivel], twist_max,
                       mats=True)
    val = {k: (v[0, 0] if isinstance(v, np.ndarray) else v) for k, v in c.items()}
    val.update(cost=best_cost, hand_rot=hand_rot[n], wrist=wrist[n])
    return n, val


def apply_arm(ctx, side, val):
    """Set the upper arm, forearm and hand of `side` from a shaft_search result."""
    bones = ctx.rig.pose.bones
    up, lo, ha = (bones[f"{n}_{side}"] for n in ("upperarm", "lowerarm", "hand"))
    up.matrix = Matrix.Translation(up.head.copy()) @ Matrix(val["r_up"].tolist()).to_4x4()
    bpy.context.view_layer.update()
    lo.matrix = Matrix.Translation(lo.head.copy()) @ Matrix(val["r_lo"].tolist()).to_4x4()
    bpy.context.view_layer.update()
    ha.matrix = Matrix.Translation(ha.head.copy()) @ Matrix(val["hand_rot"].tolist()).to_4x4()
    bpy.context.view_layer.update()


def place_spear_line(ctx, pose, grip_world, axis, pole, cone_deg=0.0, cone_step=2.0, axis_weight=1.5,
                     rolls=None, swivels=None, pole_weight=0.15, twist_max=90.0, limit=WRIST_LIMIT - 0.5,
                     window=None, twist_range=(-70.0, 70.0)):
    """Weapon-led right arm with the power grip: the fist on the shaft line through grip_world along `axis`
    (butt to tip), free to turn around it; where no arm holds that line with a straight wrist, the
    nearest line within cone_deg, or within `window` ({"pitch": (lo, hi), "yaw": (lo, hi)} deg, + tip up,
    + toward the unit's left), axis_weight per deg off it. The elbow swivel and forearm twist are
    searched for the least wrist bend (arm_candidates), the elbow preferring the world direction `pole`.
    Applies the arm. Returns (pose, report); report["spear"] is the spear's world matrix."""
    rig = ctx.rig
    b1.apply_pose(ctx, pose)
    a0 = Vector(axis).normalized()
    rolls = np.arange(-180.0, 180.0, 10.0) if rolls is None else np.asarray(rolls, dtype=float)
    swivels = np.arange(-180.0, 180.0, 5.0) if swivels is None else np.asarray(swivels, dtype=float)
    if window:
        axes, devs, tilts = axis_window(a0, window.get("pitch", (0.0, 0.0)), window.get("yaw", (0.0, 0.0)),
                                        cone_step)
    else:
        axes, devs, tilts = axis_cone(a0, cone_deg, cone_step)
    ref = np.array(UP if abs(a0.z) < 0.9 else FRONT)       # roll 0: one reference for every candidate axis

    def run(axes, devs, roll_list, swivel_list):
        rots = shaft_frames(axes, roll_list, np.broadcast_to(ref, axes.shape)).reshape(-1, 3, 3)
        extra = np.repeat(axis_weight * devs, len(roll_list))
        n, val = shaft_search(ctx, "r", grip_world, rots, pole, swivel_list, extra, twist_max, pole_weight, limit,
                              twist_range=twist_range)
        return n // len(roll_list), float(roll_list[n % len(roll_list)]), val

    k, roll, val = run(axes, devs, rolls, swivels)
    if window:
        p0, y0 = tilts[k]
        half = cone_step / 2.0
        axes, devs, tilts = axis_window(a0, (p0 - half, p0 + half), (y0 - half, y0 + half), cone_step / 4.0)
    elif cone_deg > 0:
        axes, devs, tilts = _axes_around(a0, tilts[k], cone_step / 2.0, cone_step / 4.0, a0)
    else:
        axes, devs = axes[k:k + 1], devs[k:k + 1]
    k, roll, val = run(axes, devs, np.arange(roll - 10.0, roll + 10.1, 2.0),
                       _wrap(np.arange(val["swivel"] - 5.0, val["swivel"] + 5.1, 1.0)))
    apply_arm(ctx, "r", val)
    frame = spear_world(ctx)
    socket = rig.matrix_world @ rig.pose.bones["hand_r"].matrix @ L(PALM)
    got_axis = socket.to_3x3().col[2].normalized()

    def elevation(v):
        return math.degrees(math.asin(max(-1.0, min(1.0, v.z))))

    return b1.capture(rig), {
        "wrist_bend_deg": round(wrist_bend(ctx, "r"), 2), "knuckle_deg": round(knuckle_angle(ctx, frame), 2),
        "axis_off_deg": round(math.degrees(got_axis.angle(a0)), 2),
        "shaft_elevation_deg": round(elevation(got_axis), 1), "pitch_off_deg": round(elevation(got_axis) - elevation(a0), 1),
        "roll_deg": round(roll, 1),
        "swivel_deg": round(val["swivel"], 1), "forearm_twist_deg": round(float(val["twist"]), 1),
        "elbow_bend_deg": round(float(val["bend"]), 1), "body_pen": round(float(val["pen"]), 3),
        "grip_miss_mm": round((socket.translation - Vector(grip_world)).length * 1000, 1),
        "arm_short_mm": round(float(val["short"]) * 1000, 1), "spear": frame}


def arm_led(ctx, pose, upper_dir, fore_dir, axis, swing_max=WRIST_LIMIT, twist_max=100.0):
    """Arm-led right arm: the upper arm and forearm along the given armature-space directions (the elbow
    a hinge between them), then the forearm twist and a wrist swing within swing_max that stand the
    shaft (through the power-grip socket) closest to `axis`. Applies it. Returns (pose, report)."""
    rig = ctx.rig
    b1.apply_pose(ctx, pose)
    rest = arm_rest(rig, "r")
    u, f = np.array(Vector(upper_dir).normalized()), np.array(Vector(fore_dir).normalized())
    hinge = np.cross(u, f)
    r_up = _np_basis(u, hinge) @ rest["up_local_T"]
    r_lo0 = _np_basis(f, hinge) @ rest["lo_local_T"]
    p_rot, _p_t = _socket_np("r")
    pz = p_rot[:, 2]
    step = 0.5
    grid = np.arange(-swing_max, swing_max + 1e-9, step)
    sx, sz = np.meshgrid(grid, grid)
    keep = np.hypot(sx, sz) <= swing_max + 1e-9
    sx, sz = sx[keep], sz[keep]
    ang = np.radians(np.hypot(sx, sz))
    ax = np.stack([sx, np.zeros_like(sx), sz], axis=1)
    ax = np.where(ang[:, None] > 0, ax / np.maximum(np.linalg.norm(ax, axis=1, keepdims=True), 1e-12), [1.0, 0.0, 0.0])
    # Rodrigues: swing matrices D (S, 3, 3) about axes in the hand's X-Z plane
    kx = np.zeros((len(ax), 3, 3))
    kx[:, 0, 1], kx[:, 0, 2], kx[:, 1, 0] = -ax[:, 2], ax[:, 1], ax[:, 2]
    kx[:, 1, 2], kx[:, 2, 0], kx[:, 2, 1] = -ax[:, 0], -ax[:, 1], ax[:, 0]
    d = np.eye(3) + np.sin(ang)[:, None, None] * kx + (1 - np.cos(ang))[:, None, None] * (kx @ kx)
    v = rest["C"] @ d @ pz                                                  # (S, 3) in the forearm frame
    taus = np.radians(np.arange(-twist_max, twist_max + 1e-9, 0.5))
    ct, st = np.cos(taus), np.sin(taus)
    ry_v = np.stack([ct[:, None] * v[None, :, 0] + st[:, None] * v[None, :, 2],
                     np.broadcast_to(v[None, :, 1], (len(taus), len(v))),
                     -st[:, None] * v[None, :, 0] + ct[:, None] * v[None, :, 2]], axis=-1)   # (T, S, 3)
    shaft = ry_v @ r_lo0[0].T if r_lo0.ndim == 3 else ry_v @ r_lo0.T
    inv = rig.matrix_world.inverted()
    target = np.array((inv.to_3x3() @ Vector(axis)).normalized())
    off = np.degrees(np.arccos(np.clip(shaft @ target, -1.0, 1.0)))
    score = off + 0.01 * np.degrees(ang)[None, :]
    i, j = np.unravel_index(int(np.argmin(score)), score.shape)
    tau = taus[i]
    ry = np.array([[math.cos(tau), 0.0, math.sin(tau)], [0.0, 1.0, 0.0], [-math.sin(tau), 0.0, math.cos(tau)]])
    r_lo = r_lo0 @ ry
    val = {"r_up": r_up, "r_lo": r_lo, "hand_rot": r_lo @ rest["C"] @ d[j]}
    apply_arm(ctx, "r", val)
    frame = spear_world(ctx)
    socket = rig.matrix_world @ rig.pose.bones["hand_r"].matrix @ L(PALM)
    return b1.capture(rig), {
        "wrist_bend_deg": round(wrist_bend(ctx, "r"), 2), "knuckle_deg": round(knuckle_angle(ctx, frame), 2),
        "axis_off_deg": round(float(off[i, j]), 2), "forearm_twist_deg": round(math.degrees(tau), 1),
        "elbow_bend_deg": round(math.degrees(math.acos(max(-1.0, min(1.0, float(u @ f))))), 1),
        "grip": socket.translation.copy(), "spear": frame}


MIRROR_X = Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0))


def palm_socket(side):
    """Hand-local shaft socket. Right: grip-wrap's power grip (with DIGITS). Left: the base's placeholder
    socket mirrored across the hand's local YZ plane, since the left hand keeps the base's fist, and the
    base's finger poses are exact mirror images in that convention (left vs mirrored right: 0.0 deg)."""
    return L(PALM) if side == "r" else MIRROR_X @ L(PLACEHOLDER_PALM) @ MIRROR_X


def _wrap(deg):
    return (np.asarray(deg, dtype=float) + 180.0) % 360.0 - 180.0


def shaft_hand(ctx, side, grip_world, pole, rolls=range(-180, 180, 15), swivels=range(-180, 180, 10), refine=True,
               pole_weight=0.15, limit=None):
    """Best arm for holding a shaft at the world frame `grip_world` (+Z along the shaft) with the palm
    socket of `side`, in the rig's current pose (only the shoulder position is used). The hand may turn
    around the shaft (rolls, deg); the elbow swivel and forearm twist are searched (arm_candidates); the
    right hand's wrist is held to the power grip's limit. Nothing is applied. Returns the best candidate
    (cost, roll, swivel, twist, wrist_deg, pen, bend, r_up, r_lo, hand: armature 4x4)."""
    limit = (WRIST_LIMIT - 0.5 if side == "r" else None) if limit is None else limit
    base = np.array(_np(grip_world.to_3x3()))
    point = np.array(grip_world.translation)

    def search(roll_list, swivel_list):
        r = np.radians(np.asarray(roll_list, dtype=float))
        rz = np.zeros((len(r), 3, 3))
        rz[:, 0, 0], rz[:, 0, 1], rz[:, 1, 0], rz[:, 1, 1], rz[:, 2, 2] = np.cos(r), -np.sin(r), np.sin(r), np.cos(r), 1.0
        n, val = shaft_search(ctx, side, point, base @ rz, pole, swivel_list, pole_weight=pole_weight, limit=limit)
        return dict(val, roll=float(np.asarray(roll_list, dtype=float)[n]))

    best = search(rolls, swivels)
    if refine:
        best = search(np.arange(best["roll"] - 10.0, best["roll"] + 10.1, 2.5),
                      _wrap(np.arange(best["swivel"] - 8.0, best["swivel"] + 8.1, 2.0)))
    best["hand"] = Matrix.Translation(Vector(best["wrist"])) @ Matrix(best["hand_rot"].tolist()).to_4x4()
    return best


def place_hand_on_shaft(ctx, pose, side, grip_world, pole, rolls=range(-180, 180, 15), swivels=range(-180, 180, 10),
                        pole_weight=0.15, limit=None):
    """Solve arm `side` so its palm socket holds a shaft at the world frame `grip_world` (+Z along the
    shaft), the hand free to turn around it, the elbow swivel searched for the least wrist bend
    (shaft_hand). Returns (pose, report)."""
    rig = ctx.rig
    b1.apply_pose(ctx, pose)
    best = shaft_hand(ctx, side, grip_world, pole, rolls, swivels, pole_weight=pole_weight, limit=limit)
    apply_arm(ctx, side, best)
    bones = rig.pose.bones
    got = rig.matrix_world @ bones[f"hand_{side}"].matrix @ palm_socket(side)
    miss = (got.translation - grip_world.translation).length
    return b1.capture(rig), {"roll_deg": round(best["roll"], 1), "swivel_deg": round(float(best["swivel"]), 1),
                             "wrist_bend_deg": round(wrist_bend(ctx, side), 1),
                             "forearm_twist_deg": round(float(best["twist"]), 1),
                             "elbow_bend_deg": round(float(best["bend"]), 1),
                             "body_pen": round(float(best["pen"]), 3), "grip_miss_mm": round(miss * 1000, 1)}


# --------------------------------------------------------------------------- the standing carry

# grip-wrap's neutral arm on this base (grip_wrap_solver README, section U), the author-driven look: upper
# arm 14.3 deg out and 7.6 deg forward of hanging, elbow 92 deg, forearm heading 15 deg out and 13.1 deg
# above level; the fist sits about 20 cm higher than the placeholder carry and the spear stands vertical.
CARRY = {"upper_out_deg": 14.3, "upper_fwd_deg": 7.6, "fore_out_deg": 15.0, "fore_up_deg": 13.1}


def unit_dir(fwd=0.0, right=0.0, up=0.0):
    """Armature-space direction from the unit's own forward, right and up components (it faces -Y)."""
    return (FRONT * fwd + RIGHT * right + UP * up).normalized()


def carry_dirs(carry=CARRY):
    o, f = (math.radians(carry[k]) for k in ("upper_out_deg", "upper_fwd_deg"))
    upper = (-UP + math.tan(o) * RIGHT + math.tan(f) * FRONT).normalized()
    o, e = (math.radians(carry[k]) for k in ("fore_out_deg", "fore_up_deg"))
    fore = (math.cos(e) * (math.cos(o) * FRONT + math.sin(o) * RIGHT) + math.sin(e) * UP).normalized()
    return upper, fore


def carry_reference(ctx, pose, carry=CARRY):
    """The standing carry on `pose` (arm_led with `carry`, spear vertical): its grip point and elbow
    direction in spine_03's frame, so a moving body carries them along (carry_target)."""
    upper, fore = carry_dirs(carry)
    _pose, rep = arm_led(ctx, pose, upper, fore, UP)
    pb = ctx.rig.pose.bones
    elbow = ctx.rig.matrix_world.to_3x3() @ (pb["lowerarm_r"].head - (pb["upperarm_r"].head + pb["hand_r"].head) / 2.0)
    chest = ctx.rig.matrix_world @ pb["spine_03"].matrix
    inv = chest.inverted()
    return {"grip_local": inv @ rep["grip"], "pole_local": (inv.to_3x3() @ elbow).normalized(), "report": rep}


def carry_target(ctx, pose, ref):
    """World grip point and elbow direction of the carry on `pose` (spine_03 carries them)."""
    b1.apply_pose(ctx, pose)
    chest = ctx.rig.matrix_world @ ctx.rig.pose.bones["spine_03"].matrix
    return chest @ ref["grip_local"], (chest.to_3x3() @ ref["pole_local"]).normalized()


# --------------------------------------------------------------------------- hand close-ups

# view directions, camera to fist: his right side (he faces -Y, his right is -X), the finger side (his left;
# the camera is clipped 5 mm short of the hand so his body, left arm and shield cannot hide it), the front
CLOSEUP_VIEWS = {"right": ((2.0, 0.0, -0.16), "from his right side"),
                 "finger": ((-2.0, 0.0, -0.16), "from the finger side (clipped)"),
                 "front": ((0.0, 2.0, -0.20), "from the front")}


def hand_vertex_mask(ctx):
    """The arms mesh and its right-hand vertices (heaviest group hand_r or a right finger or thumb bone)."""
    arms = next(o for o in ctx.skinned if o.name == ARMS_MESH)
    names = {g.index: g.name for g in arms.vertex_groups}
    keep = {"hand_r", *DIGITS}
    mask = np.zeros(len(arms.data.vertices), dtype=bool)
    for v in arms.data.vertices:
        if len(v.groups):
            g = max(v.groups, key=lambda e: e.weight)
            mask[v.index] = names.get(g.group, "") in keep
    return arms, mask


def render_hand_closeups(ctx, state, poses, labels, views=("right", "finger"), size=300, ortho=0.36, hook=None,
                         tag="hand", heading=None):
    """Orthographic close-ups of the right fist, one tile per pose and view, each centred on the grip socket
    (`ortho` m across). Returns a custom sheet block (b1_sheet.py)."""
    b1.setup_render(ctx, transparent=True)
    cam = b1.gk.ensure_camera("B2_Hand_Camera")
    cam.data.type = "ORTHO"
    arms, mask = hand_vertex_mask(ctx)
    shield = ctx.props[SHIELD]
    out_dir = WORK / state
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for view in views:
        direction, name = CLOSEUP_VIEWS[view]
        d = Vector(direction).normalized()
        paths = []
        for i, pose in enumerate(poses):
            b1.apply_pose(ctx, pose)
            if hook:
                hook(i)
            socket = ctx.rig.matrix_world @ ctx.rig.pose.bones["hand_r"].matrix @ L(PALM)
            b1.gk.aim_camera(cam, socket.translation, d, ortho)
            hidden = shield.hide_render
            clip = 0.1
            if view == "finger":
                co, _ = b1.ac.world_mesh(arms)
                clip = float(((co[mask] - np.array(cam.location)) @ np.array(d)).min()) - 0.005
                shield.hide_render = True
            cam.data.clip_start, cam.data.clip_end = clip, 100.0
            path = out_dir / f"{tag}_{view}_{i:02d}.png"
            b1.gk.render_png(cam, path, (size, size))
            shield.hide_render = hidden
            paths.append(str(path))
        rows.append({"label": ["right fist", name, f"{ortho * 100:.0f} cm across"], "paths": paths,
                     "labels": list(labels), "scale": 1, "bg": "3q"})
    cam.data.clip_start = 0.1
    return {"heading": heading or f"{state}: right fist on the shaft", "custom_rows": rows}


def write_hands_manifest(state, blocks, title, notes, per_row=8):
    """_work/b2/<state>/hands.json for `py -3 b1_sheet.py <state> b2 hands`."""
    path = WORK / state / "hands.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"state": state, "blocks": blocks, "title": title, "notes": notes,
                                "per_row": per_row}, indent=1), encoding="utf-8")
    return path


def grip_checks(ctx, poses, holding=None):
    """The author's grip checks on every pose whose index is in `holding` (default all): wrist bend from
    straight (flexion and deviation) and knuckle row to shaft angle, worst and per pose (deg)."""
    wrist, knuckle = [], []
    for i, pose in enumerate(poses):
        if holding is not None and i not in holding:
            continue
        b1.apply_pose(ctx, pose)
        wrist.append(round(wrist_bend(ctx, "r"), 2))
        knuckle.append(round(knuckle_angle(ctx, spear_world(ctx)), 2))
    return {"wrist_bend_deg_max": max(wrist), "knuckle_deg_max": max(knuckle), "wrist_bend_deg": wrist,
            "knuckle_deg": knuckle, "frames_checked": len(wrist), "limits_deg": [WRIST_LIMIT, KNUCKLE_LIMIT],
            "pass": max(wrist) <= WRIST_LIMIT and max(knuckle) <= KNUCKLE_LIMIT}


class PhaseObjects:
    """Render hook: per-phase world matrices (given in armature space) and visibility for objects that
    leave their bones (dropped or slung props, tools, soil). restore() puts bone-parented props back
    in the hands and hides the per-phase extras."""

    def __init__(self, ctx, mats, visible=None):
        self.ctx, self.mats, self.visible = ctx, mats, visible or {}
        self.basis = {o: o.matrix_basis.copy() for o in mats}

    def __call__(self, i):
        mw = self.ctx.rig.matrix_world
        for obj, seq in self.mats.items():
            obj.matrix_world = mw @ seq[i]
        for obj, flags in self.visible.items():
            obj.hide_render = not flags[i]
        bpy.context.view_layer.update()

    def restore(self, hide=()):
        for obj, basis in self.basis.items():
            obj.matrix_basis = basis
        for obj in self.visible:
            obj.hide_render = True
        for obj in hide:
            obj.hide_render = True
        bpy.context.view_layer.update()


# --------------------------------------------------------------------------- shield

def strap_world(ctx):
    """World frame of the shield strap socket, carried by the left forearm (+Y shield front, +Z board up)."""
    return ctx.rig.matrix_world @ ctx.rig.pose.bones["lowerarm_l"].matrix @ L(STRAP)


def strap_frame(center_world, front, up):
    y = Vector(front).normalized()
    z = (Vector(up) - y * Vector(up).dot(y)).normalized()
    x = y.cross(z)
    return Matrix.Translation(Vector(center_world)) @ Matrix((x, y, z)).transposed().to_4x4()


def elbow_hinge(rig, side):
    """The elbow's hinge axis in the lowerarm's rest frame: the normal of the rest bend plane (the rest
    pose already bends the elbows about 60 deg). Turning the lowerarm about it bends the elbow as a hinge;
    a positive angle flexes it further."""
    up_b, lo_b = rig.data.bones[f"upperarm_{side}"], rig.data.bones[f"lowerarm_{side}"]
    u, f = up_b.matrix_local.col[1].xyz, lo_b.matrix_local.col[1].xyz
    return (lo_b.matrix_local.to_3x3().inverted() @ u.cross(f).normalized()).normalized(), math.degrees(u.angle(f))


def elbow_state(rig, side, hinge):
    """(off-hinge rotation, hinge angle) of the elbow in degrees: how far the lowerarm's rotation is from a
    pure hinge turn, and the signed turn about the hinge (+ flexes from the rest bend)."""
    q = rig.pose.bones[f"lowerarm_{side}"].rotation_quaternion.normalized()
    v = Vector((q.x, q.y, q.z))
    along = hinge * v.dot(hinge)
    twist = Quaternion((q.w, along.x, along.y, along.z))
    if twist.magnitude < 1e-9:
        return 180.0, 0.0
    twist.normalize()
    off = math.degrees((q @ twist.inverted()).angle)
    angle = math.degrees(2.0 * math.atan2(v.dot(hinge), q.w))
    angle = (angle + 180.0) % 360.0 - 180.0
    return min(off, 360.0 - off), angle


def place_shield(ctx, pose, center_world, front, up, rolls=range(-180, 180, 10)):
    """Solve the left arm so the strapped shield's strap centre sits at center_world with its front face
    along `front` and board up along `up`. The forearm frame follows from the strap socket; the upper
    arm aims at the implied elbow, so where that elbow is off the upper arm's length the shield moves
    by the difference. The upper arm's roll about its own axis is then chosen so the elbow bends as a
    hinge (least off-hinge rotation, flexion within the joint's range). Returns (pose, report)."""
    rig = ctx.rig
    b1.apply_pose(ctx, pose)
    want = strap_frame(center_world, front, up)
    forearm = rig.matrix_world.inverted() @ want @ L(STRAP).inverted()
    up_b, lo_b = rig.pose.bones["upperarm_l"], rig.pose.bones["lowerarm_l"]
    shoulder = up_b.head.copy()
    elbow = forearm.translation.copy()
    length = (lo_b.head - up_b.head).length
    reach = (elbow - shoulder).length
    b1.aim(rig, up_b.name, lo_b.head.copy(), shoulder + (elbow - shoulder).normalized() * length)
    base = up_b.matrix.copy()
    axis = (lo_b.head - up_b.head).normalized()
    hinge, rest_bend = elbow_hinge(rig, "l")
    fore_rot = forearm.to_3x3().normalized().to_4x4()

    def trial(roll):
        spin = Matrix.Translation(shoulder) @ Matrix.Rotation(math.radians(roll), 4, axis) @ Matrix.Translation(-shoulder)
        up_b.matrix = spin @ base
        bpy.context.view_layer.update()
        lo_b.matrix = Matrix.Translation(lo_b.head.copy()) @ fore_rot
        bpy.context.view_layer.update()
        off, angle = elbow_state(rig, "l", hinge)
        bend = rest_bend + angle                     # total elbow bend, 0 = straight
        penalty = max(0.0, -5.0 - bend) + max(0.0, bend - 150.0)
        return off + 10.0 * penalty, off, bend

    best = min(((trial(r), r) for r in rolls), key=lambda t: t[0][0])
    fine = min(((trial(r), r) for r in np.arange(best[1] - 9, best[1] + 10, 1.0)), key=lambda t: t[0][0])
    (_score, off, bend), roll = fine
    trial(roll)
    got = strap_world(ctx)
    return b1.capture(rig), {"elbow_off_mm": round((reach - length) * 1000, 1),
                             "shield_miss_mm": round((got.translation - want.translation).length * 1000, 1),
                             "upperarm_roll_deg": round(float(roll), 1), "elbow_off_hinge_deg": round(off, 1),
                             "elbow_bend_deg": round(bend, 1)}


def shield_pose_frame(ctx):
    """(strap centre, front, up) of the shield in the current pose, world space."""
    frame = strap_world(ctx)
    rot = frame.to_3x3()
    return frame.translation.copy(), rot.col[1].normalized(), rot.col[2].normalized()


# --------------------------------------------------------------------------- props on the ground

def local_verts(obj):
    co = np.empty(len(obj.data.vertices) * 3)
    obj.data.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def lowest(verts, m):
    """Lowest z of an object's local vertices under the (armature-space) matrix m."""
    return float((verts @ np.array(m.to_3x3()).T)[:, 2].min() + m.translation.z)


def settle(verts, m, exact=False):
    """Lift `m` (armature space) so the mesh stays on or above the ground; `exact` also lowers it onto it."""
    gap = b1.CONTACT_Z - lowest(verts, m)
    if gap > 0.0 or exact:
        m = Matrix.Translation((0.0, 0.0, gap)) @ m
    return m


def spear_drop(m_release, direction, n, ease, verts):
    """The spear tips over its butt from m_release until it lies along `direction`, over n phases (ease-in)."""
    rot_r = m_release.to_quaternion()
    axis = rot_r @ Vector((0.0, 0.0, 1.0))
    rot_l = axis.rotation_difference(direction) @ rot_r
    butt_r = m_release.translation.copy()
    butt_l = Vector((butt_r.x, butt_r.y, b1.GROUND_Z))
    frames = []
    for k in range(1, n + 1):
        s = (k / n) ** ease
        m = Matrix.Translation(butt_r.lerp(butt_l, s)) @ rot_r.slerp(rot_l, s).to_matrix().to_4x4()
        frames.append(settle(verts, m, exact=(k == n)))
    return frames


def shield_drop(m_release, top_dir, move, n, ease, verts, slide_off=0.45):
    """The shield leaves the arm and lands flat, face up, its top toward top_dir, its centre moved by `move`
    on the ground, over n phases. It first moves away from the body (out along its face by slide_off, the
    way it slides off the forearm), falls with gravity (height eases in) and turns over late."""
    strap_r = m_release @ L(STRAP_PROP)
    centre = strap_r.translation + move
    landing_strap = strap_frame(centre, Vector((0.0, 0.0, 1.0)), top_dir)
    m_land = settle(verts, landing_strap @ L(STRAP_PROP).inverted(), exact=True)
    rot_r, rot_l = m_release.to_quaternion(), m_land.to_quaternion()
    face = strap_r.to_3x3().col[1]
    away = Vector((face.x, face.y, 0.0)).normalized()
    p0, p2 = m_release.translation, m_land.translation
    p1 = p0 + away * slide_off
    frames = []
    for k in range(1, n + 1):
        u = k / n
        s_xy = 1.0 - (1.0 - u) ** 2                       # moving away from the body at once
        xy = p0 * (1 - s_xy) ** 2 + p1 * (2 * (1 - s_xy) * s_xy) + p2 * s_xy * s_xy
        z = p0.z + (p2.z - p0.z) * u ** ease               # falling
        m = Matrix.Translation((xy.x, xy.y, z)) @ rot_r.slerp(rot_l, u ** 2.5).to_matrix().to_4x4()
        frames.append(settle(verts, m, exact=(k == n)))
    return frames


# --------------------------------------------------------------------------- checks and scale

ARMS_MESH = "Male_Peasant_Arms"
SLEEVE = {"l": "Byzantine_Padded_Sleeve_L", "r": "Byzantine_Padded_Sleeve_R"}
INSIDE_HEAD = ("CC0_Eyes", "CC0_Eyebrows")


def side_mask(obj, side):
    """Vertices whose heaviest vertex group is a bone of `side` (group names ending _l / _r)."""
    names = {g.index: g.name for g in obj.vertex_groups}
    out = np.zeros(len(obj.data.vertices), dtype=bool)
    for v in obj.data.vertices:
        if len(v.groups):
            g = max(v.groups, key=lambda e: e.weight)
            out[v.index] = names.get(g.group, "").endswith(f"_{side}")
    return out


def overlap_count(obj_a, obj_b, mask_b=None):
    """Intersecting triangle pairs in world space; mask_b keeps only obj_b's triangles inside it."""
    ca, ta = b1.ac.world_mesh(obj_a)
    cb, tb = b1.ac.world_mesh(obj_b)
    if mask_b is not None:
        assert len(mask_b) == len(cb), (obj_b.name, len(mask_b), len(cb))
        tb = tb[mask_b[tb].all(axis=1)]
    if len(ta) == 0 or len(tb) == 0:
        return 0
    tree_a = BVHTree.FromPolygons(ca.tolist(), ta.tolist(), all_triangles=True)
    tree_b = BVHTree.FromPolygons(cb.tolist(), tb.tolist(), all_triangles=True)
    return len(tree_a.overlap(tree_b))


def prop_overlaps(ctx, pose, masks=None):
    """Triangle-pair intersections of the spear and shield with the body, per pose. The spear's own hand
    (right arm and sleeve) and the shield's own arm (left) are reported apart: the grip and the strap
    touch them by design. Pass masks from arm_masks(ctx) to avoid recomputing them."""
    masks = masks or arm_masks(ctx)
    b1.apply_pose(ctx, pose)
    spear, shield = ctx.props[SPEAR], ctx.props[SHIELD]
    arms = next(o for o in ctx.skinned if o.name == ARMS_MESH)
    body = [o for o in ctx.skinned if o.name not in (ARMS_MESH, SLEEVE["l"], SLEEVE["r"]) + INSIDE_HEAD]
    body.append(ctx.props[b1.HELMET])
    sleeves = {s: next(o for o in ctx.skinned if o.name == SLEEVE[s]) for s in "lr"}

    def side(prop, s):
        return overlap_count(prop, arms, masks[s]) + overlap_count(prop, sleeves[s])

    parts = {}
    for prop in (spear, shield):
        for o in body:
            n = overlap_count(prop, o)
            if n:
                parts[f"{prop.name[-6:]}|{o.name}"] = n
        s = "r" if prop is shield else "l"
        n = side(prop, s)
        if n:
            parts[f"{prop.name[-6:]}|arm_{s}"] = n
    return {"spear_body": sum(v for k, v in parts.items() if k.startswith(spear.name[-6:])),
            "spear_shield": overlap_count(spear, shield),
            "shield_body": sum(v for k, v in parts.items() if k.startswith(shield.name[-6:])),
            "spear_own_arm": side(spear, "r"), "shield_own_arm": side(shield, "l"), "parts": parts}


def arm_masks(ctx):
    arms = next(o for o in ctx.skinned if o.name == ARMS_MESH)
    return {s: side_mask(arms, s) for s in "lr"}


def prop_report(ctx, poses):
    """Spear butt and shield lowest point above the ground, per pose (mm)."""
    butts, shields = [], []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        butt, _tip = spear_points(ctx)
        butts.append(round((butt.z - b1.GROUND_Z) * 1000, 1))
        co, _ = b1.ac.world_mesh(ctx.props[SHIELD])
        shields.append(round((float(co[:, 2].min()) - b1.GROUND_Z) * 1000, 1))
    return {"spear_butt_mm": [min(butts), max(butts)], "shield_low_mm": [min(shields), max(shields)]}


def game_ppm(ctx, pose):
    """Pixels per metre that put the helmet top NATIVE_HELMET_TOP_PX above the pivot (facing 3).
    Every B2 state calibrates on the approved guard idle (references()["guard_pose"]), so all states
    share one game scale."""
    ctx.turntable.rotation_euler.z = b1.facing_turn(3)
    b1.apply_pose(ctx, pose)
    up = Vector(b1.GAME_DIR).cross(Vector((1.0, 0.0, 0.0)))
    up = up if up.z > 0 else -up
    co, _ = b1.ac.world_mesh(ctx.props[b1.HELMET])
    top = float((co @ np.array(up)).max())
    pivot = float(np.dot(np.array([0.0, 0.0, b1.GROUND_Z]), np.array(up)))
    ctx.turntable.rotation_euler.z = 0.0
    bpy.context.view_layer.update()
    return NATIVE_HELMET_TOP_PX / (top - pivot)


def approved_poses(ctx, action_name, frames):
    """Poses of an approved (migrated) action of the base at the given frames."""
    return b1.sample(ctx, bpy.data.actions[action_name], frames)


def render_compare(ctx, state, approved, approved_labels, new, new_labels, ppm, title, hook=None):
    """Approved-vs-new strip: both sets rendered on one shared canvas per game facing (1 and 3), so
    they compare pixel for pixel. `hook(i)` runs after pose i (approved first, then new). Returns a
    custom sheet block."""
    poses = list(approved) + list(new)
    labels = list(approved_labels) + list(new_labels)
    k = len(approved)
    spear = ctx.props[SPEAR]
    look = getattr(ctx, "placeholder", None)

    def both(i):
        """Approved poses show the approved (placeholder) fist and spear placement; new ones the power grip
        (the builder's hook may then move the spear, e.g. dropped or planted)."""
        if look and i >= k:
            spear.matrix_basis = ctx.power_basis
            bpy.context.view_layer.update()
        if hook:
            hook(i)
        if look and i < k:
            for n, q in look["fingers"].items():
                ctx.rig.pose.bones[n].rotation_quaternion = q
            spear.matrix_basis = look["spear_basis"]
            bpy.context.view_layer.update()

    m = b1.render_views(ctx, state, poses, labels, views=("g1", "g3"), tag="compare", ppm={"g1": ppm, "g3": ppm},
                        hook=both)
    if look:
        spear.matrix_basis = ctx.power_basis
        bpy.context.view_layer.update()
    rows = []
    for view, facing in (("g1", "facing 1 (right)"), ("g3", "facing 3 (front)")):
        v = m["views"][view]
        rows.append({"label": ["approved", facing, f"{ppm:.1f} px/m, 3x"], "paths": v["paths"][:k],
                     "labels": labels[:k], "scale": 3, "bg": "game", "pivot": v["pivot_px"]})
        rows.append({"label": ["new (B2)", facing, f"{ppm:.1f} px/m, 3x"], "paths": v["paths"][k:],
                     "labels": labels[k:], "scale": 3, "bg": "game", "pivot": v["pivot_px"]})
    return {"heading": title, "custom_rows": rows}


def save_state(state, actions, meta):
    """b1.save_state, plus the right hand's static grip: the grip file's digit pose, to be keyed unchanged in
    every frame of every action (the palm socket is valid only with exactly this finger pose)."""
    path = b1.save_state(state, actions, meta)
    body = json.loads(path.read_text(encoding="utf-8"))
    body["finger_policy"] = ("right hand: grip-wrap's power grip, digit_pose_wxyz keyed unchanged in every frame; "
                             "left hand: not keyed (anatomy_map protection)")
    body["grip_file"] = GRIP_FILE.relative_to(b1.ART.parent).as_posix()
    body["digit_pose_wxyz"] = {n: [round(v, 9) for v in q] for n, q in DIGITS.items()}
    path.write_text(json.dumps(body, indent=1), encoding="utf-8")
    return path
