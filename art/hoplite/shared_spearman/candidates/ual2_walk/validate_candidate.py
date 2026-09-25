"""Validate a reopened isolated walk candidate with Blender 4.4 headlessly."""

from pathlib import Path
import json
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_candidate as util

saved = Path(bpy.data.filepath).resolve()
mixed = saved.name == "Byzantine_Walk_Carry_MIXED_CANDIDATE.blend"
full = saved.name == "Byzantine_Walk_Carry_UAL2_CANDIDATE.blend"
v2 = saved.name == "Byzantine_Walk_Carry_MIXED_V2_CANDIDATE.blend"
assert mixed or full or v2, saved
action_name = (
    "CANDIDATE_Byzantine_Walk_Carry_Mixed_V2" if v2 else
    "CANDIDATE_Byzantine_Walk_Carry_Mixed_UAL1_UAL2"
    if mixed else "CANDIDATE_Byzantine_Walk_Carry_UAL2"
)
report_file = HERE / ("mechanical_report_mixed_v2.json" if v2 else
                      "mechanical_report_mixed.json" if mixed else "mechanical_report.json")
review = HERE / ("review_v2" if v2 else "review_mixed" if mixed else "review")
scene = bpy.context.scene
rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
assert len(rig.data.bones) == 65
assert not rig.animation_data or not rig.animation_data.action
assert len([obj for obj in bpy.data.objects if obj.type == "ARMATURE"]) == 1
assert all(name in bpy.data.actions for name in (
    "Byzantine_Spear_Guard_Idle", "Byzantine_Walk_Carry",
    "Byzantine_Spear_Underarm_Thrust", "Walk_Carry_Loop", action_name,
))
action = bpy.data.actions[action_name]
assert action.use_fake_user and len(action.slots) == 1
assert tuple(round(v) for v in action.frame_range) == (0, 32)
assert scene["candidate_status"].startswith("experimental")
assert scene.render.image_settings.file_format == "PNG"
assert scene.render.fps == 30
assert all((review / f"three_quarter_f{frame:02d}.png").is_file()
           for frame in (0, 4, 8, 12, 16, 20, 24, 28, 32))
video = ("mixed_v2_walk_candidate.mp4" if v2 else
         "mixed_ual1_ual2_walk_candidate.mp4" if mixed else "ual2_walk_candidate.mp4")
assert (review / video).is_file()
if v2:
    assert (review / "mixed_v2_sprite_scale_96x120.mp4").is_file()
    assert all((review / f"contact_f{frame:02d}_sprite_96x120.png").is_file()
               for frame in (0, 3, 16, 19))
actual = util.metrics(scene, rig, action)
recorded = json.loads(report_file.read_text(encoding="utf-8"))
assert len(actual) == len(recorded) == 33
for one, two in zip(actual, recorded):
    assert one["frame"] == two["frame"]
    for key in ("foot_z", "spear_butt_z", "spear_tilt_degrees", "head_z",
                "pelvis_z", "chest_rotation_from_standing_degrees"):
        assert abs(one[key] - two[key]) < 2e-5, (one["frame"], key, one[key], two[key])
    for key in ("shield_sleeve_intersections", "shield_arm_intersections",
                "band_sleeve_intersections", "band_arm_intersections"):
        assert one[key] == two[key] == 0, (one["frame"], key)
assert actual[-1]["seam_error"] < 1e-5
if v2:
    comparison = json.loads((HERE / "v2_comparison.json").read_text(encoding="utf-8"))
    saved_frame = scene.frame_current
    saved_pose = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    rig.animation_data_create().action = action
    rig.animation_data.action_slot = action.slots[0]
    half_min = min(
        (scene.frame_set(frame, subframe=0.5),
         util.world_z_min(bpy.data.objects["Male_Peasant_Feet"]))[1]
        for frame in range(32)
    )
    rig.animation_data_clear()
    scene.frame_set(saved_frame)
    for bone in rig.pose.bones:
        bone.matrix_basis = saved_pose[bone.name]
    bpy.context.view_layer.update()
    assert abs(half_min - comparison["v2_min_boot_z_half_frames"]) < 2e-5
    assert half_min >= comparison["ground_world_z"] - 0.001
    assert comparison["max_ankle_xy_change_m"] < 0.001
    assert all(item["minimum_knee_bend_plane_dot"] > 0.95
               for item in comparison["joint_continuity"].values())
    print("VALID_V2_HALF_FRAME_GROUND_AND_KNEE_CONTINUITY", half_min)
print("VALID_CANDIDATE", saved)
print("VALID_FRAMES", len(actual))
print("VALID_SPEAR_BUTT_MIN_Z", min(item["spear_butt_z"] for item in actual))
print("VALID_BOOT_MIN_Z", min(item["foot_z"] for item in actual))
print("VALID_MAX_CHEST_ROTATION_DEGREES",
      max(item["chest_rotation_from_standing_degrees"] for item in actual))
print("VALID_ZERO_SHIELD_INTERSECTIONS_AND_LOOP_POSE")
