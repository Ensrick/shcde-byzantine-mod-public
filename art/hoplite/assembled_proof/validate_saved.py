"""Small read-only QA for the saved assembled body proof."""
import bpy

rig = bpy.data.objects["Hoplite_CC0_Rig"]
assert len(rig.data.bones) == 65
assert "Idle_Loop_Assembled_Retargeted" in bpy.data.actions
assert "Walk_Loop_Assembled_Retargeted" in bpy.data.actions
assert "Male_Peasant_Legs" in bpy.data.objects
assert "Male_Peasant_Feet" in bpy.data.objects
assert "Male_Ranger_Arms" in bpy.data.objects
for excluded in ("Male_Ranger_Head_Hood", "Male_Ranger_Acc_Pauldron", "Male_Ranger_Feet_Boots", "Male_Peasant_Body"):
    assert excluded not in bpy.data.objects, excluded
for name in ("Original_Spear", "Original_Shield"):
    assert bpy.data.objects[name].hide_render, name
for image in bpy.data.images:
    if image.source == "FILE" and image.users:
        assert image.packed_file is not None, image.name
print("ASSEMBLED PROOF VALID", len(rig.data.bones), "bones", len(bpy.data.actions), "actions")
