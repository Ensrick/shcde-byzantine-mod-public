"""Bake and validate a restrained spear-and-shield guard idle.

The assembled standing spearman is the reference pose. The shared soldier idle
supplies small relative rotations; it is never edited or applied directly to
the finished equipment. This module creates a separate optional action and
leaves the standing scene as it was.
"""

from math import acos, degrees

import bpy
from mathutils import Quaternion, Vector

from shield_attachment import collision_count


ACTION_NAME = "Byzantine_Spear_Guard_Idle"
SOURCE_ACTION_NAME = "Idle_Loop_Shared_Soldier"
REFERENCE_FRAME = 16
LAST_FRAME = 60
GROUND_Z_M = -0.004
MIN_BUTT_CLEARANCE_M = 0.005
MAX_SPEAR_TILT_DEG = 4.0


def _motion_amount(name):
    # A little more motion in the shield arm makes the guard read at sprite
    # scale; the right arm stays quiet enough to keep the long spear upright.
    if name.startswith(("clavicle_", "upperarm_", "lowerarm_", "hand_")):
        return 0.85 if name.endswith("_l") else 0.60
    if name in {"spine_02", "spine_03", "neck_01"}:
        return 0.75
    if name == "Head":
        return 0.50
    return 0.0


def _matrix_error(first, second):
    return max(
        abs(left - right)
        for first_row, second_row in zip(first, second)
        for left, right in zip(first_row, second_row)
    )


def bake_guard_idle(rig):
    """Return a new 0–60 action while preserving the assembled standing pose.

    Frame 16 equals that pose. Frame 60 is explicitly keyed to frame 0 so the
    loop closes exactly despite a small seam in the shared source action.
    """
    assert rig.type == "ARMATURE" and len(rig.data.bones) == 65
    assert not rig.animation_data or rig.animation_data.action is None
    assert ACTION_NAME not in bpy.data.actions
    assert all(bone.rotation_mode == "QUATERNION" for bone in rig.pose.bones)
    source = bpy.data.actions[SOURCE_ACTION_NAME]
    assert len(source.slots) == 1
    assert tuple(round(value) for value in source.frame_range) == (0, LAST_FRAME)

    scene = bpy.context.scene
    saved_frame = scene.frame_current
    standing = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    samples = {}
    action = None
    try:
        rig.animation_data_create().action = source
        rig.animation_data.action_slot = source.slots[0]
        for frame in range(LAST_FRAME + 1):
            scene.frame_set(frame)
            samples[frame] = {
                bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones
            }
        rig.animation_data_clear()

        reference = samples[REFERENCE_FRAME]
        action = bpy.data.actions.new(ACTION_NAME)
        action.use_fake_user = True
        rig.animation_data_create().action = action
        for frame in range(LAST_FRAME + 1):
            # The source's end is within a fraction of a degree of its start,
            # but use the start exactly to avoid an idle loop snap.
            source_pose = samples[0] if frame == LAST_FRAME else samples[frame]
            scene.frame_set(frame)
            for bone in rig.pose.bones:
                name = bone.name
                strength = _motion_amount(name)
                base = reference[name]
                source_matrix = source_pose[name]
                delta = base.to_quaternion().inverted() @ source_matrix.to_quaternion()
                bone.matrix_basis = standing[name].copy()
                bone.rotation_quaternion = (
                    standing[name].to_quaternion()
                    @ Quaternion((1, 0, 0, 0)).slerp(delta, strength)
                )
                bone.location = (
                    standing[name].to_translation()
                    + strength * (source_matrix.to_translation() - base.to_translation())
                )
                bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
                if name == "pelvis":
                    bone.keyframe_insert(data_path="location", frame=frame)
        assert len(action.slots) == 1
        return action
    finally:
        rig.animation_data_clear()
        scene.frame_set(saved_frame)
        for bone in rig.pose.bones:
            bone.matrix_basis = standing[bone.name]
        bpy.context.view_layer.update()


def validate_guard_idle(
    rig,
    action,
    spear,
    shield,
    fitted_band,
    left_sleeve,
    arm_mesh,
    ground,
    ground_z=GROUND_Z_M,
    min_butt_clearance=MIN_BUTT_CLEARANCE_M,
    max_spear_tilt=MAX_SPEAR_TILT_DEG,
):
    """Check every frame for loop closure, standing pose, gear and ground.

    The returned metrics are JSON serializable so a builder can store them on
    the scene and check the reopened blend file later.
    """
    assert not rig.animation_data or rig.animation_data.action is None
    assert action.name == ACTION_NAME and len(action.slots) == 1
    assert tuple(round(value) for value in action.frame_range) == (0, LAST_FRAME)
    assert spear.parent == rig and spear.parent_bone == "hand_r"
    assert shield.parent == rig and shield.parent_bone == "lowerarm_l"
    assert fitted_band.parent == shield
    actual_ground_z = min((ground.matrix_world @ vertex.co).z for vertex in ground.data.vertices)
    assert abs(actual_ground_z - ground_z) < 1e-4

    scene = bpy.context.scene
    saved_frame = scene.frame_current
    standing_basis = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    standing_pose = {bone.name: bone.matrix.copy() for bone in rig.pose.bones}
    standing_spear = spear.matrix_world.copy()
    standing_shield = shield.matrix_world.copy()
    minimum_clearance = float("inf")
    clearance_frame = None
    maximum_tilt = 0.0
    maximum_head_travel = 0.0
    maximum_hand_travel = 0.0
    maximum_shield_travel = 0.0
    maximum_seam_error = 0.0
    maximum_reference_error = 0.0
    first_pose = None
    first_spear = None
    first_shield = None
    try:
        rig.animation_data_create().action = action
        rig.animation_data.action_slot = action.slots[0]
        scene.frame_set(REFERENCE_FRAME)
        bpy.context.view_layer.update()
        reference_head = (rig.matrix_world @ rig.pose.bones["Head"].head).copy()
        reference_hand = (rig.matrix_world @ rig.pose.bones["hand_r"].head).copy()
        reference_shield = shield.matrix_world.translation.copy()

        for frame in range(LAST_FRAME + 1):
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            if frame == 0:
                first_pose = {
                    bone.name: bone.matrix.copy() for bone in rig.pose.bones
                }
                first_spear = spear.matrix_world.copy()
                first_shield = shield.matrix_world.copy()
            elif frame == REFERENCE_FRAME:
                maximum_reference_error = max(
                    _matrix_error(standing_pose[bone.name], bone.matrix)
                    for bone in rig.pose.bones
                )
                maximum_reference_error = max(
                    maximum_reference_error,
                    _matrix_error(standing_spear, spear.matrix_world),
                    _matrix_error(standing_shield, shield.matrix_world),
                )
            elif frame == LAST_FRAME:
                maximum_seam_error = max(
                    _matrix_error(first_pose[bone.name], bone.matrix)
                    for bone in rig.pose.bones
                )
                maximum_seam_error = max(
                    maximum_seam_error,
                    _matrix_error(first_spear, spear.matrix_world),
                    _matrix_error(first_shield, shield.matrix_world),
                )

            butt_z = min((spear.matrix_world @ vertex.co).z for vertex in spear.data.vertices)
            clearance = butt_z - ground_z
            if clearance < minimum_clearance:
                minimum_clearance, clearance_frame = clearance, frame
            axis = (spear.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
            tilt = degrees(acos(max(-1.0, min(1.0, axis.z))))
            maximum_tilt = max(maximum_tilt, tilt)

            assert collision_count(shield, left_sleeve) == 0, ("shield/sleeve", frame)
            assert collision_count(shield, arm_mesh) == 0, ("shield/arm", frame)
            assert collision_count(fitted_band, left_sleeve) == 0, ("band/sleeve", frame)
            assert collision_count(fitted_band, arm_mesh) == 0, ("band/arm", frame)

            head = rig.matrix_world @ rig.pose.bones["Head"].head
            hand = rig.matrix_world @ rig.pose.bones["hand_r"].head
            maximum_head_travel = max(maximum_head_travel, (head - reference_head).length)
            maximum_hand_travel = max(maximum_hand_travel, (hand - reference_hand).length)
            maximum_shield_travel = max(
                maximum_shield_travel,
                (shield.matrix_world.translation - reference_shield).length,
            )

        assert maximum_seam_error < 1e-5, maximum_seam_error
        assert maximum_reference_error < 1e-5, maximum_reference_error
        assert minimum_clearance >= min_butt_clearance, (
            clearance_frame, minimum_clearance
        )
        assert maximum_tilt <= max_spear_tilt, maximum_tilt
        assert maximum_head_travel >= 0.005, maximum_head_travel
        assert maximum_hand_travel >= 0.010, maximum_hand_travel
        assert maximum_shield_travel >= 0.010, maximum_shield_travel
    finally:
        rig.animation_data_clear()
        scene.frame_set(saved_frame)
        for bone in rig.pose.bones:
            bone.matrix_basis = standing_basis[bone.name]
        bpy.context.view_layer.update()

    return {
        "checked_frames": LAST_FRAME + 1,
        "minimum_butt_clearance_m": round(minimum_clearance, 6),
        "minimum_butt_clearance_frame": clearance_frame,
        "maximum_spear_tilt_degrees": round(maximum_tilt, 3),
        "maximum_head_travel_m": round(maximum_head_travel, 6),
        "maximum_hand_travel_m": round(maximum_hand_travel, 6),
        "maximum_shield_travel_m": round(maximum_shield_travel, 6),
        "seam_error": round(maximum_seam_error, 8),
        "standing_frame_error": round(maximum_reference_error, 8),
        "shield_board_and_band_clear": True,
    }
