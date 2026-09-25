"""Close-until-contact power grip on an upright spear, solved on a copy of any spearman base.

From the repo root (headless Blender 4.4), on Sol's aligned-knuckle candidate:

    blender --background -t 2 --factory-startup --python-exit-code 1 \
        art/shared_humanoid/candidates/grip_pose_search/Byzantine_Spear_AlignedKnuckles_CANDIDATE.blend \
        --python art/shared_humanoid/candidates/grip_wrap_solver/solve_grip.py -- build

On another base, name the objects and an output folder (python ... -- --help):

    ... <base.blend> --python .../solve_grip.py -- build --out-dir <folder> \
        --rig Shared_Humanoid_CC0_Rig --arms Male_Peasant_Arms --spear Byzantine_Right_Hand_Spear \
        --side r --frame 16

`build` saves <out-name>.blend, attachment_frames_power_grip.json and
solve_report.json in the output folder; the opened base is only read and is
never overwritten. `scan` tries several shaft positions and writes
scan_report*.json and scan/*.png; `spread_scan` tries pinky spreads.

Method, per the grip brief:
1. Keep the base's shoulder and elbow solution. Only finger, thumb and hand_r
   rotation channels change; no mesh, skin weight, location or scale is edited.
2. Every digit joint has a flexion axis from REST geometry
   (grip_enclosure.flexion_axes), valid for a straight T-pose rest and for a
   curled standing rest. The sign is verified on the index finger: +20 degrees
   at its knuckle must move the tip toward the palm.
3. Turn hand_r about the wrist joint until the knuckle row is vertical, so the
   spear laid parallel to it stands upright (--leaning skips this).
4. Open the digits: every finger joint and thumb_02/03 straight in line with
   its parent (grip_enclosure.rest_curl_deg), thumb_01 as in the base pose,
   keeping any non-flexion part of the base pose. Lay the shaft axis parallel to
   the knuckle row on the palmar side, --back-mm toward the wrist, and bisect its
   depth until the palm skin is PALM_GAP_M from the shaft.
5. Per finger, close the proximal joint until that finger's skin is
   CONTACT_GAP_M from the shaft, then the middle joint, then the distal joint:
   each joint walks its path in PATH_STEP_DEG steps to the first touch and
   bisects inside that step. The flexing phalanx's own joint-crease skin (first
   CREASE_FRACTION of the bone) is not a contact surface, but it may press at
   most CREASE_MAX_DEPTH_M into the shaft. Then close thumb_01/02/03 on the
   shaft or on the index/middle finger the same way; thumb_01 first opens if
   the base pose already touches, and a thumb joint that meets nothing settles
   where it comes closest.
6. Flexing the fingers pulls the palm-crease skin away from the shaft, so steps
   4-5 repeat with the closed hand's palm until the palm still touches.
"""

import argparse
import hashlib
import json
import sys
from math import atan2, degrees, radians
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ART = HERE.parents[2]
REPO = ART.parent
sys.path.insert(0, str(ART / "tools"))
sys.path.insert(0, str(ART / "hoplite" / "shared_spearman"))
import attachment_sockets as sockets  # noqa: E402
import grip_enclosure as ge  # noqa: E402
import grip_quality  # noqa: E402
import semantic_rig  # noqa: E402
from hand_grip import _maximum_edge_strain  # noqa: E402

SHAFT_RADIUS_M = 0.0165
CONTACT_GAP_M = 0.00025       # a digit stops when its skin is this far from the shaft face
PALM_GAP_M = 0.00025          # the shaft depth stops when the palm skin is this far from it
PALM_TOLERANCE_M = 0.0003     # accepted closed-hand palm gap: PALM_GAP_M +/- this
CREASE_FRACTION = 0.35
CREASE_MAX_DEPTH_M = 0.0005   # ...but that crease skin may press at most this far into the shaft
                              # (Sol's gate reads the octagon as a 16.5 mm cylinder, ~1.4 mm proud of its flats)
SCAN_BACK_MM = (12, 16, 18, 20, 22, 24, 26, 28)
MAX_FLEX_DEG = {1: 100.0, 2: 110.0, 3: 90.0}        # finger joints, from straight
THUMB_MAX_FLEX_DEG = {1: 60.0, 2: 80.0, 3: 90.0}    # thumb_01 from the base pose, 02/03 from straight
THUMB_BASE_MAX_OPEN_DEG = 40.0
BISECT_STEPS = 22
PATH_STEP_DEG = 5.0
MAX_ROUNDS = 10
PROP_SOCKET = "spear_main_grip"
FINGERS = ge.FINGERS


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="solve_grip.py", description=__doc__.split("\n")[0])
    parser.add_argument("mode", nargs="?", default="build", choices=("build", "scan", "spread_scan"))
    parser.add_argument("--out-dir", default=str(HERE), help="folder for the blend, manifest and reports")
    parser.add_argument("--out-name", default="Byzantine_Spear_PowerGrip_CANDIDATE.blend")
    parser.add_argument("--rig", default="Shared_Humanoid_CC0_Rig")
    parser.add_argument("--arms", default="Male_Peasant_Arms", help="skinned mesh that carries the hand")
    parser.add_argument("--spear", default="Byzantine_Right_Hand_Spear")
    parser.add_argument("--side", default="r", choices=("r", "l"))
    parser.add_argument("--frame", type=int, default=16, help="standing frame of the base")
    parser.add_argument("--back-mm", type=float, default=20.0,
                        help="shaft centre toward the wrist from the knuckle line (chosen by scan)")
    parser.add_argument("--grip-height-m", type=float, default=None,
                        help="prop-local grip height if the spear lacks grip_height_from_butt_m")
    parser.add_argument("--leaning", action="store_true", help="keep the base wrist; spear follows its row")
    parser.add_argument("--neighbours", action="store_true",
                        help="rejected trial: each finger also stops on the finger closed before it")
    return parser.parse_args(argv)


ARGS = parse_args()
SIDE = ARGS.side
OUT_DIR = Path(ARGS.out_dir).resolve()
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT = OUT_DIR / ARGS.out_name
MANIFEST = OUT_DIR / "attachment_frames_power_grip.json"
SOURCE = Path(bpy.data.filepath).resolve()
assert SOURCE.is_file(), "open the base .blend before running the solver"
assert OUTPUT != SOURCE, "refusing to overwrite the base file"
SIDE_WORD = "right" if SIDE == "r" else "left"
HAND_ROLE = f"{SIDE_WORD}_hand"
BODY_SOCKET = f"{SIDE_WORD}_palm_power_grip"
BODY_MARKER = f"SOCKET.{SIDE_WORD.capitalize()}Palm.PowerGrip"


def repo_path(path):
    try:
        return Path(path).resolve().relative_to(REPO).as_posix()
    except ValueError:
        return str(path)


scene = bpy.context.scene
scene.frame_set(ARGS.frame)
rig = bpy.data.objects[ARGS.rig]
arms = bpy.data.objects[ARGS.arms]
spear = bpy.data.objects[ARGS.spear]
HAND = f"hand_{SIDE}"
DETACHED_ACTION = None
if rig.animation_data and rig.animation_data.action:
    # A static candidate: keep the standing frame's pose, drop the action so it cannot overwrite it.
    DETACHED_ACTION = rig.animation_data.action.name
    held = {pb.name: (pb.location.copy(), pb.rotation_quaternion.copy(), pb.scale.copy()) for pb in rig.pose.bones}
    rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.location, pb.rotation_quaternion, pb.scale = held[pb.name]
    bpy.context.view_layer.update()
REPARENTED_SPEAR = False
if not (spear.parent == rig and spear.parent_type == "BONE" and spear.parent_bone == HAND):
    kept = spear.matrix_world.copy()
    spear.parent, spear.parent_type, spear.parent_bone = rig, "BONE", HAND
    spear.matrix_world = kept
    REPARENTED_SPEAR = True
# A parent inverse left over from earlier parenting can carry scale or shear (for example after a
# rest-pose rebuild); then a rigid hand-local socket is not representable. Identity keeps it exact.
RESET_PARENT_INVERSE = max(abs(a - b) for ra, rb in zip(spear.matrix_parent_inverse, Matrix.Identity(4))
                           for a, b in zip(ra, rb)) > 1e-6
if RESET_PARENT_INVERSE:
    kept = spear.matrix_world.copy()
    spear.matrix_parent_inverse = Matrix.Identity(4)
    spear.matrix_world = kept
    bpy.context.view_layer.update()
if ARGS.grip_height_m is not None:
    spear["grip_height_from_butt_m"] = ARGS.grip_height_m
GRIP_LOCAL = Vector((0.0, 0.0, float(spear["grip_height_from_butt_m"])))
dominant = ge.dominant_groups(arms)
regions = ge.region_indices(dominant, SIDE)
AXES = ge.flexion_axes(rig, arms, SIDE)
REST_CURL = ge.rest_curl_deg(rig, AXES, SIDE)
DIGIT_BONES = [f"{d}_{s:02d}_{SIDE}" for d in ge.DIGITS for s in (1, 2, 3)]
OPEN = {name: -radians(REST_CURL[name]) for name in DIGIT_BONES}  # straight; thumb_01: base pose
_hand = rig.pose.bones[HAND]
SOURCE_POSE = {name: rig.pose.bones[name].rotation_quaternion.copy() for name in DIGIT_BONES}
SOURCE_HAND = (_hand.location.copy(), _hand.rotation_quaternion.copy(), _hand.scale.copy())
SOURCE_SPEAR = spear.matrix_world.copy()
_mesh_to_armature = rig.matrix_world.inverted() @ arms.matrix_world
assert max(abs(a - b) for ra, rb in zip(_mesh_to_armature, Matrix.Identity(4)) for a, b in zip(ra, rb)) < 1e-6, \
    "the hand mesh must share the rig's object transform"
REST = np.array([tuple(v.co) for v in arms.data.vertices])  # mesh space is armature space
WORLD_DOWN_ARMATURE = (rig.matrix_world.to_3x3().inverted() @ Vector((0.0, 0.0, -1.0))).normalized()


def along_fraction(digit, segment):
    bone = rig.data.bones[f"{digit}_{segment:02d}_{SIDE}"]
    ids = regions[(digit, segment)]
    d = np.array((bone.tail_local - bone.head_local).normalized())
    return ids, ((REST[ids] - np.array(bone.head_local)) @ d) / bone.length


def stop_ids(digit, segment):
    ids, fraction = along_fraction(digit, segment)
    parts = [ids[fraction >= CREASE_FRACTION]]
    parts += [regions[(digit, s)] for s in range(segment + 1, 4)]
    return np.concatenate(parts)


def crease_ids(digit, segment):
    ids, fraction = along_fraction(digit, segment)
    return ids[fraction < CREASE_FRACTION]


def update():
    bpy.context.view_layer.update()


def evaluated_coords(local=False):
    evaluated = arms.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    co = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", co)
    evaluated.to_mesh_clear()
    co = co.reshape(-1, 3)
    if local:
        return co
    world = np.array(evaluated.matrix_world)
    return co @ world[:3, :3].T + world[:3, 3]


def swing_twist(q, axis):
    """q = swing @ twist, where twist rotates about `axis`; returns (swing, twist angle)."""
    angle = 2.0 * atan2(Vector((q.x, q.y, q.z)).dot(axis), q.w)
    return q @ Quaternion(axis, angle).inverted(), angle


SWING, SOURCE_TWIST = {}, {}
for _name in DIGIT_BONES:
    SWING[_name], SOURCE_TWIST[_name] = swing_twist(SOURCE_POSE[_name], AXES[_name])


def twist_of(name):
    return swing_twist(rig.pose.bones[name].rotation_quaternion, AXES[name])[1]


def flexion_deg(name, twist):
    """Flexion from straight (thumb_01: from the base pose)."""
    return degrees(twist - OPEN[name])


_REST_PALM = ge.hand_rest_frame(rig, SIDE)["palm"]
PINKY_SPREAD_AXIS = (rig.data.bones[f"pinky_01_{SIDE}"].matrix_local.to_3x3().inverted() @ _REST_PALM).normalized()
PINKY_SPREAD = {"deg": 0.0}


def set_twist(name, angle_rad):
    q = SWING[name] @ Quaternion(AXES[name], angle_rad)
    if name == f"pinky_01_{SIDE}" and PINKY_SPREAD["deg"]:
        # + about the rest palm normal turns the pinky toward the ulnar side, away from the ring.
        q = Quaternion(PINKY_SPREAD_AXIS, radians(PINKY_SPREAD["deg"])) @ q
    rig.pose.bones[name].rotation_quaternion = q


def restore_source_pose():
    """Channel by channel: writing matrix_basis would re-derive scale with float round-off."""
    for name, q in SOURCE_POSE.items():
        rig.pose.bones[name].rotation_quaternion = q
    _hand.location, _hand.rotation_quaternion, _hand.scale = SOURCE_HAND
    spear.matrix_world = SOURCE_SPEAR
    update()


def stand_knuckle_row_upright():
    """Turn the hand about the wrist joint so the index-to-pinky knuckle row is vertical.

    Only the hand bone's rotation channel changes: its location and scale stay
    as the base left them, so the wrist joint cannot move. A non-uniform pose
    scale further up the arm bends the mapping from basis to armature
    rotations slightly, hence the repeated correction.
    """
    hand = _hand
    wrist = hand.head.copy()
    source_q = hand.rotation_quaternion.copy()
    location, scale = hand.location.copy(), hand.scale.copy()

    def row():
        return (rig.pose.bones[f"pinky_01_{SIDE}"].head - rig.pose.bones[f"index_01_{SIDE}"].head).normalized()

    initial_error = degrees(row().angle(WORLD_DOWN_ARMATURE))
    for _ in range(12):
        turn = row().rotation_difference(WORLD_DOWN_ARMATURE)
        if degrees(turn.angle) < 0.01:
            break
        # pose matrix = frame @ R(q) @ S; express the armature-space turn axis in `frame`.
        frame = (hand.matrix.to_3x3() @ Matrix.Diagonal(hand.scale).inverted()
                 @ hand.rotation_quaternion.to_matrix().inverted())
        axis = (frame.inverted() @ turn.axis).normalized()
        hand.rotation_quaternion = Quaternion(axis, turn.angle) @ hand.rotation_quaternion
        update()
    moved = (hand.head - wrist).length
    assert moved < 1e-6 and degrees(row().angle(WORLD_DOWN_ARMATURE)) < 0.01, (moved, row())
    assert (hand.location - location).length == 0 and (hand.scale - scale).length == 0
    return {"knuckle_row_from_vertical_before_deg": initial_error,
            "wrist_turn_deg": degrees(source_q.rotation_difference(hand.rotation_quaternion).angle),
            "wrist_joint_moved_m": moved}


def open_all_digits():
    for name in DIGIT_BONES:
        set_twist(name, OPEN[name])
    update()


def axis_report():
    """Rest-geometry axes against the rig's local X, the rest bends, and the base pose's flexion."""
    return {name: {
        "axis_local": [round(v, 6) for v in AXES[name]],
        "angle_to_local_x_deg": round(degrees(AXES[name].angle(Vector((1, 0, 0)))), 3),
        "rest_bend_from_straight_deg": round(REST_CURL[name], 3),
        "base_pose_flexion_deg": round(flexion_deg(name, SOURCE_TWIST[name]), 3),
        "base_pose_non_flexion_swing_deg": round(degrees(SWING[name].angle), 3),
    } for name in DIGIT_BONES}


def verify_flexion_sign():
    """Straighten the index finger, then flex its knuckle by +20 deg: the tip must move palmward."""
    for segment in (1, 2, 3):
        name = f"index_{segment:02d}_{SIDE}"
        set_twist(name, OPEN[name])
    update()
    palm = np.array(ge.hand_world_frame(rig, SIDE)["palm"])
    ids = np.concatenate([regions[("index", s)] for s in (2, 3)])
    tip_before = np.array(rig.matrix_world @ rig.pose.bones[f"index_03_{SIDE}"].tail)
    skin_before = evaluated_coords()[ids].mean(axis=0)
    set_twist(f"index_01_{SIDE}", OPEN[f"index_01_{SIDE}"] + radians(20.0))
    update()
    tip_after = np.array(rig.matrix_world @ rig.pose.bones[f"index_03_{SIDE}"].tail)
    skin_after = evaluated_coords()[ids].mean(axis=0)
    result = {
        "bone": f"index_01_{SIDE}",
        "test_rotation_deg": 20.0,
        "tip_displacement_toward_palm_m": float((tip_after - tip_before) @ palm),
        "skin_centroid_displacement_toward_palm_m": float((skin_after - skin_before) @ palm),
    }
    result["positive_angle_flexes"] = (result["tip_displacement_toward_palm_m"] > 0.005
                                       and result["skin_centroid_displacement_toward_palm_m"] > 0.003)
    assert result["positive_angle_flexes"], result
    restore_source_pose()
    return result


def hand_matrix():
    """World matrix of the posed hand bone, including any rig scale; sockets live in it."""
    return rig.matrix_world @ _hand.matrix


def socket_for(depth_m, back_m):
    """Hand-local socket: shaft axis parallel to the knuckle row, `depth_m` palmar, `back_m` wristward.

    Built in the hand bone's own frame, as attachment_sockets does, so the prop
    inherits exactly the parent scale a socket attachment gives it.
    """
    frame = ge.hand_world_frame(rig, SIDE)
    toward_wrist = frame["palm"].cross(frame["row"]).normalized()
    if toward_wrist.dot(frame["wrist"] - frame["centre"]) < 0:
        toward_wrist.negate()
    centre = frame["centre"] + frame["palm"] * depth_m + toward_wrist * back_m
    up = -frame["row"]  # pinky -> index; the index knuckle is uppermost
    hand = hand_matrix()
    z_local = (hand.to_3x3().inverted() @ up).normalized()
    # The base spear's roll as a pure rotation in this hand frame (the hand matrix may carry shear).
    current = (hand.inverted() @ SOURCE_SPEAR @ Matrix.Translation(GRIP_LOCAL)).to_quaternion().to_matrix()
    rotation = (current @ Vector((0, 0, 1))).rotation_difference(z_local).to_matrix() @ current
    return Matrix.Translation(hand.inverted() @ centre) @ rotation.to_4x4()


def place_shaft(depth_m, back_m):
    local = socket_for(depth_m, back_m)
    target = hand_matrix() @ local @ Matrix.Translation(-GRIP_LOCAL)
    spear.matrix_world = target
    update()
    error = max(abs(a - b) for ra, rb in zip(spear.matrix_world, target) for a, b in zip(ra, rb))
    assert error < 1e-5, error
    return local


def palmar_palm_ids(co):
    frame = ge.hand_world_frame(rig, SIDE)
    ids = regions["palm"]
    return ids[(co[ids] - np.array(frame["centre"])) @ np.array(frame["palm"]) > 0]


def min_gap(shaft, co, ids):
    ids = ids[shaft.in_span(co[ids])]
    return float(shaft.signed_distance(co[ids]).min()) if len(ids) else float("inf")


def palm_clearance(shaft, co):
    """> 0 while the palmar palm skin is more than PALM_GAP_M from the shaft.

    Tried and rejected: also holding the closed hand's finger-base creases to
    CREASE_MAX_DEPTH_M. On Sol's candidate it backed the shaft off to a 1.5 mm
    palm gap and cut coverage from 300 to 262 degrees (README, trials).
    """
    return min_gap(shaft, co, palmar_palm_ids(co)) - PALM_GAP_M


def solve_depth(back_m, co):
    """Bisect the palmar shaft depth until palm_clearance for the hand in `co` is zero."""
    def clearance(depth):
        place_shaft(depth, back_m)
        return palm_clearance(ge.Shaft(spear), co)

    low, high = 0.0, 0.08
    assert clearance(low) < 0 < clearance(high)
    for _ in range(BISECT_STEPS):
        middle = 0.5 * (low + high)
        if clearance(middle) < 0:
            low = middle
        else:
            high = middle
    return high


def bisect_joint(name, moving_ids, gap_fn, max_deg, *, crease=(), may_open_deg=0.0, closest=False):
    """Flexion at the first touch on the closing path from open to open + max.

    The path is walked in PATH_STEP_DEG steps to the first step that touches
    (moving skin within CONTACT_GAP_M), then bisected inside that step.
    `crease` (the flexing phalanx's own joint-crease skin) is not a contact
    surface, but it may press at most CREASE_MAX_DEPTH_M into the target, or no
    deeper than it already is when open. With may_open_deg a joint that already
    touches in its open pose first opens in 5-degree steps (up to that far).
    With `closest`, a joint that meets nothing up to its limit settles where it
    comes closest instead of staying fully flexed.
    """
    crease = np.asarray(crease, dtype=np.int64)

    def raw(angle):
        set_twist(name, angle)
        update()
        co = evaluated_coords()
        return gap_fn(co, moving_ids), (gap_fn(co, crease) if len(crease) else float("inf"))

    low, high = OPEN[name], OPEN[name] + radians(max_deg)
    skin_open, crease_open = raw(low)
    floor = min(-CREASE_MAX_DEPTH_M, crease_open - CONTACT_GAP_M)

    def clearance(angle):  # > 0 clear, <= 0 touching
        skin, crease_gap = raw(angle)
        return min(skin - CONTACT_GAP_M, crease_gap - floor)

    clear_open = min(skin_open - CONTACT_GAP_M, crease_open - floor)
    opened = 0.0
    while clear_open <= 0 and opened < may_open_deg:
        opened += 5.0
        low = OPEN[name] - radians(opened)
        clear_open = clearance(low)
    if clear_open <= 0:
        return {"flexion_deg": flexion_deg(name, low), "status": "contact_when_open",
                "gap_m": raw(low)[0], "opened_first_deg": opened}
    # Walk the closing path in PATH_STEP_DEG steps to the FIRST touch: a path that enters
    # something and leaves it again would fool a plain bisection over the whole range.
    limit, previous, samples = high, low, []
    while previous < limit:
        angle = min(previous + radians(PATH_STEP_DEG), limit)
        value = clearance(angle)
        samples.append((angle, value))
        if value <= 0:
            low, high = previous, angle
            break
        previous = angle
    else:
        if not closest:
            return {"flexion_deg": flexion_deg(name, limit), "status": "no_contact_at_max",
                    "gap_m": raw(limit)[0]}
        best = min(samples, key=lambda sample: sample[1])[0]
        skin, crease_gap = raw(best)
        return {"flexion_deg": flexion_deg(name, best), "status": "closest_approach", "gap_m": skin,
                "crease_gap_m": crease_gap, "opened_first_deg": opened}
    for _ in range(BISECT_STEPS):
        middle = 0.5 * (low + high)
        if clearance(middle) > 0:
            low = middle
        else:
            high = middle
    skin, crease_gap = raw(low)
    return {"flexion_deg": flexion_deg(name, low), "status": "contact", "gap_m": skin, "crease_gap_m": crease_gap,
            "stopped_by": "crease" if crease_gap - floor < skin - CONTACT_GAP_M else "skin",
            "opened_first_deg": opened}


def digit_tree(co, digit):
    _, tris = ge.world_mesh(arms)
    ids = np.concatenate([regions[(digit, s)] for s in (1, 2, 3)])
    keep = tris[np.isin(tris, ids).all(axis=1)]
    return BVHTree.FromPolygons(co.tolist(), keep.tolist(), all_triangles=True)


def solve_fingers(shaft):
    """Close index, middle, ring, pinky in turn; with --neighbours a finger
    also stops on the skin of the finger closed just before it."""
    results = {}
    previous = None
    for digit in FINGERS:
        neighbour = digit_tree(evaluated_coords(), previous) if ARGS.neighbours and previous else None

        def gap(co, ids, neighbour=neighbour):
            value = min_gap(shaft, co, ids)
            if neighbour is not None:
                value = min(value, float(ge._signed_to_skin(neighbour, co[ids]).min()))
            return value

        results[digit] = {segment: bisect_joint(f"{digit}_{segment:02d}_{SIDE}", stop_ids(digit, segment),
                                                gap, MAX_FLEX_DEG[segment], crease=crease_ids(digit, segment))
                          for segment in (1, 2, 3)}
        previous = digit
    return results


def solve_thumb(shaft):
    """Close the thumb on the shaft or on the index/middle middle and distal phalanges.

    The palm is an obstacle too for thumb_02/03, so a thumb that misses both
    targets stops on the palm instead of curling through it.
    """
    co = evaluated_coords()
    _, tris = ge.world_mesh(arms)

    def tree(ids):
        keep = tris[np.isin(tris, ids).all(axis=1)]
        return BVHTree.FromPolygons(co.tolist(), keep.tolist(), all_triangles=True)

    finger_tree = tree(np.concatenate([regions[(d, s)] for d in ("index", "middle") for s in (2, 3)]))
    palm_tree = tree(regions["palm"])

    def gap_to(targets):
        def gap(co_now, moving):
            skin = min(float(ge._signed_to_skin(t, co_now[moving]).min()) for t in targets)
            return min(min_gap(shaft, co_now, moving), skin)
        return gap

    return {segment: bisect_joint(f"thumb_{segment:02d}_{SIDE}", stop_ids("thumb", segment),
                                  gap_to([finger_tree] if segment == 1 else [finger_tree, palm_tree]),
                                  THUMB_MAX_FLEX_DEG[segment], crease=crease_ids("thumb", segment),
                                  may_open_deg=THUMB_BASE_MAX_OPEN_DEG if segment == 1 else 0.0,
                                  closest=True)
            for segment in (1, 2, 3)}


# --------------------------------------------------------------------------- strain

def rest_coords_local():
    """Armature in rest position; must reproduce the bind mesh exactly."""
    rig.data.pose_position = "REST"
    update()
    co = evaluated_coords(local=True)
    rig.data.pose_position = "POSE"
    update()
    assert np.abs(co - REST).max() < 1e-5, np.abs(co - REST).max()
    return co


# --------------------------------------------------------------------------- solve

def solve(back_m):
    restore_source_pose()
    source_local, source_world = evaluated_coords(local=True), evaluated_coords()
    wrist = None if ARGS.leaning else stand_knuckle_row_upright()
    open_all_digits()
    depth = solve_depth(back_m, evaluated_coords())
    rounds = []
    for round_index in range(MAX_ROUNDS):
        open_all_digits()
        place_shaft(depth, back_m)
        shaft = ge.Shaft(spear)
        fingers = solve_fingers(shaft)
        thumb = solve_thumb(shaft)
        co = evaluated_coords()
        gap = min_gap(shaft, co, palmar_palm_ids(co))
        clearance = palm_clearance(shaft, co)
        rounds.append({"round": round_index, "depth_m": depth, "closed_hand_palm_gap_m": gap,
                       "closed_hand_clearance_m": clearance})
        if abs(clearance) <= PALM_TOLERANCE_M:
            break
        depth = solve_depth(back_m, co)
        place_shaft(depth, back_m)
    update()
    solved_local, solved_world = evaluated_coords(local=True), evaluated_coords()
    rest_local = rest_coords_local()
    enclosure = ge.check_enclosure(rig, arms, spear, side=SIDE)
    sol = grip_quality.check_grip(rig, arms, spear, SHAFT_RADIUS_M, side=SIDE)
    as_vectors = lambda co: [Vector(p) for p in co]  # noqa: E731
    prefixes = ("thumb", "index", "middle", "ring", "pinky")
    return {
        "back_from_knuckles_m": back_m,
        "upright_wrist": wrist,
        "palmar_depth_from_knuckle_centre_m": depth,
        "depth_rounds": rounds,
        "converged": abs(rounds[-1]["closed_hand_clearance_m"]) <= PALM_TOLERANCE_M,
        "fingers": fingers,
        "thumb": thumb,
        "flexion_from_straight_deg": {name: flexion_deg(name, twist_of(name)) for name in DIGIT_BONES},
        "base_pose_flexion_from_straight_deg": {name: flexion_deg(name, SOURCE_TWIST[name])
                                                for name in DIGIT_BONES},
        "angle_note": "thumb_01 is measured from the base pose, every other joint from straight",
        "strain": {
            "sol_metric_world_vs_base_pose": {
                "fingers_and_thumb": _maximum_edge_strain(arms, as_vectors(source_world),
                                                          as_vectors(solved_world), prefixes),
                "palm": _maximum_edge_strain(arms, as_vectors(source_world), as_vectors(solved_world), ("hand",)),
            },
            "solved_vs_rest_local": ge.edge_strain(arms, rest_local, solved_local, SIDE),
            "base_pose_vs_rest_local": ge.edge_strain(arms, rest_local, source_local, SIDE),
        },
        "enclosure": enclosure,
        "sol_overlap_gate_pass": sol["passes_numeric_grip_gate"],
        "sol_grip_quality": sol,
    }


def print_trial(result):
    e = result["enclosure"]
    s = result["strain"]
    print("TRIAL back_mm", round(result["back_from_knuckles_m"] * 1000, 1),
          "depth_mm", round(result["palmar_depth_from_knuckle_centre_m"] * 1000, 2),
          "rounds", len(result["depth_rounds"]), "converged", result["converged"],
          "ENCLOSURE", e["passes_enclosure_gate"], "SOL", result["sol_overlap_gate_pass"])
    print("    strain sol-metric", {k: round(v, 4) for k, v in s["sol_metric_world_vs_base_pose"].items()},
          "| vs rest max/p99", {k: (round(v["max"], 3), round(v["p99"], 3))
                                for k, v in s["solved_vs_rest_local"].items()},
          "| base pose vs rest max/p99", {k: (round(v["max"], 3), round(v["p99"], 3))
                                          for k, v in s["base_pose_vs_rest_local"].items()})
    for line in ge.summary_lines(e):
        print("   ", line)
    for digit, joints in list(result["fingers"].items()) + [("thumb", result["thumb"])]:
        print("   ", digit, {k: (round(j["flexion_deg"], 1), j["status"]) for k, j in joints.items()})


def render_quick(label, views=("front", "finger_side", "top")):
    camera = scene.camera
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 0.30
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = scene.render.resolution_y = 480
    scene.render.image_settings.file_format = "PNG"
    shield_parts = [o for o in bpy.data.objects if "Shield" in o.name]
    target = spear.matrix_world @ GRIP_LOCAL
    for view in views:
        for part in shield_parts:
            part.hide_render = view == "finger_side"
        if view == "top":
            camera.location = target + Vector((0, 0, 2.0))
            camera.rotation_euler = (0.0, 0.0, 0.0)
            camera.data.clip_start = 1.93
        elif view == "palm_below":  # looks up into the ring/pinky side of the fist, above the ground
            camera.location = target + ge.hand_world_frame(rig, SIDE)["palm"] * 1.8 + Vector((0, 0, -0.45))
            camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
            camera.data.clip_start = 0.1
        else:
            offset = {"front": (0, -2, 0.20), "finger_side": (2, 0, 0.16), "wrist_side": (-2, 0, 0.16)}[view]
            camera.location = target + Vector(offset)
            camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
            camera.data.clip_start = 0.1
        scene.render.filepath = str(OUT_DIR / "scan" / f"{label}_{view}.png")
        bpy.ops.render.render(write_still=True)
    for part in shield_parts:
        part.hide_render = False
    camera.data.clip_start = 0.1


def json_default(value):
    if isinstance(value, (np.floating, np.integer)):
        return value.item()
    if isinstance(value, (Vector, Quaternion)):
        return list(value)
    return float(value)


# --------------------------------------------------------------------------- build

def frame_entry(matrix):
    q = matrix.to_quaternion().normalized()
    return {"translation_m": [round(float(v), 9) for v in matrix.translation],
            "rotation_wxyz": [round(float(v), 9) for v in q]}


def pose_snapshot():
    return {pb.name: {"q": [float(v) for v in pb.rotation_quaternion], "loc": [float(v) for v in pb.location],
                      "scale": [float(v) for v in pb.scale]} for pb in rig.pose.bones}


def mesh_fingerprint(obj):
    """SHA-256 of a mesh's rest vertex positions and all vertex-group weights."""
    digest = hashlib.sha256()
    co = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", co)
    digest.update(co.tobytes())
    for vertex in obj.data.vertices:
        for group in sorted(vertex.groups, key=lambda g: g.group):
            digest.update(np.array([vertex.index, group.group, group.weight], dtype=np.float64).tobytes())
    return digest.hexdigest()


SOURCE_SNAPSHOT = pose_snapshot()
SOURCE_FINGERPRINTS = {obj.name: mesh_fingerprint(obj) for obj in (arms, spear)}


def build(result):
    anatomy = semantic_rig.load_anatomy_map()
    hand_name = anatomy["roles"][HAND_ROLE]["bone"]
    assert hand_name == HAND, (hand_name, HAND)
    local = socket_for(result["palmar_depth_from_knuckle_centre_m"], result["back_from_knuckles_m"])
    manifest = {
        "schema_version": 1,
        "status": "isolated STATIC power-grip candidate; not approved for animation or production",
        "units": "meters",
        "quaternion_order": "wxyz",
        "body_sockets": {BODY_SOCKET: dict(
            bone_role=HAND_ROLE,
            description=(f"Axis of the 33 mm spear shaft inside the wrapped {SIDE_WORD} fist of the "
                         "grip_wrap_solver pose, parallel to the index-to-pinky knuckle row; +Z runs "
                         "toward the index side. Valid only with that finger pose. The wrist joint "
                         "remains a landmark, never the grip socket."),
            **frame_entry(local))},
        "body_landmarks": {f"{SIDE_WORD}_wrist_joint": {
            "bone_role": HAND_ROLE, "point_bone_local_m": [0, 0, 0],
            "description": f"The {HAND} bone head is the wrist. This is an anatomical marker, not an attachment socket."}},
        "prop_sockets": {PROP_SOCKET: {
            "object": spear.name,
            "description": (f"Spear shaft centerline {GRIP_LOCAL.z:.3f} m above butt; +Z runs toward the tip. "
                            "Shaft radius at hand is 0.0165 m."),
            "translation_m": [0.0, 0.0, round(float(GRIP_LOCAL.z), 9)],
            "rotation_wxyz": [1.0, 0.0, 0.0, 0.0]}},
        "hand_pose": {
            "description": (f"Pose-bone quaternions (w, x, y, z) of {HAND} and the solved digits. Rotations "
                            f"only; the socket above assumes exactly these. {HAND} differs from the base "
                            "pose only by the upright-wrist turn about the wrist joint."),
            "rotation_wxyz": {name: [round(float(v), 9) for v in rig.pose.bones[name].rotation_quaternion]
                              for name in [HAND] + DIGIT_BONES},
            "upright_wrist": result["upright_wrist"],
            "flexion_from_straight_deg": {name: round(v, 3) for name, v in result["flexion_from_straight_deg"].items()},
            "angle_note": result["angle_note"],
            "flexion_axes_bone_local": {name: [round(float(v), 6) for v in AXES[name]] for name in DIGIT_BONES},
        },
        "calibration": {
            "source_blend": repo_path(SOURCE),
            "standing_frame": ARGS.frame,
            "objects": {"rig": rig.name, "arms": arms.name, "spear": spear.name, "side": SIDE},
            "arm_solution": f"shoulder and elbow as in the source; {HAND} turned about the wrist only",
            "shaft_back_from_knuckle_line_m": result["back_from_knuckles_m"],
            "shaft_palmar_depth_from_knuckle_centre_m": round(result["palmar_depth_from_knuckle_centre_m"], 6),
            "contact_gap_m": CONTACT_GAP_M,
            "palm_gap_m": PALM_GAP_M,
            "crease_fraction": CREASE_FRACTION,
            "source_shaft_radius_m": SHAFT_RADIUS_M,
            "static_only": True,
        },
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf8")
    frames = sockets.load_manifest(MANIFEST)

    before = spear.matrix_world.copy()
    target = sockets.align_by_names(rig, spear, frames, anatomy, BODY_SOCKET, PROP_SOCKET)
    actual = sockets.prop_socket_world(spear, frames["prop_sockets"][PROP_SOCKET])
    distance, angle = sockets.frame_error(target, actual)
    assert distance < 1e-6 and angle < 1e-3, (distance, angle)
    drift = max(abs(a - b) for ra, rb in zip(before, spear.matrix_world) for a, b in zip(ra, rb))
    assert drift < 1e-5, drift

    # One grip-socket marker per hand: drop stale SOCKET.* ones (Sol's SOCKET.RightPalm.ShaftGrip),
    # keep LANDMARK.* markers such as the wrist, which add_body_marker also tags as body sockets.
    stale = [o for o in bpy.data.objects if o.get("attachment_kind") == "body_socket"
             and o.get("anatomy_bone") == HAND and o.name.startswith("SOCKET.") and o.name != BODY_MARKER]
    collection = (stale[0].users_collection[0] if stale
                  else bpy.data.collections.get("ATTACHMENT FRAMES — candidate") or scene.collection)
    for obj in stale:
        bpy.data.objects.remove(obj, do_unlink=True)
    if BODY_MARKER in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[BODY_MARKER], do_unlink=True)
    marker = sockets.add_body_marker(collection, BODY_MARKER, rig, hand_name, frames["body_sockets"][BODY_SOCKET])
    assert sockets.frame_error(marker.matrix_world, target)[0] < 1e-6
    prop_marker = next((o for o in bpy.data.objects if o.get("attachment_kind") == "prop_socket"
                        and o.parent == spear), None)
    if prop_marker is None:
        prop_marker = sockets.add_prop_marker(collection, "SOCKET.Spear.MainGrip", spear,
                                              frames["prop_sockets"][PROP_SOCKET])
    assert sockets.frame_error(prop_marker.matrix_world, target)[0] < 1e-6

    spear["attachment_body_socket"] = BODY_SOCKET
    spear["attachment_prop_socket"] = PROP_SOCKET
    spear["attachment_manifest"] = MANIFEST.name
    spear["candidate_not_approved"] = True
    rig["static_grip_candidate"] = "power_grip_close_until_contact"
    rig["static_grip_parent_candidate"] = SOURCE.name
    rig["static_grip_validation"] = "static pose only; actions not transferred or retested"
    if result["upright_wrist"]:
        rig["static_grip_wrist_turn_deg"] = round(result["upright_wrist"]["wrist_turn_deg"], 4)
    for obj in (arms, spear):
        assert mesh_fingerprint(obj) == SOURCE_FINGERPRINTS[obj.name], f"{obj.name} mesh or weights changed"
    scene.frame_set(ARGS.frame)
    update()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT), compress=True)
    return {"socket_alignment_m": distance, "socket_alignment_deg": angle,
            "body_marker": BODY_MARKER, "prop_marker": prop_marker.name}


def base_record():
    return {"source_blend": repo_path(SOURCE), "frame": ARGS.frame,
            "objects": {"rig": rig.name, "arms": arms.name, "spear": spear.name, "side": SIDE},
            "body_socket": BODY_SOCKET, "prop_socket": PROP_SOCKET,
            "detached_action": DETACHED_ACTION, "reparented_spear": REPARENTED_SPEAR,
            "reset_spear_parent_inverse": RESET_PARENT_INVERSE,
            "rig_object_scale": list(rig.matrix_world.to_scale())}


if ARGS.mode == "scan":
    (OUT_DIR / "scan").mkdir(exist_ok=True)
    report = {"base": base_record(), "axes": axis_report(), "sign_check": verify_flexion_sign(), "trials": []}
    for back in SCAN_BACK_MM:
        result = solve(back / 1000.0)
        report["trials"].append(result)
        print_trial(result)
        render_quick(f"back{back:02d}")
    variant = "".join(f"_{flag}" for flag, on in (("leaning", ARGS.leaning), ("neighbours", ARGS.neighbours)) if on)
    report["variant"] = {"upright_wrist": not ARGS.leaning, "neighbour_obstacles": ARGS.neighbours}
    (OUT_DIR / f"scan_report{variant}.json").write_text(json.dumps(report, indent=1, default=json_default) + "\n",
                                                        encoding="utf8")
    restore_source_pose()
    print("SCAN_DONE")
elif ARGS.mode == "spread_scan":
    (OUT_DIR / "scan").mkdir(exist_ok=True)
    report = {"base": base_record(), "trials": []}
    for spread in (0.0, 4.0, 8.0, 12.0):
        PINKY_SPREAD["deg"] = spread
        result = solve(ARGS.back_mm / 1000.0)
        result["pinky_spread_deg"] = spread
        report["trials"].append(result)
        print("SPREAD", spread)
        print_trial(result)
        render_quick(f"spread{int(spread):02d}", views=("finger_side", "palm_below"))
    (OUT_DIR / "scan_report_pinky_spread.json").write_text(json.dumps(report, indent=1, default=json_default) + "\n",
                                                           encoding="utf8")
    restore_source_pose()
    print("SCAN_DONE")
else:
    report = {"method": __doc__, "base": base_record(), "axes": axis_report(),
              "sign_check": verify_flexion_sign(),
              "source_pose": SOURCE_SNAPSHOT, "source_mesh_sha256": SOURCE_FINGERPRINTS}
    result = solve(ARGS.back_mm / 1000.0)
    print_trial(result)
    report["solution"] = result
    report["attachment"] = build(result)
    (OUT_DIR / "solve_report.json").write_text(json.dumps(report, indent=1, default=json_default) + "\n",
                                               encoding="utf8")
    print("SAVED", OUTPUT)
