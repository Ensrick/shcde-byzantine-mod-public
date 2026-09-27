"""Render 32-phase walk/canter motion review from the isolated composite."""

from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_composite import aim_facing

HERE = Path(__file__).resolve().parent
WORK = HERE / "_work"
bpy.ops.wm.open_mainfile(filepath=str(WORK / "kenchoo_cc0_geared_PROOF.blend"))
scene = bpy.context.scene
scene.render.resolution_x = 340  # 2x review enlargement; native sheet stays 170px
scene.render.resolution_y = 340
scene.cycles.samples = 10
scene.render.film_transparent = False
scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.ffmpeg.constant_rate_factor = "HIGH"
scene.render.fps = 40
scene.frame_start = 0
scene.frame_end = 31
rig = bpy.data.objects["AnimalArmature"]
cam = bpy.data.objects["Composite_Native_Camera"]
aim_facing(cam, 0)

for label, action in (
    ("walk", "Kenchoo_Proof_Walk_Registered"),
    ("canter", "Kenchoo_Proof_Canter_Registered"),
):
    rig.animation_data_create().action = bpy.data.actions[action]
    scene.render.filepath = str(WORK / f"kenchoo_geared_cc0_{label}_facing0.mp4")
    bpy.ops.render.render(animation=True)
    print("COMPOSITE_LOOP", label, scene.render.filepath)
