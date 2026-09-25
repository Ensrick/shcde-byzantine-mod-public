"""Build isolated aligned-knuckle static pose from the prior palm-socket candidate.

Headless Blender 4.4 invocation (from repo root):
blender -b art/shared_humanoid/candidates/attachment_socket_pilot/Byzantine_Spear_PalmSocket_CANDIDATE.blend --python art/shared_humanoid/candidates/grip_pose_search/build_aligned_candidate.py

The approved shared model and the prior attachment candidate are read-only.
This is a STATIC pose proof; source idle/walk/thrust actions are unchanged.
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "attachment_socket_pilot" / "Byzantine_Spear_PalmSocket_CANDIDATE.blend"
OUTPUT = HERE / "Byzantine_Spear_AlignedKnuckles_CANDIDATE.blend"
assert Path(bpy.data.filepath).resolve() == SOURCE.resolve(), bpy.data.filepath
sys.path.insert(0, str(HERE))
import arm_ik_candidate as pilot  # noqa: E402


for bone_name in ("index_01_r", "middle_01_r", "ring_01_r", "pinky_01_r"):
    bone = pilot.rig.pose.bones[bone_name]
    bone.rotation_quaternion = (bone.rotation_quaternion.copy() @
                                Quaternion(Vector((1, 0, 0)), -30 * 3.141592653589793 / 180))
report = pilot.set_pose(1.0, (0.021, -0.017, 0), yaw_deg=15)
assert report["knuckle_off_vertical_deg"] < 6
assert report["hand_inside_count"] == 0
assert report["upper_tip_to_elbow_gap_mm"] < 1
assert report["lower_tip_to_wrist_gap_mm"] < 1
assert report["index_deepest_mm"] < 1
assert report["middle_deepest_mm"] < 2
assert report["ring_deepest_mm"] < 1
assert report["pinky_deepest_mm"] < 1
assert report["thumb_deepest_mm"] < 3
assert pilot.rig.animation_data is None or pilot.rig.animation_data.action is None

grip_world = pilot.spear.matrix_world @ Matrix.Translation(
    (0, 0, pilot.spear["grip_height_from_butt_m"]))
hand_world = pilot.rig.matrix_world @ pilot.hand.matrix
hand_local_socket = hand_world.inverted() @ grip_world
def frame(matrix):
    q = matrix.to_quaternion().normalized()
    return {
        "translation_m": [round(float(v), 9) for v in matrix.translation],
        "rotation_wxyz": [round(float(v), 9) for v in q],
    }

source_manifest = SOURCE.parent / "attachment_frames.json"
manifest = json.loads(source_manifest.read_text(encoding="utf8"))
manifest["status"] = "isolated aligned-knuckle STATIC candidate; not approved for animation or production"
manifest["body_sockets"]["right_palm_shaft_grip"].update(frame(hand_local_socket))
manifest["body_sockets"]["right_palm_shaft_grip"]["description"] = (
    "Vertical spear shaft center after whole-hand knuckle alignment and coupled upperarm/lowerarm IK. "
    "The wrist joint remains a landmark, never the grip socket.")
manifest["calibration"].update({
    "source_blend": str(SOURCE.relative_to(HERE.parents[3])).replace("\\", "/"),
    "standing_frame": 16,
    "hand_alignment_rotation_deg": 33.5578156,
    "hand_yaw_about_shaft_deg": 15,
    "four_proximal_finger_bones_local_x_rotation_deg": -30,
    "spear_world_offset_from_parent_candidate_m": [0.021, -0.017, 0],
    "static_only": True,
})
manifest.pop("visual_candidate", None)
manifest_path = HERE / "attachment_frames_aligned.json"
manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf8")

# Update visible-in-viewport named body socket to the newly calibrated grip.
body_marker = bpy.data.objects["SOCKET.RightPalm.ShaftGrip"]
body_marker.matrix_world = grip_world
bpy.context.view_layer.update()
prop_marker = bpy.data.objects["SOCKET.Spear.MainGrip"]
assert (body_marker.matrix_world.translation - grip_world.translation).length < 1e-5
assert (prop_marker.matrix_world.translation - grip_world.translation).length < 1e-5

pilot.spear["attachment_manifest"] = manifest_path.name
pilot.spear["candidate_not_approved"] = True
pilot.rig["static_grip_candidate"] = "aligned_knuckle_row_yaw15_four_finger_open30"
pilot.rig["static_grip_parent_candidate"] = SOURCE.name
pilot.rig["static_grip_validation"] = "static pose only; action clips not retested"
pilot.scene.frame_set(16)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT), compress=True)
(HERE / "static_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
print("SAVED", OUTPUT)
print("MANIFEST", manifest_path)
print("REPORT", report)
