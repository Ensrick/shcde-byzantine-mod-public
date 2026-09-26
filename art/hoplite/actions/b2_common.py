"""Stage B2 helpers: the equipped Hoplite on the uniform-scale base (headless Blender 4.4).

Builds on b1_common. The base is art/shared_humanoid/candidates/uniform_scale/
Byzantine_Spearman_UniformScale_CANDIDATE.blend: rest pose = the approved standing pose, every scale 1,
spear, shield and helmet bone-parented at their sockets (attachment_frames_uniform.json,
gear_frames_uniform.json), fingers holding the approved grip and never keyed.

Weapon-led arms (playbook 5.4): a state authors the SPEAR's world frame (grip point on the shaft and
shaft direction); place_spear() turns it into the hand_r frame through the palm socket and solves the
right arm. The shaft is round, so its roll is free: the roll that keeps the wrist nearest its rest
relation to the forearm wins. Swapping in grip-wrap's re-solved palm socket only changes PALM below;
the authored spear paths stay as they are. place_shield() does the same for the left forearm, whose
frame carries the strapped shield.
"""

import json
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

import b1_common as b1

UNIFORM = b1.ART / "shared_humanoid" / "candidates" / "uniform_scale"
BASE = UNIFORM / "Byzantine_Spearman_UniformScale_CANDIDATE.blend"
ATTACH = json.loads((UNIFORM / "attachment_frames_uniform.json").read_text(encoding="utf-8"))
GEAR = json.loads((UNIFORM / "gear_frames_uniform.json").read_text(encoding="utf-8"))
PALM = ATTACH["body_sockets"]["right_palm_shaft_grip"]          # on hand_r
GRIP = ATTACH["prop_sockets"]["spear_main_grip"]                # spear object space, +Z to the tip
STRAP = GEAR["body_sockets"]["left_forearm_shield_strap"]       # on lowerarm_l
STRAP_PROP = GEAR["prop_sockets"]["shield_strap_center"]        # shield object space, +Y front, +Z up
SPEAR = ATTACH["prop_sockets"]["spear_main_grip"]["object"]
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

def attach_spear_to_palm(ctx):
    """Move the spear onto the palm socket (the lead's instruction until grip-wrap's grip lands).
    The base still holds it at the approved placement, 62 mm off (the manifest's visual calibration
    delta), where the shaft passes through the wrist. Call with the rig at its rest (standing) pose."""
    rig, spear = ctx.rig, ctx.props[SPEAR]
    ctx.detach()
    for pb in rig.pose.bones:
        pb.rotation_quaternion, pb.location = Quaternion(), Vector()
    bpy.context.view_layer.update()
    before = spear.matrix_world.translation.copy()
    target = rig.matrix_world @ rig.pose.bones["hand_r"].matrix @ L(PALM)
    spear.matrix_world = target @ L(GRIP).inverted()
    bpy.context.view_layer.update()
    return round((spear.matrix_world.translation - before).length * 1000, 1)


def spear_world(ctx):
    """The spear's world frame through the palm socket (object origin at the butt, +Z to the tip)."""
    return ctx.rig.matrix_world @ ctx.rig.pose.bones["hand_r"].matrix @ L(PALM) @ L(GRIP).inverted()


def spear_points(ctx, frame=None):
    frame = frame or spear_world(ctx)
    length = ctx.props[SPEAR].dimensions.z
    return frame @ Vector((0.0, 0.0, 0.0)), frame @ Vector((0.0, 0.0, length))   # butt, tip


def spear_frame(grip_world, axis, roll_ref, roll_deg=0.0):
    """Spear world matrix with its grip socket at grip_world and +Z along `axis`; the roll starts from
    the reference rotation `roll_ref` (turned minimally onto the axis) and adds roll_deg about it."""
    axis = Vector(axis).normalized()
    base = roll_ref.to_quaternion() if isinstance(roll_ref, Matrix) else roll_ref
    turn = (base @ UP).rotation_difference(axis)
    rot = Quaternion(axis, math.radians(roll_deg)) @ turn @ base
    grip_local = L(GRIP)
    frame = Matrix.Translation(Vector(grip_world)) @ rot.to_matrix().to_4x4() @ grip_local.inverted()
    return frame


def wrist_bend(ctx, side="r"):
    """Rotation of the hand against its forearm, relative to the rest pose (deg)."""
    rig = ctx.rig
    lo, ha = rig.pose.bones[f"lowerarm_{side}"], rig.pose.bones[f"hand_{side}"]
    now = lo.matrix.to_quaternion().inverted() @ ha.matrix.to_quaternion()
    rest = lo.bone.matrix_local.to_quaternion().inverted() @ ha.bone.matrix_local.to_quaternion()
    d = math.degrees(rest.rotation_difference(now).angle)
    return min(d, 360.0 - d)


def place_spear(ctx, pose, grip_world, axis, roll_ref, rolls=range(-180, 180, 15), elbow_hint=None):
    """Solve the right arm so the spear's grip sits at grip_world with its shaft along `axis`.
    Tries every roll in `rolls` and keeps the one with the least wrist bend. Returns (pose, report)."""
    best = None
    hinge, rest_bend = elbow_hinge(ctx.rig, "r")
    for roll in rolls:
        frame = spear_frame(grip_world, axis, roll_ref, roll)
        b1.apply_pose(ctx, pose)
        hand = ctx.rig.matrix_world.inverted() @ frame @ L(GRIP) @ L(PALM).inverted()
        wrist = ctx.rig.matrix_world @ hand.translation
        short = b1.solve_limb(ctx, b1.ARMS["r"], wrist, hand.to_quaternion(), elbow_hint)
        bend = wrist_bend(ctx, "r")
        got = spear_world(ctx)
        miss = (got.translation - frame.translation).length
        score = bend + 2000.0 * miss
        if best is None or score < best[0]:
            off, angle = elbow_state(ctx.rig, "r", hinge)
            best = (score, roll, bend, miss, short, off, rest_bend + angle, b1.capture(ctx.rig))
    _score, roll, bend, miss, short, off, elbow, out = best
    return out, {"roll_deg": roll, "wrist_bend_deg": round(bend, 1), "spear_miss_mm": round(miss * 1000, 1),
                 "arm_short_mm": round(short * 1000, 1), "elbow_off_hinge_deg": round(off, 1),
                 "elbow_bend_deg": round(elbow, 1)}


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


def arm_rest(rig, side):
    """Rest data for solve_arm: bone lengths, each bone's local frame of (bone axis, elbow hinge), the
    hand's rest rotation relative to the forearm."""
    bones = rig.data.bones
    up, lo, ha = (bones[f"{n}_{side}"] for n in ("upperarm", "lowerarm", "hand"))
    r_up, r_lo, r_ha = (b.matrix_local.to_3x3().normalized() for b in (up, lo, ha))
    hinge = r_up.col[1].cross(r_lo.col[1]).normalized()
    y = Vector((0.0, 1.0, 0.0))
    return {"a": (lo.head_local - up.head_local).length, "b": (ha.head_local - lo.head_local).length,
            "up_local": _basis(y, r_up.inverted() @ hinge), "lo_local": _basis(y, r_lo.inverted() @ hinge),
            "lo_to_hand": (r_lo.inverted() @ r_ha).to_quaternion(),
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


def solve_arm(rest, shoulder, wrist, hand_rot, pole, torso, swivels, twist_max=100.0, pole_weight=0.15):
    """Analytic two-bone arm in armature space: the upper arm and forearm meet at a hinge elbow (the rest
    bend plane's normal), the forearm may twist about its own axis (pronation, up to twist_max), the wrist
    takes what is left. The elbow swivels about the shoulder-wrist line; swivel 0 points it toward `pole`.
    For each swivel the forearm twist that leaves the least wrist rotation is exact. Returns the best
    candidate: cost = wrist deg + 0.15 per deg of swivel + twist over 70 deg + 300 x body penetration
    + 1000 per metre the wrist target is out of reach."""
    a, b = rest["a"], rest["b"]
    d_vec = wrist - shoulder
    short = max(0.0, d_vec.length - (a + b - 1e-4))
    d = min(max(d_vec.length, abs(a - b) + 1e-4), a + b - 1e-4)
    u = d_vec.normalized()
    along = (a * a - b * b + d * d) / (2.0 * d)
    r = math.sqrt(max(0.0, a * a - along * along))
    n1 = pole - u * pole.dot(u)
    if n1.length < 1e-6:
        n1 = u.orthogonal()
    n1.normalize()
    n2 = u.cross(n1)
    q_l_inv = rest["lo_to_hand"].inverted()
    best = None
    for sw in swivels:
        s = math.radians(sw)
        e = n1 * math.cos(s) + n2 * math.sin(s)
        elbow = shoulder + u * along + e * r
        reach = shoulder + u * d
        hinge = e.cross(u)
        r_up = _basis(elbow - shoulder, hinge) @ rest["up_local"].transposed()
        r_lo0 = _basis(reach - elbow, hinge) @ rest["lo_local"].transposed()
        qn = r_lo0.to_quaternion().inverted() @ hand_rot @ q_l_inv
        twist = math.degrees(2.0 * math.atan2(qn.y, qn.w))
        twist = (twist + 180.0) % 360.0 - 180.0
        twist = max(-twist_max, min(twist_max, twist))
        t2 = math.radians(twist) / 2.0
        w = abs(math.cos(t2) * qn.w + math.sin(t2) * qn.y)
        wrist_deg = math.degrees(2.0 * math.acos(min(1.0, w)))
        pen = body_clearance(torso, [elbow, (shoulder + elbow) / 2, (elbow + reach) / 2, reach])
        cost = wrist_deg + pole_weight * abs(sw) + max(0.0, abs(twist) - 70.0) + 300.0 * pen + 1000.0 * short
        if best is None or cost < best["cost"]:
            best = {"cost": cost, "swivel": sw, "twist": twist, "wrist_deg": wrist_deg, "pen": pen,
                    "r_up": r_up, "r_lo": r_lo0 @ Matrix.Rotation(math.radians(twist), 3, "Y"), "short": short}
    return best


def place_spear_ik(ctx, pose, grip_world, axis, roll_ref, pole, rolls=range(-180, 180, 15),
                   swivels=range(-180, 180, 10)):
    """Weapon-led right arm for poses far from the rest (melee, celebrate): the spear's grip at grip_world,
    shaft along `axis`, with the free shaft roll and the elbow swivel searched for the least wrist bend
    (solve_arm), the elbow preferring the world direction `pole`. Refines around the best, applies it.
    Returns (pose, report)."""
    rig = ctx.rig
    b1.apply_pose(ctx, pose)
    rest = arm_rest(rig, "r")
    inv = rig.matrix_world.inverted()
    shoulder = rig.pose.bones["upperarm_r"].head.copy()
    torso = torso_frame(ctx)
    pole_a = (inv.to_3x3() @ Vector(pole)).normalized()

    def search(roll_list, swivel_list):
        found = None
        for roll in roll_list:
            hand = inv @ spear_frame(grip_world, axis, roll_ref, roll) @ L(GRIP) @ L(PALM).inverted()
            c = solve_arm(rest, shoulder, hand.translation, hand.to_quaternion(), pole_a, torso, swivel_list)
            if found is None or c["cost"] < found["cost"]:
                found = dict(c, roll=float(roll), hand=hand)
        return found

    best = search(rolls, swivels)
    best = search(np.arange(best["roll"] - 10.0, best["roll"] + 10.1, 2.5),
                  np.arange(best["swivel"] - 8.0, best["swivel"] + 8.1, 2.0))
    bones = rig.pose.bones
    bones["upperarm_r"].matrix = Matrix.Translation(shoulder) @ best["r_up"].to_4x4()
    bpy.context.view_layer.update()
    bones["lowerarm_r"].matrix = Matrix.Translation(bones["lowerarm_r"].head.copy()) @ best["r_lo"].to_4x4()
    bpy.context.view_layer.update()
    bones["hand_r"].matrix = (Matrix.Translation(bones["hand_r"].head.copy())
                              @ best["hand"].to_quaternion().to_matrix().to_4x4())
    bpy.context.view_layer.update()
    target = spear_frame(grip_world, axis, roll_ref, best["roll"])
    miss = (spear_world(ctx).translation - target.translation).length
    elbow = math.degrees((bones["lowerarm_r"].head - bones["upperarm_r"].head).angle(
        bones["hand_r"].head - bones["lowerarm_r"].head))
    return b1.capture(rig), {"roll_deg": round(best["roll"], 1), "swivel_deg": round(float(best["swivel"]), 1),
                             "wrist_bend_deg": round(wrist_bend(ctx, "r"), 1),
                             "forearm_twist_deg": round(best["twist"], 1), "elbow_bend_deg": round(elbow, 1),
                             "body_pen": round(best["pen"], 3), "spear_miss_mm": round(miss * 1000, 1),
                             "arm_short_mm": round(best["short"] * 1000, 1)}


MIRROR_X = Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0))


def palm_socket(side):
    """Hand-local shaft socket. The left one mirrors the right across the hand's local YZ plane: the base's
    finger poses are exact mirror images in that convention (left vs mirrored right: 0.0 deg)."""
    return L(PALM) if side == "r" else MIRROR_X @ L(PALM) @ MIRROR_X


def shaft_hand(ctx, side, grip_world, pole, rolls=range(-180, 180, 15), swivels=range(-180, 180, 10), refine=True,
               pole_weight=0.15):
    """Best arm solve for holding a shaft at the world frame `grip_world` (+Z along the shaft) with the
    palm socket of `side`, in the rig's current pose (only the shoulder position is used). The hand may
    turn around the shaft (rolls, deg); the elbow swivel is searched (solve_arm). Nothing is applied."""
    rig = ctx.rig
    rest = arm_rest(rig, side)
    inv = rig.matrix_world.inverted()
    shoulder = rig.pose.bones[f"upperarm_{side}"].head.copy()
    torso = torso_frame(ctx)
    pole_a = (inv.to_3x3() @ Vector(pole)).normalized()
    palm_inv = palm_socket(side).inverted()

    def search(roll_list, swivel_list):
        found = None
        for roll in roll_list:
            hand = inv @ grip_world @ Matrix.Rotation(math.radians(roll), 4, "Z") @ palm_inv
            c = solve_arm(rest, shoulder, hand.translation, hand.to_quaternion(), pole_a, torso, swivel_list,
                          pole_weight=pole_weight)
            if found is None or c["cost"] < found["cost"]:
                found = dict(c, roll=float(roll), hand=hand)
        return found

    best = search(rolls, swivels)
    if refine:
        best = search(np.arange(best["roll"] - 10.0, best["roll"] + 10.1, 2.5),
                      np.arange(best["swivel"] - 8.0, best["swivel"] + 8.1, 2.0))
    return best


def place_hand_on_shaft(ctx, pose, side, grip_world, pole, rolls=range(-180, 180, 15), swivels=range(-180, 180, 10),
                        pole_weight=0.15):
    """Solve arm `side` so its palm socket holds a shaft at the world frame `grip_world` (+Z along the
    shaft), the hand free to turn around it, the elbow swivel searched for the least wrist bend
    (shaft_hand). Returns (pose, report)."""
    rig = ctx.rig
    b1.apply_pose(ctx, pose)
    shoulder = rig.pose.bones[f"upperarm_{side}"].head.copy()
    best = shaft_hand(ctx, side, grip_world, pole, rolls, swivels, pole_weight=pole_weight)
    bones = rig.pose.bones
    bones[f"upperarm_{side}"].matrix = Matrix.Translation(shoulder) @ best["r_up"].to_4x4()
    bpy.context.view_layer.update()
    lo = bones[f"lowerarm_{side}"]
    lo.matrix = Matrix.Translation(lo.head.copy()) @ best["r_lo"].to_4x4()
    bpy.context.view_layer.update()
    ha = bones[f"hand_{side}"]
    ha.matrix = Matrix.Translation(ha.head.copy()) @ best["hand"].to_quaternion().to_matrix().to_4x4()
    bpy.context.view_layer.update()
    got = rig.matrix_world @ ha.matrix @ palm_socket(side)
    miss = (got.translation - grip_world.translation).length
    elbow = math.degrees((lo.head - bones[f"upperarm_{side}"].head).angle(ha.head - lo.head))
    return b1.capture(rig), {"roll_deg": round(best["roll"], 1), "swivel_deg": round(float(best["swivel"]), 1),
                             "wrist_bend_deg": round(wrist_bend(ctx, side), 1),
                             "forearm_twist_deg": round(best["twist"], 1), "elbow_bend_deg": round(elbow, 1),
                             "body_pen": round(best["pen"], 3), "grip_miss_mm": round(miss * 1000, 1)}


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
    m = b1.render_views(ctx, state, poses, labels, views=("g1", "g3"), tag="compare", ppm={"g1": ppm, "g3": ppm},
                        hook=hook)
    k = len(approved)
    rows = []
    for view, facing in (("g1", "facing 1 (right)"), ("g3", "facing 3 (front)")):
        v = m["views"][view]
        rows.append({"label": ["approved", facing, f"{ppm:.1f} px/m, 3x"], "paths": v["paths"][:k],
                     "labels": labels[:k], "scale": 3, "bg": "game", "pivot": v["pivot_px"]})
        rows.append({"label": ["new (B2)", facing, f"{ppm:.1f} px/m, 3x"], "paths": v["paths"][k:],
                     "labels": labels[k:], "scale": 3, "bg": "game", "pivot": v["pivot_px"]})
    return {"heading": title, "custom_rows": rows}


def save_state(state, actions, meta):
    return b1.save_state(state, actions, meta)
