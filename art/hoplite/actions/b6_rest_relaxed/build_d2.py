"""Hoplite B6 relaxed rest, candidate D2: the author's reference (2026-09-29, a Late Roman figurine): "shield on
the ground hand resting on the top of the rim", and "the left arm is staying curled like he did to wear the
shield".

What D2 is, and how it differs from D (build.py):
  - the shield stands on the ground IN FRONT of his left leg, a little left of centre, its face forward and a
    little out, leaning back so its top rim sits at belt height just ahead of him; its placement is searched
    over lean, turn and offset, every placement that meets the body thrown out, the closest kept;
  - from the moment it leaves the forearm it is a free object: no strap, no socket; the only contact is the
    left hand, OPEN, resting palm down on the top of the rim with the fingers draped over the front edge
    (a relaxed-hand finger pose built on the rig's own curl axes, blended from the carry fist over the move);
  - the left arm is solved from the rest bones about a prescribed hand: the upper arm hangs close to the
    torso, the elbow behind and a little outside the shoulder, the forearm to the rim; the rest profile is
    the swivel and forearm twist that give the least upper-arm twist inside an elbow band with the wrist
    inside WRIST_LIMIT_DEG;
  - the stance: phase 1 the alert pose, the rear (right) foot takes the one lifted step (STEP_PLAN) to close
    up with the left, weight even; the pelvis eases to the middle of the new stance;
  - the move (phases 2-11): the board slides down off the arm, swinging out and forward round the leg (the
    least swing that keeps it off the torso, legs and head, searched) and turning toward its rest, and stands
    on the ground from SHIELD_DOWN_BY; the hand lets go of the grip and rides BEHIND the board's back face at
    its own height while the board slides down past it, and once the rim has sunk to the hand, lifts, comes
    forward over the rim and settles onto it, the fingers opening over that last part; the arm is solved to
    that hand phase by phase (the elbow swivel and forearm twist eased from the carry to the rest, the hand's
    relation to the forearm eased from the rig's cocked carry to straight); the spear arm, torso and head are C's.
Every chain is solved from the rest bones as in round 3, and the same gates are recorded.

  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b6_rest_relaxed/build_d2.py
Writes D2/rest.json (action Hoplite_B6_Rest_Relaxed_D2_Phases; the shield's per-phase matrices and the left
hand's per-phase finger pose in meta) and D2/checks.json.
"""

import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ACTIONS = HERE.parent
sys.path.insert(0, str(ACTIONS))
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b3_common as b3  # noqa: E402
import b4_rest_shield as b4  # noqa: E402
import build as d  # noqa: E402  (round 3's legs, step, gates and arm frames)

OPTION = "D2"
NAME = f"Hoplite_B6_Rest_Relaxed_{OPTION}_Phases"
PHASES, SETTLE = d.PHASES, d.SETTLE
STANCE = {"right_ankle": (0.07, -0.02), "heading_deg": 14.0, "pelvis_shift": (0.10, -0.05),
          "line": "feet close together, the left foot a little ahead (7 cm), heels about 13 cm apart, weight even"}
# the grounded shield: its top rim at belt height, ahead of the belly, in front of the left leg; searched
SHIELD_SEARCH = {"lean_deg": (12.0, 16.0, 20.0, 24.0, 28.0), "turn_left_deg": (5.0, 15.0, 25.0),
                 "top_ahead_of_belly_m": (0.03, 0.06, 0.09, 0.12), "top_x_m": (0.10, 0.15, 0.20)}
SHIELD_CLEAR_MM = 4.0            # the board may lean this close to the body, never into it
# the open hand on the rim: the wrist above and a little behind the rim's top point, the palm down, the
# fingers over the front edge; the curl of each finger joint about the rig's own curl axis, scaled by a scan
HAND_ABOVE_RIM_M = (0.015, 0.025, 0.035, 0.045, 0.055, 0.065)
HAND_BACK_OF_TOP_M = (-0.03, -0.02, -0.01, 0.0, 0.01, 0.02)
CURL_DEG = {"01": 28.0, "02": 48.0, "03": 22.0}
THUMB_DEG = {"01": ("Z", 12.0), "02": ("X", -18.0), "03": ("X", -12.0)}
CURL_SCALES = (0.7, 1.0)
HAND_CLEAR_MM = 2.0              # the hand may touch the rim, never enter it; the forearm and its sleeve must stay clear of the board
WRIST_LIMIT_DEG = 15.0
HAND_TILT_DEG = 30.0             # the hand's line over the rim edge, down from the board's face direction
ELBOW_BAND_MM = (15.0, 60.0)     # outside the shoulder
POLE = Vector((0.25, 0.8, -0.55)).normalized()
# the board's way down: it stands on the ground from this phase; on the way it swings out (his left) and forward
# by a bulge searched for the least that keeps it off the torso, legs and head at every phase
SHIELD_DOWN_BY = 8
BULGE_SEARCH = {"out_m": (0.03, 0.06, 0.12, 0.18), "fwd_m": (0.04, 0.06, 0.08, 0.10, 0.16)}
# the hand's lane in the board's own (strap) frame: behind the back face by behind_m while the board slides
# past, then, from the phase the rim has sunk to within OVER_MARGIN_M of the wrist, lifted lift_m over the
# rim and settled onto it; searched for the least that keeps the hand out of the board
LANE_SEARCH = {"behind_m": (0.04, 0.055, 0.07), "lift_m": (0.05, 0.065, 0.08, 0.10)}
LANE_CLEAR_MM = 5.0              # the moving hand keeps this much air from the board
OVER_MARGIN_M = 0.03
OVER_LEAD = 0.7                  # the hand is over the rim by this share of the over-move; the lift peaks at half of it
FINGERS_L = sorted(n for n in b1.FINGERS if n.endswith("_l"))


def ease(t):
    return d.ease(t)


def r3(v):
    return d.r3(v)


# --------------------------------------------------------------------------- the open hand

def curl_quaternion(bone, scale):
    """The relaxed drape of one finger joint about the rig's own curl axis (probe of 2026-09-29: index to pinky
    curl about local -X, the thumb's base about local +Z, its other joints about -X)."""
    joint = bone.split("_")[1]
    if bone.startswith("thumb"):
        axis, deg = THUMB_DEG[joint]
    else:
        axis, deg = "X", -CURL_DEG[joint]
    v = {"X": (1.0, 0.0, 0.0), "Y": (0.0, 1.0, 0.0), "Z": (0.0, 0.0, 1.0)}[axis]
    return Quaternion(Vector(v), math.radians(deg * scale))


def open_hand(scale):
    return {n: (curl_quaternion(n, scale) if n.split("_")[1] in ("01", "02", "03") else Quaternion()) for n in FINGERS_L}


def set_left_fingers(ctx, pose_by_bone):
    for n in FINGERS_L:
        ctx.finger_pose[n] = pose_by_bone[n].copy()


HAND_LOCAL = {}                                  # the hand's own frame, measured on the carry fist: see measure_hand_frame


def measure_hand_frame(ctx, pose):
    """The wrist-to-middle-knuckle line and the palm's direction (the fist's folded middle finger) in the hand
    bone's frame. This rig's hand bone does not point down the hand (its axis sits 114 deg off the forearm
    with the wrist straight), so the hand's orientation is built from these two lines, never from the bone axis."""
    b1.apply_pose(ctx, pose)
    pb = ctx.rig.pose.bones
    inv = pb["hand_l"].matrix.to_3x3().normalized().inverted()
    HAND_LOCAL["long"] = (inv @ (pb["middle_01_l"].head - pb["hand_l"].head)).normalized()
    HAND_LOCAL["palm"] = (inv @ (pb["middle_01_l"].tail - pb["middle_01_l"].head)).normalized()


def hand_rot_from(ctx, long_axis, palm_normal):
    """Hand rotation (armature 3x3) whose wrist-to-knuckle line points along long_axis and whose palm faces
    palm_normal (both made square to each other)."""
    return b2._basis(long_axis, palm_normal) @ b2._basis(HAND_LOCAL["long"], HAND_LOCAL["palm"]).transposed()


# --------------------------------------------------------------------------- the grounded shield

def belly_front(ctx, pose):
    """The tunic's front at belt height in front of the left hip (armature y, more negative = further ahead)."""
    b1.apply_pose(ctx, pose)
    ys = []
    for obj in ctx.skinned:
        if obj.name in (b2.ARMS_MESH, b2.SLEEVE["l"], b2.SLEEVE["r"]) + b2.INSIDE_HEAD:
            continue
        co, _ = b1.ac.world_mesh(obj)
        pts = (np.c_[co, np.ones(len(co))] @ np.array(ctx.rig.matrix_world.inverted(), dtype=float).T)[:, :3]
        keep = (np.abs(pts[:, 0] - 0.12) < 0.10) & (np.abs(pts[:, 2] - ctx.belt_z) < 0.06)
        if keep.any():
            ys.append(float(pts[keep, 1].min()))
    return min(ys)


def shield_matrix(ctx, top_xy, lean_deg, turn_deg):
    """World matrix of the grounded shield: face turned turn_deg to his left, leaning back lean_deg (top
    toward him), standing on its lowest point with its top rim's point at top_xy on the ground plane."""
    shield = ctx.props[b2.SHIELD]
    verts = b2.local_verts(shield)
    turn, lean = math.radians(turn_deg), math.radians(lean_deg)
    up = Vector((0.0, math.sin(lean), math.cos(lean)))                    # top toward +y: back, toward him
    front = (b2.FRONT * math.cos(turn) - b2.RIGHT * math.sin(turn)).normalized()
    front = (front - up * front.dot(up)).normalized()
    m = b2.strap_frame(Vector((0.0, 0.0, 0.5)), front, up) @ b2.L(b2.STRAP_PROP).inverted()
    world = verts @ np.array(m.to_3x3()).T + np.array(m.translation)
    top = Vector(world[int(world[:, 2].argmax())])
    low_z = float(world[:, 2].min())
    shift = Vector((top_xy[0] - top.x, top_xy[1] - top.y, b1.CONTACT_Z - low_z))
    return Matrix.Translation(shift) @ m


def shield_top(ctx, m):
    return d.rim_top(ctx, m)


def shield_clearance(ctx, m, body):
    """Crossings with the body and the board's nearest distance to it (mm), the shield at world matrix m."""
    shield = ctx.props[b2.SHIELD]
    basis = shield.matrix_basis.copy()
    try:
        shield.matrix_world = m
        bpy.context.view_layer.update()
        pairs = sum(b2.overlap_count(shield, o) for o in body)
        co_s, tri_s = b1.ac.world_mesh(shield)
        tree = BVHTree.FromPolygons(co_s.tolist(), tri_s.tolist(), all_triangles=True)
        nearest = math.inf
        for o in body:
            co, _ = b1.ac.world_mesh(o)
            for j in range(0, len(co), 3):
                hit = tree.find_nearest(Vector(co[j]))
                if hit[3] is not None:
                    nearest = min(nearest, hit[3])
    finally:
        shield.matrix_basis = basis
        bpy.context.view_layer.update()
    return pairs, round(nearest * 1000, 1)


def search_shield(ctx, pose_rest):
    """Every placement of SHIELD_SEARCH against the body at rest: those meeting it are out; of the rest, the
    one leaning closest to him (its nearest point to the body the smallest, but over SHIELD_CLEAR_MM)."""
    body = d.body_objects(ctx)
    b1.apply_pose(ctx, pose_rest)
    belly = belly_front(ctx, pose_rest)
    rows = []
    for lean in SHIELD_SEARCH["lean_deg"]:
        for turn in SHIELD_SEARCH["turn_left_deg"]:
            for ahead in SHIELD_SEARCH["top_ahead_of_belly_m"]:
                for x in SHIELD_SEARCH["top_x_m"]:
                    b1.apply_pose(ctx, pose_rest)
                    m = shield_matrix(ctx, (x, belly - ahead), lean, turn)
                    pairs, nearest = shield_clearance(ctx, m, body)
                    top = shield_top(ctx, m)
                    rows.append({"lean_deg": lean, "turn_left_deg": turn, "top_ahead_of_belly_m": ahead, "top_x_m": x,
                                 "body_pairs": pairs, "nearest_mm": nearest, "top": r3(top), "top_z_m": round(top.z, 3)})
    ok = [r for r in rows if r["body_pairs"] == 0 and r["nearest_mm"] >= SHIELD_CLEAR_MM]
    assert ok, "no shield placement stands clear of the body"
    best = min(ok, key=lambda r: (r["nearest_mm"], r["top_ahead_of_belly_m"], r["lean_deg"]))
    return best, rows, belly


# --------------------------------------------------------------------------- the arm on the rim

def anatomical_wrist_deg(ctx):
    """The hand's line (wrist to middle knuckle) against the forearm's (elbow to wrist): 0 is straight. This
    rig's left hand sits 118 deg off in its own rest skeleton (the right hand 5), so this is the measure
    that matters for the left wrist, not the rotation from the rest relation."""
    pb = ctx.rig.pose.bones
    fore = (pb["hand_l"].head - pb["lowerarm_l"].head).normalized()
    knuckle = (pb["middle_01_l"].head - pb["hand_l"].head).normalized()
    return round(math.degrees(fore.angle(knuckle)), 1)


def arm_geometry(ctx, pose, W_target, swivel_deg):
    """Shoulder, the wrist clamped to reach, and the elbow at swivel_deg about the pole (armature space)."""
    rig = ctx.rig
    rest = b2.arm_rest(rig, "l")
    a, b = rest["a"], rest["b"]
    b1.apply_pose(ctx, pose)
    S = rig.pose.bones["upperarm_l"].head.copy()
    reach = W_target - S
    dist = min(max(reach.length, abs(a - b) + 1e-4), a + b - 0.002)
    u = reach.normalized()
    W = S + u * dist
    along = (a * a + dist * dist - b * b) / (2.0 * dist)
    out = math.sqrt(max(0.0, a * a - along * along))
    pole = (rig.matrix_world.inverted().to_3x3() @ POLE).normalized()
    n1 = (pole - u * u.dot(pole)).normalized()
    n2 = u.cross(n1)
    s = math.radians(swivel_deg)
    E = S + u * along + (n1 * math.cos(s) + n2 * math.sin(s)) * out
    return S, E, W


def swivel_of(ctx, S, E, W):
    """The elbow's swivel about the shoulder-wrist line in arm_geometry's convention (deg)."""
    u = (W - S).normalized()
    pole = (ctx.rig.matrix_world.inverted().to_3x3() @ POLE).normalized()
    n1 = (pole - u * u.dot(pole)).normalized()
    n2 = u.cross(n1)
    e = (E - S) - u * (E - S).dot(u)
    return math.degrees(math.atan2(e.dot(n2), e.dot(n1)))


def hand_on_rim_rot(ctx, E, W, up_b):
    """The open hand continuing the forearm's line over the rim, its palm down onto the rim top (the board's
    up axis made square to that line): an anatomically straight wrist, whatever the rig's rest relation."""
    long_axis = (W - E).normalized()
    palm = (-up_b - long_axis * (-up_b).dot(long_axis)).normalized()
    return hand_rot_from(ctx, long_axis, palm)


def pose_rest_arm(ctx, pose, W_target, up_b, swivel_deg, tau_deg=None):
    """Pose the left arm on the rim: the elbow at swivel_deg, the hand straight on the forearm and palm down;
    the forearm twist tau_deg, or the one that turns the wrist least from the rig's rest relation. Returns
    (captured pose, report)."""
    rig = ctx.rig
    rest = b2.arm_rest(rig, "l")
    C = rest["lo_to_hand"].to_matrix()
    S, E, W = arm_geometry(ctx, pose, W_target, swivel_deg)
    R_h = hand_on_rim_rot(ctx, E, W, up_b)
    if tau_deg is None:
        best = None
        for tau in range(-180, 181, 3):
            _r_up, r_lo, _r0 = d.arm_frames(rig, S, E, W, float(tau))
            dev = (r_lo @ C).transposed() @ R_h
            ang = math.degrees(dev.to_quaternion().angle)
            ang = min(ang, 360.0 - ang)
            if best is None or ang < best[0]:
                best = (ang, float(tau))
        tau_deg = best[1]
    r_up, r_lo, _r0 = d.arm_frames(rig, S, E, W, tau_deg)
    dev = (r_lo @ C).transposed() @ R_h
    from_rest = math.degrees(dev.to_quaternion().angle)
    b2.apply_arm(ctx, "l", {"r_up": b2._np(r_up), "r_lo": b2._np(r_lo), "hand_rot": b2._np(R_h)})
    c = d.arm_chain(ctx)
    turns = d.bone_turns(ctx, ("upperarm_l", "lowerarm_l"))
    report = {"swivel_deg": float(swivel_deg), "forearm_twist_deg": float(tau_deg), "wrist_anatomical_deg": anatomical_wrist_deg(ctx),
              "wrist_from_rest_relation_deg": round(min(from_rest, 360.0 - from_rest), 1),
              "elbow_outside_shoulder_mm": c["elbow_outside_shoulder_mm"], "elbow_behind_shoulder_mm": c["elbow_behind_shoulder_mm"],
              "elbow_below_shoulder_mm": c["elbow_below_shoulder_mm"], "upperarm_twist_deg": turns["upperarm_l"]["twist_deg"],
              "elbow_bend_deg": round(b1.ac.joint_angle(rig, "upperarm_l", "lowerarm_l", "hand_l"), 1)}
    return b1.capture(rig), report


def rest_arm_profile(ctx, pose_rest, m_rest, hand_above, hand_back):
    """The wrist above and a little behind the rim's top; over the elbow swivel, the hand straight on the
    forearm and palm down, the forearm twist that turns the wrist least from the rig's rest relation; keep
    the rows inside the elbow band, and of those take the least upper-arm twist."""
    inv = ctx.rig.matrix_world.inverted()
    m_a = inv @ m_rest
    top = m_a @ (m_rest.inverted() @ shield_top(ctx, m_rest))
    strap = m_a @ b2.L(b2.STRAP_PROP)
    _across, face, up_b = (strap.to_3x3().col[j].normalized() for j in (0, 1, 2))
    if face.dot(b2.FRONT) < 0:
        face = -face
    W_target = top + up_b * hand_above - face * hand_back
    rows = []
    for s in range(-90, 91, 15):
        _pose, rep = pose_rest_arm(ctx, pose_rest, W_target, up_b, float(s))
        rows.append(rep)
    ok = [r for r in rows if ELBOW_BAND_MM[0] <= r["elbow_outside_shoulder_mm"] <= ELBOW_BAND_MM[1]
          and r["elbow_behind_shoulder_mm"] >= -20.0 and r["elbow_below_shoulder_mm"] > 0]
    if not ok:
        ok = [r for r in rows if r["elbow_below_shoulder_mm"] > 0]
    assert ok, "no swivel keeps the elbow below the shoulder"
    best = min(ok, key=lambda r: abs(r["upperarm_twist_deg"]) + 0.5 * abs(r["elbow_outside_shoulder_mm"] - 40.0))
    return best, rows, {"W_target": W_target, "up_b": up_b, "top": top, "face": face}


def apply_rest_arm(ctx, pose, geo, profile):
    """Pose the left arm on the rim from a profile row; returns the captured pose."""
    pose_out, _rep = pose_rest_arm(ctx, pose, geo["W_target"], geo["up_b"], profile["swivel_deg"], profile["forearm_twist_deg"])
    return pose_out


def hand_clearance(ctx, m_rest):
    """Left-hand crossings with the board and the hand's nearest distance to it (mm), the shield at m_rest."""
    shield = ctx.props[b2.SHIELD]
    arms = next(o for o in ctx.skinned if o.name == b2.ARMS_MESH)
    mask = b4.left_hand_mask(arms)
    basis = shield.matrix_basis.copy()
    try:
        shield.matrix_world = m_rest
        bpy.context.view_layer.update()
        pairs = b2.overlap_count(shield, arms, mask)
        co_s, tri_s = b1.ac.world_mesh(shield)
        co_h, _ = b1.ac.world_mesh(arms)
        tree = BVHTree.FromPolygons(co_s.tolist(), tri_s.tolist(), all_triangles=True)
        nearest = min(tree.find_nearest(Vector(co_h[j]))[3] for j in np.where(mask)[0])
    finally:
        shield.matrix_basis = basis
        bpy.context.view_layer.update()
    return pairs, round(nearest * 1000, 1)


def forearm_mask_of(arms):
    """The arms mesh's vertices that follow the left forearm bone most."""
    names = {g.index: g.name for g in arms.vertex_groups}
    return np.array([bool(v.groups) and names[max(v.groups, key=lambda e: e.weight).group] == "lowerarm_l" for v in arms.data.vertices])


def forearm_clearance(ctx, m, arms, forearm_mask, sleeve_l):
    """Crossings of the board with the left forearm's skin and with its padded sleeve, the shield at m."""
    shield = ctx.props[b2.SHIELD]
    basis = shield.matrix_basis.copy()
    try:
        shield.matrix_world = m
        bpy.context.view_layer.update()
        return b2.overlap_count(shield, arms, forearm_mask), b2.overlap_count(shield, sleeve_l)
    finally:
        shield.matrix_basis = basis
        bpy.context.view_layer.update()


# --------------------------------------------------------------------------- build

def build(ctx, src_poses, src_mats):
    rig, mw = ctx.rig, ctx.rig.matrix_world
    inv = mw.inverted()
    shield = ctx.props[b2.SHIELD]
    fist = {n: ctx.finger_pose[n].copy() for n in FINGERS_L}
    start = src_poses[0]
    measure_hand_frame(ctx, start)
    b1.apply_pose(ctx, start)
    left_ankle = mw @ rig.pose.bones["foot_l"].head
    right_start = mw @ rig.pose.bones["foot_r"].head
    right_end = Vector((STANCE["right_ankle"][0], STANCE["right_ankle"][1], right_start.z))
    heading0 = d.heading_deg(ctx, "r")
    d.turn_foot(ctx, "r", 5.0)
    sign = 1.0 if d.heading_deg(ctx, "r") < heading0 else -1.0
    turn_total = sign * (heading0 - STANCE["heading_deg"])
    b1.apply_pose(ctx, start)

    # ---- the legs and the pelvis: the step (round 3's plan), the pelvis to the middle of the new stance
    legs, feet_report = [], []
    for k in range(1, PHASES + 1):
        pose = {n: (q.copy(), l.copy()) for n, (q, l) in src_poses[k - 1].items()}
        if k == 1:
            legs.append(pose)
            b1.apply_pose(ctx, pose)
            feet_report.append({"phase": k, "r_ankle": r3(mw @ rig.pose.bones["foot_r"].head), "r_heading_deg": round(d.heading_deg(ctx, "r"), 1),
                                "on_ground": True, "pelvis_offset_m": [0.0, 0.0]})
            continue
        travel, lift, pitch, on_ground = d.STEP_PLAN.get(k, (0.0, 0.0, 0.0, True) if k < min(d.STEP_PLAN) else (1.0, 0.0, 0.0, True))
        t = ease(travel)
        sway = d.SWAY_M * math.sin(math.pi * travel)
        shift = Vector((STANCE["pelvis_shift"][0] * t + sway, STANCE["pelvis_shift"][1] * t, 0.0))
        pose["pelvis"] = (pose["pelvis"][0], pose["pelvis"][1] + d.pelvis_offset(ctx, pose, shift))
        for n in d.LEG_BONES:
            pose[n] = (start[n][0].copy(), start[n][1].copy())
        b1.apply_pose(ctx, pose)
        d.turn_foot(ctx, "r", turn_total * t)
        d.pitch_foot(ctx, "r", pitch)
        pose = b1.capture(rig)
        target = right_start.lerp(right_end, t)
        target.z = right_start.z + lift
        pose = d.place_feet_pole(ctx, pose, {"l": left_ankle, "r": target}, planted=("l", "r") if on_ground else ("l",))
        legs.append(pose)
        b1.apply_pose(ctx, pose)
        feet_report.append({"phase": k, "r_ankle": r3(mw @ rig.pose.bones["foot_r"].head), "r_ball": r3(mw @ rig.pose.bones["ball_r"].head),
                            "r_sole_mm": round((b1.sole_min(ctx, "r") - b1.GROUND_Z) * 1000, 1), "r_heading_deg": round(d.heading_deg(ctx, "r"), 1),
                            "r_pitch_deg": pitch, "on_ground": on_ground, "knee_forward_mm": {s: d.knee_forward_mm(ctx, s) for s in "lr"},
                            "pelvis_offset_m": [round(shift.x, 4), round(shift.y, 4)]})

    # ---- the shield on the ground, searched against the rest body (phase 22's legs and C's torso)
    set_left_fingers(ctx, fist)
    place, place_rows, belly = search_shield(ctx, legs[21])
    m_rest = shield_matrix(ctx, (place["top_x_m"], belly - place["top_ahead_of_belly_m"]), place["lean_deg"], place["turn_left_deg"])
    top_world = shield_top(ctx, m_rest)

    # ---- the open hand on the rim: the finger drape, the wrist's height and setback scanned so the hand touches
    #      the rim without entering it and the forearm and its sleeve stay out of the board; the lowest wrist wins
    arms = next(o for o in ctx.skinned if o.name == b2.ARMS_MESH)
    sleeve_l = next(o for o in ctx.skinned if o.name == b2.SLEEVE["l"])
    forearm_mask = forearm_mask_of(arms)
    scan = []
    chosen = None
    for scale in CURL_SCALES:
        set_left_fingers(ctx, open_hand(scale))
        for above in HAND_ABOVE_RIM_M:
            for back in HAND_BACK_OF_TOP_M:
                profile, _rows, geo = rest_arm_profile(ctx, legs[21], m_rest, above, back)
                pose = apply_rest_arm(ctx, legs[21], geo, profile)
                b1.apply_pose(ctx, pose)
                pairs, nearest = hand_clearance(ctx, m_rest)
                fore, sleeve = forearm_clearance(ctx, m_rest, arms, forearm_mask, sleeve_l)
                row = {"curl_scale": scale, "above_m": above, "back_m": back, "hand_shield_pairs": pairs, "nearest_mm": nearest,
                       "forearm_shield_pairs": fore, "sleeve_shield_pairs": sleeve,
                       "wrist_anatomical_deg": profile["wrist_anatomical_deg"], "wrist_from_rest_relation_deg": profile["wrist_from_rest_relation_deg"],
                       "elbow_bend_deg": profile["elbow_bend_deg"], "elbow_outside_shoulder_mm": profile["elbow_outside_shoulder_mm"],
                       "upperarm_twist_deg": profile["upperarm_twist_deg"]}
                scan.append(row)
                ok = pairs == 0 and fore == 0 and sleeve == 0 and nearest >= HAND_CLEAR_MM
                if ok and (chosen is None or (above, abs(back), -scale) < (chosen[0]["above_m"], abs(chosen[0]["back_m"]), -chosen[0]["curl_scale"])):
                    chosen = (row, profile, geo, scale)
    assert chosen is not None, "no open hand rests on the rim clear of the board: " + json.dumps(
        [{k: v for k, v in r.items() if k in ("curl_scale", "above_m", "back_m", "hand_shield_pairs", "nearest_mm", "forearm_shield_pairs", "sleeve_shield_pairs")} for r in scan])
    hand_row, profile, geo, curl_scale = chosen
    fingers_open = open_hand(curl_scale)
    set_left_fingers(ctx, fingers_open)
    profile, profile_rows, geo = rest_arm_profile(ctx, legs[21], m_rest, hand_row["above_m"], hand_row["back_m"])

    # ---- the board's way down: from the forearm carry (C's phase 1) out and forward round the leg to its
    #      place, turning toward its rest from ROTATE_FROM, standing from SHIELD_DOWN_BY; the least bulge whose
    #      board never meets the torso, legs or head (the arm is solved to the board afterwards)
    m_shield0 = mw @ src_mats[0]
    body = d.body_objects(ctx)

    def board_path(out_m, fwd_m):
        mats = []
        for k in range(1, PHASES + 1):
            s = ease(min(1.0, (k - 1) / (SHIELD_DOWN_BY - 1)))
            s_rot = ease(min(1.0, max(0.0, (k - d.ROTATE_FROM) / (SHIELD_DOWN_BY - d.ROTATE_FROM))))
            q = m_shield0.to_quaternion().slerp(m_rest.to_quaternion(), s_rot)
            bulge = (-b2.RIGHT * out_m + b2.FRONT * fwd_m) * math.sin(math.pi * s)
            t = m_shield0.translation.lerp(m_rest.translation, s) + bulge
            mats.append(inv @ (Matrix.Translation(t) @ q.to_matrix().to_4x4()))
        return mats

    bulge_rows, shield_mats, bulge = [], None, None
    for out_m in BULGE_SEARCH["out_m"]:
        for fwd_m in BULGE_SEARCH["fwd_m"]:
            mats = board_path(out_m, fwd_m)
            pairs, nearest = [], []
            for k in range(2, SHIELD_DOWN_BY + 2):                # the board on the move; the still phases: the checks
                set_left_fingers(ctx, fist)
                b1.apply_pose(ctx, legs[k - 1])
                p, n = shield_clearance(ctx, mw @ mats[k - 1], body)
                pairs.append(p)
                nearest.append(n)
            row = {"out_m": out_m, "fwd_m": fwd_m, "body_pairs_max": max(pairs), "nearest_mm_min": min(nearest),
                   "body_pairs": pairs, "nearest_mm": nearest}
            bulge_rows.append(row)
            if (row["body_pairs_max"] == 0 and row["nearest_mm_min"] >= SHIELD_CLEAR_MM
                    and (bulge is None or out_m + fwd_m < bulge["out_m"] + bulge["fwd_m"])):
                bulge, shield_mats = row, mats
    assert bulge is not None, "no bulge takes the board past the body: " + json.dumps(
        [{k: v for k, v in r.items() if k in ("out_m", "fwd_m", "body_pairs_max", "nearest_mm_min")} for r in bulge_rows])

    # ---- the rest (phase 12 on): the profile's arm on the rim, the fingers open
    held = {}
    for k in range(SETTLE, PHASES + 1):
        set_left_fingers(ctx, fingers_open)
        held[k] = apply_rest_arm(ctx, legs[k - 1], geo, profile)

    # ---- the move (phases 2-11): the hand's lane in the board's strap frame, the arm solved to it
    rest_l = b2.arm_rest(rig, "l")
    C = rest_l["lo_to_hand"].to_matrix()

    def arm_state(pose, fingers):
        set_left_fingers(ctx, fingers)
        b1.apply_pose(ctx, pose)
        pb = rig.pose.bones
        S, E, W = pb["upperarm_l"].head.copy(), pb["lowerarm_l"].head.copy(), pb["hand_l"].head.copy()
        _r_up, _r_lo, r_lo0 = d.arm_frames(rig, S, E, W, 0.0)
        r_lo = pb["lowerarm_l"].matrix.to_3x3().normalized()
        ry = r_lo0.transposed() @ r_lo
        tau = math.degrees(math.atan2(ry[0][2], ry[0][0]))
        dev = (r_lo @ C).transposed() @ pb["hand_l"].matrix.to_3x3().normalized()
        return {"S": S, "E": E, "W": W, "tau": tau, "D": dev.to_quaternion(), "swivel": swivel_of(ctx, S, E, W)}

    start_arm = arm_state(legs[0], fist)
    rest_arm = arm_state(held[SETTLE], fingers_open)
    W_start, W_rest = start_arm["W"], rest_arm["W"]
    d_swivel = (rest_arm["swivel"] - start_arm["swivel"] + 180.0) % 360.0 - 180.0
    d_tau = (rest_arm["tau"] - start_arm["tau"] + 180.0) % 360.0 - 180.0
    S_obj = b2.L(b2.STRAP_PROP)                                   # the board's strap frame: +Y its front, +Z its top
    verts = b2.local_verts(shield)
    Minv = S_obj.inverted()
    vs = verts @ np.array(Minv.to_3x3()).T + np.array(Minv.translation)

    def back_y(x, z):
        """The back face's frontness (strap y) near the point (x, z) on the board."""
        near = (np.abs(vs[:, 0] - x) < 0.05) & (np.abs(vs[:, 2] - z) < 0.04)
        return float(vs[near, 1].min()) if near.any() else float(vs[:, 1].min())

    def rim_z(x):
        near = np.abs(vs[:, 0] - x) < 0.03
        return float(vs[near, 2].max()) if near.any() else float(vs[:, 2].max())

    def strap_frame_at(k):
        return shield_mats[k - 1] @ S_obj

    w_start_s = strap_frame_at(1).inverted() @ W_start
    w_rest_s = strap_frame_at(SETTLE).inverted() @ W_rest

    def lane(k, behind, lift, k_over):
        """The wrist's place at phase k (armature space) and its lane numbers."""
        h = ease((k - 2) / (SETTLE - 2))                                    # the whole move
        hd = ease(min(1.0, (k - 2) / (SHIELD_DOWN_BY - 2)))                 # the board's slide past the hand
        g = 0.0 if k_over is None or k < k_over else ease((k - k_over) / (SETTLE - k_over))
        F = strap_frame_at(k)
        x = w_start_s.x + (w_rest_s.x - w_start_s.x) * h
        z_w = W_start.z + (W_rest.z - W_start.z) * hd + lift * math.sin(math.pi * min(1.0, g / OVER_LEAD)) * (1.0 if g < OVER_LEAD else 0.0)

        def solve_z(y):                                                     # strap z at which the wrist sits at z_w
            return (z_w - F[2][0] * x - F[2][1] * y - F[2][3]) / F[2][2]

        z = solve_z(w_start_s.y)
        y_hold = min(w_start_s.y, back_y(x, z) - behind)
        y_in = w_start_s.y + (y_hold - w_start_s.y) * ease(min(1.0, (k - 2) / 3.0))   # lets go of the grip over 2-5
        y = y_in + (w_rest_s.y - y_in) * ease(min(1.0, g / OVER_LEAD))                 # over the rim while the lift is up
        z = solve_z(y)
        return F @ Vector((x, y, z)), {"h": round(h, 3), "g": round(g, 3), "strap_xyz": r3((x, y, z)), "z_w": round(z_w, 4),
                                       "rim_z": round(rim_z(x), 4), "back_y": round(back_y(x, z), 4)}

    def solve_move(behind, lift):
        """Phases 2-11 for one lane; returns (poses by phase, fingers by phase, reports by phase, k_over)."""
        k_over = None
        for k in range(d.ROTATE_FROM, SETTLE - 2):
            _w, num = lane(k, behind, lift, None)
            if num["strap_xyz"][2] >= num["rim_z"] - OVER_MARGIN_M:
                k_over = k
                break
        k_over = k_over or SETTLE - 3
        poses, fingers_by, reps = {}, {}, {}
        for k in range(2, SETTLE):
            w_target, num = lane(k, behind, lift, k_over)
            g, h = num["g"], num["h"]
            fingers = {n: fist[n].slerp(fingers_open[n], g) for n in FINGERS_L}
            set_left_fingers(ctx, fingers)
            S, E, W = arm_geometry(ctx, legs[k - 1], w_target, start_arm["swivel"] + d_swivel * h)
            tau = start_arm["tau"] + d_tau * h
            r_up, r_lo, _r0 = d.arm_frames(rig, S, E, W, tau)
            dev = start_arm["D"].slerp(rest_arm["D"], h).to_matrix()
            b2.apply_arm(ctx, "l", {"r_up": b2._np(r_up), "r_lo": b2._np(r_lo), "hand_rot": b2._np(r_lo @ C @ dev)})
            poses[k], fingers_by[k] = b1.capture(rig), fingers
            reps[k] = {**num, "wrist_bend_deg": anatomical_wrist_deg(ctx), "forearm_twist_deg": round(tau, 1),
                       "swivel_deg": round(start_arm["swivel"] + d_swivel * h, 1), "wrist_miss_mm": round((W - w_target).length * 1000, 1),
                       "elbow_bend_deg": round(b1.ac.joint_angle(rig, "upperarm_l", "lowerarm_l", "hand_l"), 1)}
        return poses, fingers_by, reps, k_over

    lane_rows, solved = [], []
    for behind in LANE_SEARCH["behind_m"]:
        for lift in LANE_SEARCH["lift_m"]:
            poses, fingers_by, reps, k_over = solve_move(behind, lift)
            pairs, nearest = [], []
            for k in range(2, SETTLE):
                set_left_fingers(ctx, fingers_by[k])
                b1.apply_pose(ctx, poses[k])
                p, n = hand_clearance(ctx, mw @ shield_mats[k - 1])
                pairs.append(p)
                nearest.append(n)
            row = {"behind_m": behind, "lift_m": lift, "hand_over_rim_from_phase": k_over, "hand_shield_pairs_max": max(pairs),
                   "nearest_mm_min": min(nearest), "hand_shield_pairs": pairs, "nearest_mm": nearest,
                   "wrist_miss_mm_max": max(r["wrist_miss_mm"] for r in reps.values())}
            lane_rows.append(row)
            solved.append((row, poses, fingers_by, reps))
    clean = [s for s in solved if s[0]["hand_shield_pairs_max"] == 0]
    if clean:                       # the least lane that keeps the hand out of the board, LANE_CLEAR_MM of air preferred
        lane_row, transfer_poses, transfer_fingers, transfer_reps = min(
            clean, key=lambda s: (s[0]["nearest_mm_min"] < LANE_CLEAR_MM, s[0]["lift_m"], s[0]["behind_m"]))
    else:                           # none is clean: keep the fewest crossings (the checks say so)
        lane_row, transfer_poses, transfer_fingers, transfer_reps = min(
            solved, key=lambda s: (sum(s[0]["hand_shield_pairs"]), -s[0]["nearest_mm_min"]))
    fingers_by_phase = {1: fist, **transfer_fingers, **{k: fingers_open for k in range(SETTLE, PHASES + 1)}}
    phases, hand_reps = [legs[0]], [None]
    for k in range(2, PHASES + 1):
        pose, rep = (transfer_poses[k], transfer_reps[k]) if k < SETTLE else (held[k], {"wrist_bend_deg": None})
        phases.append(pose)
        hand_reps.append(rep)

    # ---- checks, with the fingers of each phase applied
    def with_fingers(i):
        set_left_fingers(ctx, fingers_by_phase[i + 1])

    class Extras(b2.PhaseObjects):
        def __call__(self, i):
            with_fingers(i)
            b1.apply_pose(ctx, phases[i])
            super().__call__(i)

    geo_checks = {"hand_shield_triangle_pairs": [], "nearest_hand_shield_mm": [], "shield_body_triangle_pairs": [], "shield_nearest_body_mm": [],
                  "shield_forearm_l_triangle_pairs": [], "shield_sleeve_l_triangle_pairs": [], "shield_low_mm": [], "shield_spear_triangle_pairs": []}
    spear = ctx.props[b2.SPEAR]
    strain = d.Strain(ctx)
    extras = Extras(ctx, {shield: shield_mats})
    chain, wrists, knees, balance, spear_butt, facing, integrity, knee_geo, strains, elbows = [], [], [], [], [], [], [], [], [], []
    for i, pose in enumerate(phases):
        extras(i)
        pairs, nearest = hand_clearance(ctx, mw @ shield_mats[i])
        geo_checks["hand_shield_triangle_pairs"].append(pairs)
        geo_checks["nearest_hand_shield_mm"].append(nearest)
        b_pairs, b_near = shield_clearance(ctx, mw @ shield_mats[i], body)
        geo_checks["shield_body_triangle_pairs"].append(b_pairs)
        geo_checks["shield_nearest_body_mm"].append(b_near)
        extras(i)
        geo_checks["shield_forearm_l_triangle_pairs"].append(b2.overlap_count(shield, arms, forearm_mask))
        geo_checks["shield_sleeve_l_triangle_pairs"].append(b2.overlap_count(shield, sleeve_l))
        co_s, _ = b1.ac.world_mesh(shield)
        geo_checks["shield_low_mm"].append(round((float(co_s[:, 2].min()) - b1.GROUND_Z) * 1000, 1))
        geo_checks["shield_spear_triangle_pairs"].append(b2.overlap_count(shield, spear))
        chain.append(d.arm_chain(ctx))
        wrists.append(anatomical_wrist_deg(ctx))
        elbows.append(round(b1.ac.joint_angle(rig, "upperarm_l", "lowerarm_l", "hand_l"), 1))
        knees.append(b1.knee_elbow(ctx, pose))
        integrity.append(d.bone_integrity(ctx))
        knee_geo.append({s: d.knee_offsets(ctx, s) for s in "lr"})
        strains.append(strain.measure())
        com, inside = d.support_polygon(ctx)
        balance.append({"com_xy": com, "inside": inside})
        butt, _tip = b2.spear_points(ctx)
        spear_butt.append(round((butt.z - b1.GROUND_Z) * 1000, 1))
    extras.restore()
    set_left_fingers(ctx, fingers_open)
    b1.apply_pose(ctx, phases[SETTLE - 1])
    pb = rig.pose.bones
    hand_rest = {"palm_down": round(float((pb["hand_l"].matrix.to_3x3().normalized() @ HAND_LOCAL["palm"]).normalized().z), 3),
                 "fingers_over_the_front_mm": round((pb["middle_03_l"].tail.y - top_world.y) * -1000, 1),
                 "wrist_above_rim_top_mm": round((pb["hand_l"].head.z - top_world.z) * 1000, 1),
                 "elbow_bend_deg": elbows[SETTLE - 1]}
    turns_rest = d.bone_turns(ctx, ("clavicle_l", "upperarm_l", "lowerarm_l", "hand_l"))
    # the elbow's bend against the author's figure (well under 30 deg at rest): what the rim's height dictates
    a_len, b_len = rest_l["a"], rest_l["b"]
    S_rest, W_rest_now = pb["upperarm_l"].head.copy(), pb["hand_l"].head.copy()
    d_rest = (W_rest_now - S_rest).length
    d_30 = math.sqrt(a_len * a_len + b_len * b_len + 2.0 * a_len * b_len * math.cos(math.radians(30.0)))
    r_xy = math.hypot(W_rest_now.x - S_rest.x, W_rest_now.y - S_rest.y)
    z_wrist_30 = S_rest.z - math.sqrt(max(0.0, d_30 * d_30 - r_xy * r_xy))
    board_height = float(verts[:, 2].max() - verts[:, 2].min()) if abs(verts[:, 2].max() - verts[:, 2].min()) > 0.9 else 1.092
    top_for_30 = z_wrist_30 - (W_rest_now.z - top_world.z)
    elbow_arithmetic = {"upperarm_m": round(a_len, 4), "forearm_m": round(b_len, 4), "shoulder_z_m": round(S_rest.z, 4),
                        "wrist_z_m": round(W_rest_now.z, 4), "rim_top_z_m": round(top_world.z, 4), "wrist_above_rim_top_m": round(W_rest_now.z - top_world.z, 4),
                        "shoulder_to_wrist_m": round(d_rest, 4), "elbow_bend_deg": elbows[SETTLE - 1],
                        "shoulder_to_wrist_for_30_deg_m": round(d_30, 4), "wrist_horizontal_offset_m": round(r_xy, 4),
                        "wrist_z_for_30_deg_m": round(z_wrist_30, 4), "rim_top_z_for_30_deg_m": round(top_for_30, 4),
                        "board_height_m": round(board_height, 4),
                        "board_lean_for_30_deg": round(math.degrees(math.acos(max(-1.0, min(1.0, top_for_30 / board_height)))), 1),
                        "board_lean_now_deg": place["lean_deg"]}
    feet = b1.check_feet(ctx, phases, plants={"l": [(0, PHASES - 1)], "r": [(0, d.STEP[0] - 1), (d.STEP[1] - 1, PHASES - 1)]})
    elbow_path = b3.elbow_path(ctx, phases, "l", cyclic=False)
    still = range(SETTLE - 1, PHASES)
    set_left_fingers(ctx, fist)
    b1.apply_pose(ctx, src_poses[0])
    strain_alert = strain.measure()
    changed = {}
    for n in b1.BODY:
        dd = max(b1.pose_angle(p, q, bones=[n]) for p, q in zip(phases, src_poses))
        loc = max((p[n][1] - q[n][1]).length for p, q in zip(phases, src_poses)) * 1000
        if dd > 0.01 or loc > 0.1:
            changed[n] = {"max_rotation_deg": round(dd, 2), "max_location_mm": round(loc, 1)}
    checks = {
        **geo_checks,
        "spear_butt_mm": spear_butt,
        "left_wrist_anatomical_deg": wrists, "left_elbow_bend_deg": elbows,
        "left_wrist_note": "the hand's line against the forearm's, 0 straight; this rig's left hand rests 118 deg off in its own "
                           "skeleton (the right hand 5), so the rotation from the rest relation is not the measure",
        "left_arm_chain": chain,
        "elbow_below_shoulder_mm": [c["elbow_below_shoulder_mm"] for c in chain],
        "elbow_outside_shoulder_mm": [c["elbow_outside_shoulder_mm"] for c in chain],
        "elbow_behind_shoulder_mm": [c["elbow_behind_shoulder_mm"] for c in chain],
        "left_elbow_path": {k: v for k, v in elbow_path.items() if k != "step_mm"}, "left_elbow_step_mm": elbow_path["step_mm"],
        "transfer": {"wrist_bend_deg_max": max(r["wrist_bend_deg"] for r in hand_reps[1:SETTLE - 1]),
                     "wrist_unbend_monotonic": all(wrists[i + 1] <= wrists[i] + 0.5 for i in range(SETTLE - 1)),
                     "wrist_step_deg_max": max(abs(wrists[i + 1] - wrists[i]) for i in range(SETTLE - 1)),
                     "elbow_monotonic": all((chain[i + 1]["elbow_below_shoulder_mm"] >= chain[i]["elbow_below_shoulder_mm"] - 5.0
                                             and chain[i + 1]["elbow_outside_shoulder_mm"] >= chain[i]["elbow_outside_shoulder_mm"] - 5.0)
                                            for i in range(SETTLE - 1)),
                     "elbow_bend_deg_1_to_12": elbows[:SETTLE], "board_stands_from_phase": SHIELD_DOWN_BY,
                     "hand_over_rim_from_phase": lane_row["hand_over_rim_from_phase"],
                     "bulge": {k: v for k, v in bulge.items() if k in ("out_m", "fwd_m", "body_pairs_max", "nearest_mm_min")},
                     "lane": {k: v for k, v in lane_row.items() if k in ("behind_m", "lift_m", "hand_shield_pairs_max", "nearest_mm_min", "wrist_miss_mm_max")},
                     "per_phase": hand_reps[1:SETTLE - 1]},
        "bulge_search": [{k: v for k, v in r.items() if k in ("out_m", "fwd_m", "body_pairs_max", "nearest_mm_min")} for r in bulge_rows],
        "lane_search": [{k: v for k, v in r.items() if k not in ("hand_shield_pairs", "nearest_mm")} for r in lane_rows],
        "hand_rest": hand_rest, "bone_turns_rest_phase_22": turns_rest, "elbow_arithmetic": elbow_arithmetic,
        "knee_elbow": knees,
        "joint_limits": {"knee_max": max(max(k["knee_l"], k["knee_r"]) for k in knees), "elbow_max": max(max(k["elbow_l"], k["elbow_r"]) for k in knees),
                         "pass": all(0.0 <= k[j] <= (140.0 if j.startswith("knee") else 145.0) for k in knees for j in k)},
        "max_step_deg": b1.max_step_deg(phases), "loop_seam_phase32_vs_12_deg": b1.pose_angle(phases[SETTLE - 1], phases[PHASES - 1]),
        "feet": feet, "feet_report": feet_report,
        "balance_still_phases_inside": all(balance[i]["inside"] for i in still), "balance": balance,
        "gate1_bone_integrity": {"max_length_change_pct": max(r["max_length_change_pct"] for r in integrity),
                                 "max_scale_deviation": max(r["max_scale_deviation"] for r in integrity), "per_phase": integrity},
        "gate2_knees": {"per_phase": knee_geo, "ahead_mm_min": {s: min(k[s]["ahead_mm"] for k in knee_geo) for s in "lr"},
                        "sideways_mm_max_abs": {s: max(abs(k[s]["sideways_mm"]) for k in knee_geo) for s in "lr"}},
        "gate3_strain": {"per_phase": strains, "rest_phase_22": strains[21], "alert_pose_baseline": strain_alert,
                         "max_over_phases": {r: max(s[r]["max_pct"] for s in strains) for r in d.DEFORM_REGIONS},
                         "meshes": [o.name for o in strain.meshes], "skipped": strain.skipped},
        "bones_changed_from_C": changed,
        "shield_placement": {"chosen": place, "belly_front_y": round(belly, 4), "search": place_rows},
        "hand_scan": {"chosen": hand_row, "scan": scan},
        "arm_profile": {"chosen": profile, "scan": profile_rows},
    }
    meta_extra = {"placed": {"m_rest_world": [[round(v, 6) for v in row] for row in m_rest], "rim_top_world": r3(top_world),
                             "rim_top_z_m": round(top_world.z, 3), "belt_z_m": round(ctx.belt_z, 3), "left_ankle": r3(left_ankle),
                             "right_ankle_end": r3(right_end), "shield": place, "hand": hand_row, "arm": profile},
                  "left_digit_pose_wxyz_per_phase": {n: [[round(v, 7) for v in fingers_by_phase[k][n]] for k in range(1, PHASES + 1)] for n in FINGERS_L},
                  "left_digit_pose_wxyz_rest": {n: [round(v, 7) for v in fingers_open[n]] for n in FINGERS_L}}
    return phases, shield_mats, checks, meta_extra


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    b2.attach_spear_to_palm(ctx)
    data, src_poses, src_mats, src_sha = d.load_source()
    phases, shield_mats, checks, meta_extra = build(ctx, src_poses, src_mats)
    out = HERE / OPTION
    out.mkdir(parents=True, exist_ok=True)
    b1.DATA = b2.DATA = out
    b1.WORK = b2.WORK = out / "work"
    meta = {**{k: v for k, v in data["meta"].items() if k not in ("checks", "objects_armature_space_4x4_row_major", "lateral_ease", "shield_rest")},
            "source": {"file": d.SOURCE.relative_to(b1.ART.parent).as_posix(), "action": d.SOURCE_ACTION, "sha256": src_sha},
            # render_sprites.load_block reads meta.checks (the builder's game scale; the grip height is the grip file's)
            "checks": {"game_px_per_m": data["meta"].get("checks", {}).get("game_px_per_m"),
                       "note": "the gates and numbers are in checks.json beside this file"},
            "option": {OPTION: STANCE}, "step_plan": {str(k): v for k, v in d.STEP_PLAN.items()}, "sway_m": d.SWAY_M,
            "shield_search": SHIELD_SEARCH, "hand_scan": {"above_m": HAND_ABOVE_RIM_M, "back_m": HAND_BACK_OF_TOP_M, "curl_deg": CURL_DEG,
                                                          "thumb_deg": THUMB_DEG, "curl_scales": CURL_SCALES},
            "wrist_limit_deg": WRIST_LIMIT_DEG, "elbow_band_mm": ELBOW_BAND_MM, "pole": r3(POLE), "shield_down_by": SHIELD_DOWN_BY,
            "bulge_search": BULGE_SEARCH, "lane_search": LANE_SEARCH, "over_margin_m": OVER_MARGIN_M, "over_lead": OVER_LEAD,
            "hand_clear_mm": HAND_CLEAR_MM, "lane_clear_mm": LANE_CLEAR_MM,
            "left_hand": "open on the rim from phase 12; the finger pose per phase is in left_digit_pose_wxyz_per_phase (the sprite "
                         "renderer must apply it; the left hand is otherwise the base's fist)",
            **meta_extra,
            "objects_armature_space_4x4_row_major": {b2.SHIELD: [[round(v, 6) for row in m for v in row] for m in shield_mats]}}
    path = b2.save_state("rest", {NAME: (list(range(1, PHASES + 1)), phases)}, meta)
    (out / "checks.json").write_text(json.dumps(checks, indent=1), encoding="utf-8")
    print(f"## OPTION {OPTION} {path}", flush=True)


if __name__ == "__main__":
    main()
