"""Read-only validation of the saved spear attachment proof scene."""

import bpy
from mathutils import Vector


rig = bpy.data.objects["Plain_Peasant_CC0_Rig"]
spear = bpy.data.objects["Right_Hand_Kontarion_Spear"]
assert len(rig.data.bones) == 65
assert spear.type == "MESH"
assert spear.parent == rig
assert spear.parent_type == "BONE"
assert spear.parent_bone == "hand_r"
assert len([obj for obj in bpy.data.objects if "Spear" in obj.name]) == 1
assert "Male_Peasant_Arms" in bpy.data.objects
assert "CC0_Head_Only" in bpy.data.objects

for name, frame in (("Idle_Loop_Plain_Body_Upright", 16),
                    ("Walk_Loop_Plain_Body_Upright", 8),
                    ("Walk_Loop_Plain_Body_Upright", 20)):
    action = bpy.data.actions[name]
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    hand = rig.matrix_world @ rig.pose.bones["hand_r"].head
    grip = spear.matrix_world @ Vector((0, 0, spear["grip_height_from_butt_m"]))
    error = (grip - hand).length
    up = (spear.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized().z
    assert error < 0.065, (name, frame, error)
    assert up > 0.9, (name, frame, up)
    print("POSE VERIFIED", name, frame, "hand-to-shaft m", round(error, 5), "upright", round(up, 4))

walk = bpy.data.actions["Walk_Loop_Plain_Body_Upright"]
rig.animation_data.action = walk
rig.animation_data.action_slot = walk.slots[0]
worst_distance = 0.0
least_upright = 1.0
least_upright_frame = None
for frame in range(int(walk.frame_range[0]), int(walk.frame_range[1]) + 1):
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    hand = rig.matrix_world @ rig.pose.bones["hand_r"].head
    grip = spear.matrix_world @ Vector((0, 0, spear["grip_height_from_butt_m"]))
    worst_distance = max(worst_distance, (grip - hand).length)
    up = (spear.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized().z
    if up < least_upright:
        least_upright = up
        least_upright_frame = frame
assert worst_distance < 0.065, worst_distance
assert least_upright > 0.80, least_upright
print("WALK SWEEP", "frames", tuple(walk.frame_range), "max grip distance m",
      round(worst_distance, 5), "min upright", round(least_upright, 4),
      "at frame", least_upright_frame)

for image in bpy.data.images:
    if image.source == "FILE" and image.users:
        assert image.packed_file is not None, image.name
print("SPEAR PROOF VALID", len(rig.data.bones), "bones")
