"""Render eight Lord proof poses at review and native sprite-camera sizes.

The script samples actual native slot mapping, including equipment state, from
the saved editable actions. Each pose gets 300x340 silhouette and 256x256
native-camera images. It does not build or install a game atlas.
"""

import json
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parent
sys.path[:0] = [str(HERE), str(ART / "tools"), str(ART / "hoplite" / "actions")]
import anim_cookbook as ac
import b1_common as b1
import gear_kit as gk
from carrier_slots import native_slot

rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
root = bpy.data.objects["Shared_Humanoid_Height"]
ctx = b1.Ctx()
b1.setup_render(ctx)
ctx.scene.display.shading.color_type = "MATERIAL"
if ctx.ground:
    ctx.ground.hide_render = True
camera = gk.three_quarter_camera(target=(0, 0, 0.90), ortho=2.5,
                                 name="Lord_Review_ThreeQuarter")
native_ppu = 72
native_target_z = (128 - 80) / (native_ppu * math.cos(math.radians(30)))
native_camera = gk.game_camera(target=(0, 0, native_target_z), ortho=256 / native_ppu,
                               name="Lord_Review_Native_Camera")
review = HERE / "review" / os.environ.get("LORD_REVIEW_SUBDIR", "")
review.mkdir(exist_ok=True)
native_review = review / "native"
native_review.mkdir(exist_ok=True)
slots = [
    ("calm_walk", 3),
    ("armed_guard_phase5", 168 + 3),
    ("greeting", 256 + 8 * 6 + 3),
    ("melee_chop", 640 + 8 * 12 + 3),
    ("melee_spin", 640 + 8 * 28 + 3),
    ("inspect", 1440 + 8 * 14 + 3),
    ("defeat_arms", 1216 + 8 * 15 + 3),
    ("defeat_slump", 1216 + 8 * 27 + 3),
]
manifest = []
for label, slot in slots:
    sample = native_slot(slot)
    bpy.data.objects["Lord_Drawn_Spathion"].hide_render = not sample.held_sword
    bpy.data.objects["Lord_Drawn_Spathion"].hide_viewport = not sample.held_sword
    bpy.data.objects["Lord_Sheathed_Spathion"].hide_render = (
        sample.held_sword or sample.dropped_sword)
    bpy.data.objects["Lord_Sheathed_Spathion"].hide_viewport = (
        sample.held_sword or sample.dropped_sword)
    bpy.data.objects["Lord_Dropped_Spathion"].hide_render = not sample.dropped_sword
    bpy.data.objects["Lord_Dropped_Spathion"].hide_viewport = not sample.dropped_sword
    ac.play(rig, bpy.data.actions[sample.action])
    ctx.scene.frame_set(sample.frame)
    root.rotation_euler.z = b1.facing_turn(sample.facing)
    bpy.context.view_layer.update()
    path = review / (label + ".png")
    gk.render_png(camera, path, (300, 340))
    native_path = native_review / (label + ".png")
    gk.render_png(native_camera, native_path, (256, 256))
    manifest.append({"label": label, "native_slot": slot, "action": sample.action,
                     "frame": sample.frame, "facing": sample.facing,
                     "native_pixels_per_m": native_ppu,
                     "held_sword": sample.held_sword,
                     "dropped_sword": sample.dropped_sword,
                     "png": str(path.relative_to(HERE)),
                     "native_png": str(native_path.relative_to(HERE))})
(review / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
print("LORD_REVIEW_OK", len(manifest), str(review))
