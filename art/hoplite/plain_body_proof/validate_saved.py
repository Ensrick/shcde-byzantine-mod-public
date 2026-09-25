"""Read-only validation to run against the saved plain-body .blend."""

import bpy

rig = bpy.data.objects["Plain_Peasant_CC0_Rig"]
assert len(rig.data.bones) == 65
assert {obj.name for obj in bpy.data.objects if obj.name.startswith("Male_Peasant_")} == {
    "Male_Peasant_Arms", "Male_Peasant_Body", "Male_Peasant_Legs", "Male_Peasant_Feet"
}
assert "CC0_Head_Only" in bpy.data.objects
assert "Idle_Loop_Plain_Body_Retargeted" in bpy.data.actions
assert "Walk_Loop_Plain_Body_Retargeted" in bpy.data.actions
assert len(bpy.data.actions) == 2
assert not any("Ranger" in obj.name or "Bracer" in obj.name for obj in bpy.data.objects)
for image in bpy.data.images:
    if image.source == "FILE" and image.users:
        assert image.packed_file is not None, image.name
print("PLAIN BODY VALID", len(rig.data.bones), "bones", len(bpy.data.actions), "actions")
