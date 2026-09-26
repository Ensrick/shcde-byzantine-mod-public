"""Reopen a saved power-grip candidate in a fresh process and check everything again.

From the repo root:

    blender --background -t 2 --factory-startup --python-exit-code 1 \
        art/shared_humanoid/candidates/grip_wrap_solver/Byzantine_Spear_PowerGrip_CANDIDATE.blend \
        --python art/shared_humanoid/candidates/grip_wrap_solver/validate_saved.py

Works on any blend written by solve_grip.py: object names, side, socket and
marker names come from the solve_report.json beside the opened blend.

Checks: Sol's overlap gate and the enclosure gate on the evaluated mesh; the
named socket against the prop and both scene markers; that only the hand bone
and the digit bones differ from the base, in rotation channels only, and no
mesh or skin weight changed (against solve_report.json); skin strain against
the rest mesh; the spear's evaluated length; and which scene meshes the spear
intersects. For a neutral-arm solve, upperarm and lowerarm rotations may change
too, and the arm bones' location/scale channels must read exactly 0 and 1 where
the solve reset them; the wrist must be within 8 degrees of neutral in flexion
and deviation (against a straight wrist: on a base whose rest is a posed stance,
the solve's wrist_rest_q is composed in), the spear within 3 degrees of vertical, the butt 5-30 mm above
the ground, and nothing but the hand may touch the spear. For cupped fingers,
no hand skin may sit deeper in the shaft's real faces than the solve's limit.
Writes validation.json beside the blend and exits non-zero on any failure.
"""

import hashlib
import json
import sys
from math import atan2, degrees
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parents[2]
sys.path.insert(0, str(ART / "tools"))
sys.path.insert(0, str(ART / "hoplite" / "shared_spearman"))
import anim_cookbook as ac  # noqa: E402
import attachment_sockets as sockets  # noqa: E402
import grip_enclosure as ge  # noqa: E402
import grip_quality  # noqa: E402
import semantic_rig  # noqa: E402

BLEND = Path(bpy.data.filepath).resolve()
FOLDER = BLEND.parent
solve_report = json.loads((FOLDER / "solve_report.json").read_text(encoding="utf8"))
base = solve_report["base"]
names = base["objects"]
SIDE = names["side"]
HAND = f"hand_{SIDE}"
BODY_SOCKET, PROP_SOCKET = base["body_socket"], base["prop_socket"]
BODY_MARKER = solve_report["attachment"]["body_marker"]
PROP_MARKER = solve_report["attachment"]["prop_marker"]
DIGIT_BONES = {f"{d}_{s:02d}_{SIDE}" for d in ge.DIGITS for s in (1, 2, 3)}
NEUTRAL_ARM = base.get("arm_mode") == "neutral"
ARM_BONES = set(base.get("arm_bones", [HAND])) if NEUTRAL_ARM else {HAND}
RESET_CHANNELS = ARM_BONES if base.get("arm_channels_reset") else set()
MAX_WRIST_DEG = 8.0
MAX_SPEAR_TILT_DEG = 3.0
BUTT_RANGE_MM = (5.0, 30.0)

scene = bpy.context.scene
scene.frame_set(base["frame"])
bpy.context.view_layer.update()
rig = bpy.data.objects[names["rig"]]
arms = bpy.data.objects[names["arms"]]
spear = bpy.data.objects[names["spear"]]
failures = []


def check(condition, message):
    if not condition:
        failures.append(message)
    return condition


def repo_path(path):
    try:
        return path.relative_to(ART.parent).as_posix()
    except ValueError:
        return str(path)


report = {"blend": repo_path(BLEND), "frame": scene.frame_current, "base": base}
check(rig.animation_data is None or rig.animation_data.action is None, "rig has an active action")

# 1. Both gates on the evaluated mesh.
sol = grip_quality.check_grip(rig, arms, spear, 0.0165, side=SIDE)
enclosure = ge.check_enclosure(rig, arms, spear, side=SIDE)
report["sol_overlap_gate"] = sol
report["enclosure_gate"] = enclosure
check(sol["passes_numeric_grip_gate"], "Sol's overlap gate fails")
check(enclosure["passes_enclosure_gate"], "enclosure gate fails")

# 2. Named socket, prop socket and markers.
frames = sockets.load_manifest(FOLDER / "attachment_frames_power_grip.json")
anatomy = semantic_rig.load_anatomy_map()
hand_name = anatomy["roles"][frames["body_sockets"][BODY_SOCKET]["bone_role"]]["bone"]
check(hand_name == HAND, f"socket role resolves to {hand_name}, not {HAND}")
check(spear.parent == rig and spear.parent_type == "BONE" and spear.parent_bone == hand_name,
      "spear is not bone-parented to the socket's hand bone")
body = sockets.body_socket_world(rig, hand_name, frames["body_sockets"][BODY_SOCKET])
prop = sockets.prop_socket_world(spear, frames["prop_sockets"][PROP_SOCKET])
distance, angle = sockets.frame_error(body, prop)
marker_body = bpy.data.objects.get(BODY_MARKER)
marker_prop = bpy.data.objects.get(PROP_MARKER)
stale = [o.name for o in bpy.data.objects if o.get("attachment_kind") == "body_socket"
         and o.get("anatomy_bone") == HAND and o.name.startswith("SOCKET.") and o.name != BODY_MARKER]
report["socket"] = {
    "body_to_prop_error_m": distance,
    "body_to_prop_error_deg": angle,
    "body_marker_error_m": sockets.frame_error(marker_body.matrix_world, body)[0] if marker_body else None,
    "prop_marker_error_m": sockets.frame_error(marker_prop.matrix_world, prop)[0] if marker_prop else None,
    "stale_grip_markers": stale,
    "socket_in_hand_local_m": frames["body_sockets"][BODY_SOCKET]["translation_m"],
}
check(distance < 1e-6 and angle < 1e-3, "socket frames disagree")
check(marker_body is not None and report["socket"]["body_marker_error_m"] < 1e-6, "body marker off")
check(marker_prop is not None and report["socket"]["prop_marker_error_m"] < 1e-6, "prop marker off")
check(not stale, f"stale grip markers remain: {stale}")
markers = [o for o in bpy.data.objects if o.get("attachment_kind") in ("body_socket", "prop_socket")]
check(all(o.hide_render for o in markers), "a socket or landmark marker renders")

# 3. Only the hand bone and the digits moved (plus upperarm/lowerarm for a neutral-arm solve), in
#    rotation channels only, except arm location/scale channels the solve reset to exactly 0 and 1;
#    no mesh or weight edit.
changed, moved_or_scaled = [], {}
for pb in rig.pose.bones:  # double precision: mathutils' float32 acos hides turns under ~0.05 deg
    source = solve_report["source_pose"][pb.name]
    q, q0 = np.array(pb.rotation_quaternion, dtype=np.float64), np.array(source["q"])
    q_error = min(np.abs(q - q0).max(), np.abs(q + q0).max())
    other = np.abs(np.array(list(pb.location) + list(pb.scale)) - np.array(source["loc"] + source["scale"])).max()
    if q_error > 1e-7 or other > 1e-7:
        changed.append(pb.name)
    if other > 1e-7:
        moved_or_scaled[pb.name] = float(other)
report["changed_pose_bones"] = sorted(changed)
report["bones_with_changed_location_or_scale"] = moved_or_scaled
allowed = DIGIT_BONES | ARM_BONES
check(set(changed) <= allowed, f"unexpected pose changes: {set(changed) - allowed}")
check(set(moved_or_scaled) <= RESET_CHANNELS, f"location/scale channels changed: {moved_or_scaled}")
for name in RESET_CHANNELS:
    pb = rig.pose.bones[name]
    check(tuple(pb.location) == (0.0, 0.0, 0.0) and tuple(pb.scale) == (1.0, 1.0, 1.0),
          f"{name} location/scale not reset to exactly 0 and 1")
hand_q = np.array(rig.pose.bones[HAND].rotation_quaternion, dtype=np.float64)
report["hand_turn_deg"] = float(np.degrees(2 * np.arccos(min(1.0, abs(hand_q @ np.array(
    solve_report["source_pose"][HAND]["q"]))))))
fingerprints = {}
for obj in (arms, spear):
    digest = hashlib.sha256()
    co = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", co)
    digest.update(co.tobytes())
    for vertex in obj.data.vertices:
        for group in sorted(vertex.groups, key=lambda g: g.group):
            digest.update(np.array([vertex.index, group.group, group.weight], dtype=np.float64).tobytes())
    fingerprints[obj.name] = digest.hexdigest()
report["mesh_sha256_matches_source"] = fingerprints == solve_report["source_mesh_sha256"]
check(report["mesh_sha256_matches_source"], "mesh or skin weights differ from the base")


# 4. Skin strain against the rest (bind) mesh, in mesh space.
def local_coords():
    evaluated = arms.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    co = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", co)
    evaluated.to_mesh_clear()
    return co.reshape(-1, 3)


posed = local_coords()
rig.data.pose_position = "REST"
bpy.context.view_layer.update()
rest = local_coords()
rig.data.pose_position = "POSE"
bpy.context.view_layer.update()
bind = np.array([tuple(v.co) for v in arms.data.vertices])
report["rest_matches_bind_mesh_max_m"] = float(np.abs(rest - bind).max())
check(report["rest_matches_bind_mesh_max_m"] < 1e-5, "rest pose does not reproduce the bind mesh")
report["strain_vs_rest"] = ge.edge_strain(arms, rest, posed, SIDE)
report["strain_base_pose_vs_rest_from_solve"] = solve_report["solution"]["strain"]["base_pose_vs_rest_local"]
report["strain_sol_metric_vs_base_pose_from_solve"] = solve_report["solution"]["strain"]["sol_metric_world_vs_base_pose"]

# 5. Spear geometry and what it touches.
report["spear_evaluated_length_m"] = enclosure["shaft"]["evaluated_prop_length_m"]
report["spear_axis_from_vertical_deg"] = enclosure["shaft"]["axis_from_world_vertical_deg"]
report["spear_local_length_m"] = float(max(v.co.z for v in spear.data.vertices) - min(v.co.z for v in spear.data.vertices))
report["spear_triangle_intersections"] = {
    obj.name: ac.overlap_pairs(spear, obj) for obj in scene.objects
    if obj.type == "MESH" and obj is not spear and not obj.hide_render}


# 6. Neutral-arm checks: wrist angles from hand_r's rotation channel (its rest pose is a straight
#    wrist), elbow, spear tilt, butt height and what else the spear touches.
def wrist_angles():
    frame = ge.hand_rest_frame(rig, SIDE)
    inverse = rig.data.bones[HAND].matrix_local.to_3x3().inverted()
    y = Vector((0.0, 1.0, 0.0))
    palm = inverse @ frame["palm"]
    palm = (palm - y * palm.dot(y)).normalized()
    ulnar = inverse @ frame["row"]
    ulnar = (ulnar - y * ulnar.dot(y) - palm * ulnar.dot(palm)).normalized()
    # base["wrist_rest_q"]: the rest wrist relative to a straight one (absent or identity on the T-pose rig)
    q = Quaternion(base.get("wrist_rest_q") or (1.0, 0.0, 0.0, 0.0)) @ rig.pose.bones[HAND].rotation_quaternion
    turned = q @ y
    twist = 2.0 * atan2(Vector((q.x, q.y, q.z)).dot(y), q.w)
    return {"flexion_deg": degrees(atan2(turned.dot(palm), turned.dot(y))),
            "radial_deviation_deg": -degrees(atan2(turned.dot(ulnar), turned.dot(y))),
            "twist_about_forearm_deg": degrees(twist)}


world = rig.matrix_world
bones = rig.pose.bones
upper = (world @ bones[f"lowerarm_{SIDE}"].head - world @ bones[f"upperarm_{SIDE}"].head).normalized()
fore = (world @ bones[f"lowerarm_{SIDE}"].tail - world @ bones[f"lowerarm_{SIDE}"].head).normalized()
report["wrist"] = wrist_angles()
report["elbow_flexion_world_deg"] = degrees(upper.angle(fore))
report["forearm_elevation_world_deg"] = degrees(atan2(fore.z, fore.xy.length))
ground = bpy.data.objects.get("Ground")
evaluated = spear.evaluated_get(bpy.context.evaluated_depsgraph_get())
mesh = evaluated.to_mesh()
lowest = min((evaluated.matrix_world @ v.co).z for v in mesh.vertices)
evaluated.to_mesh_clear()
report["spear_butt_above_ground_mm"] = ((lowest - max((ground.matrix_world @ v.co).z for v in ground.data.vertices))
                                        * 1000.0 if ground else None)
if NEUTRAL_ARM:
    if base.get("wrist_limit_deg", MAX_WRIST_DEG) is not None:  # None: a forearm-elevation variant solved the wrist
        check(abs(report["wrist"]["flexion_deg"]) <= MAX_WRIST_DEG + 0.05, f"wrist flexion {report['wrist']}")
        check(abs(report["wrist"]["radial_deviation_deg"]) <= MAX_WRIST_DEG + 0.05,
              f"wrist deviation {report['wrist']}")
    check(report["spear_axis_from_vertical_deg"] <= MAX_SPEAR_TILT_DEG, "spear leans more than 3 degrees")
    if report["spear_butt_above_ground_mm"] is not None:
        check(BUTT_RANGE_MM[0] <= report["spear_butt_above_ground_mm"] <= BUTT_RANGE_MM[1],
              f"spear butt {report['spear_butt_above_ground_mm']:.1f} mm above the ground")
    touching = {k: v for k, v in report["spear_triangle_intersections"].items() if v and k != arms.name}
    check(not touching, f"the spear touches {touching}")

# 7. Cupped fingers: the deepest hand skin in the shaft's real faces, against the solve's limit.
if base.get("cup_overlap_mm") is not None:
    deepest = max([entry["overlap_m"] for entry in enclosure["digits"].values()] + [enclosure["palm"]["overlap_m"]])
    report["deepest_hand_overlap_real_faces_mm"] = deepest * 1000.0
    check(deepest * 1000.0 <= base["cup_overlap_mm"] + 0.01,
          f"hand skin {deepest * 1000:.2f} mm inside the shaft (limit {base['cup_overlap_mm']} mm)")

report["failures"] = failures
report["passes"] = not failures
(FOLDER / "validation.json").write_text(json.dumps(report, indent=2, default=float) + "\n", encoding="utf8")
print("SOL_GATE", sol["passes_numeric_grip_gate"], "knuckle", round(sol["knuckle_axis_error_deg"], 3))
for line in ge.summary_lines(enclosure):
    print(line)
print("SOCKET", report["socket"])
print("CHANGED_BONES", report["changed_pose_bones"], "hand turn", round(report["hand_turn_deg"], 3))
print("MESH_UNCHANGED", report["mesh_sha256_matches_source"])
for label, stats in report["strain_vs_rest"].items():
    print("STRAIN_VS_REST", label, {k: round(v, 4) for k, v in stats.items() if isinstance(v, float)})
print("SPEAR_LENGTH", round(report["spear_evaluated_length_m"], 4), "of", round(report["spear_local_length_m"], 4),
      "tilt", round(report["spear_axis_from_vertical_deg"], 3))
print("SPEAR_INTERSECTIONS", {k: v for k, v in report["spear_triangle_intersections"].items() if v})
print("WRIST", {k: round(v, 2) for k, v in report["wrist"].items()}, "elbow", round(report["elbow_flexion_world_deg"], 1),
      "forearm elevation", round(report["forearm_elevation_world_deg"], 1),
      "butt above ground mm", report["spear_butt_above_ground_mm"] and round(report["spear_butt_above_ground_mm"], 2))
if "deepest_hand_overlap_real_faces_mm" in report:
    print("DEEPEST_HAND_OVERLAP_MM", round(report["deepest_hand_overlap_real_faces_mm"], 3))
print("FAILURES", failures)
if failures:
    raise SystemExit(1)
print("VALIDATION_PASS")
