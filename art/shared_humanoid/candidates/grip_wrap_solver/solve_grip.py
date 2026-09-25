"""Close-until-contact power grip, solved on a copy of Sol's aligned-knuckle candidate.

From the repo root (headless Blender 4.4):

    blender --background -t 2 --factory-startup --python-exit-code 1 \
        art/shared_humanoid/candidates/grip_pose_search/Byzantine_Spear_AlignedKnuckles_CANDIDATE.blend \
        --python art/shared_humanoid/candidates/grip_wrap_solver/solve_grip.py -- build

`-- scan` tries several shaft positions and writes only scan_report.json plus
scan/*.png. `-- build` solves BACK_FROM_KNUCKLES_M, attaches the spear with a
named hand-local socket and saves Byzantine_Spear_PowerGrip_CANDIDATE.blend,
attachment_frames_power_grip.json and solve_report.json beside this file.
Sol's candidate is only read; the result is saved under a new name.

Method, per the grip brief:
1. Keep Sol's shoulder/elbow/wrist solution. Only finger and thumb pose-bone
   rotations change; no mesh, skin weight or arm bone is edited.
2. Every digit joint has a flexion axis from REST geometry
   (grip_enclosure.flexion_axes). The sign is verified on the index finger:
   +20 degrees at index_01 must move the tip toward the palm.
3. Open all digits (flexion 0 about those axes, keeping any non-flexion part of
   Sol's pose). Lay the shaft axis parallel to the knuckle row on the palmar
   side, BACK_FROM_KNUCKLES_M toward the wrist, and bisect its depth until the
   palm skin is PALM_GAP_M from the shaft.
4. Per finger, bisect the proximal joint until that finger's skin is
   CONTACT_GAP_M from the shaft, then the middle joint, then the distal joint.
   The flexing phalanx's own joint-crease skin (first CREASE_FRACTION of the
   bone) is left out of its stop test: it barely moves and already rests on the
   palm contact. Then close thumb_01/02/03 on the shaft or on the index/middle
   finger the same way.
5. Flexing the fingers pulls the palm-crease skin away from the shaft, so steps
   3-4 repeat with the closed hand's palm until the palm still touches.
"""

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
SOURCE = ART / "shared_humanoid" / "candidates" / "grip_pose_search" / "Byzantine_Spear_AlignedKnuckles_CANDIDATE.blend"
OUTPUT = HERE / "Byzantine_Spear_PowerGrip_CANDIDATE.blend"
MANIFEST = HERE / "attachment_frames_power_grip.json"
SOL_MANIFEST = SOURCE.parent / "attachment_frames_aligned.json"
sys.path.insert(0, str(ART / "tools"))
sys.path.insert(0, str(ART / "hoplite" / "shared_spearman"))
import attachment_sockets as sockets  # noqa: E402
import grip_enclosure as ge  # noqa: E402
import grip_quality  # noqa: E402
import semantic_rig  # noqa: E402
from hand_grip import _maximum_edge_strain  # noqa: E402

FRAME = 16
SHAFT_RADIUS_M = 0.0165
CONTACT_GAP_M = 0.00025       # a digit stops when its skin is this far from the shaft face
PALM_GAP_M = 0.00025          # the shaft depth stops when the palm skin is this far from it
PALM_TOLERANCE_M = 0.0003     # accepted closed-hand palm gap: PALM_GAP_M +/- this
CREASE_FRACTION = 0.35
BACK_FROM_KNUCKLES_M = 0.020  # shaft centre toward the wrist from the knuckle line (chosen by scan)
SCAN_BACK_M = (0.012, 0.016, 0.018, 0.020, 0.022, 0.024, 0.026, 0.028)
MAX_FLEX_DEG = {1: 100.0, 2: 110.0, 3: 90.0}
THUMB_MAX_FLEX_DEG = {1: 60.0, 2: 80.0, 3: 90.0}
BISECT_STEPS = 22
MAX_ROUNDS = 10
UPRIGHT_WRIST = "--leaning" not in sys.argv  # stand the knuckle row (and shaft) vertical
NEIGHBOUR_OBSTACLES = "--neighbours" in sys.argv
BODY_SOCKET = "right_palm_power_grip"
PROP_SOCKET = "spear_main_grip"
FINGERS = ge.FINGERS
SIDE = "r"

assert Path(bpy.data.filepath).resolve() == SOURCE.resolve(), bpy.data.filepath
mode = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "build"
scene = bpy.context.scene
scene.frame_set(FRAME)
rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
arms = bpy.data.objects["Male_Peasant_Arms"]
spear = bpy.data.objects["Byzantine_Right_Hand_Spear"]
assert rig.animation_data is None or rig.animation_data.action is None
assert spear.parent == rig and spear.parent_type == "BONE" and spear.parent_bone == f"hand_{SIDE}"
GRIP_LOCAL = Vector((0.0, 0.0, float(spear["grip_height_from_butt_m"])))
dominant = ge.dominant_groups(arms)
regions = ge.region_indices(dominant, SIDE)
AXES = ge.flexion_axes(rig, arms, SIDE)
DIGIT_BONES = [f"{d}_{s:02d}_{SIDE}" for d in ge.DIGITS for s in (1, 2, 3)]
SOURCE_POSE = {name: rig.pose.bones[name].rotation_quaternion.copy() for name in DIGIT_BONES}
SOURCE_SPEAR = spear.matrix_world.copy()
_mesh_to_armature = rig.matrix_world.inverted() @ arms.matrix_world
assert max(abs(a - b) for ra, rb in zip(_mesh_to_armature, Matrix.Identity(4)) for a, b in zip(ra, rb)) < 1e-6
REST = np.array([tuple(v.co) for v in arms.data.vertices])  # mesh space is armature space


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


SWING, SOURCE_FLEX = {}, {}
for _name in DIGIT_BONES:
    SWING[_name], SOURCE_FLEX[_name] = swing_twist(SOURCE_POSE[_name], AXES[_name])


def flexion_of(name):
    return degrees(swing_twist(rig.pose.bones[name].rotation_quaternion, AXES[name])[1])


_REST_PALM = ge.hand_rest_frame(rig, SIDE)["palm"]
PINKY_SPREAD_AXIS = (rig.data.bones[f"pinky_01_{SIDE}"].matrix_local.to_3x3().inverted() @ _REST_PALM).normalized()
PINKY_SPREAD = {"deg": 0.0}


def set_flex(name, angle_rad):
    q = SWING[name] @ Quaternion(AXES[name], angle_rad)
    if name == f"pinky_01_{SIDE}" and PINKY_SPREAD["deg"]:
        # + about the rest palm normal turns the pinky toward the ulnar side, away from the ring.
        q = Quaternion(PINKY_SPREAD_AXIS, radians(PINKY_SPREAD["deg"])) @ q
    rig.pose.bones[name].rotation_quaternion = q


_hand = rig.pose.bones[f"hand_{SIDE}"]
SOURCE_HAND = (_hand.location.copy(), _hand.rotation_quaternion.copy(), _hand.scale.copy())


def restore_source_pose():
    """Channel by channel: writing matrix_basis would re-derive scale with float round-off."""
    for name, q in SOURCE_POSE.items():
        rig.pose.bones[name].rotation_quaternion = q
    _hand.location, _hand.rotation_quaternion, _hand.scale = SOURCE_HAND
    spear.matrix_world = SOURCE_SPEAR
    update()


def stand_knuckle_row_upright():
    """Turn hand_r about the wrist joint so the index-to-pinky knuckle row is vertical.

    Only hand_r.rotation_quaternion changes: its location and scale channels
    stay as Sol left them, so the wrist joint cannot move. The rig's object
    scale is diagonal, so vertical in armature space is vertical in the world.
    The forearm's non-uniform pose scale bends the mapping from basis to
    armature rotations slightly, hence the repeated correction.
    """
    hand = rig.pose.bones[f"hand_{SIDE}"]
    down = Vector((0.0, 0.0, -1.0))
    wrist = hand.head.copy()
    source_q = hand.rotation_quaternion.copy()
    location, scale = hand.location.copy(), hand.scale.copy()

    def row():
        return (rig.pose.bones[f"pinky_01_{SIDE}"].head - rig.pose.bones[f"index_01_{SIDE}"].head).normalized()

    initial_error = degrees(row().angle(down))
    for _ in range(12):
        turn = row().rotation_difference(down)
        if degrees(turn.angle) < 0.01:
            break
        # pose matrix = frame @ R(q) @ S; express the armature-space turn axis in `frame`.
        frame = (hand.matrix.to_3x3() @ Matrix.Diagonal(hand.scale).inverted()
                 @ hand.rotation_quaternion.to_matrix().inverted())
        axis = (frame.inverted() @ turn.axis).normalized()
        hand.rotation_quaternion = Quaternion(axis, turn.angle) @ hand.rotation_quaternion
        update()
    moved = (hand.head - wrist).length
    assert moved < 1e-6 and degrees(row().angle(down)) < 0.01, (moved, degrees(row().angle(down)))
    assert (hand.location - location).length == 0 and (hand.scale - scale).length == 0
    return {"knuckle_row_from_vertical_before_deg": initial_error,
            "wrist_turn_deg": degrees(source_q.rotation_difference(hand.rotation_quaternion).angle),
            "wrist_joint_moved_m": moved}


def open_all_digits():
    for name in DIGIT_BONES:
        set_flex(name, 0.0)
    update()


def axis_report():
    """Rest-geometry axis versus the rig's local X, and Sol's pose split into flexion and the rest."""
    return {name: {
        "axis_local": [round(v, 6) for v in AXES[name]],
        "angle_to_local_x_deg": round(degrees(AXES[name].angle(Vector((1, 0, 0)))), 3),
        "sol_flexion_deg": round(degrees(SOURCE_FLEX[name]), 3),
        "sol_non_flexion_swing_deg": round(degrees(SWING[name].angle), 3),
    } for name in DIGIT_BONES}


def verify_flexion_sign():
    """Open the index finger, then flex index_01 by +20 deg: the tip must move palmward."""
    for segment in (1, 2, 3):
        set_flex(f"index_{segment:02d}_{SIDE}", 0.0)
    update()
    palm = np.array(ge.hand_world_frame(rig, SIDE)["palm"])
    ids = np.concatenate([regions[("index", s)] for s in (2, 3)])
    tip_before = np.array(rig.matrix_world @ rig.pose.bones[f"index_03_{SIDE}"].tail)
    skin_before = evaluated_coords()[ids].mean(axis=0)
    set_flex(f"index_01_{SIDE}", radians(20.0))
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
    """World matrix of the posed hand bone, including the rig's scale; sockets live in it."""
    return rig.matrix_world @ rig.pose.bones[f"hand_{SIDE}"].matrix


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
    # Sol's spear roll as a pure rotation in this hand frame (the hand matrix carries shear).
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


def solve_depth(back_m, co):
    """Bisect the palmar shaft depth until the palm skin in `co` is PALM_GAP_M away."""
    palm = palmar_palm_ids(co)

    def gap(depth):
        place_shaft(depth, back_m)
        return min_gap(ge.Shaft(spear), co, palm)

    low, high = 0.0, 0.08
    assert gap(low) < PALM_GAP_M < gap(high)
    for _ in range(BISECT_STEPS):
        middle = 0.5 * (low + high)
        if gap(middle) < PALM_GAP_M:
            low = middle
        else:
            high = middle
    return high


def bisect_joint(name, moving_ids, gap_fn, max_deg):
    """Largest flexion in [0, max] before the moving skin reaches CONTACT_GAP_M."""
    def gap(angle):
        set_flex(name, angle)
        update()
        return gap_fn(evaluated_coords(), moving_ids)

    low, high = 0.0, radians(max_deg)
    gap_open = gap(low)
    if gap_open <= CONTACT_GAP_M:
        return {"angle_deg": 0.0, "status": "contact_when_open", "gap_m": gap_open}
    gap_closed = gap(high)
    if gap_closed > CONTACT_GAP_M:
        return {"angle_deg": max_deg, "status": "no_contact_at_max", "gap_m": gap_closed}
    for _ in range(BISECT_STEPS):
        middle = 0.5 * (low + high)
        if gap(middle) > CONTACT_GAP_M:
            low = middle
        else:
            high = middle
    return {"angle_deg": degrees(low), "status": "contact", "gap_m": gap(low), "gap_open_m": gap_open}


def digit_tree(co, digit):
    _, tris = ge.world_mesh(arms)
    ids = np.concatenate([regions[(digit, s)] for s in (1, 2, 3)])
    keep = tris[np.isin(tris, ids).all(axis=1)]
    return BVHTree.FromPolygons(co.tolist(), keep.tolist(), all_triangles=True)


def solve_fingers(shaft):
    """Close index, middle, ring, pinky in turn; with NEIGHBOUR_OBSTACLES a finger
    also stops on the skin of the finger closed just before it."""
    results = {}
    previous = None
    for digit in FINGERS:
        neighbour = digit_tree(evaluated_coords(), previous) if NEIGHBOUR_OBSTACLES and previous else None

        def gap(co, ids, neighbour=neighbour):
            value = min_gap(shaft, co, ids)
            if neighbour is not None:
                value = min(value, float(ge._signed_to_skin(neighbour, co[ids]).min()))
            return value

        results[digit] = {segment: bisect_joint(f"{digit}_{segment:02d}_{SIDE}", stop_ids(digit, segment),
                                                gap, MAX_FLEX_DEG[segment])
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
                                  THUMB_MAX_FLEX_DEG[segment])
            for segment in (1, 2, 3)}


# --------------------------------------------------------------------------- strain

def strain_stats(before, after):
    return ge.edge_strain(arms, before, after, SIDE)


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
    wrist = stand_knuckle_row_upright() if UPRIGHT_WRIST else None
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
        rounds.append({"round": round_index, "depth_m": depth, "closed_hand_palm_gap_m": gap})
        if abs(gap - PALM_GAP_M) <= PALM_TOLERANCE_M:
            break
        depth = solve_depth(back_m, co)
        place_shaft(depth, back_m)
    update()
    solved_local, solved_world = evaluated_coords(local=True), evaluated_coords()
    rest_local = rest_coords_local()
    enclosure = ge.check_enclosure(rig, arms, spear)
    sol = grip_quality.check_grip(rig, arms, spear, SHAFT_RADIUS_M)
    as_vectors = lambda co: [Vector(p) for p in co]  # noqa: E731
    return {
        "back_from_knuckles_m": back_m,
        "upright_wrist": wrist,
        "palmar_depth_from_knuckle_centre_m": depth,
        "depth_rounds": rounds,
        "converged": abs(rounds[-1]["closed_hand_palm_gap_m"] - PALM_GAP_M) <= PALM_TOLERANCE_M,
        "fingers": fingers,
        "thumb": thumb,
        "joint_flexion_deg": {name: flexion_of(name) for name in DIGIT_BONES},
        "sol_joint_flexion_deg": {name: degrees(SOURCE_FLEX[name]) for name in DIGIT_BONES},
        "strain": {
            "sol_metric_world_vs_sol_fist": {
                "fingers_and_thumb": _maximum_edge_strain(arms, as_vectors(source_world), as_vectors(solved_world),
                                                          ("thumb", "index", "middle", "ring", "pinky")),
                "palm": _maximum_edge_strain(arms, as_vectors(source_world), as_vectors(solved_world), ("hand",)),
            },
            "solved_vs_rest_local": strain_stats(rest_local, solved_local),
            "sol_fist_vs_rest_local": strain_stats(rest_local, source_local),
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
    print("    strain sol-metric", {k: round(v, 4) for k, v in s["sol_metric_world_vs_sol_fist"].items()},
          "| vs rest max/p99", {k: (round(v["max"], 3), round(v["p99"], 3))
                                for k, v in s["solved_vs_rest_local"].items()},
          "| sol fist vs rest max/p99", {k: (round(v["max"], 3), round(v["p99"], 3))
                                         for k, v in s["sol_fist_vs_rest_local"].items()})
    for line in ge.summary_lines(e):
        print("   ", line)
    for digit, joints in result["fingers"].items():
        print("   ", digit, {k: (round(j["angle_deg"], 1), j["status"]) for k, j in joints.items()})
    print("    thumb", {k: (round(j["angle_deg"], 1), j["status"]) for k, j in result["thumb"].items()})


def render_quick(label, views=("front", "finger_side", "top")):
    camera = scene.camera
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 0.30
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = scene.render.resolution_y = 480
    scene.render.image_settings.file_format = "PNG"
    shield = bpy.data.objects["Byzantine_Left_Forearm_Shield"]
    shield_parts = [shield] + [o for o in bpy.data.objects if o.parent == shield]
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
        scene.render.filepath = str(HERE / "scan" / f"{label}_{view}.png")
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
    hand_name = anatomy["roles"]["right_hand"]["bone"]
    assert hand_name == f"hand_{SIDE}"
    local = socket_for(result["palmar_depth_from_knuckle_centre_m"], result["back_from_knuckles_m"])
    sol_manifest = json.loads(SOL_MANIFEST.read_text(encoding="utf8"))
    manifest = {
        "schema_version": 1,
        "status": "isolated STATIC power-grip candidate; not approved for animation or production",
        "units": "meters",
        "quaternion_order": "wxyz",
        "body_sockets": {BODY_SOCKET: dict(
            bone_role="right_hand",
            description=("Axis of the 33 mm spear shaft inside the wrapped right fist of the "
                         "grip_wrap_solver pose, parallel to the index-to-pinky knuckle row; +Z runs "
                         "toward the index side. Valid only with that finger pose. The wrist joint "
                         "remains a landmark, never the grip socket."),
            **frame_entry(local))},
        "body_landmarks": sol_manifest["body_landmarks"],
        "prop_sockets": {PROP_SOCKET: sol_manifest["prop_sockets"][PROP_SOCKET]},
        "keepout": sol_manifest["keepout"],
        "hand_pose": {
            "description": ("Pose-bone quaternions (w, x, y, z) of hand_r and the solved digits. Rotations "
                            "only; the socket above assumes exactly these. hand_r differs from the source "
                            "candidate only by the upright-wrist turn about the wrist joint."),
            "rotation_wxyz": {name: [round(float(v), 9) for v in rig.pose.bones[name].rotation_quaternion]
                              for name in [f"hand_{SIDE}"] + DIGIT_BONES},
            "upright_wrist": result["upright_wrist"],
            "flexion_deg_about_rest_axes": {name: round(result["joint_flexion_deg"][name], 3)
                                            for name in DIGIT_BONES},
            "flexion_axes_bone_local": {name: [round(float(v), 6) for v in AXES[name]] for name in DIGIT_BONES},
        },
        "calibration": {
            "source_blend": SOURCE.relative_to(REPO).as_posix(),
            "standing_frame": FRAME,
            "arm_solution": "unchanged from source (upperarm_r, lowerarm_r, hand_r)",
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

    old_marker = bpy.data.objects.get("SOCKET.RightPalm.ShaftGrip")
    collection = old_marker.users_collection[0] if old_marker else bpy.context.scene.collection
    if old_marker is not None:
        bpy.data.objects.remove(old_marker, do_unlink=True)
    marker = sockets.add_body_marker(collection, "SOCKET.RightPalm.PowerGrip", rig, hand_name,
                                     frames["body_sockets"][BODY_SOCKET])
    assert sockets.frame_error(marker.matrix_world, target)[0] < 1e-6
    assert sockets.frame_error(bpy.data.objects["SOCKET.Spear.MainGrip"].matrix_world, target)[0] < 1e-6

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
    scene.frame_set(FRAME)
    update()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT), compress=True)
    return {"socket_alignment_m": distance, "socket_alignment_deg": angle}


if mode == "scan":
    (HERE / "scan").mkdir(exist_ok=True)
    report = {"axes": axis_report(), "sign_check": verify_flexion_sign(), "trials": []}
    for back in SCAN_BACK_M:
        result = solve(back)
        report["trials"].append(result)
        print_trial(result)
        render_quick(f"back{round(back * 1000):02d}")
    variant = "".join(f"_{flag.strip('-')}" for flag in ("--leaning", "--neighbours") if flag in sys.argv)
    report["variant"] = {"upright_wrist": UPRIGHT_WRIST, "neighbour_obstacles": NEIGHBOUR_OBSTACLES}
    (HERE / f"scan_report{variant}.json").write_text(json.dumps(report, indent=1, default=json_default) + "\n",
                                                     encoding="utf8")
    restore_source_pose()
    print("SCAN_DONE")
elif mode == "spread_scan":
    report = {"trials": []}
    for spread in (0.0, 4.0, 8.0, 12.0):
        PINKY_SPREAD["deg"] = spread
        result = solve(BACK_FROM_KNUCKLES_M)
        result["pinky_spread_deg"] = spread
        report["trials"].append(result)
        print("SPREAD", spread)
        print_trial(result)
        render_quick(f"spread{int(spread):02d}", views=("finger_side", "palm_below"))
    (HERE / "scan_report_pinky_spread.json").write_text(json.dumps(report, indent=1, default=json_default) + "\n",
                                                        encoding="utf8")
    restore_source_pose()
    print("SCAN_DONE")
elif mode == "build":
    report = {"method": __doc__, "axes": axis_report(), "sign_check": verify_flexion_sign(),
              "source_pose": SOURCE_SNAPSHOT, "source_mesh_sha256": SOURCE_FINGERPRINTS}
    result = solve(BACK_FROM_KNUCKLES_M)
    print_trial(result)
    report["solution"] = result
    report["attachment"] = build(result)
    (HERE / "solve_report.json").write_text(json.dumps(report, indent=1, default=json_default) + "\n",
                                            encoding="utf8")
    print("SAVED", OUTPUT)
else:
    raise SystemExit(f"unknown mode {mode}")
