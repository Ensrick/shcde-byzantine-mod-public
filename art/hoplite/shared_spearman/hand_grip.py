"""Align the source fist and spear by changing the elbow bend.

The wrist stays in place, and the hand follows the forearm naturally. Neither
the hand mesh nor any individual finger pose is edited.
"""

from math import radians, sqrt

from mathutils import Matrix, Vector

import bpy


ELBOW_SWING_DEGREES = 30.0
SPEAR_X_SHIFT_M = -0.015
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


def _evaluated_arm_vertices(arms):
    evaluated = arms.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        return [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
    finally:
        evaluated.to_mesh_clear()


def _maximum_edge_strain(arms, before, after, prefixes):
    """Catch skinning stretch even when every finger bone pose is unchanged."""
    names = {group.index: group.name for group in arms.vertex_groups}
    selected = {
        vertex.index for vertex in arms.data.vertices
        if sum(group.weight for group in vertex.groups
               if names[group.group].endswith("_r")
               and names[group.group].startswith(prefixes)) > 0.7
    }
    edges = [tuple(edge.vertices) for edge in arms.data.edges
             if all(index in selected for index in edge.vertices)]
    assert len(edges) > 100, (prefixes, len(edges))
    strains = []
    for first, second in edges:
        original = (before[first] - before[second]).length
        if original > 1e-6:
            strains.append(abs((after[first] - after[second]).length / original - 1.0))
    assert strains
    return max(strains)


def pose_right_spear_grip(rig, spear):
    """Swing the elbow while keeping the wrist and source fingers unchanged."""
    assert rig.type == "ARMATURE"
    assert spear.parent == rig and spear.parent_bone == "hand_r"
    assert not rig.animation_data or rig.animation_data.action is None
    assert not rig.get("right_spear_grip_pose_applied"), "Apply grip only once"

    fixed_spear = spear.matrix_world.copy()
    arms = bpy.data.objects["Male_Peasant_Arms"]
    before_vertices = _evaluated_arm_vertices(arms)
    original_fingers = {name: rig.pose.bones[name].matrix_basis.copy() for name in FINGER_NAMES}
    upperarm = rig.pose.bones["upperarm_r"]
    forearm = rig.pose.bones["lowerarm_r"]
    hand = rig.pose.bones["hand_r"]
    old_wrist = rig.matrix_world @ hand.head
    shoulder = upperarm.head.copy()
    elbow = forearm.head.copy()
    target = hand.head.copy()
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
    swung_bend = Matrix.Rotation(radians(ELBOW_SWING_DEGREES), 3, axis) @ bend_direction
    desired_elbow = shoulder + axis * projection + swung_bend.normalized() * bend_height
    _aim_bone_at_local(upperarm, desired_elbow)
    _aim_bone_at_local(forearm, target)
    bpy.context.view_layer.update()
    spear.matrix_world = Matrix.Translation(Vector((SPEAR_X_SHIFT_M, 0.0, 0.0))) @ fixed_spear
    bpy.context.view_layer.update()

    actual = rig.matrix_world @ hand.head - old_wrist
    assert actual.length < 1e-5, actual
    assert matrix_error(spear.matrix_world,
                        Matrix.Translation(Vector((SPEAR_X_SHIFT_M, 0.0, 0.0))) @ fixed_spear) < 1e-6
    assert all(matrix_error(rig.pose.bones[name].matrix_basis, original_fingers[name]) < 1e-6
               for name in FINGER_NAMES), "Finger pose changed"
    after_vertices = _evaluated_arm_vertices(arms)
    finger_strain = _maximum_edge_strain(
        arms, before_vertices, after_vertices, ("thumb", "index", "middle", "ring", "pinky"))
    palm_strain = _maximum_edge_strain(arms, before_vertices, after_vertices, ("hand",))
    assert finger_strain < 0.02 and palm_strain < 0.02, (finger_strain, palm_strain)
    rig["right_spear_grip_elbow_swing_deg"] = ELBOW_SWING_DEGREES
    rig["right_spear_grip_wrist_shift_m"] = round(actual.length, 7)
    rig["right_spear_grip_spear_x_shift_m"] = SPEAR_X_SHIFT_M
    rig["right_spear_grip_finger_max_edge_strain"] = round(finger_strain, 6)
    rig["right_spear_grip_palm_max_edge_strain"] = round(palm_strain, 6)
    rig["source_finger_pose_preserved"] = True
    rig["right_spear_grip_pose_applied"] = True
    return actual


def validate_right_spear_grip(rig, spear):
    """Record untouched fingertip positions relative to the fitted shaft."""
    assert rig["right_spear_grip_pose_applied"] is True
    assert rig["source_finger_pose_preserved"] is True
    assert rig["right_spear_grip_elbow_swing_deg"] == ELBOW_SWING_DEGREES
    assert rig["right_spear_grip_wrist_shift_m"] < 1e-5
    assert rig["right_spear_grip_spear_x_shift_m"] == SPEAR_X_SHIFT_M
    assert rig["right_spear_grip_finger_max_edge_strain"] < 0.02
    assert rig["right_spear_grip_palm_max_edge_strain"] < 0.02
    tips = {
        digit: spear.matrix_world.inverted() @ (rig.matrix_world @ rig.pose.bones[f"{digit}_03_r"].tail)
        for digit in ("index", "middle", "ring", "pinky", "thumb")
    }
    return {digit: tuple(round(value, 5) for value in point) for digit, point in tips.items()}
