"""Which shaft is which, for look 2's review (NOTES.md, "Look 2"): the author saw what looked like a third spare in the
shield hand. For the look the run is in (VANGUARD_LOOK=1 "now", 2 "new"): the 3-javelin kit's idle guard (A01) at game
scale from his right, the front and his left (facings 1, 3, 5), each frame in Cycles as the game renders it (the
sprite rig) and again as an ID frame from the same camera (Workbench, flat, no anti-aliasing: the ready javelin red,
spare B green, spare C blue, spare A magenta, the shield grey, the rest dark). Writes
art/vanguard/_work/look2/shafts_<now|new>/ and shafts_<now|new>.json: the paths, and the javelin meshes each kit
renders (the ready javelin and the spares, whole objects and anything parented to them). Nothing is saved.

  set VANGUARD_LOOK=2
  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/shafts_review.py
"""
import json
import math
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "art" / "hoplite" / "sprites"))
import core_common as c  # noqa: E402
import render_sprites as rs  # noqa: E402
import vanguard_gear  # noqa: E402

LOOK = vanguard_gear.LOOK
NAME = {"1": "now", "2": "new"}[LOOK]
WORK = HERE.parent / "_work" / "look2"
OUT = WORK / f"shafts_{NAME}"
CFG = json.loads((REPO / "art" / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))
FACINGS = (1, 3, 5)
IDS = {"ready": (1.0, 0.0, 0.0), "spare B": (0.0, 1.0, 0.0), "spare C": (0.0, 0.0, 1.0), "spare A": (1.0, 0.0, 1.0),
       "shield": (0.5, 0.5, 0.5)}
DARK = (0.08, 0.08, 0.08)


def owners():
    return {c.JAVELIN.name: "ready", c.SPARES[0].name: "spare A", c.SPARES[1].name: "spare B",
            c.SPARES[2].name: "spare C", c.SHIELD.name: "shield"}


def owner(obj, table):
    while obj is not None:
        if obj.name in table:
            return table[obj.name]
        obj = obj.parent
    return None


def guard(javelins):
    """The idle's first phase (the guard, A01) in the kit with `javelins`, posed as look2_review.py poses it."""
    import kits
    for o in bpy.data.objects:
        if o.type == "MESH" and (o.name.startswith("Vanguard_Death_") or o.name == "Vanguard_Kite_Shield_Melee"):
            o.hide_render = True
    c.ac.play(c.RIG, bpy.data.actions["Vanguard_Idle_Javelin"])
    path = bpy.data.actions.get("Vanguard_Idle_Javelin_Javelin_Path")
    if path:
        c.ac.play(c.JAVELIN, path)
    kits.show(javelins)
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()


def id_frame(path):
    """The frame again in flat ID colours (IDS by owner, DARK for the rest); the scene's settings put back."""
    scene, table = bpy.context.scene, owners()
    kept = {o.name: tuple(o.color) for o in scene.objects}
    shading = scene.display.shading
    before = (scene.render.engine, scene.view_settings.view_transform, scene.view_settings.look, scene.display.render_aa,
              shading.light, shading.color_type, shading.show_specular_highlight, shading.show_shadows,
              shading.show_cavity, shading.show_object_outline)
    for o in scene.objects:
        o.color = IDS.get(owner(o, table), DARK) + (1.0,)
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.view_settings.view_transform, scene.view_settings.look = "Standard", "None"
    scene.display.render_aa = "OFF"
    shading.light, shading.color_type = "FLAT", "OBJECT"
    shading.show_specular_highlight = shading.show_shadows = shading.show_cavity = shading.show_object_outline = False
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    for o in scene.objects:
        o.color = kept[o.name]
    (scene.render.engine, scene.view_settings.view_transform, scene.view_settings.look, scene.display.render_aa,
     shading.light, shading.color_type, shading.show_specular_highlight, shading.show_shadows, shading.show_cavity,
     shading.show_object_outline) = before


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    vanguard_gear.install("sample")
    ground = bpy.data.objects.get("Ground")
    if ground:
        ground.hide_render = True
    cam = rs.Camera(CFG)
    rs.setup_lights(CFG, CFG["lighting"]["preset"])
    rs.setup_render(CFG, CFG["render"]["samples"])
    table = owners()
    out = {"look": LOOK, "ids": {k: [round(v * 255) for v in col] for k, col in IDS.items()}, "meshes": {}, "frames": {}}
    for javelins in (3, 2, 1):
        guard(javelins)
        out["meshes"][str(javelins)] = sorted(
            f"{o.name} ({owner(o, table)})" for o in scene.objects
            if o.type == "MESH" and not o.hide_render and owner(o, table) not in (None, "shield"))
    guard(3)
    for facing in FACINGS:
        c.ROOT.rotation_euler.z = math.radians((3 - facing) * 45)
        bpy.context.view_layer.update()
        scene.camera = cam.cam
        game, ident = OUT / f"guard_f{facing}.png", OUT / f"guard_f{facing}_id.png"
        scene.render.filepath = str(game)
        bpy.ops.render.render(write_still=True)
        id_frame(ident)
        out["frames"][str(facing)] = {"game": game.relative_to(REPO).as_posix(), "id": ident.relative_to(REPO).as_posix()}
    c.ROOT.rotation_euler.z = 0.0
    (WORK / f"shafts_{NAME}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("## shafts", NAME, json.dumps(out["meshes"]))


main()
