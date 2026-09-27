"""Render the same eight native proof slots at 72 px/m, with ground pivot fixed."""

import json
import math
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
from carrier_slots import native_slot

scene = bpy.context.scene
rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
root = bpy.data.objects["Shared_Humanoid_Height"]
ctx = b1.Ctx()
b1.setup_render(ctx)
scene.display.shading.color_type = "MATERIAL"
if ctx.ground:
    ctx.ground.hide_render = True
ppu = 72
target_z = (128 - 80) / (ppu * math.cos(math.radians(30)))
camera = gk.game_camera(target=(0, 0, target_z), ortho=256 / ppu,
                        name="Lord_Candidate_72px_Native_Camera")
scene.camera = camera
scene.render.resolution_x = scene.render.resolution_y = 256
scene.render.resolution_percentage = 100
bpy.context.view_layer.update()
projected = world_to_camera_view(scene, camera, Vector((0, 0, 0)))
pivot = [projected.x * 256, projected.y * 256]
assert abs(pivot[0] - 128) < 0.001 and abs(pivot[1] - 80) < 0.001, pivot

out = HERE / "review" / "scaled72"
out.mkdir(parents=True, exist_ok=True)
slots = [
    ("calm_walk", 3), ("armed_guard_phase5", 171), ("greeting", 307),
    ("melee_chop", 739), ("melee_spin", 867), ("inspect", 1555),
    ("defeat_arms", 1339), ("defeat_slump", 1435),
]
rows = []
for label, slot in slots:
    sample = native_slot(slot)
    held, fallen = sample.held_sword, sample.dropped_sword
    for name, visible in (("Lord_Drawn_Spathion", held),
                          ("Lord_Sheathed_Spathion", not held and not fallen),
                          ("Lord_Dropped_Spathion", fallen)):
        obj = bpy.data.objects[name]
        obj.hide_render = obj.hide_viewport = not visible
    ac.play(rig, bpy.data.actions[sample.action])
    scene.frame_set(sample.frame)
    root.rotation_euler.z = b1.facing_turn(sample.facing)
    bpy.context.view_layer.update()
    path = out / (label + ".png")
    gk.render_png(camera, path, (256, 256))
    rows.append({"label": label, "slot": slot, "file": path.name})
(out / "manifest.json").write_text(json.dumps({"pixels_per_m": ppu,
    "ground_pivot_px_bottom_left": pivot, "frames": rows}, indent=2), encoding="utf8")
print("LORD_CAMERA_CANDIDATE_OK", len(rows), ppu, pivot, str(out), flush=True)
