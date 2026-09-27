"""Headless native-camera Kenchoo coat contact sheet, without a rider."""

import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE), str(REPO / "art/horse/candidates/kenchoo_composite")]
from build_composite import aim_facing  # noqa: E402
from apply_coat import apply_coat, COATS  # noqa: E402

PROOF = REPO / "art/horse/candidates/kenchoo_composite/_work/kenchoo_cc0_geared_PROOF.blend"
OUT = HERE / "review/frames"
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(PROOF))
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 24
scene.render.resolution_x = scene.render.resolution_y = 340  # 2x native 170-px proof camera
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
cam = bpy.data.objects["Composite_Native_Camera"]
scene.camera = cam
rig = bpy.data.objects["AnimalArmature"]
rig.animation_data_create().action = bpy.data.actions["Kenchoo_Proof_Walk_Registered"]
scene.frame_set(8)
body = bpy.data.objects["Kenchoo_Body_CC0_Gaits_PROOF"]
for coat in COATS:
    apply_coat(body, coat)
    for facing in (1, 3):
        aim_facing(cam, facing)
        scene.render.filepath = str(OUT / f"{coat}_f{facing}.png")
        bpy.ops.render.render(write_still=True)
        print("KENCHOO_COAT_PREVIEW", coat, facing, scene.render.filepath, flush=True)
