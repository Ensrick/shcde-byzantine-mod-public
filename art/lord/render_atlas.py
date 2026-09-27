"""Render the 1,936 rough Lord slots to local PNGs (no game installation).

Only run after the shared Blender render queue is free. Workbench, one thread,
transparent 256x256 canvas, one fixed native game camera and pivot.
"""

import json
import math
import os
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parent
sys.path[:0] = [str(HERE), str(ART / "tools"), str(ART / "hoplite" / "actions")]
import anim_cookbook as ac
import b1_common as b1
import gear_kit as gk
from carrier_slots import native_slot, validate_contract

contract = validate_contract()
rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
root = bpy.data.objects["Shared_Humanoid_Height"]
ctx = b1.Ctx()
b1.setup_render(ctx)
ctx.scene.display.shading.color_type = "MATERIAL"
ctx.scene.render.resolution_x = ctx.scene.render.resolution_y = 256
ctx.scene.render.resolution_percentage = 100
if ctx.ground:
    ctx.ground.hide_render = True
native_ppu = 72
native_target_z = (128 - 80) / (native_ppu * math.cos(math.radians(30)))
camera = gk.game_camera(target=(0, 0, native_target_z), ortho=256 / native_ppu,
                        name="Lord_Native_Atlas_Camera")
ctx.scene.camera = camera
bpy.context.view_layer.update()
ground = world_to_camera_view(ctx.scene, camera, Vector((0, 0, 0)))
ground_px = (ground.x * 256, ground.y * 256)
assert abs(ground_px[0] - 128) < 0.001 and abs(ground_px[1] - 80) < 0.001, ground_px
variant = os.environ.get("LORD_ATLAS_VARIANT", "")
assert not variant or (variant.isidentifier() and variant.isascii()), variant
out = HERE / "out" / variant / "raw"
out.mkdir(parents=True, exist_ok=True)

previous_action = None
previous_gear = None
rows = []
for ordinal in range(contract["total"]):
    slot, alternate = (ordinal, False) if ordinal < 1680 else (ordinal - 1680, True)
    sample = native_slot(slot, alternate)
    if sample.action != previous_action:
        ac.play(rig, bpy.data.actions[sample.action])
        previous_action = sample.action
    gear = (sample.held_sword, sample.dropped_sword)
    if gear != previous_gear:
        bpy.data.objects["Lord_Drawn_Spathion"].hide_render = not sample.held_sword
        bpy.data.objects["Lord_Drawn_Spathion"].hide_viewport = not sample.held_sword
        bpy.data.objects["Lord_Sheathed_Spathion"].hide_render = (
            sample.held_sword or sample.dropped_sword)
        bpy.data.objects["Lord_Sheathed_Spathion"].hide_viewport = (
            sample.held_sword or sample.dropped_sword)
        bpy.data.objects["Lord_Dropped_Spathion"].hide_render = not sample.dropped_sword
        bpy.data.objects["Lord_Dropped_Spathion"].hide_viewport = not sample.dropped_sword
        previous_gear = gear
    ctx.scene.frame_set(sample.frame)
    root.rotation_euler.z = b1.facing_turn(sample.facing)
    bpy.context.view_layer.update()
    name = f"body_lord-{slot}{'x' if alternate else ''}"
    path = out / (name + ".png")
    gk.render_png(camera, path, (256, 256))
    rows.append({"slot": slot, "alternate": alternate, "action": sample.action,
                 "frame": sample.frame, "facing": sample.facing, "file": path.name})
    if (ordinal + 1) % 128 == 0:
        print("LORD_ATLAS_PROGRESS", ordinal + 1, contract["total"], flush=True)

manifest = {
    "schema": "byzantine_lord_rough_raw/1",
    "camera": {"canvas": [256, 256], "pivot_px_bottom_left": [128, 80],
               "pixels_per_m": native_ppu, "pixels_per_unit": 64,
               "elevation_deg": 30, "facing_order": list(range(8))},
    "counts": contract,
    "frames": rows,
}
(out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
print("LORD_ATLAS_RENDER_OK", len(rows), str(out), flush=True)
