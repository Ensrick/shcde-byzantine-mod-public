"""Numerical QA for the isolated playbook walk; no files are changed."""

from pathlib import Path
import json
import math
from statistics import median
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
import anim_cookbook as ac  # noqa: E402

BLEND = HERE / "Playbook_Walk_Pilot_CANDIDATE.blend"
OUT = HERE / "validation.json"
FRAMES = range(33)


def boot_min(feet, side):
    evaluated = feet.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        sign = 1 if side == "l" else -1
        return min((evaluated.matrix_world @ vert.co).z for vert in mesh.vertices
                   if feet.data.vertices[vert.index].co.x * sign > 0.015)
    finally:
        evaluated.to_mesh_clear()


def fixed_marker(feet, index):
    evaluated = feet.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        return evaluated.matrix_world @ mesh.vertices[index].co
    finally:
        evaluated.to_mesh_clear()


def positions(rig, action, end=32):
    ac.play(rig, action)
    scene = bpy.context.scene
    result = {}
    for frame in range(end+1):
        scene.frame_set(frame)
        result[frame] = {pb.name: rig.matrix_world @ pb.head for pb in rig.pose.bones}
    return result


def velocity_metrics(samples, end=32):
    names = ("pelvis", "Head", "foot_l", "foot_r")
    report = {}
    for name in names:
        velocity_in = samples[end][name] - samples[end-1][name]
        velocity_out = samples[1][name] - samples[0][name]
        jump = (velocity_out - velocity_in).length
        denom = max(velocity_in.length, velocity_out.length, 1e-9)
        report[name] = {"jump_m_per_frame": jump, "jump_over_peak_step": jump/denom,
                        "closing_position_error_m": (samples[end][name]-samples[0][name]).length}
    return report


def main():
    assert Path(bpy.data.filepath).resolve() == BLEND.resolve()
    scene = bpy.context.scene
    control = bpy.data.objects["PILOT_Animation_Control_Rig"]
    deform = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    feet = bpy.data.objects["Male_Peasant_Feet"]
    raw = bpy.data.actions["PILOT_Walk_RestAligned_Raw"]
    corrected = bpy.data.actions["PILOT_Walk_Contact_Control"]
    baked = bpy.data.actions["PILOT_Walk_Baked_Review"]
    p_raw = positions(control, raw, end=40)
    p_layered = positions(control, bpy.data.actions["PILOT_Walk_Upright_Layered"])
    p_final = positions(control, corrected)
    p_baked = positions(deform, baked)
    max_bake_error = max((p_baked[f][name] - p_final[f][name]).length
                         for f in FRAMES for name in p_final[f])
    ac.play(deform, baked)
    ground = bpy.data.objects["Ground"].location.z
    keyed = []
    half = []
    contact_markers = []
    for frame in range(32):
        scene.frame_set(frame)
        keyed.extend(boot_min(feet, side) for side in ("l", "r"))
        contact_markers.append({"right_toe": fixed_marker(feet, 1008),
                                "left_heel": fixed_marker(feet, 13),
                                "left_toe": fixed_marker(feet, 69)})
        scene.frame_set(frame, subframe=0.5)
        half.extend(boot_min(feet, side) for side in ("l", "r"))
    scene.frame_set(32)
    keyed.extend(boot_min(feet, side) for side in ("l", "r"))
    contact_markers.append({"right_toe": fixed_marker(feet, 1008),
                            "left_heel": fixed_marker(feet, 13),
                            "left_toe": fixed_marker(feet, 69)})
    # Source is an in-place walk; infer the actor's world travel from the
    # fixed right-toe vertex during clean support frames.  A changing
    # "lowest-sole centre" would jump when contact rolls heel to toe.
    actor_y = median([-(contact_markers[f+1]["right_toe"].y
                       - contact_markers[f]["right_toe"].y) for f in range(21, 30)])
    travel = Vector((0, actor_y, 0))
    right_contact = []
    for f in (*range(21, 32), 0, 1, 2):
        a, b = contact_markers[f]["right_toe"], contact_markers[f+1]["right_toe"]
        active = max(a.z, b.z) <= ground + 0.005
        right_contact.append({"from": f, "to": f+1, "active": active,
                              "world_drift_xy_m": (b-a+travel).xy.length})
    right_drift = max(row["world_drift_xy_m"] for row in right_contact if row["active"])
    left_toe_contact = []
    for f in range(4, 16):
        a, b = contact_markers[f]["left_toe"], contact_markers[f+1]["left_toe"]
        active = max(a.z, b.z) <= ground + 0.005
        left_toe_contact.append({"from":f,"to":f+1,"active":active,
                                 "world_drift_xy_m":(b-a+travel).xy.length})
    left_toe_drift = max(row["world_drift_xy_m"] for row in left_toe_contact if row["active"])
    left_heel_drift = (contact_markers[1]["left_heel"]
                       - contact_markers[0]["left_heel"] + travel).xy.length
    ac.play(deform, baked)
    bone_spikes = []
    quaternion_sign_flips = []
    for frame in range(32):
        scene.frame_set(frame)
        first = {pb.name: pb.rotation_quaternion.copy() for pb in deform.pose.bones}
        scene.frame_set(frame + 1)
        for pb in deform.pose.bones:
            q0, q1 = first[pb.name], pb.rotation_quaternion
            angle = math.degrees(q0.rotation_difference(q1).angle)
            if angle > 45:
                bone_spikes.append({"frame": frame, "bone": pb.name, "angle_deg": angle})
            if q0.dot(q1) < 0:
                quaternion_sign_flips.append({"frame": frame, "bone": pb.name})
    # Source is an in-place walk; world-space stance drift is not meaningful
    # without its intended actor travel.  Report bone motion and ground checks.
    report = {
        "bake_max_bone_head_error_m": max_bake_error,
        "raw_seam": velocity_metrics(p_raw, end=40),
        "layered_seam": velocity_metrics(p_layered),
        "final_seam": velocity_metrics(p_baked),
        "ground_z_m": ground,
        "keyed_min_boot_z_m": min(keyed),
        "half_frame_min_boot_z_m": min(half),
        "keyed_penetration_m": max(0.0, ground-min(keyed)),
        "half_frame_penetration_m": max(0.0, ground-min(half)),
        "rotation_spikes_over_45deg": bone_spikes,
        "quaternion_sign_flips": quaternion_sign_flips,
        "phase_aware_contact": {
            "right_toe_marker_index": 1008, "left_heel_marker_index": 13,
            "left_toe_marker_index": 69,
            "virtual_actor_travel_per_frame_y_m": actor_y,
            "right_toe_intervals": right_contact,
            "max_active_right_toe_drift_m": right_drift,
            "left_toe_intervals": left_toe_contact,
            "max_active_left_toe_drift_m": left_toe_drift,
            "left_heel_landing_drift_0_1_m": left_heel_drift,
            "stance_drift_under_1cm": (right_drift <= 0.010 and left_toe_drift <= 0.010
                                         and left_heel_drift <= 0.010),
        },
        "render": str(HERE / "review" / "playbook_walk_six_cycles_30fps.mp4"),
    }
    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k not in ("raw_seam", "layered_seam", "final_seam")}, indent=2))
    print("RAW_SEAM", json.dumps(report["raw_seam"]))
    print("LAYERED_SEAM", json.dumps(report["layered_seam"]))
    print("FINAL_SEAM", json.dumps(report["final_seam"]))
    print("PHASE_AWARE_CONTACT", json.dumps(report["phase_aware_contact"]))
    assert max_bake_error < 1e-4
    assert min(keyed) >= ground - 0.001
    assert min(half) >= ground - 0.001


if __name__ == "__main__":
    main()
