"""Bring the shared spearman's right palm to the fixed spear shaft.

The source hand mesh stays intact.  Moving the wrist requires a small change
to the right arm pose; the spear world matrix is then restored exactly so its
approved standing position is unchanged.  Modest finger curls and an opposing
thumb turn complete the first grip proof.
"""

from math import radians, sqrt

from mathutils import Matrix, Quaternion, Vector

import bpy


WRIST_BACK_SHIFT_M = 0.025
FINGER_ROOT_FLEX_DEGREES = {"index": 18.0, "middle": 12.0, "ring": 8.0, "pinky": 3.0}
FINGER_TIP_SWING_DEGREES = {"index": -20.0, "middle": -18.0, "ring": -12.0, "pinky": -10.0}


def matrix_error(left, right):
    return max(abs(a - b) for row_a, row_b in zip(left, right)
               for a, b in zip(row_a, row_b))


def _aim_bone_at_local(bone, target):
    head = bone.head.copy()
    direction = (bone.tail - head).normalized()
    turn = direction.rotation_difference((target - head).normalized())
    bone.matrix = (
        Matrix.Translation(head)
        @ turn.to_matrix().to_4x4()
        @ Matrix.Translation(-head)
        @ bone.matrix
    )
    bpy.context.view_layer.update()


def _flex_local_x(bone, degrees):
    bone.rotation_quaternion = bone.rotation_quaternion @ Quaternion((1, 0, 0), radians(degrees))


def _swing_about_armature_z(bone, degrees):
    head = bone.head.copy()
    bone.matrix = (
        Matrix.Translation(head)
        @ Matrix.Rotation(radians(degrees), 4, "Z")
        @ Matrix.Translation(-head)
        @ bone.matrix
    )


def pose_right_spear_grip(rig, spear):
    """Bring the hand and fingers around the fixed shaft in the standing pose."""
    assert rig.type == "ARMATURE"
    assert spear.parent == rig and spear.parent_bone == "hand_r"
    assert not rig.animation_data or rig.animation_data.action is None
    assert not rig.get("right_spear_grip_pose_applied"), "Apply grip only once"

    fixed_spear = spear.matrix_world.copy()
    upperarm = rig.pose.bones["upperarm_r"]
    forearm = rig.pose.bones["lowerarm_r"]
    hand = rig.pose.bones["hand_r"]
    original_hand_orientation = hand.matrix.to_3x3().copy()
    old_wrist = rig.matrix_world @ hand.head
    shoulder = upperarm.head.copy()
    elbow = forearm.head.copy()
    target = rig.matrix_world.inverted() @ (old_wrist + Vector((0.0, WRIST_BACK_SHIFT_M, 0.0)))
    first_length = upperarm.length
    second_length = forearm.length
    span = target - shoulder
    distance = span.length
    assert abs(first_length - second_length) < distance < first_length + second_length
    axis = span.normalized()
    projection = (first_length**2 - second_length**2 + distance**2) / (2.0 * distance)
    bend_height = sqrt(max(0.0, first_length**2 - projection**2))
    bend_direction = elbow - shoulder
    bend_direction -= axis * bend_direction.dot(axis)
    assert bend_direction.length > 1e-5
    desired_elbow = shoulder + axis * projection + bend_direction.normalized() * bend_height
    _aim_bone_at_local(upperarm, desired_elbow)
    _aim_bone_at_local(forearm, target)
    hand.matrix = Matrix.Translation(hand.head) @ original_hand_orientation.to_4x4()
    bpy.context.view_layer.update()
    spear.matrix_world = fixed_spear
    bpy.context.view_layer.update()

    for digit, degrees in FINGER_ROOT_FLEX_DEGREES.items():
        _flex_local_x(rig.pose.bones[f"{digit}_01_r"], degrees)
    bpy.context.view_layer.update()
    for digit, degrees in FINGER_TIP_SWING_DEGREES.items():
        _swing_about_armature_z(rig.pose.bones[f"{digit}_03_r"], degrees)
        bpy.context.view_layer.update()
    _flex_local_x(rig.pose.bones["thumb_01_r"], 8.0)
    _flex_local_x(rig.pose.bones["thumb_03_r"], 8.0)
    _swing_about_armature_z(rig.pose.bones["thumb_01_r"], -60.0)
    bpy.context.view_layer.update()

    actual = rig.matrix_world @ hand.head - old_wrist
    assert 0.015 <= actual.y <= 0.035, actual
    assert abs(actual.x) < 0.015 and abs(actual.z) < 0.015, actual
    assert matrix_error(spear.matrix_world, fixed_spear) < 1e-6
    rig["right_spear_grip_wrist_shift_y_m"] = round(actual.y, 6)
    rig["right_spear_grip_pose_applied"] = True
    return actual


def validate_right_spear_grip(rig, spear):
    """Check that the thumb and index end on opposite sides of the shaft."""
    assert rig["right_spear_grip_pose_applied"] is True
    assert 0.020 <= rig["right_spear_grip_wrist_shift_y_m"] <= 0.030
    tips = {
        digit: spear.matrix_world.inverted() @ (rig.matrix_world @ rig.pose.bones[f"{digit}_03_r"].tail)
        for digit in ("index", "middle", "ring", "pinky", "thumb")
    }
    assert tips["index"].x > 0.005, tips["index"]
    assert tips["thumb"].x < -0.010, tips["thumb"]
    assert abs(tips["middle"].x) < 0.010, tips["middle"]
    return {digit: tuple(round(value, 5) for value in point) for digit, point in tips.items()}
