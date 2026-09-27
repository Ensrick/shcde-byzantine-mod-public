"""Render the complete 44-frame Kenchoo-native walk with fitted armor, headless."""

from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
WORK = HERE / "_work"
bpy.ops.wm.open_mainfile(filepath=str(WORK / "kenchoo_gear_native_walk.blend"))
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 44
scene.render.resolution_x = 560
scene.render.resolution_y = 460
scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.ffmpeg.constant_rate_factor = "HIGH"
scene.render.fps = 30
camera = bpy.data.objects["Review_Camera"]
target = Vector((0, -0.2, 0.95))

for label, offset in (("side", (4.5, 0.0, 1.0)), ("three_quarter", (3.5, -4.2, 2.3))):
    camera.location = target + Vector(offset)
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(WORK / f"kenchoo_gear_walk_{label}.mp4")
    bpy.ops.render.render(animation=True)
    print("WALK_VIDEO", scene.render.filepath)
