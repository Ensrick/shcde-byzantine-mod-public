"""Headless close-up review of the saved socket through existing actions."""

from pathlib import Path

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
assert Path(bpy.data.filepath).resolve() == (HERE / "Byzantine_Spear_PalmSocket_CANDIDATE.blend").resolve()
REVIEW = HERE / "review"
REVIEW.mkdir(exist_ok=True)
scene = bpy.context.scene
rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
spear = bpy.data.objects["Byzantine_Right_Hand_Spear"]
shield = bpy.data.objects["Byzantine_Left_Forearm_Shield"]
band = bpy.data.objects["Shield_Leather_Forearm_Band"]
camera = scene.camera
camera.data.type = "ORTHO"
camera.data.ortho_scale = 0.34
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 640
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

for label, action_name, frame in (
    ("idle_f30", "Byzantine_Spear_Guard_Idle", 30),
    ("walk_f16", "Byzantine_Walk_Carry", 16),
    ("thrust_f17", "Byzantine_Spear_Underarm_Thrust", 17),
):
    action = bpy.data.actions[action_name]
    rig.animation_data_create().action = action
    rig.animation_data.action_slot = action.slots[0]
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    target = spear.matrix_world @ Vector((0, 0, spear["grip_height_from_butt_m"]))
    for view, offset, hide_shield in (
        ("wrist_side", (-2.0, 0.0, 0.18), False),
        ("finger_side", (2.0, 0.0, 0.16), True),
    ):
        shield.hide_render = band.hide_render = hide_shield
        camera.location = target + Vector(offset)
        camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(REVIEW / f"{label}_{view}.png")
        bpy.ops.render.render(write_still=True)
        print("RENDER", scene.render.filepath)
