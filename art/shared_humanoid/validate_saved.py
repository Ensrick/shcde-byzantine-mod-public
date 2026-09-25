"""Read-only validation to run against the saved shared humanoid .blend."""

import bpy

rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
assert len(rig.data.bones) == 65
assert {obj.name for obj in bpy.data.objects if obj.name.startswith("Male_Peasant_")} == {
    "Male_Peasant_Arms", "Male_Peasant_Body", "Male_Peasant_Legs", "Male_Peasant_Feet"
}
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
}
assert {action.name for action in bpy.data.actions} == expected_actions
assert rig.animation_data.action.name == "Idle_Loop_Shared_Upright"
assert len(bpy.data.actions) == 4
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

assert scene.frame_start == round(bpy.data.actions["Idle_Loop_Shared_Upright"].frame_range[0])
assert scene.frame_end == round(bpy.data.actions["Idle_Loop_Shared_Upright"].frame_range[1])
print("SHARED HUMANOID VALID", len(rig.data.bones), "bones", len(bpy.data.actions), "actions")
