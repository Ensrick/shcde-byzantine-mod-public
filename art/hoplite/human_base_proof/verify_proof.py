"""Sanity-check the saved standalone Blender proof in headless mode."""

import bpy


names = {action.name for action in bpy.data.actions}
print("ACTIONS", sorted(names))
print("OBJECTS", [(obj.name, obj.type) for obj in bpy.data.objects])
assert names == {
    "Idle_Loop_HumanBase_Retargeted",
    "Walk_Loop_HumanBase_Retargeted",
}, names
rigs = [obj for obj in bpy.data.objects if obj.type == "ARMATURE"]
assert len(rigs) == 1, rigs
assert len(rigs[0].pose.bones) == 65
assert len([obj for obj in bpy.data.objects if obj.type == "MESH"]) == 4
assert rigs[0].animation_data.action.name == "Walk_Loop_HumanBase_Retargeted"
print("PROOF VERIFIED", sorted(names), "bones", len(rigs[0].pose.bones))
