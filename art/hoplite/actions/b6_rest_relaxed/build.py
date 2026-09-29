"""Hoplite B6 relaxed rest, candidate D: the author's 2026-09-29 verdict on the installed B4 and Sol's C.

The author: "the hand is bending in an unnatural fashion ... The wrist shouldn't quite bend like that. With
the shield closer, he needn't stretch his arm out so far. The fist should rest on the rim of the shield.
From the side it looks like it also bent the elbow upwards. The stance is also not good ... the feet are
not together. He needs his heels closer together and a relaxed stance."

Built from Sol's candidate C (b5_rest_planted/lateral/rest.json, read only). What changes, and only this:
  - the shield stands on its bottom edge beside the left boot. Its turn and offset are searched: every
    placement that meets the body is rejected, and of the rest the one whose rim top lies nearest a comfort
    point below and ahead of the left shoulder wins (SEARCH). The board is then tipped a few degrees about
    its bottom edge (B4's contact pivot) and the fist set the least height above the rim that keeps the
    fist clear of the board (FIST_SCAN);
  - the left arm is solved from the shield (prop-led): the base's fist on the rim's top with the rim along
    the board through the fist, the wrist held to the 8 degree grip standard, the elbow pole pointing down;
    the hand's roll and the elbow swivel may only move a little from one phase to the next through the
    transfer, are smoothed, and are held through the loop, so the elbow cannot hop between solutions (C's
    146 mm jump at 7-8);
  - the stance: phase 1 stays the alert pose; the right (rear) foot takes one small lifted step forward
    under the pelvis over phases 2-7 while the left foot stays planted; the pelvis eases a little forward
    (over the feet) and, while the foot is in the air, sways over the planted foot and returns. Options A
    and B differ in where the right foot lands and how far the pelvis moves. The spear arm, torso, head
    and right hand rows are C's, unchanged (the spear is still in the air until phase 12, so the pelvis
    move never slides a planted butt).

  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b6_rest_relaxed/build.py -- [A] [B]
Writes <option>/rest.json (action Hoplite_B6_Rest_Relaxed_<option>_Phases, the shield's per-phase matrices
in meta) and <option>/checks.json.
"""

import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ACTIONS = HERE.parent
sys.path.insert(0, str(ACTIONS))
sys.dont_write_bytecode = True

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b3_common as b3  # noqa: E402  (the B3 power grip; b3.elbow_path)
import b4_rest_shield as b4  # noqa: E402  (geometry_checks and the hand mask, read only)

SOURCE = ACTIONS / "b5_rest_planted" / "lateral" / "rest.json"
SOURCE_ACTION = "Hoplite_B5_Rest_Lateral_Phases"
PHASES, SETTLE = 32, 12
STEP = (2, 7)                    # the right foot leaves the ground after phase 2 and is planted from 7
STEP_LIFT_M = 0.05
SWAY_M = 0.03                    # the pelvis toward the planted left foot while the right foot is in the air
HAND_TO_RIM = (2, 11)            # the left hand slides from its carry grip to the rim over these phases
SLIDE_CLEAR_M = 0.10             # the sliding hand stands this far off the board's arm side at mid-slide
SLIDE_LIFT_M = 0.09              # and this far above its straight path, so it comes down onto the rim
LEANS = (-30.0, -20.0, -10.0, 0.0, 10.0, 20.0, 30.0)   # the fist's lean about the forearm line, scanned for the profile
TWIST_MAX_DEG = 95.0             # forearm pronation/supination the profile may use
PATH_BULGE_M = 0.09              # the lowering shield swings this far out and forward at mid-path
ROTATE_FROM = 3                  # the shield turns toward its rest only from this phase (it first moves away from the tunic)
TILT_BACK_DEG = 6.0
SEARCH = {"turn_left_deg": (45.0, 55.0, 65.0, 75.0), "left_m": (0.16, 0.20, 0.24), "fwd_m": (0.04, 0.08, 0.12, 0.16)}
COMFORT = Vector((0.13, -0.17, -0.21))                    # the rim top wanted here, from the left shoulder (left, fwd, down)
# the hammer fist: the base's fist stands on the rim's top point, its grip channel vertical (thumb up), this far above
FIST_SCAN = {"above_m": (0.01, 0.015, 0.02, 0.025, 0.03, 0.04), "pitch_deg": (0.0,), "yaw_deg": 0.0}
FIST_CLEAR_MM = 1.0              # the fist may touch the rim, never enter it
POLE = Vector((0.35, 0.15, -1.0)).normalized()           # where the left elbow points: down, a little out and back
POLE_WEIGHT, WRIST_LIMIT_DEG = 0.4, 8.0
ELBOW_OUTSIDE_MM = 45.0          # the rest profile: the elbow a little outside the shoulder (JOINT_LIMITS.md, the Varangian rest)
ROLL_WINDOW, SWIVEL_WINDOW = 40.0, 30.0                   # per-phase freedom of the hand's roll and the elbow swivel
OPTIONS = {
    "A": {"right_ankle": (-0.02, 0.06), "heading_deg": 22.0, "pelvis_shift": (0.02, -0.04),
          "line": "A: weight on the right leg, the left heel a little ahead (right ankle 15 cm behind the left, 22 cm to its right)"},
    "B": {"right_ankle": (0.0, -0.03), "heading_deg": 12.0, "pelvis_shift": (0.06, -0.09),
          "line": "B: nearly square (right ankle 6 cm behind the left, 20 cm to its right), the pelvis between the feet"},
}
LEG_BONES = {f"{p}_{s}" for p in ("thigh", "calf", "foot", "ball", "ball_leaf") for s in "lr"}


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def r3(v):
    return [round(float(x), 4) for x in v]


def load_source():
    raw = SOURCE.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    act = data["actions"][SOURCE_ACTION]
    poses = [{n: (Quaternion(act["rotation_quaternion"][n][i]),
                  Vector(act["location"][n][i]) if n in act["location"] else Vector()) for n in b1.BODY}
             for i in range(PHASES)]
    mats = [Matrix([f[j:j + 4] for j in range(0, 16, 4)]) for f in data["meta"]["objects_armature_space_4x4_row_major"][b2.SHIELD]]
    return data, poses, mats, hashlib.sha256(raw).hexdigest().upper()


def heading_deg(ctx, side):
    """The foot's direction over the ground: degrees to the unit's right of straight ahead."""
    pb = ctx.rig.pose.bones
    d = pb[f"ball_{side}"].head - pb[f"foot_{side}"].head
    return math.degrees(math.atan2(-d.x, -d.y))


def turn_foot(ctx, side, delta_deg):
    """Turn the foot bone about the vertical through its ankle (the toes sweep, the ankle stays)."""
    fo = ctx.rig.pose.bones[f"foot_{side}"]
    head = fo.head.copy()
    q = Quaternion(b1.UP, math.radians(delta_deg))
    fo.matrix = Matrix.Translation(head) @ q.to_matrix().to_4x4() @ Matrix.Translation(-head) @ fo.matrix
    bpy.context.view_layer.update()


def pelvis_offset(ctx, pose, d_world):
    """Pelvis local location change that moves it by d_world (armature-space vector), as b1.pelvis_shift."""
    b1.apply_pose(ctx, pose)
    arm = ctx.rig.matrix_world.inverted().to_3x3() @ Vector(d_world)
    return b1.parent_frame(ctx.rig, "pelvis").to_3x3().inverted() @ arm


def body_objects(ctx):
    return [o for o in ctx.skinned if o.name not in (b2.ARMS_MESH, b2.SLEEVE["l"], b2.SLEEVE["r"]) + b2.INSIDE_HEAD] + [ctx.props[b1.HELMET]]


def shield_rest_matrix(ctx, left_ankle, turn_deg, left_m, fwd_m, pitch_deg=0.0, yaw_deg=0.0):
    """World matrix of the grounded shield: face turned turn_deg to his left, top tilted back TILT_BACK_DEG,
    standing on its lowest point (left_m, fwd_m) from the planted left ankle; then B4's contact pivot
    (pitch about the board's across axis, yaw about its front, both through the lowest point) and a
    re-drop onto the ground."""
    shield = ctx.props[b2.SHIELD]
    verts = b2.local_verts(shield)
    turn, tilt = math.radians(turn_deg), math.radians(TILT_BACK_DEG)
    front = (b2.FRONT * math.cos(turn) - b2.RIGHT * math.sin(turn)).normalized()
    front = (front * math.cos(tilt) + b2.UP * math.sin(tilt)).normalized()
    up = (b2.UP - front * b2.UP.dot(front)).normalized()
    m = b2.strap_frame(Vector((0.0, 0.0, 0.5)), front, up) @ b2.L(b2.STRAP_PROP).inverted()

    def world_pts(mat):
        return verts @ np.array(mat.to_3x3()).T + np.array(mat.translation)

    low = Vector(world_pts(m)[int(world_pts(m)[:, 2].argmin())])
    target = Vector(left_ankle) - b2.RIGHT * left_m + b2.FRONT * fwd_m
    target.z = b1.CONTACT_Z
    m = Matrix.Translation(target - low) @ m
    if pitch_deg or yaw_deg:
        strap = m @ b2.L(b2.STRAP_PROP)
        across, face = (strap.to_3x3().col[j].normalized() for j in (0, 1))
        pts = world_pts(m)
        pivot = Vector(pts[int(pts[:, 2].argmin())])
        rot = Matrix.Rotation(math.radians(pitch_deg), 4, across) @ Matrix.Rotation(math.radians(yaw_deg), 4, face)
        m = Matrix.Translation(pivot) @ rot @ Matrix.Translation(-pivot) @ m
        low_z = float(world_pts(m)[:, 2].min())
        m = Matrix.Translation((0.0, 0.0, b1.CONTACT_Z - low_z)) @ m
    return m


def rim_top(ctx, m):
    verts = b2.local_verts(ctx.props[b2.SHIELD])
    world = verts @ np.array(m.to_3x3()).T + np.array(m.translation)
    return Vector(world[int(world[:, 2].argmax())])


def search_rest(ctx, pose_rest, left_ankle):
    """Every placement of SEARCH: those meeting the body are out; of the rest the one whose rim top lies
    nearest the comfort point wins."""
    shield = ctx.props[b2.SHIELD]
    body = body_objects(ctx)
    basis = shield.matrix_basis.copy()
    b1.apply_pose(ctx, pose_rest)
    sh = ctx.rig.pose.bones["upperarm_l"].head.copy()
    comfort = ctx.rig.matrix_world @ (sh + Vector((COMFORT.x, COMFORT.y, COMFORT.z)))
    rows = []
    try:
        for turn in SEARCH["turn_left_deg"]:
            for left in SEARCH["left_m"]:
                for fwd in SEARCH["fwd_m"]:
                    m = shield_rest_matrix(ctx, left_ankle, turn, left, fwd)
                    shield.matrix_world = m
                    bpy.context.view_layer.update()
                    pairs = sum(b2.overlap_count(shield, o) for o in body)
                    top = rim_top(ctx, m)
                    rows.append({"turn_left_deg": turn, "left_m": left, "fwd_m": fwd, "body_pairs": pairs,
                                 "rim_top": r3(top), "reach_from_comfort_m": round((top - comfort).length, 4)})
    finally:
        shield.matrix_basis = basis
        bpy.context.view_layer.update()
    clear = [r for r in rows if r["body_pairs"] == 0]
    assert clear, "no shield placement clears the body"
    best = min(clear, key=lambda r: r["reach_from_comfort_m"])
    return best, rows


def smooth_series(values, passes=3):
    v = np.degrees(np.unwrap(np.radians(np.asarray(values, dtype=float))))
    for _ in range(passes):
        v[1:-1] = (v[:-2] + v[1:-1] + v[2:]) / 3.0
    return v


def wrap(deg):
    return (deg + 180.0) % 360.0 - 180.0


def solve_hand(ctx, pose, grip_frame, roll=None, swivel=None, near=None):
    """Left arm from the rim: a free search (near=None), a search near the previous phase's roll and
    swivel (near=(roll, swivel)), or exactly the given roll and swivel (held)."""
    b1.apply_pose(ctx, pose)
    if roll is not None:
        best = b2.shaft_hand(ctx, "l", grip_frame, POLE, rolls=[roll], swivels=[swivel], refine=False,
                             pole_weight=POLE_WEIGHT, limit=WRIST_LIMIT_DEG)
    elif near is not None:
        r0, s0 = near
        best = b2.shaft_hand(ctx, "l", grip_frame, POLE, rolls=wrap(np.arange(r0 - ROLL_WINDOW, r0 + ROLL_WINDOW + 0.1, 5.0)),
                             swivels=wrap(np.arange(s0 - SWIVEL_WINDOW, s0 + SWIVEL_WINDOW + 0.1, 5.0)),
                             pole_weight=POLE_WEIGHT, limit=WRIST_LIMIT_DEG)
    else:
        best = b2.shaft_hand(ctx, "l", grip_frame, POLE, pole_weight=POLE_WEIGHT, limit=WRIST_LIMIT_DEG)
    b2.apply_arm(ctx, "l", best)
    got = ctx.rig.matrix_world @ ctx.rig.pose.bones["hand_l"].matrix @ b2.palm_socket("l")
    return b1.capture(ctx.rig), {"roll_deg": round(float(best["roll"]), 1), "swivel_deg": round(float(best["swivel"]), 1),
                                 "wrist_bend_deg": round(b2.wrist_bend(ctx, "l"), 2),
                                 "forearm_twist_deg": round(float(best["twist"]), 1),
                                 "elbow_bend_deg": round(float(best["bend"]), 1), "body_pen": round(float(best["pen"]), 3),
                                 "grip_miss_mm": round((got.translation - grip_frame.translation).length * 1000, 1)}


HANG = Vector((0.03, 0.02, -0.235))      # where a hanging elbow sits from the shoulder (left, back, down), m


def rim_grip_frame(ctx, m_rest, above_m, shoulder, lean_deg=0.0):
    """(socket point in the shield's frame, the grip axis in the shield's frame, the rim's top point) for the
    hammer fist: the palm socket above_m above the rim's top, its grip channel pointing down and square to
    the forearm's line from a hanging elbow (thumb up), leaned lean_deg about that line, so the pinky side
    of the fist rests on the edge and the board passes below the fist."""
    top = rim_top(ctx, m_rest)
    socket = top + Vector((0.0, 0.0, above_m))
    forearm = (socket - (Vector(shoulder) + HANG)).normalized()
    down = Vector((0.0, 0.0, -1.0))
    axis = (down - forearm * down.dot(forearm)).normalized()
    axis = Quaternion(forearm, math.radians(lean_deg)) @ axis
    p_local = m_rest.inverted() @ socket
    axis_local = (m_rest.to_3x3().inverted() @ axis).normalized()
    return p_local, axis_local, top


def arm_params(ctx, pose, grip_frame):
    """The roll (about the grip frame's axis) and the elbow swivel (about the pole) that the arm of `pose`
    already has, in shaft_hand's conventions, so the next solve can start from them."""
    b1.apply_pose(ctx, pose)
    rig = ctx.rig
    inv = rig.matrix_world.inverted()
    pb = rig.pose.bones
    sh, el, wr = pb["upperarm_l"].head, pb["lowerarm_l"].head, pb["hand_l"].head
    u = (wr - sh).normalized()
    e = (el - sh) - u * (el - sh).dot(u)
    pole = (inv.to_3x3() @ POLE).normalized()
    n1 = (pole - u * u.dot(pole)).normalized()
    n2 = u.cross(n1)
    swivel = math.degrees(math.atan2(e.dot(n2), e.dot(n1)))
    base = (inv @ grip_frame).to_3x3()
    actual = (pb["hand_l"].matrix @ b2.palm_socket("l")).to_3x3()
    m = base.inverted() @ actual
    roll = math.degrees(math.atan2(m[1][0], m[0][0]))
    return roll, swivel


def fist_scan(ctx, pose_rest, left_ankle, place):
    """The least fist height above the rim, and the least contact pivot, that keep the fist clear of the board."""
    shield = ctx.props[b2.SHIELD]
    arms = next(o for o in ctx.skinned if o.name == b2.ARMS_MESH)
    hand = b4.left_hand_mask(arms)
    basis = shield.matrix_basis.copy()
    rows = []
    b1.apply_pose(ctx, pose_rest)
    shoulder = ctx.rig.matrix_world @ ctx.rig.pose.bones["upperarm_l"].head
    try:
        for pitch in FIST_SCAN["pitch_deg"]:
            yaw = FIST_SCAN["yaw_deg"] if pitch else 0.0
            m = shield_rest_matrix(ctx, left_ankle, place["turn_left_deg"], place["left_m"], place["fwd_m"], pitch, yaw)
            for above in FIST_SCAN["above_m"]:
                p_local, axis_local, _top = rim_grip_frame(ctx, m, above, shoulder)
                base = Vector((0.0, 0.0, 1.0)).rotation_difference(axis_local)
                grip = m @ Matrix.Translation(p_local) @ base.to_matrix().to_4x4()
                _pose, rep = solve_hand(ctx, pose_rest, grip)
                shield.matrix_world = m
                bpy.context.view_layer.update()
                pairs = b2.overlap_count(shield, arms, hand)
                co_s, tri_s = b1.ac.world_mesh(shield)
                co_h, _ = b1.ac.world_mesh(arms)
                tree = BVHTree.FromPolygons(co_s.tolist(), tri_s.tolist(), all_triangles=True)
                nearest = min(tree.find_nearest(Vector(co_h[j]))[3] for j in np.where(hand)[0])
                rows.append({"pitch_deg": pitch, "yaw_deg": yaw, "above_m": above, "hand_shield_pairs": pairs,
                             "nearest_mm": round(nearest * 1000, 1), "wrist_bend_deg": rep["wrist_bend_deg"],
                             "swivel_deg": rep["swivel_deg"], "elbow_bend_deg": rep["elbow_bend_deg"]})
    finally:
        shield.matrix_basis = basis
        bpy.context.view_layer.update()
    ok = [r for r in rows if r["hand_shield_pairs"] == 0 and r["nearest_mm"] >= FIST_CLEAR_MM]
    assert ok, "no fist height keeps the fist clear of the board"
    best = min(ok, key=lambda r: (r["above_m"], abs(r["pitch_deg"])))
    return best, rows


def elbow_profile(ctx, pose_rest, m_rest, above_m, shoulder):
    """The rest's own arm profile: over every elbow swivel and fist lean, the hand's roll searched, the pair
    whose elbow sits nearest ELBOW_OUTSIDE_MM outside the shoulder with the wrist inside the grip standard
    and the forearm twist inside TWIST_MAX_DEG."""
    rows = []
    for lean in LEANS:
        p_local, axis_local, _top = rim_grip_frame(ctx, m_rest, above_m, shoulder, lean)
        base = Vector((0.0, 0.0, 1.0)).rotation_difference(axis_local)
        grip = m_rest @ Matrix.Translation(p_local) @ base.to_matrix().to_4x4()
        for s in range(-90, 91, 5):
            b1.apply_pose(ctx, pose_rest)
            best = b2.shaft_hand(ctx, "l", grip, POLE, rolls=np.arange(-180.0, 180.0, 5.0), swivels=[float(s)], refine=False,
                                 pole_weight=0.0, limit=WRIST_LIMIT_DEG)
            b2.apply_arm(ctx, "l", best)
            c = arm_chain(ctx)
            rows.append({"lean_deg": lean, "swivel_deg": float(s), "roll_deg": round(float(best["roll"]), 1),
                         "wrist_bend_deg": round(b2.wrist_bend(ctx, "l"), 2), "forearm_twist_deg": round(float(best["twist"]), 1),
                         "elbow_bend_deg": round(float(best["bend"]), 1),
                         "elbow_outside_shoulder_mm": c["elbow_outside_shoulder_mm"], "elbow_below_shoulder_mm": c["elbow_below_shoulder_mm"],
                         "body_pen": round(float(best["pen"]), 3)})
    ok = [r for r in rows if r["wrist_bend_deg"] <= WRIST_LIMIT_DEG and abs(r["forearm_twist_deg"]) <= TWIST_MAX_DEG
          and r["body_pen"] == 0.0 and r["elbow_below_shoulder_mm"] > 0]
    assert ok, "no swivel and lean keep the wrist inside the grip standard"
    best = min(ok, key=lambda r: (abs(r["elbow_outside_shoulder_mm"] - ELBOW_OUTSIDE_MM), abs(r["lean_deg"])))
    return best, rows


def fist_height(ctx, pose_rest, m_rest, shoulder, profile):
    """With the profile's lean, roll and swivel held, the least fist height that keeps the fist clear of the board."""
    shield = ctx.props[b2.SHIELD]
    arms = next(o for o in ctx.skinned if o.name == b2.ARMS_MESH)
    hand = b4.left_hand_mask(arms)
    basis = shield.matrix_basis.copy()
    rows = []
    try:
        for above in (0.02, 0.025, 0.03, 0.035, 0.04, 0.045, 0.05, 0.06, 0.07):
            p_local, axis_local, _top = rim_grip_frame(ctx, m_rest, above, shoulder, profile["lean_deg"])
            base = Vector((0.0, 0.0, 1.0)).rotation_difference(axis_local)
            grip = m_rest @ Matrix.Translation(p_local) @ base.to_matrix().to_4x4()
            _pose, rep = solve_hand(ctx, pose_rest, grip, profile["roll_deg"], profile["swivel_deg"])
            shield.matrix_world = m_rest
            bpy.context.view_layer.update()
            pairs = b2.overlap_count(shield, arms, hand)
            co_s, tri_s = b1.ac.world_mesh(shield)
            co_h, _ = b1.ac.world_mesh(arms)
            tree = BVHTree.FromPolygons(co_s.tolist(), tri_s.tolist(), all_triangles=True)
            nearest = min(tree.find_nearest(Vector(co_h[j]))[3] for j in np.where(hand)[0])
            c = arm_chain(ctx)
            rows.append({"above_m": above, "hand_shield_pairs": pairs, "nearest_mm": round(nearest * 1000, 1),
                         "wrist_bend_deg": rep["wrist_bend_deg"], "elbow_outside_shoulder_mm": c["elbow_outside_shoulder_mm"]})
    finally:
        shield.matrix_basis = basis
        bpy.context.view_layer.update()
    ok = [r for r in rows if r["hand_shield_pairs"] == 0 and r["nearest_mm"] >= FIST_CLEAR_MM]
    assert ok, "no fist height keeps the leaned fist clear of the board"
    return min(ok, key=lambda r: r["above_m"]), rows


def arm_chain(ctx):
    """Shoulder, elbow, wrist of the left arm (armature space) and the numbers the author looks at."""
    pb = ctx.rig.pose.bones
    sh, el, wr = pb["upperarm_l"].head.copy(), pb["lowerarm_l"].head.copy(), pb["hand_l"].head.copy()
    return {"shoulder": r3(sh), "elbow": r3(el), "wrist": r3(wr),
            "elbow_below_shoulder_mm": round((sh.z - el.z) * 1000, 1),
            "elbow_outside_shoulder_mm": round((el.x - sh.x) * 1000, 1),
            "elbow_behind_shoulder_mm": round((el.y - sh.y) * 1000, 1)}


def support_polygon(ctx):
    """Convex hull (xy) of the sole vertices on the ground, and whether the trunk's mass point lies inside it."""
    co, _ = b1.ac.world_mesh(ctx.feet)
    pts = co[co[:, 2] < b1.GROUND_Z + 0.03][:, :2]
    if len(pts) < 3:
        return None, False
    pts = sorted(set(map(tuple, np.round(pts, 4))))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]
    pb = ctx.rig.pose.bones
    com = pb["pelvis"].head + (pb["neck_01"].head - pb["pelvis"].head) * 0.3
    c = (com.x, com.y)
    inside = all(cross(hull[i], hull[(i + 1) % len(hull)], c) >= 0 for i in range(len(hull)))
    return [round(float(v), 3) for v in c], inside


def build(ctx, option, src_poses, src_mats):
    opt = OPTIONS[option]
    rig, mw = ctx.rig, ctx.rig.matrix_world
    shield = ctx.props[b2.SHIELD]
    inv = mw.inverted()
    start = src_poses[0]
    b1.apply_pose(ctx, start)
    left_ankle = mw @ rig.pose.bones["foot_l"].head
    right_start = mw @ rig.pose.bones["foot_r"].head
    right_end = Vector((opt["right_ankle"][0], opt["right_ankle"][1], right_start.z))
    heading0 = heading_deg(ctx, "r")
    turn_foot(ctx, "r", 5.0)                       # which way a positive turn takes the foot, on the rig
    sign = 1.0 if heading_deg(ctx, "r") < heading0 else -1.0
    turn_total = sign * (heading0 - opt["heading_deg"])
    b1.apply_pose(ctx, start)

    # ---- the legs and the pelvis: one small step of the right foot, the left foot planted
    legs, feet_report = [], []
    for k in range(1, PHASES + 1):
        pose = {n: (q.copy(), l.copy()) for n, (q, l) in src_poses[k - 1].items()}
        if k == 1:
            legs.append(pose)
            b1.apply_pose(ctx, pose)
            feet_report.append({"phase": k, "r_ankle": r3(mw @ rig.pose.bones["foot_r"].head),
                                "r_heading_deg": round(heading_deg(ctx, "r"), 1), "planted": True, "pelvis_offset_m": [0.0, 0.0]})
            continue
        t = ease((k - STEP[0]) / (STEP[1] - STEP[0]))
        in_air = STEP[0] < k < STEP[1]
        u = min(max((k - STEP[0]) / (STEP[1] - STEP[0]), 0.0), 1.0)
        sway = SWAY_M * math.sin(math.pi * u)
        shift = Vector((opt["pelvis_shift"][0] * t + sway, opt["pelvis_shift"][1] * t, 0.0))
        d = pelvis_offset(ctx, pose, shift)
        pose["pelvis"] = (pose["pelvis"][0], pose["pelvis"][1] + d)
        # both legs start from the alert pose's bones: the left never moves, the right is re-solved to its step
        for n in LEG_BONES:
            pose[n] = (start[n][0].copy(), start[n][1].copy())
        b1.apply_pose(ctx, pose)
        turn_foot(ctx, "r", turn_total * t)
        pose = b1.capture(rig)
        target = right_start.lerp(right_end, t)
        target.z = right_start.z + (STEP_LIFT_M * math.sin(math.pi * t) if in_air else 0.0)
        pose = b1.place_feet(ctx, pose, {"l": left_ankle, "r": target}, planted=("l",) if in_air else ("l", "r"))
        legs.append(pose)
        b1.apply_pose(ctx, pose)
        feet_report.append({"phase": k, "r_ankle": r3(mw @ rig.pose.bones["foot_r"].head),
                            "r_heading_deg": round(heading_deg(ctx, "r"), 1), "planted": not in_air,
                            "pelvis_offset_m": [round(shift.x, 4), round(shift.y, 4)]})

    # ---- the shield's rest: searched clear of the body, then the fist height and contact pivot
    place, place_rows = search_rest(ctx, legs[21], left_ankle)
    fist, fist_rows = fist_scan(ctx, legs[21], left_ankle, place)
    m_rest = shield_rest_matrix(ctx, left_ankle, place["turn_left_deg"], place["left_m"], place["fwd_m"],
                                fist["pitch_deg"], fist["yaw_deg"])
    b1.apply_pose(ctx, legs[21])
    shoulder_rest = mw @ rig.pose.bones["upperarm_l"].head
    # the profile (lean, swivel, roll) and the fist height depend on each other: iterate to a fixed point
    above = fist["above_m"]
    for _round in range(4):
        profile, profile_rows = elbow_profile(ctx, legs[SETTLE - 1], m_rest, above, shoulder_rest)
        height, height_rows = fist_height(ctx, legs[SETTLE - 1], m_rest, shoulder_rest, profile)
        if height["above_m"] == above:
            break
        above = height["above_m"]
    fist = dict(fist, above_m=height["above_m"], nearest_mm=height["nearest_mm"], wrist_bend_deg=height["wrist_bend_deg"], leaned=True)
    rim_local, rim_axis_local, top = rim_grip_frame(ctx, m_rest, fist["above_m"], shoulder_rest, profile["lean_deg"])
    m_shield0 = mw @ src_mats[0]
    b1.apply_pose(ctx, start)                      # the carry grip is read on the alert pose, not the last solve
    hand_socket0 = m_shield0.inverted() @ (mw @ rig.pose.bones["hand_l"].matrix @ b2.palm_socket("l"))
    bulge_dir = (Vector((1.0, 0.0, 0.0)) + b2.FRONT).normalized()
    shield_mats = []
    for k in range(1, PHASES + 1):
        s = ease((min(k, SETTLE) - 1) / (SETTLE - 1))
        s_rot = ease((min(k, SETTLE) - ROTATE_FROM) / (SETTLE - ROTATE_FROM))
        q = m_shield0.to_quaternion().slerp(m_rest.to_quaternion(), s_rot)
        t = m_shield0.translation.lerp(m_rest.translation, s) + bulge_dir * (PATH_BULGE_M * math.sin(math.pi * s))
        shield_mats.append(inv @ (Matrix.Translation(t) @ q.to_matrix().to_4x4()))

    # ---- the left arm from the shield: near the previous phase, then smoothed into the rest profile and held
    slide_side = 1.0 if hand_socket0.translation.y >= 0.0 else -1.0       # the board's arm side, in its own frame

    def grip_frame(k):
        h = ease((k - HAND_TO_RIM[0]) / (HAND_TO_RIM[1] - HAND_TO_RIM[0]))
        p_local = (hand_socket0.translation.lerp(rim_local, h)
                   + Vector((0.0, slide_side * SLIDE_CLEAR_M * math.sin(math.pi * h), SLIDE_LIFT_M * math.sin(math.pi * h))))
        z_local = hand_socket0.to_3x3().col[2].normalized().slerp(rim_axis_local, h).normalized()
        base = Vector((0.0, 0.0, 1.0)).rotation_difference(z_local)
        return (mw @ shield_mats[k - 1]) @ Matrix.Translation(p_local) @ base.to_matrix().to_4x4()

    # the elbow swivel runs on a schedule from the alert arm's own value into the profile's; the roll is
    # searched near its own schedule, so the wrist can stay small; then both are smoothed and held
    roll0, swivel0 = arm_params(ctx, legs[0], grip_frame(2))
    roll1, swivel1 = profile["roll_deg"], profile["swivel_deg"]
    roll1 = roll0 + wrap(roll1 - roll0)                       # the shorter way round
    first = [None]
    for k in range(2, SETTLE + 1):
        h = ease((k - HAND_TO_RIM[0]) / (HAND_TO_RIM[1] - HAND_TO_RIM[0]))
        r_s, s_s = roll0 + (roll1 - roll0) * h, swivel0 + (swivel1 - swivel0) * h
        b1.apply_pose(ctx, legs[k - 1])
        best = b2.shaft_hand(ctx, "l", grip_frame(k), POLE, rolls=wrap(np.arange(r_s - 25.0, r_s + 25.1, 5.0)), swivels=[s_s],
                             refine=False, pole_weight=POLE_WEIGHT, limit=WRIST_LIMIT_DEG)
        first.append({"roll_deg": float(best["roll"]), "swivel_deg": float(s_s), "wrist_bend_deg": round(float(best["wrist_deg"]), 2)})
    first[-1] = dict(first[-1], roll_deg=roll1, swivel_deg=swivel1)       # the transfer ends in the profile
    rolls = smooth_series([r["roll_deg"] for r in first[1:]])
    swivels = smooth_series([r["swivel_deg"] for r in first[1:]])
    phases, hand_reps = [legs[0]], [None]
    for k in range(2, PHASES + 1):
        i = min(k, SETTLE) - 2
        pose, rep = solve_hand(ctx, legs[k - 1], grip_frame(k), float(rolls[i]), float(swivels[i]))
        rep["first_pass"] = first[k - 1] if k <= SETTLE else None
        phases.append(pose)
        hand_reps.append(rep)

    # ---- checks
    geo = b4.geometry_checks(ctx, phases, shield_mats)
    extras = b2.PhaseObjects(ctx, {shield: shield_mats})
    chain, wrists, knees, balance, spear_butt = [], [], [], [], []
    for i, pose in enumerate(phases):
        b1.apply_pose(ctx, pose)
        extras(i)
        chain.append(arm_chain(ctx))
        wrists.append(round(b2.wrist_bend(ctx, "l"), 2))
        knees.append(b1.knee_elbow(ctx, pose))
        com, inside = support_polygon(ctx)
        balance.append({"com_xy": com, "inside": inside})
        butt, _tip = b2.spear_points(ctx)
        spear_butt.append(round((butt.z - b1.GROUND_Z) * 1000, 1))
    extras.restore()
    feet = b1.check_feet(ctx, phases, plants={"l": [(0, PHASES - 1)], "r": [(0, STEP[0] - 1), (STEP[1] - 1, PHASES - 1)]})
    elbow = b3.elbow_path(ctx, phases, "l", cyclic=False)
    still = range(SETTLE - 1, PHASES)
    changed = {}
    for n in b1.BODY:
        d = max(b1.pose_angle(a, b, bones=[n]) for a, b in zip(phases, src_poses))
        loc = max((a[n][1] - b[n][1]).length for a, b in zip(phases, src_poses)) * 1000
        if d > 0.01 or loc > 0.1:
            changed[n] = {"max_rotation_deg": round(d, 2), "max_location_mm": round(loc, 1)}
    checks = {
        "hand_shield_triangle_pairs": geo["hand_shield_triangle_pairs"],
        "nearest_hand_shield_mm": geo["nearest_hand_shield_mm"],
        "shield_body_triangle_pairs": geo["shield_body_triangle_pairs"],
        "shield_spear_triangle_pairs": geo["shield_spear_triangle_pairs"],
        "shield_low_mm": geo["shield_low_mm"],
        "spear_butt_mm": spear_butt,
        "left_wrist_bend_deg": wrists,
        "left_wrist_bend_deg_max_from_phase_%d" % HAND_TO_RIM[1]: max(wrists[HAND_TO_RIM[1] - 1:]),
        "left_arm_chain": chain,
        "elbow_below_shoulder_mm": [c["elbow_below_shoulder_mm"] for c in chain],
        "elbow_outside_shoulder_mm": [c["elbow_outside_shoulder_mm"] for c in chain],
        "left_elbow_path": {k: v for k, v in elbow.items() if k != "step_mm"},
        "left_elbow_step_mm": elbow["step_mm"],
        "knee_elbow": knees,
        "joint_limits": {"knee_max": max(max(k["knee_l"], k["knee_r"]) for k in knees),
                         "elbow_max": max(max(k["elbow_l"], k["elbow_r"]) for k in knees),
                         "pass": all(0.0 <= k[j] <= (140.0 if j.startswith("knee") else 145.0) for k in knees for j in k)},
        "max_step_deg": b1.max_step_deg(phases),
        "loop_seam_phase32_vs_12_deg": b1.pose_angle(phases[SETTLE - 1], phases[PHASES - 1]),
        "feet": feet, "feet_report": feet_report,
        "balance_still_phases_inside": all(balance[i]["inside"] for i in still),
        "balance": balance,
        "hand_on_rim": hand_reps,
        "bones_changed_from_C": changed,
        "shield_placement": {"chosen": place, "fist": fist, "search": place_rows, "fist_scan": fist_rows},
        "elbow_profile": {"chosen": profile, "scan": profile_rows},
        "fist_height": {"chosen": height, "scan": height_rows},
    }
    placed = {"m_rest_world": [[round(v, 6) for v in row] for row in m_rest], "rim_top_world": r3(top),
              "left_ankle": r3(left_ankle), "right_ankle_end": r3(right_end),
              "right_heading_deg_start_end": [round(heading0, 1), opt["heading_deg"]],
              "shield_turn_left_deg": place["turn_left_deg"], "shield_low_from_left_ankle_m": [place["left_m"], place["fwd_m"]],
              "contact_pivot_deg": [fist["pitch_deg"], fist["yaw_deg"]], "fist_above_rim_m": fist["above_m"],
              "elbow_profile": profile}
    return phases, shield_mats, checks, placed


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    which = [o for o in OPTIONS if o in argv] or list(OPTIONS)
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    b2.attach_spear_to_palm(ctx)
    data, src_poses, src_mats, src_sha = load_source()
    for option in which:
        phases, shield_mats, checks, placed = build(ctx, option, src_poses, src_mats)
        out = HERE / option
        out.mkdir(parents=True, exist_ok=True)
        b1.DATA = b2.DATA = out
        b1.WORK = b2.WORK = out / "work"
        name = f"Hoplite_B6_Rest_Relaxed_{option}_Phases"
        meta = {**{k: v for k, v in data["meta"].items() if k not in ("checks", "objects_armature_space_4x4_row_major", "lateral_ease", "shield_rest")},
                "source": {"file": SOURCE.relative_to(b1.ART.parent).as_posix(), "action": SOURCE_ACTION, "sha256": src_sha},
                "option": {option: OPTIONS[option]}, "step": STEP, "step_lift_m": STEP_LIFT_M, "sway_m": SWAY_M,
                "hand_to_rim": HAND_TO_RIM, "path_bulge_m": PATH_BULGE_M, "tilt_back_deg": TILT_BACK_DEG,
                "comfort_from_shoulder_m": r3(COMFORT), "pole": r3(POLE), "pole_weight": POLE_WEIGHT,
                "wrist_limit_deg": WRIST_LIMIT_DEG, "roll_window_deg": ROLL_WINDOW, "swivel_window_deg": SWIVEL_WINDOW,
                "placed": placed,
                "objects_armature_space_4x4_row_major": {b2.SHIELD: [[round(v, 6) for row in m for v in row] for m in shield_mats]}}
        path = b2.save_state("rest", {name: (list(range(1, PHASES + 1)), phases)}, meta)
        (out / "checks.json").write_text(json.dumps(checks, indent=1), encoding="utf-8")
        summary = {k: checks[k] for k in ("hand_shield_triangle_pairs", "nearest_hand_shield_mm", "shield_body_triangle_pairs",
                                          "shield_spear_triangle_pairs", "left_wrist_bend_deg", "elbow_below_shoulder_mm",
                                          "elbow_outside_shoulder_mm", "left_elbow_path", "joint_limits", "max_step_deg",
                                          "loop_seam_phase32_vs_12_deg", "feet", "balance_still_phases_inside", "bones_changed_from_C")}
        summary["shield_low_mm_12_on"] = [min(checks["shield_low_mm"][SETTLE - 1:]), max(checks["shield_low_mm"][SETTLE - 1:])]
        summary["spear_butt_mm_12_on"] = [min(checks["spear_butt_mm"][SETTLE - 1:]), max(checks["spear_butt_mm"][SETTLE - 1:])]
        summary["hand_rim_roll_swivel"] = [(r["roll_deg"], r["swivel_deg"]) if r else None for r in checks["hand_on_rim"]]
        summary["elbow_bend_deg"] = [r["elbow_bend_deg"] if r else None for r in checks["hand_on_rim"]]
        summary["balance_com"] = [b["com_xy"] for b in checks["balance"][SETTLE - 1:SETTLE]]
        summary["placed"] = placed
        summary["fist_scan_ok"] = [r for r in checks["shield_placement"]["fist_scan"] if r["hand_shield_pairs"] == 0][:6]
        print(f"## OPTION {option} {path}", flush=True)
        print(f"## SUMMARY {option} " + json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
