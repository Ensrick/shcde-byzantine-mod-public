"""The Fire Siphoner's look at render time (the .blend is never saved).

The author (DESIGN.md): "gold/brass-looking lamellar and helmet", and (2026-09-27) every troop's helmet looks
metallic, a brass one keeping its brass colour.
  - metal_look(): the helmet, the coat's plates and its shoulder guards as polished brass (METAL, their colours
    kept), in the material nodes, which Cycles reads, and in the materials' display values, which Workbench
    reads.
  - review_render(scene): the reviews rendered as the in-game sprites are, Cycles with the sprite rig's key, fill
    and world (art/hoplite/sprites/sprite_config.json). Workbench shows no metal as metal: it gives flat brass,
    or with its specular lighting on (as these reviews had it) olive brass and glossy cloth.
The review scripts (render_fire_siphoner.py, render_core.py, render_deaths.py) call both; an in-game atlas built
from Fire_Siphoner_Actions.blend calls metal_look() after opening it.
"""

import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import bpy  # noqa: E402

HERE = Path(__file__).resolve().parent
SPRITES = HERE.parent / "hoplite" / "sprites"
METAL = {"metallic": 0.9, "roughness": 0.3}
METAL_PARTS = {"Byzantine_Fitted_Helmet": ("Sol_Fire_Siphoner_Helmet",),
               "Sol_Lamellar_Plates": ("Sol_Lamellar_Light", "Sol_Lamellar_Dark"),
               "Byzantine_Padded_Sleeve_L": ("Sol_Fire_Siphoner_Shoulder_L",),
               "Byzantine_Padded_Sleeve_R": ("Sol_Fire_Siphoner_Shoulder_R",)}


def metal_look():
    """METAL on the helmet's, plates' and shoulder guards' brass. Returns {material: (metallic, roughness)
    before}."""
    before = {}
    for obj_name, names in METAL_PARTS.items():
        mats = {s.material.name: s.material for s in bpy.data.objects[obj_name].material_slots if s.material}
        for name in names:
            m = mats[name]
            bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            before[name] = (round(bsdf.inputs["Metallic"].default_value, 3),
                            round(bsdf.inputs["Roughness"].default_value, 3))
            bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = \
                METAL["metallic"], METAL["roughness"]
            m.metallic, m.roughness = METAL["metallic"], METAL["roughness"]
            m.diffuse_color = bsdf.inputs["Base Color"].default_value
    return before


def review_render(scene, transparent=False):
    """Cycles with the sprite rig (render_sprites.setup_render and setup_lights, the config's samples and
    lighting preset) in place of the review scripts' Workbench."""
    sys.path.insert(0, str(SPRITES))
    import render_sprites as rs
    cfg = json.loads((SPRITES / "sprite_config.json").read_text(encoding="utf-8"))
    rs.setup_render(cfg, cfg["render"]["samples"])
    rs.setup_lights(cfg, cfg["lighting"]["preset"])
    scene.render.film_transparent = transparent
