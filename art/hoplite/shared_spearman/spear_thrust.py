"""Bake and validate the shared Byzantine spearman's first spear jab.

The action retains the saved standing pose, keeps the spear rigidly parented to
hand_r, and leaves the shield arm in its normal guard.
"""

import math

import bpy
from mathutils import Matrix, Vector

from shield_attachment import collision_count

ACTION_NAME = "Byzantine_Spear_Underarm_Thrust"
LAST_FRAME = 36
STAGE_HAND = Vector((-0.42, -0.15, 1.02))
STRIKE_HAND = Vector((-0.42, -0.30, 1.11))
STAGE_AXIS = Vector((0.2, -1.0, 0.25)).normalized()
STRIKE_AXIS = Vector((0.3, -1.0, 0.25)).normalized()
UP_AXIS = Vector((0.0, 0.0, 1.0))


def _smooth(start, end, frame):
    t = max(0.0, min(1.0, (frame - start) / (end - start)))
    return t * t * (3.0 - 2.0 * t)


def _matrix_error(first, second):
    return max(abs(x - y) for row_a, row_b in zip(first, second)
               for x, y in zip(row_a, row_b))


def _aim(rig, bone_name, target_local):
    bone = rig.pose.bones[bone_name]
    origin = bone.head.copy()
    initial = (bone.tail - origin).normalized()
    direction = (target_local - origin).normalized()
    rotation = initial.rotation_difference(direction)
    bone.matrix = (Matrix.Translation(origin) @ rotation.to_matrix().to_4x4()
                   @ Matrix.Translation(-origin) @ bone.matrix)
    bpy.context.view_layer.update()


def _solve(rig, spear, hand_world, shaft_axis, elbow_pole):
    upper = rig.pose.bones["upperarm_r"]
    lower = rig.pose.bones["lowerarm_r"]
    hand = rig.pose.bones["hand_r"]
    shoulder = upper.head.copy()
    hand_local = rig.matrix_world.inverted() @ hand_world
    reach = hand_local - shoulder
    distance = reach.length
    upper_length, lower_length = upper.length, lower.length
    if not (abs(upper_length - lower_length) + 0.003 < distance
            < upper_length + lower_length - 0.003):
        raise ValueError(f"Right hand target is unreachable: {tuple(hand_world)}")
    direction = reach.normalized()
    adjacent = (upper_length**2 - lower_length**2 + distance**2) / (2 * distance)
    radius = math.sqrt(max(0.0, upper_length**2 - adjacent**2))
    center = shoulder + adjacent * direction
    pole = elbow_pole - center
    pole -= direction * pole.dot(direction)
    if pole.length < 1e-6:
        raise ValueError("Elbow pole collapsed")
    elbow = center + radius * pole.normalized()
    _aim(rig, "upperarm_r", elbow)
    _aim(rig, "lowerarm_r", hand_local)

    # The spear has a fixed local grip and follows hand_r. Only rotate the
    # hand bone to aim the shaft; the prop itself has no separate action.
    current_world_axis = (spear.matrix_world.to_3x3() @ UP_AXIS).normalized()
    rig_inverse = rig.matrix_world.inverted().to_3x3()
    current_local_axis = (rig_inverse @ current_world_axis).normalized()
    target_local_axis = (rig_inverse @ shaft_axis).normalized()
    turn = current_local_axis.rotation_difference(target_local_axis)
    pivot = hand.head.copy()
    hand.matrix = (Matrix.Translation(pivot) @ turn.to_matrix().to_4x4()
                   @ Matrix.Translation(-pivot) @ hand.matrix)
    bpy.context.view_layer.update()
    actual = rig.matrix_world @ hand.head
    if (actual - hand_world).length > 0.002:
        raise AssertionError(("hand target drift", (actual - hand_world).length))


def _target(frame, standing_hand):
    if frame <= 6:
        return standing_hand.lerp(STAGE_HAND, _smooth(0, 6, frame)), UP_AXIS
    if frame <= 12:
        t = _smooth(6, 12, frame)
        return STAGE_HAND, UP_AXIS.lerp(STAGE_AXIS, t).normalized()
    if frame <= 17:
        t = _smooth(12, 17, frame)
        return STAGE_HAND.lerp(STRIKE_HAND, t), STAGE_AXIS.lerp(STRIKE_AXIS, t).normalized()
    if frame <= 19:
        return STRIKE_HAND, STRIKE_AXIS
    if frame <= 24:
        t = _smooth(19, 24, frame)
        return STRIKE_HAND.lerp(STAGE_HAND, t), STRIKE_AXIS.lerp(STAGE_AXIS, t).normalized()
    if frame <= 30:
        t = _smooth(24, 30, frame)
        return STAGE_HAND, STAGE_AXIS.lerp(UP_AXIS, t).normalized()
    return STAGE_HAND.lerp(standing_hand, _smooth(30, 36, frame)), UP_AXIS


def bake_spear_thrust(rig, spear):
    """Create a standalone 0–36 rig action and restore the saved standing pose."""
    assert rig.type == "ARMATURE" and len(rig.data.bones) == 65
    assert spear.parent == rig and spear.parent_bone == "hand_r"
    assert not rig.animation_data or rig.animation_data.action is None
    assert ACTION_NAME not in bpy.data.actions
    assert all(b.rotation_mode == "QUATERNION" for b in rig.pose.bones)
    scene = bpy.context.scene
    saved_frame = scene.frame_current
    standing = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    standing_hand = (rig.matrix_world @ rig.pose.bones["hand_r"].head).copy()
    elbow_pole = rig.pose.bones["lowerarm_r"].head.copy()
    action = None
    try:
        action = bpy.data.actions.new(ACTION_NAME)
        action.use_fake_user = True
        rig.animation_data_create().action = action
        for frame in range(LAST_FRAME + 1):
            scene.frame_set(frame)
            for bone in rig.pose.bones:
                bone.matrix_basis = standing[bone.name].copy()
            bpy.context.view_layer.update()
            if frame not in (0, LAST_FRAME):
                hand, axis = _target(frame, standing_hand)
                _solve(rig, spear, hand, axis, elbow_pole)
            for bone in rig.pose.bones:
                bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
                if bone.name == "pelvis":
                    bone.keyframe_insert(data_path="location", frame=frame)
        assert len(action.slots) == 1
        return action
    finally:
        rig.animation_data_clear()
        scene.frame_set(saved_frame)
        for bone in rig.pose.bones:
            bone.matrix_basis = standing[bone.name]
        bpy.context.view_layer.update()


def validate_spear_thrust(rig, action, spear, shield, fitted_band,
                          right_sleeve, left_sleeve, body, cuirass, arm_mesh,
                          ground, ground_z=-0.004):
    """Check frames and half-frames for contacts, grip and pose return."""
    assert not rig.animation_data or rig.animation_data.action is None
    assert action.name == ACTION_NAME and len(action.slots) == 1
    assert tuple(round(x) for x in action.frame_range) == (0, LAST_FRAME)
    assert spear.parent == rig and spear.parent_bone == "hand_r"
    assert shield.parent == rig and shield.parent_bone == "lowerarm_l"
    assert fitted_band.parent == shield
    actual_ground = min((ground.matrix_world @ v.co).z for v in ground.data.vertices)
    assert abs(actual_ground - ground_z) < 1e-4
    scene = bpy.context.scene
    saved_frame = scene.frame_current
    standing = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    standing_pose = {b.name: b.matrix.copy() for b in rig.pose.bones}
    standing_spear = spear.matrix_world.copy()
    standing_shield = shield.matrix_world.copy()
    max_start_error = max_end_error = max_seam_error = 0.0
    max_shield_error = 0.0
    grip_min, grip_max = float("inf"), 0.0
    min_clearance, min_clearance_frame = float("inf"), None
    max_contacts = {name: 0 for name in (
        "spear_right_sleeve", "spear_left_sleeve", "spear_body",
        "spear_cuirass", "spear_shield", "shield_arm", "shield_left_sleeve",
        "band_arm", "band_left_sleeve")}
    first_pose = first_spear = first_shield = None
    tip_at_windup = tip_at_strike = strike_axis = None
    tip_local = max((v.co for v in spear.data.vertices), key=lambda v: v.z).copy()
    try:
        rig.animation_data_create().action = action
        rig.animation_data.action_slot = action.slots[0]
        for sample in range(2 * LAST_FRAME + 1):
            frame = sample / 2
            scene.frame_set(sample // 2, subframe=0.5 if sample % 2 else 0.0)
            bpy.context.view_layer.update()
            if frame == 0:
                first_pose = {b.name: b.matrix.copy() for b in rig.pose.bones}
                first_spear = spear.matrix_world.copy()
                first_shield = shield.matrix_world.copy()
                max_start_error = max(
                    max(_matrix_error(standing_pose[b.name], b.matrix)
                        for b in rig.pose.bones),
                    _matrix_error(standing_spear, spear.matrix_world),
                    _matrix_error(standing_shield, shield.matrix_world))
            if frame == LAST_FRAME:
                max_end_error = max(
                    max(_matrix_error(standing_pose[b.name], b.matrix)
                        for b in rig.pose.bones),
                    _matrix_error(standing_spear, spear.matrix_world),
                    _matrix_error(standing_shield, shield.matrix_world))
                max_seam_error = max(
                    max(_matrix_error(first_pose[b.name], b.matrix)
                        for b in rig.pose.bones),
                    _matrix_error(first_spear, spear.matrix_world),
                    _matrix_error(first_shield, shield.matrix_world))
            max_shield_error = max(
                max_shield_error, _matrix_error(standing_shield, shield.matrix_world))
            counts = {
                "spear_right_sleeve": collision_count(spear, right_sleeve),
                "spear_left_sleeve": collision_count(spear, left_sleeve),
                "spear_body": collision_count(spear, body),
                "spear_cuirass": collision_count(spear, cuirass),
                "spear_shield": collision_count(spear, shield),
                "shield_arm": collision_count(shield, arm_mesh),
                "shield_left_sleeve": collision_count(shield, left_sleeve),
                "band_arm": collision_count(fitted_band, arm_mesh),
                "band_left_sleeve": collision_count(fitted_band, left_sleeve),
            }
            for name, value in counts.items():
                max_contacts[name] = max(max_contacts[name], value)
                assert value == 0, (name, frame, value)
            grip = ((spear.matrix_world @ Vector((0, 0, 0.985)))
                    - (rig.matrix_world @ rig.pose.bones["hand_r"].head)).length
            grip_min, grip_max = min(grip_min, grip), max(grip_max, grip)
            butt = min((spear.matrix_world @ v.co).z for v in spear.data.vertices)
            clearance = butt - ground_z
            if clearance < min_clearance:
                min_clearance, min_clearance_frame = clearance, frame
            if frame == 12:
                tip_at_windup = spear.matrix_world @ tip_local
            if frame == 17:
                tip_at_strike = spear.matrix_world @ tip_local
                strike_axis = (spear.matrix_world.to_3x3() @ UP_AXIS).normalized()
        tip_advance = (tip_at_strike - tip_at_windup).dot(strike_axis)
        assert max_start_error < 1e-5, max_start_error
        assert max_end_error < 1e-5, max_end_error
        assert max_seam_error < 1e-5, max_seam_error
        assert max_shield_error < 1e-5, max_shield_error
        # This measures the shaft from the wrist bone's head, not from the
        # fingers.  The fitted palm reaches the shaft with a longer offset.
        assert 0.060 <= grip_min <= grip_max <= 0.080, (grip_min, grip_max)
        assert min_clearance >= 0.005, (min_clearance_frame, min_clearance)
        assert tip_advance >= 0.10, tip_advance
    finally:
        rig.animation_data_clear()
        scene.frame_set(saved_frame)
        for bone in rig.pose.bones:
            bone.matrix_basis = standing[bone.name]
        bpy.context.view_layer.update()
    return {
        "checked_frames": LAST_FRAME + 1,
        "checked_samples": 2 * LAST_FRAME + 1,
        "sample_step_frames": 0.5,
        "minimum_butt_clearance_m": round(min_clearance, 6),
        "minimum_butt_clearance_frame": min_clearance_frame,
        "minimum_grip_distance_m": round(grip_min, 6),
        "maximum_grip_distance_m": round(grip_max, 6),
        "tip_advance_m": round(tip_advance, 6),
        "start_error": round(max_start_error, 8),
        "end_error": round(max_end_error, 8),
        "seam_error": round(max_seam_error, 8),
        "shield_pose_error": round(max_shield_error, 8),
        "maximum_collision_pairs": max_contacts,
    }
