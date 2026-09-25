"""Isolated V2: correct mixed-walk heel/toe contacts on their own leg.

The UAL1/UAL2 mixed action is the complete motion source. Penetrating heel
vertices use a small two-bone thigh/calf solve toward an ankle-height target;
penetrating ball vertices use toe dorsiflexion around the existing ball joint.
No pelvis, torso, shield, spear, hand or finger transforms are edited. All
corrections are on a new action and the approved files remain untouched.
"""

from math import degrees, radians, sqrt
from pathlib import Path
import json
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_candidate as util
from leg_target_solver import solve_leg


SOURCE_BLEND = HERE / "Byzantine_Walk_Carry_MIXED_CANDIDATE.blend"
OUTPUT = HERE / "Byzantine_Walk_Carry_MIXED_V2_CANDIDATE.blend"
REPORT = HERE / "mechanical_report_mixed_v2.json"
COMPARISON = HERE / "v2_comparison.json"
ACTION_NAME = "CANDIDATE_Byzantine_Walk_Carry_Mixed_V2"
SOURCE_NAME = "CANDIDATE_Byzantine_Walk_Carry_Mixed_UAL1_UAL2"
GROUND_Z = -0.004
SAFE_Z = GROUND_Z + 0.001
LAST = 32
SIDES = ("l", "r")


def lowest_vertex(feet, side):
    """Classify the currently lowest original boot vertex by skin weight."""
    dg = bpy.context.evaluated_depsgraph_get()
    evaluated = feet.evaluated_get(dg)
    mesh = evaluated.to_mesh()
    try:
        assert len(mesh.vertices) == len(feet.data.vertices)
        sign = 1 if side == "l" else -1
        height, index = min(
            ((evaluated.matrix_world @ vertex.co).z, vertex.index)
            for vertex in mesh.vertices
            if feet.data.vertices[vertex.index].co.x * sign > 0.015
        )
        original = feet.data.vertices[index]
        groups = {feet.vertex_groups[g.group].name: g.weight for g in original.groups}
        return height, index, groups
    finally:
        evaluated.to_mesh_clear()


def rotate_ball(rig, side, degrees_amount, starting=None):
    ball = rig.pose.bones[f"ball_{side}"]
    if starting is not None:
        ball.matrix = starting.copy()
        bpy.context.view_layer.update()
    head = ball.head.copy()
    ball.matrix = (
        Matrix.Translation(head)
        @ Matrix.Rotation(radians(-degrees_amount), 4, "X")
        @ Matrix.Translation(-head)
        @ ball.matrix
    )
    bpy.context.view_layer.update()


def required_toe_pitch(rig, feet, side):
    """Find the minimum dorsiflexion that clears the penetrating toe."""
    ball = rig.pose.bones[f"ball_{side}"]
    starting = ball.matrix.copy()
    low, high = 0.0, 20.0
    rotate_ball(rig, side, high, starting)
    assert lowest_vertex(feet, side)[0] >= SAFE_Z, (side, "toe could not clear")
    for _ in range(12):
        middle = (low+high)/2
        rotate_ball(rig, side, middle, starting)
        if lowest_vertex(feet, side)[0] >= SAFE_Z:
            high = middle
        else:
            low = middle
    ball.matrix = starting
    bpy.context.view_layer.update()
    return high


def circular_upper_envelope(values, neighbor_factor=0.45):
    """Spread correction across nearby frames without losing clearance."""
    return [max(values[i], neighbor_factor*values[(i-1)%LAST],
                neighbor_factor*values[(i+1)%LAST])
            for i in range(LAST)]


def vector_distance(a, b):
    return sqrt(sum((x-y)*(x-y) for x, y in zip(a, b)))


def seam_jump(report, landmark, seam):
    prev = report[(seam-1)%LAST]["landmarks"][landmark]
    here = report[seam]["landmarks"][landmark]
    after = report[(seam+1)%LAST]["landmarks"][landmark]
    return vector_distance([after[i]-here[i] for i in range(3)],
                           [here[i]-prev[i] for i in range(3)])


def joint_samples(scene, rig, action):
    rig.animation_data_create().action = action
    rig.animation_data.action_slot = action.slots[0]
    values = []
    for frame in range(LAST+1):
        scene.frame_set(frame)
        row = {}
        for side in SIDES:
            thigh = rig.pose.bones[f"thigh_{side}"]
            calf = rig.pose.bones[f"calf_{side}"]
            foot = rig.pose.bones[f"foot_{side}"]
            H, K, A = thigh.head.copy(), calf.head.copy(), calf.tail.copy()
            axis = (A-H).normalized()
            knee_plane = K-H-axis*((K-H).dot(axis))
            row[side] = {
                "knee": list(rig.matrix_world @ K),
                "knee_plane": list(knee_plane.normalized()),
                "thigh_quaternion": list(thigh.matrix_basis.to_quaternion()),
                "calf_quaternion": list(calf.matrix_basis.to_quaternion()),
                "foot_quaternion": list(foot.matrix_basis.to_quaternion()),
            }
        values.append(row)
    rig.animation_data_clear()
    return values


def quaternion_angle_degrees(a, b):
    from mathutils import Quaternion
    return degrees(Quaternion(a).rotation_difference(Quaternion(b)).angle)


def render_contact_stills(scene, rig, action):
    review = HERE / "review_v2"
    review.mkdir(exist_ok=True)
    camera = scene.camera
    rig.animation_data_create().action = action
    rig.animation_data.action_slot = action.slots[0]
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x, scene.render.resolution_y = 540, 660
    for frame in (3, 19):
        scene.frame_set(frame)
        scene.render.filepath = str(review / f"contact_f{frame:02d}_three_quarter.png")
        bpy.ops.render.render(write_still=True)
    old_location = camera.location.copy()
    old_rotation = camera.rotation_euler.copy()
    camera.location = Vector((5.0, 0.0, 2.1))
    camera.rotation_euler = (Vector((0, 0, 1.35))-camera.location).to_track_quat("-Z","Y").to_euler()
    for frame in (3, 19):
        scene.frame_set(frame)
        scene.render.filepath = str(review / f"contact_f{frame:02d}_side.png")
        bpy.ops.render.render(write_still=True)
    camera.location, camera.rotation_euler = old_location, old_rotation
    scene.render.resolution_x, scene.render.resolution_y = 96, 120
    for frame in (0, 3, 16, 19):
        scene.frame_set(frame)
        scene.render.filepath = str(review / f"contact_f{frame:02d}_sprite_96x120.png")
        bpy.ops.render.render(write_still=True)
    scene.render.resolution_x, scene.render.resolution_y = 540, 660
    rig.animation_data_clear()


def render_sprite_video(scene, rig, action):
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x, scene.render.resolution_y = 96, 120
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.frame_start, scene.frame_end, scene.render.fps = 0, 31, 30
    scene.render.filepath = str(HERE / "review_v2" / "mixed_v2_sprite_scale_96x120.mp4")
    rig.animation_data_create().action = action
    rig.animation_data.action_slot = action.slots[0]
    bpy.ops.render.render(animation=True)
    scene.render.image_settings.file_format = "PNG"
    scene.frame_end = LAST
    scene.render.resolution_x, scene.render.resolution_y = 540, 660
    print("SPRITE_VIDEO", HERE / "review_v2" / "mixed_v2_sprite_scale_96x120.mp4")


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_BLEND))
    scene = bpy.context.scene
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    feet = bpy.data.objects["Male_Peasant_Feet"]
    assert not rig.animation_data or not rig.animation_data.action
    standing = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    source = bpy.data.actions[SOURCE_NAME]
    baseline = util.metrics(scene, rig, source)
    rig.animation_data_create().action = source
    rig.animation_data.action_slot = source.slots[0]
    poses = []
    heel_raw = {side: [] for side in SIDES}
    toe_raw = {side: [] for side in SIDES}
    origins = []
    for frame in range(LAST):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        poses.append({bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones})
        for side in SIDES:
            z, index, groups = lowest_vertex(feet, side)
            if z < SAFE_Z:
                if groups.get(f"ball_{side}", 0.0) >= 0.6:
                    toe_raw[side].append(required_toe_pitch(rig, feet, side))
                    heel_raw[side].append(0.0)
                    kind = "toe"
                else:
                    heel_raw[side].append(SAFE_Z-z)
                    toe_raw[side].append(0.0)
                    kind = "heel"
                origins.append({"frame": frame, "side": side, "kind": kind,
                                "vertex_index": index, "initial_min_z": z})
            else:
                heel_raw[side].append(0.0)
                toe_raw[side].append(0.0)
    rig.animation_data_clear()
    heel_lifts = {side: circular_upper_envelope(heel_raw[side]) for side in SIDES}
    toe_pitches = {side: circular_upper_envelope(toe_raw[side]) for side in SIDES}
    assert max(max(v) for v in heel_lifts.values()) <= 0.010
    assert max(max(v) for v in toe_pitches.values()) <= 15.0

    action = bpy.data.actions.new(ACTION_NAME)
    action.use_fake_user = True
    rig.animation_data_create().action = action
    knee_errors = []
    for frame in range(LAST+1):
        scene.frame_set(frame)
        index = frame % LAST
        for bone in rig.pose.bones:
            bone.matrix_basis = poses[index][bone.name].copy()
        bpy.context.view_layer.update()
        for side in SIDES:
            if heel_lifts[side][index]:
                stats = solve_leg(rig, side, heel_lifts[side][index])
                knee_errors.append(max(stats["knee_distance_m"], stats["ankle_distance_m"]))
            if toe_pitches[side][index]:
                rotate_ball(rig, side, toe_pitches[side][index])
        for bone in rig.pose.bones:
            bone.rotation_mode = "QUATERNION"
            bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
            if bone.name == "pelvis":
                bone.keyframe_insert(data_path="location", frame=frame)
    rig.animation_data_clear()
    scene.frame_set(16)
    for bone in rig.pose.bones:
        bone.matrix_basis = standing[bone.name]
    bpy.context.view_layer.update()
    report = util.metrics(scene, rig, action)
    REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Half-frames catch Bezier overshoot between the 30 fps integer keys.
    half_min = float("inf")
    saved_frame = scene.frame_current
    rig.animation_data_create().action = action
    rig.animation_data.action_slot = action.slots[0]
    for frame in range(LAST):
        scene.frame_set(frame, subframe=0.5)
        half_min = min(half_min, util.world_z_min(feet))
    rig.animation_data_clear()
    scene.frame_set(saved_frame)
    for bone in rig.pose.bones:
        bone.matrix_basis = standing[bone.name]
    bpy.context.view_layer.update()

    comparison = {
        "ground_world_z": GROUND_Z,
        "contact_origin": origins,
        "heel_lifts_m": heel_lifts,
        "toe_pitches_degrees": toe_pitches,
        "baseline_min_boot_z": min(x["foot_z"] for x in baseline),
        "v2_min_boot_z": min(x["foot_z"] for x in report),
        "v2_min_boot_z_half_frames": half_min,
        "baseline_min_spear_butt_z": min(x["spear_butt_z"] for x in baseline),
        "v2_min_spear_butt_z": min(x["spear_butt_z"] for x in report),
        "baseline_head_span_m": max(x["head_z"] for x in baseline)-min(x["head_z"] for x in baseline),
        "v2_head_span_m": max(x["head_z"] for x in report)-min(x["head_z"] for x in report),
        "max_knee_target_error_m": max(knee_errors, default=0.0),
        "max_ankle_xy_change_m": max(vector_distance(
            baseline[frame]["landmarks"][name][:2], report[frame]["landmarks"][name][:2])
            for frame in range(LAST+1) for name in ("foot_l", "foot_r")),
        "seam_velocity_jump_m_per_frame": {
            f"{name}_{seam}": {"baseline": seam_jump(baseline, name, seam),
                                   "v2": seam_jump(report, name, seam)}
            for seam in (0,16) for name in ("foot_l", "foot_r")
        },
    }
    source_joints = joint_samples(scene, rig, source)
    v2_joints = joint_samples(scene, rig, action)
    comparison["joint_continuity"] = {}
    for side in SIDES:
        plane_dots = [sum(a*b for a,b in zip(source_joints[frame][side]["knee_plane"],
                                             v2_joints[frame][side]["knee_plane"]))
                      for frame in range(LAST+1)]
        comparison["joint_continuity"][side] = {
            "minimum_knee_bend_plane_dot": min(plane_dots),
            "maximum_knee_world_shift_m": max(vector_distance(
                source_joints[frame][side]["knee"], v2_joints[frame][side]["knee"])
                for frame in range(LAST+1)),
            "maximum_thigh_correction_degrees": max(quaternion_angle_degrees(
                source_joints[frame][side]["thigh_quaternion"],
                v2_joints[frame][side]["thigh_quaternion"]) for frame in range(LAST+1)),
            "maximum_calf_correction_degrees": max(quaternion_angle_degrees(
                source_joints[frame][side]["calf_quaternion"],
                v2_joints[frame][side]["calf_quaternion"]) for frame in range(LAST+1)),
            "frame_to_frame_degrees": {
                bone: {
                    "baseline_max": max(quaternion_angle_degrees(
                        source_joints[frame][side][f"{bone}_quaternion"],
                        source_joints[frame+1][side][f"{bone}_quaternion"])
                        for frame in range(LAST)),
                    "v2_max": max(quaternion_angle_degrees(
                        v2_joints[frame][side][f"{bone}_quaternion"],
                        v2_joints[frame+1][side][f"{bone}_quaternion"])
                        for frame in range(LAST)),
                }
                for bone in ("thigh", "calf", "foot")
            },
        }
    COMPARISON.write_text(json.dumps(comparison, indent=2), encoding="utf-8")
    print("V2_COMPARISON", json.dumps(comparison, sort_keys=True))
    print("V2_MAX_COLLISIONS", {key: max(x[key] for x in report)
                                for key in report[0] if key.endswith("intersections")})
    print("V2_MAX_SPEAR_TILT", max(x["spear_tilt_degrees"] for x in report))
    print("V2_SEAM_POSE", report[-1]["seam_error"])
    assert report[-1]["seam_error"] < 1e-5
    assert comparison["v2_min_boot_z"] >= GROUND_Z - 1e-4
    assert comparison["v2_min_boot_z_half_frames"] >= GROUND_Z - 0.001
    assert comparison["v2_min_spear_butt_z"] >= GROUND_Z + 0.005
    assert comparison["max_ankle_xy_change_m"] < 0.001
    assert all(info["minimum_knee_bend_plane_dot"] > 0.95
               and info["maximum_knee_world_shift_m"] < 0.030
               and all(step["v2_max"] <= step["baseline_max"] + 7.0
                       for step in info["frame_to_frame_degrees"].values())
               for info in comparison["joint_continuity"].values())
    assert max(x["spear_tilt_degrees"] for x in report) < 4.0
    assert all(x[key] == 0 for x in report for key in x if key.endswith("intersections"))

    scene["candidate_source"] = "Mixed UAL1/UAL2 walk plus local heel IK and toe dorsiflexion"
    scene["candidate_status"] = "experimental V2; foot seam timing still needs review"
    scene["candidate_report"] = REPORT.name
    util.REVIEW = HERE / "review_v2"
    rig.animation_data_create()
    util.render_keys(scene, rig, action)
    render_contact_stills(scene, rig, action)
    render_sprite_video(scene, rig, action)
    rig.animation_data_clear()
    scene.frame_set(16)
    for bone in rig.pose.bones:
        bone.matrix_basis = standing[bone.name]
    bpy.context.view_layer.update()
    for image in bpy.data.images:
        if image.source == "FILE" and image.users and not image.packed_file:
            image.pack()
    if "--preview-only" not in sys.argv:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
        print("SAVED", OUTPUT)


if __name__ == "__main__":
    main()
