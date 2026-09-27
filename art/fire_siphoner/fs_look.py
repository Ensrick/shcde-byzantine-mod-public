"""The Fire Siphoner's look at render time (the .blend is never saved).

The author (DESIGN.md): "gold/brass-looking lamellar and helmet", and (2026-09-27) every troop's helmet looks
metallic, a brass one keeping its brass colour.
  - metal_look(): the helmet as polished brass and the coat's plates and shoulder guards as softer brass (METAL
    per part, their colours kept), in the material nodes, which Cycles reads, and in the materials' display
    values, which Workbench reads. The coat is softer as Sol's lamellar is on every unit (the lead, 2026-09-27),
    so that it cannot blow out into white blocks at the game scale.
  - review_render(scene): the reviews rendered as the in-game sprites are, Cycles with the sprite rig's key, fill
    and world (art/hoplite/sprites/sprite_config.json). Workbench shows no metal as metal: it gives flat brass,
    or with its specular lighting on (as these reviews had it) olive brass and glossy cloth.
  - b2_arrow(rig, arrow): the arrow death's arrow at the Hoplite B2 size the author prefers (14 mm thick, 0.58 m
    showing; the built one is 44 mm thick and 1 m long), in the same place and direction.
The review scripts (render_fire_siphoner.py, render_core.py, render_deaths.py) call metal_look and review_render,
render_deaths.py b2_arrow too; an in-game atlas built from Fire_Siphoner_Actions.blend calls metal_look() and
b2_arrow() after opening it.
"""

import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

HERE = Path(__file__).resolve().parent
ART = HERE.parent
SPRITES = ART / "hoplite" / "sprites"
METAL = {"helmet": (0.9, 0.3), "coat": (0.6, 0.45)}               # (metallic, roughness)
METAL_PARTS = {"Byzantine_Fitted_Helmet": ("helmet", ("Sol_Fire_Siphoner_Helmet",)),
               "Sol_Lamellar_Plates": ("coat", ("Sol_Lamellar_Light", "Sol_Lamellar_Dark")),
               "Byzantine_Padded_Sleeve_L": ("coat", ("Sol_Fire_Siphoner_Shoulder_L",)),
               "Byzantine_Padded_Sleeve_R": ("coat", ("Sol_Fire_Siphoner_Shoulder_R",))}
ARROW_DEATH = "Fire_Siphoner_Death_Arrow"


def metal_look():
    """METAL on the helmet's, plates' and shoulder guards' brass. Returns {material: (metallic, roughness)
    before}."""
    before = {}
    for obj_name, (part, names) in METAL_PARTS.items():
        metallic, roughness = METAL[part]
        mats = {s.material.name: s.material for s in bpy.data.objects[obj_name].material_slots if s.material}
        for name in names:
            m = mats[name]
            bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            before[name] = (round(bsdf.inputs["Metallic"].default_value, 3),
                            round(bsdf.inputs["Roughness"].default_value, 3))
            bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = metallic, roughness
            m.metallic, m.roughness = metallic, roughness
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


def _b2_dims():
    """b2_death.ARROW (the Hoplite B2 arrow; b2_death reads its kind from the command line when imported)."""
    sys.path.insert(0, str(ART / "hoplite" / "actions"))
    argv, sys.argv = sys.argv, sys.argv[:1]
    try:
        import b2_death
    finally:
        sys.argv = argv
    return b2_death.ARROW


def b2_arrow(rig, arrow):
    """Sol's arrow (a mesh along the object's +Z from its tip, riding spine_03) replaced by the B2 arrow in the
    same frame: a six-sided shaft, three vanes, b2_death.ARROW's radius and length, its `embed` inside the body
    from where the built arrow leaves it (found on the arrow death's phase 1, where it was placed). The
    materials are the built arrow's. Returns a report."""
    dims = _b2_dims()
    sys.path.insert(0, str(ART / "tools"))
    import anim_cookbook as ac
    ac.play(rig, bpy.data.actions[ARROW_DEATH])
    bpy.context.scene.frame_set(1)
    m = arrow.matrix_world.copy()
    origin, axis = m.translation.copy(), (m.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
    body = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and o.parent == rig
            and o is not arrow and not any(k in o.name for k in ("Siphon", "Blood", "Arms", "Sleeve"))]
    exit_z = None
    for o in body:                                   # where the shaft leaves the body, from outside in
        co, tris = ac.world_mesh(o)
        tree = BVHTree.FromPolygons(co.tolist(), tris.tolist(), all_triangles=True)
        hit = tree.ray_cast(origin + axis * 1.5, -axis, 1.9)       # on past the built tip, which sits at the skin
        if hit[0] is not None:
            z = (hit[0] - origin).dot(axis)
            exit_z = z if exit_z is None else max(exit_z, z)
    assert exit_z is not None, "the arrow's shaft meets no body mesh"
    r, length, ring = dims["radius"], dims["length"], 6
    z_tip = exit_z - dims["embed"]
    bm = bmesh.new()
    bottom = [bm.verts.new((r * math.cos(2 * math.pi * j / ring), r * math.sin(2 * math.pi * j / ring), z_tip))
              for j in range(ring)]
    top = [bm.verts.new((v.co.x, v.co.y, z_tip + length)) for v in bottom]
    for j in range(ring):
        bm.faces.new((bottom[j], bottom[(j + 1) % ring], top[(j + 1) % ring], top[j]))
    bm.faces.new(list(reversed(bottom)))
    bm.faces.new(top)
    shaft = len(bm.faces)
    vane_len, vane_h = dims["vane"]
    for j in range(3):
        d = Vector((math.cos(2 * math.pi * j / 3), math.sin(2 * math.pi * j / 3), 0.0))
        z0, z1 = z_tip + length - 0.02 - vane_len, z_tip + length - 0.02
        bm.faces.new([bm.verts.new(d * r + Vector((0, 0, z0))), bm.verts.new(d * r + Vector((0, 0, z1))),
                      bm.verts.new(d * (r + vane_h) + Vector((0, 0, z1 - 0.02))),
                      bm.verts.new(d * (r + vane_h) + Vector((0, 0, z0 + 0.03)))])
    mesh = bpy.data.meshes.new("Fire_Siphoner_Death_Arrow_B2")
    bm.to_mesh(mesh)
    bm.free()
    for mat in arrow.data.materials:
        mesh.materials.append(mat)
    for f in mesh.polygons:
        f.material_index = 0 if f.index < shaft else min(1, len(mesh.materials) - 1)
    arrow.data = mesh
    return {"thickness_mm": round(2000 * r, 1), "length_m": length, "showing_m": round(length - dims["embed"], 3),
            "exit_m_from_built_tip": round(exit_z, 3)}
