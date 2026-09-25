"""Bake a separate spear-and-shield walk from the assembled standing spearman.

The input rig must be in its saved standing carry pose with no active action.
This module never changes source actions, equipment meshes, or the final standing
pose. The returned action is retained with a fake user until a caller activates
it on a derived scene.
"""

from math import acos, degrees

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


ACTION_NAME = "Byzantine_Walk_Carry"
SOURCE_ACTION_NAME = "Walk_Loop_Shared_Upright"
HAND_LIFT_M = 0.05
GROUND_Z_M = -0.004
MIN_BUTT_CLEARANCE_M = 0.005
MAX_SPEAR_TILT_DEG = 4.0


def _upper_body_names(rig):
    """The spine and every descendant need the static carry pose as a unit."""
    return {
        bone.name
        for bone in rig.data.bones
        if bone.name == "spine_01"
        or any(parent.name == "spine_01" for parent in bone.parent_recursive)
    }


def _aim_bone_at_world(rig, name, target_world):
    bone = rig.pose.bones[name]
    head = bone.head.copy()
    old_direction = (bone.tail - head).normalized()
    local_target = rig.matrix_world.inverted().to_3x3() @ (
        Vector(target_world) - rig.matrix_world @ head
    )
    turn = old_direction.rotation_difference(local_target.normalized())
    bone.matrix = (
        Matrix.Translation(head)
        @ turn.to_matrix().to_4x4()
        @ Matrix.Translation(-head)
        @ bone.matrix
    )
    bpy.context.view_layer.update()


def bake_walk_carry(
    rig,
    source_action_name=SOURCE_ACTION_NAME,
    action_name=ACTION_NAME,
    hand_lift_m=HAND_LIFT_M,
):
    """Return a new 33-frame action; leave the assembled standing pose intact.

    The source walk supplies pelvis and leg motion. The whole spine_01 subtree
    keeps the assembled standing pose so the shield stays on the forearm and the
    spear stays upright. The right forearm then aims its wrist 5 cm higher and
    the hand keeps its original orientation, moving the gripped spear with it.
    """
    assert rig.type == "ARMATURE" and len(rig.data.bones) == 65
    assert not rig.animation_data or rig.animation_data.action is None
    assert action_name not in bpy.data.actions
    assert hand_lift_m > 0
    source = bpy.data.actions[source_action_name]
    assert len(source.slots) == 1
    first, last = (round(value) for value in source.frame_range)
    assert (first, last) == (0, 32)
    # The source walk has an inherited leg-speed hitch at this loop seam.
    # Baking preserves its timing; the validator checks endpoint poses only.
    scene = bpy.context.scene
    saved_frame = scene.frame_current
    standing = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    upper = _upper_body_names(rig)
    assert "hand_r" in upper and "hand_l" in upper and "pelvis" not in upper

    rig.animation_data_create().action = source
    rig.animation_data.action_slot = source.slots[0]
    samples = {}
    for frame in range(first, last + 1):
        scene.frame_set(frame)
        for name in upper:
            rig.pose.bones[name].matrix_basis = standing[name]
        bpy.context.view_layer.update()
        hand = rig.pose.bones["hand_r"]
        original_hand_matrix = hand.matrix.copy()
        wrist_target = rig.matrix_world @ hand.head + Vector((0, 0, hand_lift_m))
        _aim_bone_at_world(rig, "lowerarm_r", wrist_target)
        hand.matrix = (
            Matrix.Translation(hand.head)
            @ original_hand_matrix.to_3x3().to_4x4()
        )
        bpy.context.view_layer.update()
        samples[frame] = {
            bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones
        }

    rig.animation_data_clear()
    action = bpy.data.actions.new(action_name)
    action.use_fake_user = True
    rig.animation_data_create().action = action
    for frame in range(first, last + 1):
        scene.frame_set(frame)
        for bone in rig.pose.bones:
            bone.matrix_basis = samples[frame][bone.name]
            bone.rotation_mode = "QUATERNION"
            bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
            if bone.name == "pelvis":
                bone.keyframe_insert(data_path="location", frame=frame)
    assert len(action.slots) == 1
    rig.animation_data_clear()
    scene.frame_set(saved_frame)
    for bone in rig.pose.bones:
        bone.matrix_basis = standing[bone.name]
    bpy.context.view_layer.update()
    return action


def _world_bvh(obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        vertices = [evaluated.matrix_world @ v.co for v in mesh.vertices]
        faces = [tuple(p.vertices) for p in mesh.polygons]
        return BVHTree.FromPolygons(vertices, faces)
    finally:
        evaluated.to_mesh_clear()


def _butt_z(spear):
    return min((spear.matrix_world @ v.co).z for v in spear.data.vertices)


def validate_walk_carry(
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
    """Verify all 33 frames; return the worst ground and gear measurements.

    The current saved shield revision has zero board and fitted-band surface
    intersections with the left padded sleeve and underlying arm. This checks
    those strict zero requirements at every walk frame.
    """
    assert not rig.animation_data or rig.animation_data.action is None
    assert spear.parent == rig and spear.parent_bone == "hand_r"
    assert shield.parent == rig and shield.parent_bone == "lowerarm_l"
    assert fitted_band.parent == shield
    actual_ground_z = min((ground.matrix_world @ v.co).z for v in ground.data.vertices)
    assert abs(actual_ground_z - ground_z) < 1e-4
    scene = bpy.context.scene
    saved_frame = scene.frame_current
    standing = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    minimum_clearance = float("inf")
    maximum_tilt = 0.0
    min_frame = None
    first_pose = None
    try:
        rig.animation_data_create().action = action
        rig.animation_data.action_slot = action.slots[0]
        for frame in range(33):
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            if frame == 0:
                first_pose = {
                    bone.name: bone.matrix.copy() for bone in rig.pose.bones
                }
            elif frame == 32:
                assert all(
                    max(
                        abs(left - right)
                        for first_row, last_row in zip(first_pose[bone.name], bone.matrix)
                        for left, right in zip(first_row, last_row)
                    ) < 1e-6
                    for bone in rig.pose.bones
                ), "walk pose does not close at frame 32"
            clearance = _butt_z(spear) - ground_z
            if clearance < minimum_clearance:
                minimum_clearance, min_frame = clearance, frame
            axis = (spear.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
            tilt = degrees(acos(max(-1.0, min(1.0, axis.z))))
            maximum_tilt = max(maximum_tilt, tilt)
            shield_hull = _world_bvh(shield)
            band_hull = _world_bvh(fitted_band)
            sleeve_hull = _world_bvh(left_sleeve)
            arm_hull = _world_bvh(arm_mesh)
            assert not shield_hull.overlap(sleeve_hull), ("shield/sleeve", frame)
            assert not shield_hull.overlap(arm_hull), ("shield/arm", frame)
            assert not band_hull.overlap(sleeve_hull), ("band/sleeve", frame)
            assert not band_hull.overlap(arm_hull), ("band/arm", frame)
        assert minimum_clearance >= min_butt_clearance, (
            "spear butt below safe clearance", min_frame, minimum_clearance
        )
        assert maximum_tilt <= max_spear_tilt, maximum_tilt
    finally:
        rig.animation_data_clear()
        scene.frame_set(saved_frame)
        for bone in rig.pose.bones:
            bone.matrix_basis = standing[bone.name]
        bpy.context.view_layer.update()
    return {
        "minimum_butt_clearance_m": round(minimum_clearance, 6),
        "minimum_butt_clearance_frame": min_frame,
        "maximum_spear_tilt_degrees": round(maximum_tilt, 3),
        "checked_frames": 33,
        "shield_board_and_band_clear": True,
    }
