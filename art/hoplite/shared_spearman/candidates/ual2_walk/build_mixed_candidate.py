"""Blend UAL2 upper-body rhythm into the approved UAL1 carry gait.

The approved 33-frame leg/pelvis action is the complete walking base. UAL2
Walk_Carry_Loop contributes retimed relative spine, neck, head and shoulder
motion. This is a separate candidate; neither source action is modified.
"""

from math import floor
from pathlib import Path
import json
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_candidate as util


OUTPUT = HERE / "Byzantine_Walk_Carry_MIXED_CANDIDATE.blend"
REPORT = HERE / "mechanical_report_mixed.json"
BASELINE_REPORT = HERE / "mechanical_report_approved_walk.json"
ACTION_NAME = "CANDIDATE_Byzantine_Walk_Carry_Mixed_UAL1_UAL2"
OLD_ACTION = "Byzantine_Walk_Carry"


def upper_influence(name):
    if name in ("spine_01", "spine_02", "spine_03"):
        return 0.30
    if name.startswith("neck_") or name == "Head":
        return 0.32
    if name.startswith("clavicle_"):
        return 0.22
    if name.startswith("upperarm_"):
        return 0.12
    if name.startswith("lowerarm_"):
        return 0.05
    return 0.0


def main():
    bpy.ops.wm.open_mainfile(filepath=str(util.APPROVED))
    scene = bpy.context.scene
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    assert not rig.animation_data or not rig.animation_data.action
    standing = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    old = bpy.data.actions[OLD_ACTION]
    rig.animation_data_create().action = old
    rig.animation_data.action_slot = old.slots[0]
    old_poses = {}
    for frame in range(util.LAST + 1):
        scene.frame_set(frame)
        old_poses[frame] = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    rig.animation_data_clear()
    scene.frame_set(16)
    for bone in rig.pose.bones:
        bone.matrix_basis = standing[bone.name]
    bpy.context.view_layer.update()
    baseline_report = util.metrics(scene, rig, old)
    BASELINE_REPORT.write_text(json.dumps(baseline_report, indent=2), encoding="utf-8")
    rig.animation_data_create().action = old
    rig.animation_data.action_slot = old.slots[0]
    scene.frame_set(0)
    old_hand_orientation = rig.pose.bones["hand_r"].matrix.to_3x3().to_4x4()
    rig.animation_data_clear()
    scene.frame_set(16)
    for bone in rig.pose.bones:
        bone.matrix_basis = standing[bone.name]

    before_objects = set(bpy.data.objects)
    before_actions = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(util.UAL2))
    objects = set(bpy.data.objects) - before_objects
    imported_actions = set(bpy.data.actions) - before_actions
    donor = next(obj for obj in objects if obj.type == "ARMATURE")
    assert len(donor.data.bones) == len(rig.data.bones) == 65
    source = bpy.data.actions[util.SOURCE_NAME]
    assert source in imported_actions and tuple(round(x) for x in source.frame_range) == (0, util.SOURCE_LAST)
    donor.animation_data_create().action = source
    donor.animation_data.action_slot = source.slots[0]
    source_poses = {}
    for frame in range(util.LAST + 1):
        source_frame = frame * util.SOURCE_LAST / util.LAST
        whole = floor(source_frame)
        scene.frame_set(whole, subframe=source_frame - whole)
        source_poses[frame] = {bone.name: bone.matrix_basis.copy() for bone in donor.pose.bones}
    donor.animation_data_clear()
    for obj in objects:
        bpy.data.objects.remove(obj, do_unlink=True)
    for action in imported_actions:
        if action != source:
            bpy.data.actions.remove(action)
    source.use_fake_user = True

    action = bpy.data.actions.new(ACTION_NAME)
    action.use_fake_user = True
    rig.animation_data_create().action = action
    ref = source_poses[0]
    spear = bpy.data.objects["Byzantine_Right_Hand_Spear"]
    for frame in range(util.LAST + 1):
        scene.frame_set(frame)
        src = source_poses[0 if frame == util.LAST else frame]
        base = old_poses[frame]
        for bone in rig.pose.bones:
            name = bone.name
            bone.matrix_basis = base[name].copy()
            strength = upper_influence(name)
            if strength:
                delta = ref[name].to_quaternion().inverted() @ src[name].to_quaternion()
                bone.rotation_quaternion = base[name].to_quaternion() @ Quaternion((1, 0, 0, 0)).slerp(delta, strength)
        bpy.context.view_layer.update()
        hand = rig.pose.bones["hand_r"]
        hand.matrix = Matrix.Translation(hand.head) @ old_hand_orientation
        bpy.context.view_layer.update()
        # Small elbow lift only where the moving torso would ground the butt.
        butt = util.world_z_min(spear)
        if butt < 0.002:
            wrist = rig.matrix_world @ hand.head
            util.aim_bone(rig, "lowerarm_r", wrist + Vector((0, 0, 0.002 - butt + 0.005)))
            hand.matrix = Matrix.Translation(hand.head) @ old_hand_orientation
            bpy.context.view_layer.update()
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
    # The fallback does not change a single pelvis or leg key. Verify the
    # measured boot soles and contact paths remain identical to the approved
    # gait, including its known minor review-ground penetration.
    assert all(
        abs(candidate["foot_z"] - approved["foot_z"]) < 1e-6
        and all(abs(candidate["boots"][side]["min_z"] - approved["boots"][side]["min_z"]) < 1e-6
                and all(abs(a-b) < 1e-6 for a, b in zip(candidate["boots"][side]["sole_center_xy"], approved["boots"][side]["sole_center_xy"]))
                for side in ("negative_x", "positive_x"))
        for candidate, approved in zip(report, baseline_report)
    ), "mixed-donor candidate regressed the approved feet"
    print("WORST_FOOT_Z", min(x["foot_z"] for x in report))
    print("WORST_SPEAR_BUTT_Z", min(x["spear_butt_z"] for x in report))
    print("MAX_SPEAR_TILT", max(x["spear_tilt_degrees"] for x in report))
    print("MAX_COLLISIONS", {key: max(x[key] for x in report) for key in report[0] if key.endswith("intersections")})
    print("SEAM", report[-1]["seam_error"])
    assert report[-1]["seam_error"] < 1e-5
    assert min(x["spear_butt_z"] for x in report) >= 0.001
    assert max(x["spear_tilt_degrees"] for x in report) < 4.0
    assert not any(x[key] for x in report for key in x if key.endswith("intersections"))
    scene["candidate_source"] = "UAL1 Byzantine_Walk_Carry leg/pelvis base + UAL2 Standard Walk_Carry_Loop retimed upper motion"
    scene["candidate_status"] = "experimental; requires visual review and old gait seam polish"
    scene["candidate_report"] = REPORT.name
    util.REVIEW = HERE / "review_mixed"
    util.render_keys(scene, rig, action)
    rig.animation_data_clear()
    scene.frame_set(16)
    for bone in rig.pose.bones:
        bone.matrix_basis = standing[bone.name]
    bpy.context.view_layer.update()
    for image in bpy.data.images:
        if image.source == "FILE" and image.users and not image.packed_file:
            image.pack()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
    print("SAVED", OUTPUT)


if __name__ == "__main__":
    main()
