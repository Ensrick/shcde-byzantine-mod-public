"""Varangian helmet steel, look check (the author, 2026-09-27: "All the troops helmets should look metallic").

The helmet bowl, its mail skirt and the mail at the neck as polished steel, and Sol's lamellar and shoulder guards
toned down (gear_models.steel_look: STEEL and TAME, set at render time), before and after, posed as the in-game atlas
poses the idle's phase 1 (unit_varangian.Posing; the helmet is the same on every loadout):
  - Cycles with the sprite rig's lights and camera (art/hoplite/sprites/sprite_config.json), as the in-game atlas
    renders it: 57.37 px/m at game facings 1, 3, 5 and 7, and a close-up of the head at 640 px/m;
  - Workbench as the review sheets and movies render it (b1.setup_render; after: specular highlight on);
  - for each view, a mask: the helmet bowl red, the mail green, the lamellar and shoulder guards blue, everything
    else black (Workbench, flat material colours, no antialiasing), so helmet_steel_sheet.py counts blown
    highlights on each part only.
"sweep" renders only the game scale, all eight facings, at roughness 0.30, 0.35, 0.40 and 0.45.
Writes the renders and helmet_steel.json (or sweep.json) to art/varangian/_work/core/helmet_steel/.
Varangian_Core.blend is opened read only, never saved.

  pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend \
       -Script art/varangian/gear/helmet_steel_look.py -Tag helmet_steel [-ScriptArgs sweep]
  py -3 art/varangian/gear/helmet_steel_sheet.py
  py -3 art/varangian/varangian_core_sheet.py helmet_steel
"""

import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(REPO / "runtime" / "preview" / "tools"))
sys.path.insert(0, str(REPO / "art" / "hoplite" / "sprites"))
import varangian_core_common as core  # noqa: E402
import gear_models  # noqa: E402
import unit_varangian as uv  # noqa: E402
import render_sprites as rs  # noqa: E402

b1, vc = core.b1, core.vc
OUT = core.WORK / "helmet_steel"
BLOCK = "one_hand_axe_idle"
CLOSE_PPM = 640.0
SWEEP = (0.30, 0.35, 0.40, 0.45)
CFG = json.loads((REPO / "art" / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))


def steel_centre():
    """The steel parts' centre in the current pose (world)."""
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for name in gear_models.STEEL_PARTS:
        ev = bpy.data.objects[name].evaluated_get(dg)
        me = ev.to_mesh()
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        m = np.array(ev.matrix_world)
        pts.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
        ev.to_mesh_clear()
    return Vector(np.vstack(pts).mean(axis=0))


def render(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    assert path.is_file(), path
    return str(path)


def render_mask(scene, path, steel):
    """The parts' pixels: the helmet bowl red, the mail green, the lamellar and shoulder guards blue, all else black
    (Workbench, flat material colours, no antialiasing); every material's display colour and the shading are put
    back after."""
    mats = {m.name: tuple(m.diffuse_color) for m in bpy.data.materials}
    sh, disp = scene.display.shading, scene.display
    kept = (scene.render.engine, sh.light, sh.color_type, disp.render_aa, sh.show_specular_highlight,
            sh.show_shadows, sh.show_cavity, sh.show_object_outline, scene.render.film_transparent)
    for m in bpy.data.materials:
        m.diffuse_color = (0.0, 0.0, 0.0, 1.0)
        if m.name in gear_models.TAME:
            m.diffuse_color = (0.0, 0.0, 1.0, 1.0)
        elif m.name in steel:
            m.diffuse_color = (1.0, 0.0, 0.0, 1.0) if m.name.startswith("Sol_Varangian_Helmet") else (0.0, 1.0, 0.0, 1.0)
    scene.render.engine, sh.light, sh.color_type, disp.render_aa = "BLENDER_WORKBENCH", "FLAT", "MATERIAL", "OFF"
    sh.show_specular_highlight = sh.show_shadows = sh.show_cavity = sh.show_object_outline = False
    scene.render.film_transparent = True
    try:
        return render(scene, path)
    finally:
        for m in bpy.data.materials:
            m.diffuse_color = mats[m.name]
        (scene.render.engine, sh.light, sh.color_type, disp.render_aa, sh.show_specular_highlight, sh.show_shadows,
         sh.show_cavity, sh.show_object_outline, scene.render.film_transparent) = kept


def set_roughness(steel, value):
    for name in steel:
        if name in gear_models.TAME:
            continue
        m = bpy.data.materials[name]
        gear_models._bsdf(m).inputs["Roughness"].default_value = m.roughness = value


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sweep = "sweep" in args
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    ctx = b1.Ctx()
    assert ctx.uniform, "open art/varangian/Varangian_Core.blend"
    posing = uv.Posing()                         # the gear, and the steel (taken off below for "before")
    own = posing.steel
    gear_models.plain_look()
    scene = bpy.context.scene
    rs.setup_render(CFG, CFG["render"]["samples"])
    scene.render.use_motion_blur = scene.render.use_border = False
    bpy.context.view_layer.material_override = None
    cam = rs.Camera(CFG)
    lights = rs.setup_lights(CFG, CFG["lighting"]["preset"])
    if bpy.data.objects.get("Ground"):
        bpy.data.objects["Ground"].hide_render = True
    sprite = {"loc": cam.cam.location.copy(), "ortho": cam.cam.data.ortho_scale}
    facings = tuple(range(8)) if sweep else (1, 3, 5, 7)
    views = ("game",) if sweep else ("game", "close")
    looks = [f"r{r:.2f}" for r in SWEEP] if sweep else ["before", "after"]
    renders, masks = [], {}
    for look in looks:
        if look != "before":
            vc.varangian_look()                  # the steel, and Workbench's specular highlight from here on
            if sweep:
                set_roughness(own, float(look[1:]))
        for engine in ("cycles", "workbench"):
            for facing in facings:
                posing.pose(BLOCK, 1, False)
                posing.face(BLOCK, facing)
                bpy.context.view_layer.update()
                centre = steel_centre()
                for view in views:
                    if engine == "cycles":
                        rs.setup_render(CFG, CFG["render"]["samples"])
                    else:
                        b1.setup_render(ctx, transparent=True)
                    scene.camera = cam.cam
                    cam.cam.location, cam.cam.data.ortho_scale = sprite["loc"], sprite["ortho"]
                    if view == "close":
                        cam.cam.data.ortho_scale = max(cam.W, cam.H) / CLOSE_PPM
                        cam.cam.location = centre - cam.d * CFG["camera"]["distance_m"]
                    bpy.context.view_layer.update()
                    if (view, facing) not in masks:
                        masks[(view, facing)] = render_mask(scene, OUT / f"mask_{view}_f{facing}.png", own)
                    path = OUT / f"{engine}_{view}_f{facing}_{look}.png"
                    renders.append({"look": look, "engine": engine, "view": view, "facing": facing,
                                    "px_per_m": CFG["px_per_m"] if view == "game" else CLOSE_PPM,
                                    "path": render(scene, path), "mask": masks[(view, facing)]})
                    print(f"## {path.name} ({time.time() - t0:.0f} s)", flush=True)
    cam.cam.location, cam.cam.data.ortho_scale = sprite["loc"], sprite["ortho"]
    report = {"block": BLOCK, "phase": 1, "facings": list(facings), "steel": gear_models.STEEL,
              "tame": {k: dict(zip(("metallic", "roughness", "tone"), v)) for k, v in gear_models.TAME.items()},
              "sweep_roughness": list(SWEEP) if sweep else None,
              "parts": {k: list(v) for k, v in gear_models.STEEL_PARTS.items()},
              "own_values": own,
              "sprite_lighting": lights, "samples": CFG["render"]["samples"], "renders": renders}
    out = OUT / ("sweep.json" if sweep else "helmet_steel.json")
    out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", out, f"({time.time() - t0:.0f} s)")


main()
