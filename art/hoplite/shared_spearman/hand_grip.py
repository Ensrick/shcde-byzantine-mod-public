"""Bring the shared spearman's right palm to the fixed spear shaft.

The source hand mesh and finger pose stay intact.  Moving the wrist requires
a small change to the right arm pose; the spear world matrix is then restored
exactly so its approved standing position is unchanged.
"""

from math import radians, sqrt

from mathutils import Matrix, Vector

import bpy


WRIST_BACK_SHIFT_M = 0.025
FOREARM_PRONATION_DEGREES = 30.0
FINGER_NAMES = tuple(
    f"{digit}_{segment:02d}_r"
    for digit in ("index", "middle", "ring", "pinky", "thumb")
    for segment in (1, 2, 3)
)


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


def pose_right_spear_grip(rig, spear):
    """Re-aim the right arm; leave the source hand and fixed shaft intact."""
    assert rig.type == "ARMATURE"
    assert spear.parent == rig and spear.parent_bone == "hand_r"
    assert not rig.animation_data or rig.animation_data.action is None
    assert not rig.get("right_spear_grip_pose_applied"), "Apply grip only once"

    fixed_spear = spear.matrix_world.copy()
    original_fingers = {name: rig.pose.bones[name].matrix_basis.copy() for name in FINGER_NAMES}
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
    # Turn the whole forearm so the source fist closes around the shaft.
    # Its finger bones and mesh remain untouched.
    forearm_head = forearm.head.copy()
    forearm_axis = (forearm.tail - forearm_head).normalized()
    forearm.matrix = (
        Matrix.Translation(forearm_head)
        @ Matrix.Rotation(radians(FOREARM_PRONATION_DEGREES), 4, forearm_axis)
        @ Matrix.Translation(-forearm_head)
        @ forearm.matrix
    )
    bpy.context.view_layer.update()
    spear.matrix_world = fixed_spear
    bpy.context.view_layer.update()

    actual = rig.matrix_world @ hand.head - old_wrist
    assert 0.015 <= actual.y <= 0.035, actual
    assert abs(actual.x) < 0.015 and abs(actual.z) < 0.015, actual
    assert matrix_error(spear.matrix_world, fixed_spear) < 1e-6
    assert all(matrix_error(rig.pose.bones[name].matrix_basis, original_fingers[name]) < 1e-6
               for name in FINGER_NAMES), "Finger pose changed"
    rig["right_spear_grip_wrist_shift_y_m"] = round(actual.y, 6)
    rig["right_spear_grip_forearm_pronation_deg"] = FOREARM_PRONATION_DEGREES
    rig["source_finger_pose_preserved"] = True
    rig["right_spear_grip_pose_applied"] = True
    return actual


def validate_right_spear_grip(rig, spear):
    """Record untouched fingertip positions relative to the fixed shaft."""
    assert rig["right_spear_grip_pose_applied"] is True
    assert rig["source_finger_pose_preserved"] is True
    assert 0.020 <= rig["right_spear_grip_wrist_shift_y_m"] <= 0.030
    assert rig["right_spear_grip_forearm_pronation_deg"] == FOREARM_PRONATION_DEGREES
    tips = {
        digit: spear.matrix_world.inverted() @ (rig.matrix_world @ rig.pose.bones[f"{digit}_03_r"].tail)
        for digit in ("index", "middle", "ring", "pinky", "thumb")
    }
    return {digit: tuple(round(value, 5) for value in point) for digit, point in tips.items()}
