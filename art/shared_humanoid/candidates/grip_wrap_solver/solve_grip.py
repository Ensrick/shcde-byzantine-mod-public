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
scan_report*.json and scan/*.png; `spread_scan` tries pinky spreads;
`arm_scan` tries neutral-arm headings with the base fist; `cup_grid` gates
cupped hands at fixed shaft depths; `cup_probe` prints each finger's skin depth
along its cup blend.

Method, per the grip brief (--arm base --fingers contact, the defaults):
1. Keep the base's shoulder and elbow solution. Only finger, thumb and hand_r
   rotation channels change; no mesh, skin weight, location or scale is edited.
2. Every digit joint has a flexion axis from REST geometry
   (grip_enclosure.flexion_axes), valid for a straight T-pose rest and for a
   curled standing rest. The sign is verified on the index finger: +20 degrees
   at its knuckle must move the tip toward the palm.
3. Turn hand_r about the wrist joint until the knuckle row is vertical, so the
   spear laid parallel to it stands upright (--leaning skips this).
4. Open the digits: every finger joint and thumb_02/03 straight in line with
   its parent (grip_enclosure.rest_curl_deg), thumb_01 (which has no straight
   reference) at its rest-pose flexion, each keeping any non-flexion part of
   the base pose. Lay the shaft axis parallel to
   the knuckle row on the palmar side, --back-mm toward the wrist, and bisect its
   depth until the palm skin is PALM_GAP_M from the shaft.
5. Per finger, close the proximal joint until that finger's skin is
   CONTACT_GAP_M from the shaft, then the middle joint, then the distal joint:
   each joint walks its path in PATH_STEP_DEG steps to the first touch and
   bisects inside that step. The flexing phalanx's own joint-crease skin (first
   CREASE_FRACTION of the bone) is not a contact surface, but it may press at
   most CREASE_MAX_DEPTH_M into the shaft. Then close thumb_01/02/03 on the
   shaft or on the index/middle finger the same way; thumb_01 first opens if
   its open pose already touches, and a thumb joint that meets nothing settles
   where it comes closest.
6. Flexing the fingers pulls the palm-crease skin away from the shaft, so steps
   4-5 repeat with the closed hand's palm until the palm still touches.

Neutral wrist and cupped fingers (--arm neutral --fingers cup, the author's
second review):
7. Arm. hand_r carries only the requested wrist swing relative to lowerarm_r
   (--wrist-radial-deg, --wrist-flex-deg; no twist), measured from a straight
   wrist (--wrist-rest-q when the base's rest wrist is not straight). The hand
   is placed with its knuckle row vertical and turned about the shaft so the
   forearm heads --forearm-azimuth-deg; the elbow is a hinge about lowerarm_r's
   local X (--elbow-deg from the rest, or --elbow-total-deg in all); the
   forearm's own twist is chosen so the upper arm hangs nearest --abduction-deg
   out from vertical. The clavicle keeps its pose. The arm bones'
   location/scale channels are reset to 0/1 (--keep-arm-channels keeps them).
8. --butt-above-ground-mm slides the spear through the fist (its grip height)
   so its lowest point sits that far above the Ground object.
9. Cup. Each finger blends from straight toward the --cup-target fist, all its
   joints by one blend parameter, to the largest blend whose skin stays within
   --cup-overlap-mm of the shaft's real faces and within 2 mm of grip_quality's
   16.5 mm cylinder (cup_depth). With --cup-base-contact curl_on, a finger whose
   proximal phalanx reaches that limit first keeps its knuckle there and blends
   its middle and end joints on. The thumb blends the same way against the
   shaft and the index/middle skin.
10. Depth (--depth-rule overlap_limit, the cup default). From the open hand's
   palm-contact depth the shaft moves into the cupped hand until some skin can
   no longer stay within the limit; the palm gap is what that leaves.
"""

import argparse
import hashlib
import json
import sys
from math import atan2, cos, degrees, radians, sin, tan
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
import anim_cookbook as ac  # noqa: E402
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
THUMB_MAX_FLEX_DEG = {1: 60.0, 2: 80.0, 3: 90.0}    # thumb_01 from its rest flexion, 02/03 from straight
THUMB_BASE_MAX_OPEN_DEG = 40.0
BISECT_STEPS = 22
PATH_STEP_DEG = 5.0
MAX_ROUNDS = 10
PROP_SOCKET = "spear_main_grip"
FINGERS = ge.FINGERS


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="solve_grip.py", description=__doc__.split("\n")[0])
    parser.add_argument("mode", nargs="?", default="build",
                        choices=("build", "scan", "spread_scan", "arm_scan", "cup_probe", "cup_grid"))
    parser.add_argument("--out-dir", default=str(HERE), help="folder for the blend, manifest and reports")
    parser.add_argument("--out-name", default="Byzantine_Spear_PowerGrip_CANDIDATE.blend")
    parser.add_argument("--rig", default="Shared_Humanoid_CC0_Rig")
    parser.add_argument("--arms", default="Male_Peasant_Arms", help="skinned mesh that carries the hand")
    parser.add_argument("--spear", default="Byzantine_Right_Hand_Spear")
    parser.add_argument("--side", default="r", choices=("r", "l"))
    parser.add_argument("--frame", type=int, default=16, help="standing frame of the base")
    parser.add_argument("--back-mm", type=float, default=20.0,
                        help="shaft centre toward the wrist from the knuckle line (chosen by scan)")
    parser.add_argument("--depth-rule", default=None, choices=("palm_contact", "overlap_limit"),
                        help="palm_contact: close the shaft onto the closed hand's palm (default for contact "
                             "fingers); overlap_limit: move it into the cupped hand until the skin can no longer "
                             "stay within --cup-overlap-mm (default for cup fingers)")
    parser.add_argument("--depth-mm", type=float, default=None,
                        help="fixed palmar shaft depth from the knuckle centre, overriding --depth-rule")
    parser.add_argument("--scan-back-mm", type=float, nargs="+", default=None,
                        help="scan mode: shaft positions to try (default 12 16 18 20 22 24 26 28)")
    parser.add_argument("--grid-depth-mm", type=float, nargs="+", default=None,
                        help="cup_grid mode: palmar shaft depths (from the knuckle centre) to try")
    parser.add_argument("--grip-height-m", type=float, default=None,
                        help="prop-local grip height if the spear lacks grip_height_from_butt_m")
    parser.add_argument("--leaning", action="store_true", help="keep the base wrist; spear follows its row")
    parser.add_argument("--neighbours", action="store_true",
                        help="rejected trial: each finger also stops on the finger closed before it")
    parser.add_argument("--arm", default="base", choices=("base", "neutral"),
                        help="base: keep the base arm (and stand the knuckle row up at the wrist unless "
                             "--leaning); neutral: re-solve shoulder and elbow for a near-neutral wrist")
    parser.add_argument("--forearm-azimuth-deg", type=float, default=0.0,
                        help="neutral arm: forearm heading, 0 straight ahead, + toward the body's midline")
    parser.add_argument("--wrist-radial-deg", type=float, default=0.0,
                        help="neutral arm: radial (+) / ulnar (-) deviation of the hand, within 8")
    parser.add_argument("--wrist-flex-deg", type=float, default=0.0,
                        help="neutral arm: palmar flexion (+) / extension (-) of the hand, within 8")
    parser.add_argument("--forearm-elevation-deg", type=float, default=None,
                        help="neutral arm: solve the radial deviation that puts the forearm this far above level "
                             "(negative: below), instead of --wrist-radial-deg. The variant switch for a lower, "
                             "hanging forearm, e.g. the approved -20.6 deg, at the cost of a deviated wrist")
    parser.add_argument("--elbow-deg", type=float, default=90.0,
                        help="neutral arm: elbow hinge rotation from the rest pose (the elbow flexion on a "
                             "straight-armed rest)")
    parser.add_argument("--elbow-total-deg", type=float, default=None,
                        help="neutral arm: total elbow flexion (upper arm to forearm), overriding --elbow-deg; "
                             "use it on a base whose rest elbow is bent")
    parser.add_argument("--wrist-rest-q", type=float, nargs=4, default=None, metavar=("W", "X", "Y", "Z"),
                        help="hand_r's rest orientation relative to a straight wrist, in its bone frame "
                             "(default identity: the T-pose rig's rest wrist is straight). On a base whose rest is "
                             "the approved standing pose, pass the approved blend's frame-16 hand_r quaternion")
    parser.add_argument("--abduction-deg", type=float, default=10.0,
                        help="neutral arm: upper arm tilted this far out from vertical")
    parser.add_argument("--keep-arm-channels", action="store_true",
                        help="neutral arm: keep the base's location/scale channels on upperarm/lowerarm/hand")
    parser.add_argument("--butt-above-ground-mm", type=float, default=None,
                        help="slide the spear through the fist so its lowest point sits this far above the "
                             "Ground object (the approved blend has 14.4)")
    parser.add_argument("--fingers", default="contact", choices=("contact", "cup"),
                        help="contact: close each joint until it touches; cup: blend each digit from open "
                             "toward the --cup-target fist until it presses --cup-overlap-mm into the shaft")
    parser.add_argument("--cup-overlap-mm", type=float, default=1.0)
    parser.add_argument("--cup-base-contact", default="stop", choices=("stop", "curl_on"),
                        help="when a finger's proximal phalanx reaches the limit first: stop the whole finger, or "
                             "hold the knuckle there and blend the middle and end joints on, in the fist's ratio")
    parser.add_argument("--cup-crease", default="limit", choices=("limit", "allow"),
                        help="limit: the finger-base crease is held to --cup-overlap-mm like the rest of the "
                             "finger; allow: it may stay as deep as it is with the finger straight")
    parser.add_argument("--cup-target", default="base", choices=("base", "source"),
                        help="fist the cup blends toward: base = the opened blend's own fist (Sol's candidate: "
                             "knuckles 30 deg open); source = that fist with Sol's 30 deg knuckle opening undone, "
                             "i.e. the approved model's original curl")
    parser.add_argument("--sleeve", default="Byzantine_Padded_Sleeve_R",
                        help="sleeve mesh on the gripping arm, for the clearance report")
    return parser.parse_args(argv)


ARGS = parse_args()
if ARGS.depth_rule is None:
    ARGS.depth_rule = "overlap_limit" if ARGS.fingers == "cup" else "palm_contact"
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


def solver_arguments():
    """This run's arguments, with paths inside the repo made repo-relative."""
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return [repo_path(arg) if (":" in arg or "\\" in arg or "/" in arg) and Path(arg).is_absolute() else arg
            for arg in argv]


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
OPEN = {name: -radians(REST_CURL[name]) for name in DIGIT_BONES}  # straight; thumb_01: its rest flexion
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

# Fist the cup blend curls toward. Sol's build_aligned_candidate.py opened the four knuckle bones of
# the approved fist by q @ Quaternion(X, -30 deg); "source" undoes exactly that on the base pose.
CUP_TARGET = dict(SOURCE_TWIST)
if ARGS.cup_target == "source":
    for _digit in FINGERS:
        _name = f"{_digit}_01_{SIDE}"
        _q = SOURCE_POSE[_name] @ Quaternion((1.0, 0.0, 0.0), radians(30.0))
        CUP_TARGET[_name] = swing_twist(_q, AXES[_name])[1]


def twist_of(name):
    return swing_twist(rig.pose.bones[name].rotation_quaternion, AXES[name])[1]


def flexion_deg(name, twist):
    """Flexion from straight (thumb_01, which has no straight reference: from the rest pose)."""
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


UPPER, LOWER, CLAVICLE = f"upperarm_{SIDE}", f"lowerarm_{SIDE}", f"clavicle_{SIDE}"
ARM_POSE_BONES = [UPPER, LOWER, HAND]
SOURCE_ARM = {name: (rig.pose.bones[name].location.copy(), rig.pose.bones[name].rotation_quaternion.copy(),
                     rig.pose.bones[name].scale.copy()) for name in (UPPER, LOWER)}
SOURCE_GRIP_HEIGHT = float(GRIP_LOCAL.z)


def restore_source_pose():
    """Channel by channel: writing matrix_basis would re-derive scale with float round-off."""
    for name, q in SOURCE_POSE.items():
        rig.pose.bones[name].rotation_quaternion = q
    _hand.location, _hand.rotation_quaternion, _hand.scale = SOURCE_HAND
    for name, (location, rotation, scale) in SOURCE_ARM.items():
        pb = rig.pose.bones[name]
        pb.location, pb.rotation_quaternion, pb.scale = location, rotation, scale
    set_grip_height(SOURCE_GRIP_HEIGHT)
    spear.matrix_world = SOURCE_SPEAR
    update()


def set_grip_height(height_m):
    """Where along the shaft the fist holds it (prop-local height above the butt)."""
    GRIP_LOCAL.z = height_m
    spear["grip_height_from_butt_m"] = height_m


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


# --------------------------------------------------------------------------- neutral-wrist arm

Y_AXIS = Vector((0.0, 1.0, 0.0))
LATERAL = Vector((-1.0, 0.0, 0.0)) if SIDE == "r" else Vector((1.0, 0.0, 0.0))  # the character's outside
MEDIAL_SIGN = 1.0 if SIDE == "r" else -1.0  # + heading turns the forearm toward the body's midline


def rest_rotation(name):
    return rig.data.bones[name].matrix_local.to_3x3()


def pose_rotation(name):
    return rig.pose.bones[name].matrix.to_3x3().to_quaternion().normalized().to_matrix()


def _hand_local_axes():
    """Palm normal and ulnar (index-to-pinky) direction in the hand bone's rest frame, across the bone."""
    frame = ge.hand_rest_frame(rig, SIDE)
    inverse = rest_rotation(HAND).inverted()
    palm = inverse @ frame["palm"]
    palm = (palm - Y_AXIS * palm.dot(Y_AXIS)).normalized()
    ulnar = inverse @ frame["row"]
    ulnar = (ulnar - Y_AXIS * ulnar.dot(Y_AXIS) - palm * ulnar.dot(palm)).normalized()
    return palm, ulnar


HAND_PALM_LOCAL, HAND_ULNAR_LOCAL = _hand_local_axes()
# The rest wrist relative to a straight one (identity on the T-pose rig). On a base whose rest is a
# posed stance, the wrist a channel rotation q produces is WRIST_REST_Q @ q.
WRIST_REST_Q = Quaternion(ARGS.wrist_rest_q).normalized() if ARGS.wrist_rest_q else Quaternion()


def wrist_angles():
    """The hand relative to the forearm from its rotation channel, against a straight wrist."""
    q = WRIST_REST_Q @ _hand.rotation_quaternion
    turned = q @ Y_AXIS
    return {"flexion_deg": degrees(atan2(turned.dot(HAND_PALM_LOCAL), turned.dot(Y_AXIS))),
            "radial_deviation_deg": -degrees(atan2(turned.dot(HAND_ULNAR_LOCAL), turned.dot(Y_AXIS))),
            "twist_deg": degrees(swing_twist(q, Y_AXIS)[1]),
            "total_swing_deg": degrees(turned.angle(Y_AXIS))}


def arm_geometry():
    """Joint positions and angles as rendered (world) plus the wrist from its channels."""
    world = rig.matrix_world
    bones = rig.pose.bones
    shoulder, elbow = world @ bones[UPPER].head, world @ bones[LOWER].head
    upper = (elbow - shoulder).normalized()
    fore = (world @ bones[LOWER].tail - elbow).normalized()
    knuckles = sum((world @ bones[f"{d}_01_{SIDE}"].head for d in FINGERS), Vector()) / len(FINGERS)
    row = (world @ bones[f"pinky_01_{SIDE}"].head - world @ bones[f"index_01_{SIDE}"].head).normalized()
    down = Vector((0.0, 0.0, -1.0))
    upper_arm = (bones[UPPER].tail - bones[UPPER].head).normalized()
    fore_arm = (bones[LOWER].tail - bones[LOWER].head).normalized()
    return {
        "wrist": wrist_angles(),
        "elbow_flexion_deg": degrees(upper_arm.angle(fore_arm)),
        "elbow_flexion_world_deg": degrees(upper.angle(fore)),
        "forearm_elevation_world_deg": degrees(atan2(fore.z, fore.xy.length)),
        "upperarm_from_vertical_world_deg": degrees(upper.angle(down)),
        "upperarm_outward_world_deg": degrees(atan2(upper.dot(LATERAL), -upper.z)),
        "upperarm_forward_world_deg": degrees(atan2(-upper.y, -upper.z)),
        "knuckle_row_from_vertical_deg": degrees(row.angle(down)),
        "shoulder_world": [round(v, 4) for v in shoulder],
        "elbow_world": [round(v, 4) for v in elbow],
        "wrist_world": [round(v, 4) for v in world @ bones[HAND].head],
        "knuckle_centre_world": [round(v, 4) for v in knuckles],
    }


def frame_columns(first, second):
    a = first.normalized()
    b = (second - a * second.dot(a)).normalized()
    return Matrix((a, b, a.cross(b))).transposed()


def elbow_hinge_for(total_deg, upper_to_lower):
    """Hinge rotation about lowerarm's local X giving `total_deg` between upper arm and forearm.

    The forearm's direction in the upper arm's frame is upper_to_lower @ Rx(hinge) @ Y; its own
    twist does not move it. Searched near total - rest bend, the flexing branch.
    """
    def total(hinge):
        return degrees(Y_AXIS.angle(upper_to_lower @ (Quaternion((1.0, 0.0, 0.0), hinge).to_matrix() @ Y_AXIS)))

    rest_bend = total(0.0)
    guess = radians(total_deg - rest_bend)
    best = min((guess + radians(k * 0.5) for k in range(-60, 61)), key=lambda h: abs(total(h) - total_deg))
    low, high = best - radians(0.5), best + radians(0.5)
    for _ in range(40):
        a, b = low + (high - low) * 0.382, low + (high - low) * 0.618
        if abs(total(a) - total_deg) < abs(total(b) - total_deg):
            high = b
        else:
            low = a
    return 0.5 * (low + high), rest_bend


def neutral_arm_rotations(azimuth_deg, radial_deg, flex_deg, elbow_deg, abduction_deg, elbow_total_deg=None,
                          forearm_elevation_deg=None):
    """Rotation channels for upperarm, lowerarm and hand, built back from the hand.

    The hand is placed with its knuckle row vertical (index up) and turned about
    the shaft so the forearm heads `azimuth_deg` from straight ahead. The wrist
    carries only the given swing (no twist) from a straight wrist; WRIST_REST_Q
    converts it to the hand's channel on a base whose rest wrist is bent. With
    `forearm_elevation_deg` the radial deviation is instead solved to put the
    forearm that far above level. The elbow is a pure hinge about the forearm's
    local X, the rig's flexion axis (armature Z at rest), turned `elbow_deg` from
    the rest pose or to `elbow_total_deg` in all; forearm roll (pronation) is
    chosen so the upper arm hangs as close as possible to `abduction_deg` out
    from vertical. The clavicle keeps its pose.
    """
    rest = ge.hand_rest_frame(rig, SIDE)
    hand_rest = rest_rotation(HAND)
    rest_frame_inverse = frame_columns(rest["row"], rest["palm"]).inverted()
    world3 = rig.matrix_world.to_3x3()

    def heading(rotation):
        a = rotation @ Y_AXIS
        return atan2(MEDIAL_SIGN * a.x, -a.y)

    def hand_and_forearm(radial):
        q_wrist = (Quaternion(Y_AXIS.cross(HAND_ULNAR_LOCAL), radians(-radial))
                   @ Quaternion(Y_AXIS.cross(HAND_PALM_LOCAL), radians(flex_deg)))
        q_hand = (WRIST_REST_Q.inverted() @ q_wrist).normalized()
        hand_to_forearm = q_hand.to_matrix().inverted() @ hand_rest.inverted() @ rest_rotation(LOWER)

        def forearm(palm_azimuth):
            palm_target = Vector((cos(palm_azimuth), sin(palm_azimuth), 0.0))
            hand = frame_columns(WORLD_DOWN_ARMATURE, palm_target) @ rest_frame_inverse @ hand_rest
            return hand @ hand_to_forearm

        palm_azimuth = MEDIAL_SIGN * (radians(azimuth_deg) - heading(forearm(0.0)))
        return q_hand, forearm(palm_azimuth), palm_azimuth

    def elevation(radial):
        direction = (world3 @ (hand_and_forearm(radial)[1] @ Y_AXIS)).normalized()
        return degrees(atan2(direction.z, direction.xy.length))

    if forearm_elevation_deg is not None:  # more radial deviation lowers the forearm
        low, high = -60.0, 80.0
        assert elevation(low) > forearm_elevation_deg > elevation(high), "forearm elevation out of reach"
        for _ in range(50):
            middle = 0.5 * (low + high)
            if elevation(middle) > forearm_elevation_deg:
                low = middle
            else:
                high = middle
        radial_deg = 0.5 * (low + high)
    q_hand, lower, palm_azimuth = hand_and_forearm(radial_deg)
    upper_to_lower = rest_rotation(UPPER).inverted() @ rest_rotation(LOWER)
    target = (WORLD_DOWN_ARMATURE + LATERAL * tan(radians(abduction_deg))).normalized()
    if elbow_total_deg is None:
        hinge, rest_bend = radians(elbow_deg), None
    else:
        hinge, rest_bend = elbow_hinge_for(elbow_total_deg, upper_to_lower)

    def upper(pronation):
        q_lower = Quaternion((1.0, 0.0, 0.0), hinge) @ Quaternion((0.0, 1.0, 0.0), pronation)
        return lower @ (upper_to_lower @ q_lower.to_matrix()).inverted(), q_lower

    def miss(pronation):
        return (upper(pronation)[0] @ Y_AXIS).angle(target)

    best = min((radians(k) for k in range(-180, 180)), key=miss)
    low, high = best - radians(1.0), best + radians(1.0)
    for _ in range(40):
        a, b = low + (high - low) * 0.382, low + (high - low) * 0.618
        if miss(a) < miss(b):
            high = b
        else:
            low = a
    pronation = 0.5 * (low + high)
    upper_rotation, q_lower = upper(pronation)
    clavicle_to_upper = rest_rotation(CLAVICLE).inverted() @ rest_rotation(UPPER)
    q_upper = ((pose_rotation(CLAVICLE) @ clavicle_to_upper).inverted() @ upper_rotation).to_quaternion().normalized()
    info = {"forearm_heading_deg": azimuth_deg, "wrist_radial_deg": radial_deg, "wrist_flex_deg": flex_deg,
            "forearm_elevation_target_deg": forearm_elevation_deg,
            "elbow_hinge_from_rest_deg": degrees(hinge), "elbow_total_target_deg": elbow_total_deg,
            "elbow_rest_bend_deg": rest_bend, "abduction_target_deg": abduction_deg,
            "wrist_rest_q": list(WRIST_REST_Q),
            "forearm_pronation_deg": degrees(pronation), "palm_azimuth_deg": degrees(palm_azimuth),
            "upperarm_miss_from_target_deg": degrees(miss(pronation))}
    return q_upper, q_lower, q_hand, info


def apply_neutral_arm():
    """Pose the arm for a near-neutral wrist; returns what was set and what it measures."""
    q_upper, q_lower, q_hand, info = neutral_arm_rotations(
        ARGS.forearm_azimuth_deg, ARGS.wrist_radial_deg, ARGS.wrist_flex_deg, ARGS.elbow_deg, ARGS.abduction_deg,
        ARGS.elbow_total_deg, ARGS.forearm_elevation_deg)
    for name, q in ((UPPER, q_upper), (LOWER, q_lower), (HAND, q_hand)):
        pb = rig.pose.bones[name]
        if not ARGS.keep_arm_channels:
            # Sol's matrix-based IK left 0.95-1.05 scale and sub-millimetre location on these
            # channels; the approved blend has scale 1 and location 0.
            pb.location, pb.scale = (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)
        pb.rotation_quaternion = q
    update()
    if ARGS.keep_arm_channels:  # non-unit scales bend the exact construction slightly
        info["row_correction"] = stand_knuckle_row_upright()
    info["measured"] = arm_geometry()
    row_error = info["measured"]["knuckle_row_from_vertical_deg"]
    assert row_error < 0.05, row_error
    return info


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
    # to_quaternion() of a sheared matrix is not unit length: normalise before to_matrix().
    current = (hand.inverted() @ SOURCE_SPEAR @ Matrix.Translation(GRIP_LOCAL)).to_quaternion().normalized().to_matrix()
    rotation = (current @ Vector((0, 0, 1))).rotation_difference(z_local).to_matrix() @ current
    return Matrix.Translation(hand.inverted() @ centre) @ rotation.to_4x4()


def place_shaft(depth_m, back_m):
    local = socket_for(depth_m, back_m)
    target = hand_matrix() @ local @ Matrix.Translation(-GRIP_LOCAL)
    spear.matrix_world = target
    update()
    error = max(abs(a - b) for ra, rb in zip(spear.matrix_world, target) for a, b in zip(ra, rb))
    if error >= 1e-5:
        print("PLACE_DEBUG hand scale", tuple(_hand.matrix.to_scale()), "lower",
              tuple(rig.pose.bones[LOWER].matrix.to_scale()), "upper", tuple(rig.pose.bones[UPPER].matrix.to_scale()),
              "spear basis scale", tuple(spear.scale), "local scale", tuple(local.to_scale()))
        print("PLACE_DEBUG target", [list(r) for r in target], "actual", [list(r) for r in spear.matrix_world])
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


def blend_to_limit(depth_at, limit_m, start=0.0):
    """Largest blend t in [start, 1] whose penetration depth_at(t) stays within limit_m.

    Walks t in steps of (1 - start) / 20 to the first step over the limit, then
    bisects inside it. A straight finger can start over the limit: the skin at its
    base crease may sit inside a shaft pressed into the palm and leave it as the
    knuckle bends. Then the walk first finds where the finger comes out (bisecting,
    or at the least-overlap blend if it never quite does) and goes on from there.
    """
    steps = [start + (1.0 - start) * k / 20 for k in range(21)]
    entry = {}
    if depth_at(start) > limit_m:
        entry["overlap_at_start_m"] = depth_at(start)
        values = [depth_at(t) for t in steps]
        out = next((k for k, value in enumerate(values) if value <= limit_m), None)
        if out is None:
            k = min(range(len(steps)), key=values.__getitem__)
            low, high = steps[max(k - 1, 0)], steps[min(k + 1, 20)]
            for _ in range(BISECT_STEPS):  # golden-section search for the least overlap
                a, b = low + (high - low) * 0.382, low + (high - low) * 0.618
                if depth_at(a) < depth_at(b):
                    high = b
                else:
                    low = a
            best = 0.5 * (low + high)
            if depth_at(best) > limit_m:
                return {"blend": best, "status": "over_limit_on_whole_path", "overlap_m": depth_at(best), **entry}
            start = best
        else:
            low, high = steps[out - 1], steps[out]
            for _ in range(BISECT_STEPS):
                middle = 0.5 * (low + high)
                if depth_at(middle) > limit_m:
                    low = middle
                else:
                    high = middle
            start = high
        entry["came_out_at_blend"] = start
    previous, found = start, None
    for t in steps:
        if t <= start:
            continue
        if depth_at(t) > limit_m:
            found = (previous, t)
            break
        previous = t
    if found is None:
        return {"blend": 1.0, "status": "full_fist_within_limit", "overlap_m": depth_at(1.0), **entry}
    low, high = found
    for _ in range(BISECT_STEPS):
        middle = 0.5 * (low + high)
        if depth_at(middle) > limit_m:
            high = middle
        else:
            low = middle
    return {"blend": low, "status": "stopped_at_overlap_limit", "overlap_m": depth_at(low), **entry}


SOL_GATE_MAX_OVERLAP_M = 0.002 - 0.00002  # grip_quality.check_grip's 2 mm limit, less 20 um of float slack


def cup_depth(shaft, co, ids):
    """Deepest skin of `ids` in the grip span, in --cup-overlap-mm terms: the depth into the real
    octagonal faces, or the depth into Sol's 16.5 mm cylinder less (Sol's 2 mm limit - ours),
    whichever is worse. So a skin vertex within the limit also passes grip_quality's gate, whose
    cylinder stands up to 1.3 mm proud of the octagon's flats."""
    ids = ids[shaft.in_span(co[ids])]
    if not len(ids):
        return float("-inf")
    points = co[ids] - np.array(shaft.center)
    axis = np.array(shaft.axis)
    radial = np.linalg.norm(points - np.outer(points @ axis, axis), axis=1)
    cylinder = SHAFT_RADIUS_M - radial - (SOL_GATE_MAX_OVERLAP_M - ARGS.cup_overlap_mm / 1000.0)
    return float(max((-shaft.signed_distance(co[ids])).max(), cylinder.max()))


def cup_blend(names, t):
    for name in names:
        set_twist(name, OPEN[name] + t * (CUP_TARGET[name] - OPEN[name]))
    update()


def cup_fingers(shaft):
    """Curl each finger from straight toward the cup target fist, all its joints in the fist's
    proportions, to the largest blend that presses no deeper than --cup-overlap-mm into the shaft.

    With --cup-crease allow, the finger-base crease (first CREASE_FRACTION of the proximal phalanx)
    may stay as deep as it is with the finger straight. With --cup-base-contact curl_on, a finger
    whose proximal phalanx reached the limit while its middle and distal phalanges are still clear
    keeps its knuckle there and blends only the middle and end joints on (same target, same blend
    parameter, so their ratio stays the fist's) until the finger reaches the limit again; the
    proximal phalanx may not press deeper than it did when the knuckle stopped.
    """
    limit = ARGS.cup_overlap_mm / 1000.0
    results = {}
    for digit in FINGERS:
        names = [f"{digit}_{s:02d}_{SIDE}" for s in (1, 2, 3)]
        body = stop_ids(digit, 1)
        crease = crease_ids(digit, 1)
        cup_blend(names, 0.0)
        crease_open = cup_depth(shaft, evaluated_coords(), crease)
        allowance = max(0.0, crease_open + CONTACT_GAP_M - limit) if ARGS.cup_crease == "allow" else 0.0

        def depth_at(t, names=names, body=body, crease=crease, allowance=allowance):
            cup_blend(names, t)
            co = evaluated_coords()
            return max(cup_depth(shaft, co, body), cup_depth(shaft, co, crease) - allowance)

        entry = blend_to_limit(depth_at, limit)
        cup_blend(names, entry["blend"])
        co = evaluated_coords()
        segment_depth = {s: cup_depth(shaft, co, regions[(digit, s)]) for s in (1, 2, 3)}
        entry["segment_overlap_m"] = segment_depth
        clear_beyond_base = max(segment_depth[2], segment_depth[3]) < limit - 0.0001
        if (ARGS.cup_base_contact == "curl_on" and entry["status"] != "full_fist_within_limit"
                and clear_beyond_base):
            outer = names[1:]
            moving = stop_ids(digit, 2)
            held = np.concatenate([regions[(digit, 1)], crease_ids(digit, 2)])
            held_cap = max(limit, cup_depth(shaft, co, held)) + 0.0001

            def outer_depth(t, outer=outer, moving=moving, held=held, held_cap=held_cap):
                cup_blend(outer, t)
                now = evaluated_coords()
                return max(cup_depth(shaft, now, moving), cup_depth(shaft, now, held) - (held_cap - limit))

            second = blend_to_limit(outer_depth, limit, start=entry["blend"])
            cup_blend(outer, second["blend"])
            entry["knuckle_held_at_blend"] = entry["blend"]
            entry["outer_joints"] = second
        entry["flexion_deg"] = {name: flexion_deg(name, twist_of(name)) for name in names}
        entry["crease_depth_straight_m"] = crease_open
        entry["crease_allowance_m"] = allowance
        results[digit] = entry
    return results


def cup_thumb(shaft):
    """The thumb blends the same way; it may press --cup-overlap-mm into the shaft or into the
    index/middle middle and distal phalanges."""
    limit = ARGS.cup_overlap_mm / 1000.0
    names = [f"thumb_{s:02d}_{SIDE}" for s in (1, 2, 3)]
    moving = stop_ids("thumb", 1)
    co = evaluated_coords()
    _, tris = ge.world_mesh(arms)
    ids = np.concatenate([regions[(d, s)] for d in ("index", "middle") for s in (2, 3)])
    keep = tris[np.isin(tris, ids).all(axis=1)]
    finger_tree = BVHTree.FromPolygons(co.tolist(), keep.tolist(), all_triangles=True)

    def depth_at(t):
        cup_blend(names, t)
        now = evaluated_coords()
        return max(cup_depth(shaft, now, moving), -float(ge._signed_to_skin(finger_tree, now[moving]).min()))

    entry = blend_to_limit(depth_at, limit)
    cup_blend(names, entry["blend"])
    entry["flexion_deg"] = {name: flexion_deg(name, twist_of(name)) for name in names}
    return {"thumb": entry}


def spear_lowest_z():
    evaluated = spear.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        return min((evaluated.matrix_world @ v.co).z for v in mesh.vertices)
    finally:
        evaluated.to_mesh_clear()


def fit_butt(target_z, depth_m, back_m):
    """Slide the shaft through the fist (change the grip height) until its lowest point is at target_z."""
    for _ in range(4):
        axis = spear.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))
        error = spear_lowest_z() - target_z
        if abs(error) < 1e-5:
            break
        set_grip_height(float(GRIP_LOCAL.z) + error / axis.z)
        place_shaft(depth_m, back_m)
    return {"grip_height_from_butt_m": float(GRIP_LOCAL.z), "spear_lowest_z": spear_lowest_z()}


def clearance_report():
    """Triangle intersections of the spear and of the gripping arm with the rest of the figure."""
    meshes = [o for o in scene.objects if o.type == "MESH" and not o.hide_render and o.name != "Ground"]
    sleeve = bpy.data.objects.get(ARGS.sleeve)
    arm_meshes = [arms] + ([sleeve] if sleeve else [])
    others = [o for o in meshes if o not in arm_meshes and o is not spear]
    return {
        "spear": {o.name: ac.overlap_pairs(spear, o) for o in meshes if o is not spear and o is not arms},
        "arm": {f"{a.name}|{o.name}": ac.overlap_pairs(a, o) for a in arm_meshes for o in others},
    }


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

def ground_z():
    ground = bpy.data.objects.get("Ground")
    if ground is None or ground.type != "MESH":
        return 0.0
    return max((ground.matrix_world @ v.co).z for v in ground.data.vertices)


def hand_overlap(shaft, co):
    """Deepest palm, finger and thumb skin inside the shaft (0 when clear), measured as cup_depth."""
    parts = {"palm": regions["palm"]}
    parts.update({digit: np.concatenate([regions[(digit, s)] for s in (1, 2, 3)]) for digit in ge.DIGITS})
    return {name: max(0.0, cup_depth(shaft, co, ids)) for name, ids in parts.items()}


def cup_overlap_at(depth_m, back_m, detail=False):
    open_all_digits()
    place_shaft(depth_m, back_m)
    shaft = ge.Shaft(spear)
    cup_fingers(shaft)
    cup_thumb(shaft)
    parts = hand_overlap(shaft, evaluated_coords())
    return (max(parts.values()), parts) if detail else max(parts.values())


def depth_at_overlap_limit(back_m, open_depth_m):
    """Closest palmar shaft depth at which the cupped hand still keeps every skin vertex within
    --cup-overlap-mm of the shaft: walk inward from the open hand's palm-contact depth in 0.5 mm
    steps to the first depth over the limit, then bisect. Closer than that, a finger base (in
    practice the pinky's) cannot stay within the limit at any blend."""
    limit = ARGS.cup_overlap_mm / 1000.0
    outer, trace = open_depth_m, []
    for _ in range(20):  # rarely needed: back out until the cupped hand is within the limit
        value = cup_overlap_at(outer, back_m)
        trace.append((outer, value))
        if value <= limit:
            break
        outer += 0.0005
    else:
        raise AssertionError("over the overlap limit even 10 mm outside the open-hand depth")
    for _ in range(40):
        inner = outer - 0.0005
        value = cup_overlap_at(inner, back_m)
        trace.append((inner, value))
        if value > limit:
            break
        outer = inner
    else:
        raise AssertionError("no depth over the overlap limit within 20 mm")
    for _ in range(10):
        middle = 0.5 * (inner + outer)
        if cup_overlap_at(middle, back_m) > limit:
            inner = middle
        else:
            outer = middle
    _, stops = cup_overlap_at(inner, back_m, detail=True)
    return outer, {"walk": [{"depth_m": d, "overlap_m": v} for d, v in trace],
                   "just_deeper_m": inner, "overlap_by_part_just_deeper_m": stops}


def solve(back_m):
    restore_source_pose()
    source_local, source_world = evaluated_coords(local=True), evaluated_coords()
    base_arm = arm_geometry()
    base_clearance = clearance_report()
    wrist = arm = butt = None
    if ARGS.arm == "neutral":
        arm = apply_neutral_arm()
    elif not ARGS.leaning:
        wrist = stand_knuckle_row_upright()
    open_all_digits()
    depth = solve_depth(back_m, evaluated_coords())
    if ARGS.butt_above_ground_mm is not None:
        place_shaft(depth, back_m)
        butt = fit_butt(ground_z() + ARGS.butt_above_ground_mm / 1000.0, depth, back_m)
        depth = solve_depth(back_m, evaluated_coords())  # the shaft is a little thinner higher up
    open_hand_depth, depth_trace = depth, None
    if ARGS.depth_mm is not None:
        depth = ARGS.depth_mm / 1000.0
    elif ARGS.depth_rule == "overlap_limit":
        depth, depth_trace = depth_at_overlap_limit(back_m, depth)
    rounds = []
    for round_index in range(MAX_ROUNDS):
        open_all_digits()
        place_shaft(depth, back_m)
        shaft = ge.Shaft(spear)
        if ARGS.fingers == "cup":
            fingers = cup_fingers(shaft)
            thumb = cup_thumb(shaft)
        else:
            fingers = solve_fingers(shaft)
            thumb = solve_thumb(shaft)
        co = evaluated_coords()
        gap = min_gap(shaft, co, palmar_palm_ids(co))
        clearance = palm_clearance(shaft, co)
        rounds.append({"round": round_index, "depth_m": depth, "closed_hand_palm_gap_m": gap,
                       "closed_hand_clearance_m": clearance})
        if ARGS.depth_mm is not None or ARGS.depth_rule != "palm_contact" or abs(clearance) <= PALM_TOLERANCE_M:
            break
        depth = solve_depth(back_m, co)
        place_shaft(depth, back_m)
    update()
    if butt is not None:
        butt["final_spear_lowest_z"] = spear_lowest_z()
        butt["final_butt_above_ground_mm"] = (spear_lowest_z() - ground_z()) * 1000.0
    solved_local, solved_world = evaluated_coords(local=True), evaluated_coords()
    rest_local = rest_coords_local()
    enclosure = ge.check_enclosure(rig, arms, spear, side=SIDE)
    sol = grip_quality.check_grip(rig, arms, spear, SHAFT_RADIUS_M, side=SIDE)
    as_vectors = lambda co: [Vector(p) for p in co]  # noqa: E731
    prefixes = ("thumb", "index", "middle", "ring", "pinky")
    return {
        "back_from_knuckles_m": back_m,
        "upright_wrist": wrist,
        "neutral_arm": arm,
        "base_arm": base_arm,
        "final_arm": arm_geometry(),
        "butt": butt,
        "grip_height_from_butt_m": float(GRIP_LOCAL.z),
        "finger_mode": ARGS.fingers,
        "palmar_depth_from_knuckle_centre_m": depth,
        "depth_rule": "fixed --depth-mm" if ARGS.depth_mm is not None else ARGS.depth_rule,
        "open_hand_palm_contact_depth_m": open_hand_depth,
        "overlap_limit_depth_walk": depth_trace,
        "depth_rounds": rounds,
        "converged": (ARGS.depth_mm is not None or ARGS.depth_rule != "palm_contact"
                      or abs(rounds[-1]["closed_hand_clearance_m"]) <= PALM_TOLERANCE_M),
        "fingers": fingers,
        "thumb": thumb,
        "flexion_from_straight_deg": {name: flexion_deg(name, twist_of(name)) for name in DIGIT_BONES},
        "base_pose_flexion_from_straight_deg": {name: flexion_deg(name, SOURCE_TWIST[name])
                                                for name in DIGIT_BONES},
        "angle_note": "thumb_01 is measured from the rest pose, every other joint from straight",
        "clearance": clearance_report(),
        "base_clearance": base_clearance,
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
    if result["finger_mode"] == "cup":
        for digit, entry in list(result["fingers"].items()) + list(result["thumb"].items()):
            outer = entry.get("outer_joints")
            print("   ", digit, "blend", round(entry["blend"], 3), entry["status"],
                  "overlap_mm", round(entry["overlap_m"] * 1000, 2),
                  f"| outer joints on to {outer['blend']:.3f} {outer['status']}" if outer else "",
                  {k[:-2]: round(v, 1) for k, v in entry["flexion_deg"].items()})
    else:
        for digit, joints in list(result["fingers"].items()) + [("thumb", result["thumb"])]:
            print("   ", digit, {k: (round(j["flexion_deg"], 1), j["status"]) for k, j in joints.items()})
    for label, arm in (("base arm", result["base_arm"]), ("final arm", result["final_arm"])):
        w = arm["wrist"]
        print(f"    {label}: wrist flex {w['flexion_deg']:.1f} radial {w['radial_deviation_deg']:.1f} "
              f"twist {w['twist_deg']:.1f}; elbow {arm['elbow_flexion_deg']:.1f} (world "
              f"{arm['elbow_flexion_world_deg']:.1f}); forearm elevation {arm['forearm_elevation_world_deg']:.1f}; "
              f"upper arm out {arm['upperarm_outward_world_deg']:.1f} fwd {arm['upperarm_forward_world_deg']:.1f}; "
              f"knuckles {arm['knuckle_centre_world']}")
    if result["butt"]:
        print("    grip height", round(result["grip_height_from_butt_m"], 4), "butt above ground mm",
              round(result["butt"]["final_butt_above_ground_mm"], 1))
    if result["overlap_limit_depth_walk"]:
        walk = result["overlap_limit_depth_walk"]
        step_um = (result["palmar_depth_from_knuckle_centre_m"] - walk["just_deeper_m"]) * 1e6
        print("    depth: open-hand palm contact", round(result["open_hand_palm_contact_depth_m"] * 1000, 2),
              f"mm; {step_um:.1f} um deeper the overlap by part (mm) would be",
              {k: round(v * 1000, 3) for k, v in walk["overlap_by_part_just_deeper_m"].items()})
    print("    spear touches", {k: v for k, v in result["clearance"]["spear"].items() if v},
          "| arm touches", {k: v for k, v in result["clearance"]["arm"].items() if v},
          "| base arm touches", {k: v for k, v in result["base_clearance"]["arm"].items() if v})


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


HAND_LOCAL_GRIP = OUT_DIR / "power_grip_hand_local.json"


def write_hand_local_grip(manifest, result):
    """Everything an equipped action needs from this grip, all hand-local: the finger and thumb
    rotations, the shaft socket in hand_r, the spear's grip socket, and the wrist references.
    Loadable with attachment_sockets.load_manifest; no arm or standing-pose data."""
    grip = {
        "schema_version": 1,
        "units": "meters",
        "quaternion_order": "wxyz",
        "status": "isolated STATIC power-grip candidate; not approved for production",
        "body_sockets": manifest["body_sockets"],
        "prop_sockets": manifest["prop_sockets"],
        "digit_pose": {
            "description": (f"Pose-bone rotation_quaternion (w, x, y, z) of the {len(DIGIT_BONES)} finger and thumb "
                            "bones, relative to this rig's rest pose. Key them unchanged in every frame of an "
                            f"equipped action: the {BODY_SOCKET} socket is valid only with exactly this finger pose."),
            "rotation_wxyz": {name: [round(float(v), 9) for v in rig.pose.bones[name].rotation_quaternion]
                              for name in DIGIT_BONES},
            "flexion_from_straight_deg": {name: round(result["flexion_from_straight_deg"][name], 3)
                                          for name in DIGIT_BONES},
            "angle_note": result["angle_note"],
        },
        "wrist": {
            "description": ("hand_r rotation channels on this rig. The author's rule: hand_r within 8 deg of a "
                            "straight wrist in flexion/extension and radial/ulnar deviation, with the arm carrying "
                            "the pose; twist about the forearm and the fist's turn about the shaft are free."),
            "straight_wrist_channel_wxyz": [round(float(v), 9) for v in WRIST_REST_Q.inverted()],
            "rest_wrist_vs_straight_wxyz": [round(float(v), 9) for v in WRIST_REST_Q],
            "solved_channel_wxyz": [round(float(v), 9) for v in _hand.rotation_quaternion],
            "solved_wrist_deg": {k: round(v, 3) for k, v in result["final_arm"]["wrist"].items()},
        },
        "grip_height_note": (f"The prop socket holds the shaft {float(GRIP_LOCAL.z):.4f} m above the butt, chosen for "
                             "the standing solve. Sliding it along the shaft (for example back to "
                             f"{SOURCE_GRIP_HEIGHT:.3f} m) does not change the hand-local socket, since its +Z is the "
                             "shaft axis."),
        "calibration": {
            "source_blend": repo_path(SOURCE),
            "candidate_blend": repo_path(OUTPUT),
            "solver_arguments": solver_arguments(),
            "objects": {"rig": rig.name, "arms": arms.name, "spear": spear.name, "side": SIDE},
            "shaft_back_from_knuckle_line_m": result["back_from_knuckles_m"],
            "palm_gap_m": result["enclosure"]["palm"]["palmar_gap_m"],
            "enclosure_gate_pass": result["enclosure"]["passes_enclosure_gate"],
            "sol_overlap_gate_pass": result["sol_overlap_gate_pass"],
        },
    }
    HAND_LOCAL_GRIP.write_text(json.dumps(grip, indent=2) + "\n", encoding="utf8")
    sockets.load_manifest(HAND_LOCAL_GRIP)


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
                            "Shaft radius at hand is 0.0165 m."
                            + (f" Moved along the shaft from the base's {SOURCE_GRIP_HEIGHT:.3f} m so the butt "
                               f"sits {ARGS.butt_above_ground_mm:g} mm above the ground." if result["butt"] else "")),
            "translation_m": [0.0, 0.0, round(float(GRIP_LOCAL.z), 9)],
            "rotation_wxyz": [1.0, 0.0, 0.0, 0.0]}},
        "hand_pose": {
            "description": (f"Pose-bone quaternions (w, x, y, z) of the arm bones and the solved digits. "
                            "The socket above assumes exactly this pose."),
            "rotation_wxyz": {name: [round(float(v), 9) for v in rig.pose.bones[name].rotation_quaternion]
                              for name in ARM_POSE_BONES + DIGIT_BONES},
            "arm_channels": {name: {"location": [round(float(v), 9) for v in rig.pose.bones[name].location],
                                    "scale": [round(float(v), 9) for v in rig.pose.bones[name].scale]}
                             for name in ARM_POSE_BONES},
            "neutral_arm": result["neutral_arm"],
            "upright_wrist": result["upright_wrist"],
            "flexion_from_straight_deg": {name: round(v, 3) for name, v in result["flexion_from_straight_deg"].items()},
            "angle_note": result["angle_note"],
            "flexion_axes_bone_local": {name: [round(float(v), 6) for v in AXES[name]] for name in DIGIT_BONES},
        },
        "calibration": {
            "source_blend": repo_path(SOURCE),
            "standing_frame": ARGS.frame,
            "objects": {"rig": rig.name, "arms": arms.name, "spear": spear.name, "side": SIDE},
            "arm_solution": (f"shoulder and elbow re-solved for a near-neutral wrist ({UPPER}, {LOWER}, {HAND}"
                             " rotations; clavicle unchanged)" if ARGS.arm == "neutral" else
                             f"shoulder and elbow as in the source; {HAND} turned about the wrist only"),
            "finger_mode": ARGS.fingers,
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
    write_hand_local_grip(manifest, result)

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
    else:  # the grip may have moved along the shaft
        prop_marker.matrix_world = sockets.prop_socket_world(spear, frames["prop_sockets"][PROP_SOCKET])
        update()
    assert sockets.frame_error(prop_marker.matrix_world, target)[0] < 1e-6

    spear["attachment_body_socket"] = BODY_SOCKET
    spear["attachment_prop_socket"] = PROP_SOCKET
    spear["attachment_manifest"] = MANIFEST.name
    spear["candidate_not_approved"] = True
    rig["static_grip_candidate"] = ("power_grip_neutral_wrist_" if ARGS.arm == "neutral" else "power_grip_") + (
        "cupped_fingers" if ARGS.fingers == "cup" else "close_until_contact")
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
            "rig_object_scale": list(rig.matrix_world.to_scale()),
            "arm_mode": ARGS.arm, "finger_mode": ARGS.fingers,
            "wrist_rest_q": list(WRIST_REST_Q),
            "cup_overlap_mm": ARGS.cup_overlap_mm if ARGS.fingers == "cup" else None,
            "butt_above_ground_mm": ARGS.butt_above_ground_mm,
            "arm_bones": ARM_POSE_BONES,
            "arm_channels_reset": ARGS.arm == "neutral" and not ARGS.keep_arm_channels,
            "wrist_limit_deg": 8.0 if ARGS.forearm_elevation_deg is None else None,
            "command_line": solver_arguments()}


if ARGS.mode == "cup_grid":
    # Cup at fixed shaft depths (no palm-contact rounds) and gate each result.
    rows = []
    for back in ARGS.scan_back_mm or [ARGS.back_mm]:
        restore_source_pose()
        if ARGS.arm == "neutral":
            apply_neutral_arm()
        open_all_digits()
        open_depth = solve_depth(back / 1000.0, evaluated_coords())
        if ARGS.butt_above_ground_mm is not None:
            place_shaft(open_depth, back / 1000.0)
            fit_butt(ground_z() + ARGS.butt_above_ground_mm / 1000.0, open_depth, back / 1000.0)
        for depth_mm in ARGS.grid_depth_mm:
            open_all_digits()
            place_shaft(depth_mm / 1000.0, back / 1000.0)
            shaft = ge.Shaft(spear)
            fingers, thumb = cup_fingers(shaft), cup_thumb(shaft)
            e = ge.check_enclosure(rig, arms, spear, side=SIDE)
            d = e["digits"]
            wrap = {k: round(min(v["proximal_pad_gap_m"], v["middle_pad_gap_m"]) * 1000, 1)
                    for k, v in d.items() if k in FINGERS}
            row = {"back_mm": back, "depth_mm": depth_mm, "open_depth_mm": open_depth * 1000,
                   "pass": e["passes_enclosure_gate"],
                   "fails": [k for k, v in e["criteria"].items() if not v],
                   "palm_gap_mm": e["palm"]["palmar_gap_m"] * 1000,
                   "max_overlap_mm": max([v["overlap_m"] for v in d.values()] + [e["palm"]["overlap_m"]]) * 1000,
                   "coverage_deg": e["coverage"]["palm_and_fingers_deg"], "wrap_gap_mm": wrap,
                   "thumb": {k: round(v, 3) for k, v in e["thumb"].items()},
                   "blends": {k: (round(v["blend"], 3), round(v["outer_joints"]["blend"], 3)) if "outer_joints" in v
                              else round(v["blend"], 3) for k, v in list(fingers.items()) + list(thumb.items())}}
            rows.append(row)
            print(f"GRID back {back:4.1f} depth {depth_mm:5.1f} (open {open_depth * 1000:5.2f}) "
                  f"{'PASS' if row['pass'] else 'fail ' + ','.join(row['fails'])} | palm {row['palm_gap_mm']:5.2f} "
                  f"overlap {row['max_overlap_mm']:4.2f} cov {row['coverage_deg']:5.1f} wrap {wrap} "
                  f"thumb cs {e['thumb']['counter_sweep_deg']:.0f} im {e['thumb']['index_middle_gap_m'] * 1000:.1f} "
                  f"sh {e['thumb']['shaft_gap_m'] * 1000:.1f} | blends {row['blends']}")
    (OUT_DIR / "cup_grid_report.json").write_text(json.dumps({"base": base_record(), "rows": rows}, indent=1,
                                                             default=json_default) + "\n", encoding="utf8")
    restore_source_pose()
    print("GRID_DONE")
elif ARGS.mode == "cup_probe":
    # Per finger, skin depth into the shaft along the cup blend, with the shaft at the open hand's depth.
    for back in ARGS.scan_back_mm or [ARGS.back_mm]:
        restore_source_pose()
        if ARGS.arm == "neutral":
            apply_neutral_arm()
        open_all_digits()
        depth = solve_depth(back / 1000.0, evaluated_coords())
        place_shaft(depth, back / 1000.0)
        shaft = ge.Shaft(spear)
        co = evaluated_coords()
        print(f"PROBE back {back} depth_mm {depth * 1000:.2f} palm_gap_mm {min_gap(shaft, co, palmar_palm_ids(co)) * 1000:.2f}")
        for digit in FINGERS:
            names = [f"{digit}_{s:02d}_{SIDE}" for s in (1, 2, 3)]
            ids1, fraction = along_fraction(digit, 1)
            rows = []
            for k in range(11):
                cup_blend(names, k / 10)
                co = evaluated_coords()
                mm = lambda ids: min_gap(shaft, co, ids) * 1000  # noqa: E731
                rows.append(f"t{k / 10:.1f} c{mm(ids1[fraction < CREASE_FRACTION]):6.2f} "
                            f"P{mm(ids1[fraction >= CREASE_FRACTION]):6.2f} M{mm(regions[(digit, 2)]):6.2f} "
                            f"D{mm(regions[(digit, 3)]):6.2f} palm{mm(palmar_palm_ids(co)):5.2f}")
            cup_blend(names, 0.0)
            print(f"  {digit:6s} target {[round(flexion_deg(n, CUP_TARGET[n]), 1) for n in names]}")
            for row in rows:
                print("     ", row)
        # Which palm skin holds the shaft off, and which digit's curl pulls it away?
        frame = ge.hand_world_frame(rig, SIDE)
        toward_wrist = frame["palm"].cross(frame["row"]).normalized()
        if toward_wrist.dot(frame["wrist"] - frame["centre"]) < 0:
            toward_wrist.negate()
        groups = {g.index: g.name for g in arms.vertex_groups}

        def contact(label):
            co = evaluated_coords()
            ids = palmar_palm_ids(co)
            ids = ids[shaft.in_span(co[ids])]
            gaps = shaft.signed_distance(co[ids])
            v = int(ids[np.argmin(gaps)])
            rel = Vector(co[v]) - frame["centre"]
            weights = sorted(((g.weight, groups[g.group]) for g in arms.data.vertices[v].groups), reverse=True)[:3]
            print(f"  CONTACT {label}: gap {gaps.min() * 1000:.2f} mm vertex {v} row {rel.dot(frame['row']) * 1000:.1f} "
                  f"wristward {rel.dot(toward_wrist) * 1000:.1f} palmar {rel.dot(frame['palm']) * 1000:.1f} mm "
                  f"weights {[(n, round(w, 2)) for w, n in weights]}")

        open_all_digits()
        contact("open hand")
        for digit in ge.DIGITS:
            names = [f"{digit}_{s:02d}_{SIDE}" for s in (1, 2, 3)]
            cup_blend(names, 0.8)
            contact(f"after {digit} at t=0.8")
    restore_source_pose()
    print("PROBE_DONE")
elif ARGS.mode == "arm_scan":
    # Arm only: the base fist stays, the spear follows the socket at the last build's depth.
    rows = []
    for azimuth in (-15.0, 0.0, 15.0, 30.0):
        for radial in (0.0, 4.0, 8.0):
            for abduction in (5.0, 10.0, 15.0):
                ARGS.forearm_azimuth_deg, ARGS.wrist_radial_deg, ARGS.abduction_deg = azimuth, radial, abduction
                restore_source_pose()
                info = apply_neutral_arm()
                depth, back = 0.0242, ARGS.back_mm / 1000.0
                place_shaft(depth, back)
                butt = fit_butt(ground_z() + (ARGS.butt_above_ground_mm or 14.4) / 1000.0, depth, back)
                clear = clearance_report()
                arm = info["measured"]
                row = {"forearm_heading_deg": azimuth, "wrist_radial_deg": radial, "abduction_target_deg": abduction,
                       "pronation_deg": info["forearm_pronation_deg"], "arm": arm, "butt": butt,
                       "spear_hits": {k: v for k, v in clear["spear"].items() if v},
                       "arm_hits": {k: v for k, v in clear["arm"].items() if v},
                       "spear_axis_xy": list((spear.matrix_world @ GRIP_LOCAL).xy)}
                rows.append(row)
                print(f"ARM heading {azimuth:5.1f} radial {radial:3.1f} abd {abduction:4.1f} | pronation "
                      f"{info['forearm_pronation_deg']:6.1f} elbow {arm['elbow_flexion_world_deg']:5.1f} "
                      f"forearm {arm['forearm_elevation_world_deg']:5.1f} up-out {arm['upperarm_outward_world_deg']:5.1f} "
                      f"fwd {arm['upperarm_forward_world_deg']:5.1f} | knuckles {arm['knuckle_centre_world']} "
                      f"grip h {butt['grip_height_from_butt_m']:.3f} spear xy {[round(v, 3) for v in row['spear_axis_xy']]} "
                      f"| spear hits {row['spear_hits']} arm hits {row['arm_hits']}")
    restore_source_pose()
    rows.append({"base_arm": arm_geometry(), "base_clearance": clearance_report()})
    (OUT_DIR / "arm_scan_report.json").write_text(json.dumps({"base": base_record(), "rows": rows}, indent=1,
                                                             default=json_default) + "\n", encoding="utf8")
    print("BASE_ARM_HITS", {k: v for k, v in rows[-1]["base_clearance"]["arm"].items() if v},
          "SPEAR", {k: v for k, v in rows[-1]["base_clearance"]["spear"].items() if v})
    print("ARM_SCAN_DONE")
elif ARGS.mode == "scan":
    (OUT_DIR / "scan").mkdir(exist_ok=True)
    report = {"base": base_record(), "axes": axis_report(), "sign_check": verify_flexion_sign(), "trials": []}
    for back in ARGS.scan_back_mm or SCAN_BACK_MM:
        result = solve(back / 1000.0)
        report["trials"].append(result)
        print_trial(result)
        render_quick(f"back{back:+05.1f}")
    variant = "".join(f"_{flag}" for flag, on in (
        ("leaning", ARGS.leaning), ("neighbours", ARGS.neighbours),
        (f"neutral_arm_heading{ARGS.forearm_azimuth_deg:+g}", ARGS.arm == "neutral"),
        (f"cup_{ARGS.cup_target}_{ARGS.cup_base_contact}", ARGS.fingers == "cup")) if on)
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
