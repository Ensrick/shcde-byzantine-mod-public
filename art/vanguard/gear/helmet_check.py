"""The helmet's steel (vanguard_gear.SHEEN, metal_look) checked in Workbench, as the reviews render it (metal_check.py
checks every metal part in Cycles, as the atlas renders it): the helmet close up before and after (the
idle's first pose, three-quarter and front, 600 px/m), and at game scale (57.37 px/m, the review's game
camera, all eight turns of the idle's first pose, a walk pose and the forward death's phases 4 and 5, where
the crown turns to the light) how bright its pixels get. Helmet pixels are found by rendering once more
with it hidden.

Writes gear/helmet_check.json and its renders to art/vanguard/_work/helmet_check/ (the review sheet,
review/helmet_steel_closeup.png, is metal_check.py's).

  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/helmet_check.py
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import core_common as c  # noqa: E402
import gear_kit as gk  # noqa: E402
import vanguard_gear  # noqa: E402

WORK = HERE.parent / "_work" / "helmet_check"
WORK.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.render.film_transparent = False
scene.display.render_aa = "8"
sh = scene.display.shading
sh.light, sh.color_type = "STUDIO", "TEXTURE"
sh.show_shadows, sh.show_cavity, sh.show_object_outline, sh.show_specular_highlight = True, False, False, True
scene.view_settings.view_transform, scene.view_settings.look = "Standard", "None"
scene.world.color = (0.25, 0.26, 0.28)
ground = bpy.data.objects.get("Ground")
if ground:
    ground.hide_render = True
vanguard_gear.install("sample")
import kits  # noqa: E402

c.ac.play(c.RIG, bpy.data.actions["Vanguard_Idle_Javelin"])
c.ac.play(c.JAVELIN, bpy.data.actions["Vanguard_Idle_Javelin_Javelin_Path"])
kits.show(3)
scene.frame_set(1)
helmet = bpy.data.objects["Byzantine_Fitted_Helmet"]


def pixels(path):
    img = bpy.data.images.load(str(path), check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)[..., :3]


def game(turn, tag):
    """The review's game camera (render_core.py) with him turned `turn` eighths of a circle."""
    c.ROOT.rotation_euler.z = math.radians(45 * turn)
    cam = gk.game_camera(name="Helmet_Game")
    e = math.radians(30)
    gk.aim_camera(cam, (0, -0.20, 1.12), (0, math.cos(e), -math.sin(e)), 4.1)
    size = (2 * round(4.1 * 57.37 / 2), 2 * round(2.65 * 57.37 / 2))
    return gk.render_png(cam, WORK / f"t{turn}_{tag}.png", size)


def close(direction, tag):
    c.ROOT.rotation_euler.z = 0
    bpy.context.view_layer.update()
    co, _tr = gk.world_mesh(helmet)
    target = (co.min(axis=0) + co.max(axis=0)) / 2
    cam = gk.aim_camera(gk.ensure_camera("Helmet_Close"), target, direction, 0.42)
    return gk.render_png(cam, WORK / f"close_{tag}.png", (252, 252))


mat = helmet.data.materials[0]
report = {"helmet": helmet.name, "material": mat.name, "base_colour": [round(v, 3) for v in mat.diffuse_color],
          "steel": dict(zip(("metallic", "roughness", "tone"), vanguard_gear.SHEEN["Sol_Vanguard_Helmet"])),
          "game": "per pose and turn (eighths of a circle): helmet pixels' brightest channel, 0-255, now and before "
                  "(the outfit's own material), and how many are 245 or more now",
          "per_pose": {}}
for action, frame in (("Vanguard_Idle_Javelin", 1), ("Vanguard_Walk_Javelin", 9), ("Vanguard_Death_Forward", 4),
                      ("Vanguard_Death_Forward", 5)):
    c.ac.play(c.RIG, bpy.data.actions[action])
    scene.frame_set(frame)
    rows = {}
    for turn in range(8):
        on = pixels(game(turn, "steel"))
        helmet.hide_render = True
        off = pixels(game(turn, "nohelmet"))
        helmet.hide_render = False
        vanguard_gear.metal_look(False)
        before = pixels(game(turn, "before"))
        vanguard_gear.metal_look(True)
        mask = np.abs(on - off).max(axis=2) > 0.02
        vals, was = on[mask].max(axis=1), before[mask].max(axis=1)
        rows[turn] = {"pixels": int(mask.sum()), "brightest": round(float(vals.max()) * 255),
                      "mean": round(float(vals.mean()) * 255), "at_or_over_245": int((vals >= 245 / 255).sum()),
                      "before_brightest": round(float(was.max()) * 255), "before_mean": round(float(was.mean()) * 255)}
    report["per_pose"][f"{action} {frame}"] = rows
report["brightest_anywhere"] = max(r["brightest"] for p in report["per_pose"].values() for r in p.values())
c.ac.play(c.RIG, bpy.data.actions["Vanguard_Idle_Javelin"])
scene.frame_set(1)
for tag, d in (("3q", (2.7, 5.0, -0.85)), ("front", (0.0, 1.0, -0.25))):
    close(d, f"{tag}_steel")
    vanguard_gear.metal_look(False)
    close(d, f"{tag}_before")
    vanguard_gear.metal_look(True)
c.ROOT.rotation_euler.z = 0
(HERE / "helmet_check.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
print("## helmet", json.dumps(report))
