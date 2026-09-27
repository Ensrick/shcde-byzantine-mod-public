"""Varangian armour: every state of every loadout, posed as the in-game atlas poses it (unit_varangian.Posing), with
nordwar's armour worn (gear/armour.py), checked for the gear crossing it:
  - weapon_armour, shield_armour: intersecting triangle pairs of the weapon and the shield with the armour;
  - shield_poke: armour vertices that come out through the shield's front (inside its board's disc and in front of
    the shield's own surface there: the board's face, or the boss's dome over the middle), which would show. A held
    shield's strapped arm meets the board's back by design, and the vambrace reaches into the boss's hollow;
    only what comes through counts.
Writes art/varangian/gear/armour_crossings.json; Varangian_Core.blend is opened read only, never saved.

  pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend \
       -Script art/varangian/gear/armour_check.py -Tag armour_check
"""

import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "runtime" / "preview" / "tools"))
import varangian_core_common as core  # noqa: E402
import gear_models  # noqa: E402
import unit_varangian as uv  # noqa: E402
import armour  # noqa: E402

b1, b2 = core.b1, core.b2
BOARD = {"radius": 0.3776, "front": 0.0107}      # the prepared shield's board at its 0.40 m size (round_shield.json)


def world_points(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    m = np.array(ev.matrix_world)
    out = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    ev.to_mesh_clear()
    return out


def shield_tree(shield):
    """The shield's own mesh in its object frame, for its front surface's height."""
    me = shield.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, dtype=np.int64)
    me.loop_triangles.foreach_get("vertices", t)
    return BVHTree.FromPolygons(co.reshape(-1, 3).tolist(), t.reshape(-1, 3).tolist(), all_triangles=True)


def poke(shield, tree, pieces, scale):
    """Armour vertices in front of the shield's own front surface, inside its board: (count, furthest mm, by
    piece)."""
    inv = np.array(shield.matrix_world.inverted())
    r, front = (BOARD["radius"] - 0.01) * scale, BOARD["front"] * scale
    count, deep, by = 0, 0.0, {}
    for obj, pts in pieces:
        loc = pts @ inv[:3, :3].T + inv[:3, 3]
        near = (loc[:, 0] ** 2 + loc[:, 2] ** 2 < r * r) & (loc[:, 1] > front)
        n = 0
        for p in loc[near]:
            hit = tree.ray_cast(Vector((p[0], 1.0, p[2])), Vector((0.0, -1.0, 0.0)), 2.0)
            surface = hit[0].y if hit[0] is not None else front
            if p[1] > surface:
                n += 1
                deep = max(deep, (p[1] - surface) * 1000)
        if n:
            count += n
            by[obj.name] = n
    return count, round(deep, 1), by


def main():
    t0 = time.time()
    b1.Ctx()
    posing = uv.Posing()
    objs = armour.wear_armour()
    report = {"worn": posing.worn, "armour": [o.name for o in objs], "blocks": {}}
    for block in uv.BLOCKS:
        loadout, _state = uv.split(block)
        kit = posing.kit[loadout]
        weapon, shield = kit["weapon"], kit["shield"]
        scale = (gear_models.LOADOUT_SHIELD_RADIUS[loadout] + gear_models.SHIELD_RIM) / (0.40 + gear_models.SHIELD_RIM)
        tree = shield_tree(shield)
        seen, rows = set(), []
        for phase, _facing, alt, _slot in uv.frames(block):
            if (phase, alt) in seen:
                continue
            seen.add((phase, alt))
            posing.pose(block, phase, alt)
            bpy.context.view_layer.update()
            pieces = [(o, world_points(o)) for o in objs]
            n_poke, deep, by = poke(shield, tree, pieces, scale)
            rows.append({"phase": phase, "alt": alt,
                         "weapon_armour": sum(b2.overlap_count(weapon, o) for o in objs),
                         "shield_armour": sum(b2.overlap_count(shield, o) for o in objs),
                         "shield_poke": n_poke, "shield_poke_mm": deep, "poke_by": by})
        worst = {k: max(r[k] for r in rows) for k in ("weapon_armour", "shield_armour", "shield_poke", "shield_poke_mm")}
        where = {k: [(r["phase"], r["alt"]) for r in rows if r[k]] for k in ("weapon_armour", "shield_armour", "shield_poke")}
        report["blocks"][block] = {"frames": len(rows), "max": worst, "where": {k: v for k, v in where.items() if v},
                                   "poke_by": {k: v for r in rows for k, v in r["poke_by"].items()}}
        print(f"## {block}: {worst} {report['blocks'][block]['where']} ({time.time() - t0:.0f} s)", flush=True)
    out = HERE / "armour_crossings.json"
    core.backup(out)
    out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", out)


main()
