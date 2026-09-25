"""Reopen the saved power-grip candidate in a fresh process and check everything again.

From the repo root:

    blender --background -t 2 --factory-startup --python-exit-code 1 \
        art/shared_humanoid/candidates/grip_wrap_solver/Byzantine_Spear_PowerGrip_CANDIDATE.blend \
        --python art/shared_humanoid/candidates/grip_wrap_solver/validate_saved.py

Checks: Sol's overlap gate and the enclosure gate on the evaluated mesh; the
named socket against the prop and both scene markers; that only hand_r and the
digit bones differ from Sol's candidate and no mesh or skin weight changed
(against solve_report.json); skin strain against the rest mesh; the spear's
evaluated length; and which scene meshes the spear intersects. Writes
validation.json and exits non-zero on any failure.
"""

import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
ART = HERE.parents[2]
BLEND = HERE / "Byzantine_Spear_PowerGrip_CANDIDATE.blend"
sys.path.insert(0, str(ART / "tools"))
sys.path.insert(0, str(ART / "hoplite" / "shared_spearman"))
import anim_cookbook as ac  # noqa: E402
import attachment_sockets as sockets  # noqa: E402
import grip_enclosure as ge  # noqa: E402
import grip_quality  # noqa: E402
import semantic_rig  # noqa: E402

BODY_SOCKET, PROP_SOCKET = "right_palm_power_grip", "spear_main_grip"
DIGIT_BONES = {f"{d}_{s:02d}_r" for d in ge.DIGITS for s in (1, 2, 3)}

assert Path(bpy.data.filepath).resolve() == BLEND.resolve(), bpy.data.filepath
scene = bpy.context.scene
scene.frame_set(16)
bpy.context.view_layer.update()
rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
arms = bpy.data.objects["Male_Peasant_Arms"]
spear = bpy.data.objects["Byzantine_Right_Hand_Spear"]
solve_report = json.loads((HERE / "solve_report.json").read_text(encoding="utf8"))
failures = []


def check(condition, message):
    if not condition:
        failures.append(message)
    return condition


report = {"blend": BLEND.relative_to(ART.parent).as_posix(), "frame": scene.frame_current}
check(rig.animation_data is None or rig.animation_data.action is None, "rig has an active action")

# 1. Both gates on the evaluated mesh.
sol = grip_quality.check_grip(rig, arms, spear, 0.0165)
enclosure = ge.check_enclosure(rig, arms, spear)
report["sol_overlap_gate"] = sol
report["enclosure_gate"] = enclosure
check(sol["passes_numeric_grip_gate"], "Sol's overlap gate fails")
check(enclosure["passes_enclosure_gate"], "enclosure gate fails")

# 2. Named socket, prop socket and markers.
frames = sockets.load_manifest(HERE / "attachment_frames_power_grip.json")
anatomy = semantic_rig.load_anatomy_map()
hand_name = anatomy["roles"][frames["body_sockets"][BODY_SOCKET]["bone_role"]]["bone"]
check(spear.parent == rig and spear.parent_type == "BONE" and spear.parent_bone == hand_name,
      "spear is not bone-parented to the socket's hand bone")
body = sockets.body_socket_world(rig, hand_name, frames["body_sockets"][BODY_SOCKET])
prop = sockets.prop_socket_world(spear, frames["prop_sockets"][PROP_SOCKET])
distance, angle = sockets.frame_error(body, prop)
marker_body = bpy.data.objects.get("SOCKET.RightPalm.PowerGrip")
marker_prop = bpy.data.objects.get("SOCKET.Spear.MainGrip")
report["socket"] = {
    "body_to_prop_error_m": distance,
    "body_to_prop_error_deg": angle,
    "body_marker_error_m": sockets.frame_error(marker_body.matrix_world, body)[0] if marker_body else None,
    "prop_marker_error_m": sockets.frame_error(marker_prop.matrix_world, prop)[0] if marker_prop else None,
    "stale_sol_marker_present": "SOCKET.RightPalm.ShaftGrip" in bpy.data.objects,
    "socket_in_hand_local_m": frames["body_sockets"][BODY_SOCKET]["translation_m"],
}
check(distance < 1e-6 and angle < 1e-3, "socket frames disagree")
check(marker_body is not None and report["socket"]["body_marker_error_m"] < 1e-6, "body marker off")
check(marker_prop is not None and report["socket"]["prop_marker_error_m"] < 1e-6, "prop marker off")
check(not report["socket"]["stale_sol_marker_present"], "Sol's old body marker still in the scene")
check(all(bpy.data.objects[n].hide_render for n in ("SOCKET.RightPalm.PowerGrip", "SOCKET.Spear.MainGrip",
                                                    "LANDMARK.RightWrist.NOT_A_GRIP")), "a marker renders")

# 3. Only hand_r and the digits moved; no mesh or skin-weight edit.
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
check(set(changed) <= DIGIT_BONES | {"hand_r"}, f"unexpected pose changes: {set(changed) - DIGIT_BONES}")
check(not moved_or_scaled, f"location/scale channels changed: {moved_or_scaled}")
hand_q = np.array(rig.pose.bones["hand_r"].rotation_quaternion, dtype=np.float64)
report["hand_r_turn_deg"] = float(np.degrees(2 * np.arccos(min(1.0, abs(hand_q @ np.array(
    solve_report["source_pose"]["hand_r"]["q"]))))))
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
check(report["mesh_sha256_matches_source"], "mesh or skin weights differ from the source candidate")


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
report["strain_vs_rest"] = ge.edge_strain(arms, rest, posed)
report["strain_sol_fist_vs_rest_from_solve"] = solve_report["solution"]["strain"]["sol_fist_vs_rest_local"]
report["strain_sol_metric_vs_sol_fist_from_solve"] = solve_report["solution"]["strain"]["sol_metric_world_vs_sol_fist"]

# 5. Spear geometry and what it touches.
report["spear_evaluated_length_m"] = enclosure["shaft"]["evaluated_prop_length_m"]
report["spear_axis_from_vertical_deg"] = enclosure["shaft"]["axis_from_world_vertical_deg"]
report["spear_local_length_m"] = float(max(v.co.z for v in spear.data.vertices) - min(v.co.z for v in spear.data.vertices))
report["spear_triangle_intersections"] = {
    obj.name: ac.overlap_pairs(spear, obj) for obj in scene.objects
    if obj.type == "MESH" and obj is not spear and not obj.hide_render}

report["failures"] = failures
report["passes"] = not failures
(HERE / "validation.json").write_text(json.dumps(report, indent=2, default=float) + "\n", encoding="utf8")
print("SOL_GATE", sol["passes_numeric_grip_gate"], "knuckle", round(sol["knuckle_axis_error_deg"], 3))
for line in ge.summary_lines(enclosure):
    print(line)
print("SOCKET", report["socket"])
print("CHANGED_BONES", report["changed_pose_bones"], "hand_r turn", round(report["hand_r_turn_deg"], 3))
print("MESH_UNCHANGED", report["mesh_sha256_matches_source"])
for label, stats in report["strain_vs_rest"].items():
    print("STRAIN_VS_REST", label, {k: round(v, 4) for k, v in stats.items() if isinstance(v, float)})
print("SPEAR_LENGTH", round(report["spear_evaluated_length_m"], 4), "of", round(report["spear_local_length_m"], 4),
      "tilt", round(report["spear_axis_from_vertical_deg"], 3))
print("SPEAR_INTERSECTIONS", {k: v for k, v in report["spear_triangle_intersections"].items() if v})
print("FAILURES", failures)
if failures:
    raise SystemExit(1)
print("VALIDATION_PASS")
