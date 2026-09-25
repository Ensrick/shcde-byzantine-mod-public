"""Read-only validation to run against the saved shared humanoid .blend."""

import bpy

rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
height_root = bpy.data.objects["Shared_Humanoid_Height"]
assert rig.parent is height_root
assert tuple(round(value, 3) for value in height_root.scale) == (1.0, 1.0, 0.9)
assert tuple(round(value, 3) for value in rig.scale) == (1.0, 1.0, 1.0)
assert len(rig.data.bones) == 65
assert {obj.name for obj in bpy.data.objects if obj.name.startswith("Male_Peasant_")} == {
    "Male_Peasant_Arms", "Male_Peasant_Body", "Male_Peasant_Legs", "Male_Peasant_Feet"
}
body = bpy.data.objects["Male_Peasant_Body"]
assert body.get("shared_tunic_hem_extended") is True
assert len(body.data.vertices) == 2956
assert min(vertex.co.z for vertex in body.data.vertices) < 0.70
buckle = bpy.data.objects["Shared_Humanoid_Rectangular_Buckle"]
assert buckle.parent is rig and len(buckle.data.polygons) > 0
assert any(modifier.type == "ARMATURE" and modifier.object is rig for modifier in buckle.modifiers)
assert "CC0_Head_Only" in bpy.data.objects
for object_name, atlas_name in (
    ("CC0_Head_Only", "T_Superhero_Male_Dark.png"),
    ("CC0_Eyes", "T_Eye_Brown.png"),
):
    material = bpy.data.objects[object_name].data.materials[0]
    assert any(
        node.type == "TEX_IMAGE" and node.image and node.image.name == atlas_name
        for node in material.node_tree.nodes
    ), (object_name, atlas_name)
expected_actions = {
    "Idle_Loop_Shared_Retargeted",
    "Walk_Loop_Shared_Retargeted",
    "Idle_Loop_Shared_Upright",
    "Walk_Loop_Shared_Upright",
    "Idle_Loop_Shared_Soldier",
}
assert {action.name for action in bpy.data.actions} == expected_actions
assert rig.animation_data.action.name == "Idle_Loop_Shared_Soldier"
assert len(bpy.data.actions) == 5
assert not any("Ranger" in obj.name or "Bracer" in obj.name for obj in bpy.data.objects)
assert not any(
    any(word in obj.name.lower() for word in ("shield", "spear", "helmet", "hoplite"))
    for obj in bpy.data.objects
)
for object_name in ("Male_Peasant_Arms", "Male_Peasant_Body", "Male_Peasant_Legs", "Male_Peasant_Feet"):
    obj = bpy.data.objects[object_name]
    assert obj.data.uv_layers, object_name
    assert any(
        node.type == "TEX_IMAGE" and node.image
        for material in obj.data.materials if material.use_nodes
        for node in material.node_tree.nodes
    ), object_name
for image in bpy.data.images:
    if image.source == "FILE" and image.users:
        assert image.packed_file is not None, image.name
scene = bpy.context.scene
for original_name, upright_name, frame in (
    ("Idle_Loop_Shared_Retargeted", "Idle_Loop_Shared_Upright", 16),
    ("Walk_Loop_Shared_Retargeted", "Walk_Loop_Shared_Upright", 20),
):
    original = bpy.data.actions[original_name]
    upright = bpy.data.actions[upright_name]
    assert tuple(original.frame_range) == tuple(upright.frame_range)
    rig.animation_data.action = original
    rig.animation_data.action_slot = original.slots[0]
    scene.frame_set(frame)
    original_spine = rig.pose.bones["spine_02"].rotation_quaternion.copy()
    rig.animation_data.action = upright
    rig.animation_data.action_slot = upright.slots[0]
    scene.frame_set(frame)
    upright_spine = rig.pose.bones["spine_02"].rotation_quaternion.copy()
    assert abs(original_spine.rotation_difference(upright_spine).angle - 0.139626) < 0.001

upright = bpy.data.actions["Idle_Loop_Shared_Upright"]
soldier = bpy.data.actions["Idle_Loop_Shared_Soldier"]
assert scene.frame_start == round(soldier.frame_range[0])
assert scene.frame_end == round(soldier.frame_range[1])
for frame in (0, 16, 30, 45, 60):
    rig.animation_data.action = upright
    rig.animation_data.action_slot = upright.slots[0]
    scene.frame_set(frame)
    upper_body_rotation = rig.pose.bones["spine_01"].rotation_quaternion.copy()
    old_neck = rig.pose.bones["neck_01"].rotation_quaternion.copy()
    rig.animation_data.action = soldier
    rig.animation_data.action_slot = soldier.slots[0]
    scene.frame_set(frame)
    chest_difference = upper_body_rotation.rotation_difference(
        rig.pose.bones["spine_01"].rotation_quaternion
    ).angle
    assert chest_difference < 0.001
    neck_difference = old_neck.rotation_difference(rig.pose.bones["neck_01"].rotation_quaternion).angle
    assert abs(neck_difference - 0.139626) < 0.001
    left = rig.pose.bones["foot_l"]
    right = rig.pose.bones["foot_r"]
    assert 0.095 < left.head.x < 0.12 and -0.12 < right.head.x < -0.095
    assert abs(left.head.y - right.head.y) < 0.015
    assert abs(left.head.z - right.head.z) < 0.015
    assert abs(left.tail.x - left.head.x) < 0.02
    assert abs(right.tail.x - right.head.x) < 0.02
scene.frame_set(16)
feet = bpy.data.objects["Male_Peasant_Feet"]
evaluated = feet.evaluated_get(bpy.context.evaluated_depsgraph_get())
mesh = evaluated.to_mesh()
points = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
ground_z = bpy.data.objects["Ground"].location.z
for side in (-1, 1):
    boot = [point for point in points if point.x * side > 0]
    assert boot
    toe = [point.z for point in boot if point.y < -0.01]
    heel = [point.z for point in boot if point.y > 0.11]
    assert abs(min(toe) - min(heel)) < 0.004
    assert abs(min(point.z for point in boot) - ground_z) < 0.004
left_inner = min(point.x for point in points if point.x > 0)
right_inner = max(point.x for point in points if point.x < 0)
assert 0.03 < left_inner - right_inner < 0.06
evaluated.to_mesh_clear()
print("SHARED HUMANOID VALID", len(rig.data.bones), "bones", len(bpy.data.actions), "actions")
