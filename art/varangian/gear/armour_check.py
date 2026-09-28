"""Varangian armour: every state of every loadout, posed as the in-game atlas poses it (unit_varangian.Posing), with
nordwar's armour worn (gear/armour.py), checked for the gear crossing it:
  - weapon_armour, shield_armour: intersecting triangle pairs of the weapon and the shield with the armour;
  - shield_poke: armour vertices that come out through the shield's front (inside its board's disc and in front of
    the shield's own surface there: the board's face, or the boss's dome over the middle), which would show. A held
    shield's strapped arm meets the board's back by design, and the vambrace reaches into the boss's hollow;
    only what comes through counts;
  - body_through: the vertices of his body that armour.py shows (his head, neck and hands) that come out through
    the armour in the pose (armour.through, on the posed meshes), per body mesh and armour piece; summed over the
    pieces per frame.
Writes art/varangian/gear/armour_crossings.json; Varangian_Core.blend is opened read only, never saved. Given blocks
(-ScriptArgs danish_axe_deathA,danish_axe_deathC), it checks only those, into armour_crossings_partial.json.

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
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
BLOCKS = [b for b in ARGS if b in uv.BLOCKS] or uv.BLOCKS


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


def posed(obj):
    """The object's evaluated mesh in world space: points, unit normals and triangles."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    no = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("normal", no)
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, dtype=np.int64)
    me.loop_triangles.foreach_get("vertices", t)
    m = np.array(ev.matrix_world)
    ev.to_mesh_clear()
    n = no.reshape(-1, 3) @ np.linalg.inv(m[:3, :3])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3], n, t.reshape(-1, 3)


def tree_of(meshes):
    pts, tris, off = [], [], 0
    for p, _n, t in meshes:
        pts.append(p)
        tris.append(t + off)
        off += len(p)
    return BVHTree.FromPolygons(np.vstack(pts).tolist(), np.vstack(tris).tolist(), all_triangles=True)


def body_through(objs):
    """His shown vertices that come out through the armour in the current pose, per body mesh and armour piece
    ("CC0_Head_Only/Helmet"); his whole body is evaluated, as the masks are off in the viewport, which the check
    uses."""
    pieces = {o.name.replace("Varangian_Armour_", "").replace("Varangian_", ""): tree_of([posed(o)]) for o in objs}
    out = {}
    for name in armour._WORN["masked"]:
        if name in armour.EYES:
            continue
        mesh = posed(bpy.data.objects[name])
        mine = tree_of([mesh])
        p, n, _t = mesh
        for piece, atree in pieces.items():
            k = sum(armour.through(Vector(p[i]), Vector(n[i]), atree, mine)
                    for i in np.nonzero(armour._WORN["kept"][name])[0])
            if k:
                out[f"{name}/{piece}"] = int(k)
    return out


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
    for name in armour._WORN["masked"]:
        bpy.data.objects[name].modifiers[armour.MASK].show_viewport = False
    report = {"worn": posing.worn, "armour": [o.name for o in objs], "body_shown": armour._WORN["shown"],
              "blocks": {}}
    for block in BLOCKS:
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
            through = body_through(objs)
            rows.append({"phase": phase, "alt": alt,
                         "weapon_armour": sum(b2.overlap_count(weapon, o) for o in objs),
                         "shield_armour": sum(b2.overlap_count(shield, o) for o in objs),
                         "shield_poke": n_poke, "shield_poke_mm": deep, "poke_by": by,
                         "body_through": sum(through.values()), "through_by": through})
        keys = ("weapon_armour", "shield_armour", "shield_poke", "shield_poke_mm", "body_through")
        worst = {k: max(r[k] for r in rows) for k in keys}
        where = {k: [(r["phase"], r["alt"]) for r in rows if r[k]] for k in keys if k != "shield_poke_mm"}
        face = [(r["phase"], r["alt"], sum(v for k, v in r["through_by"].items()
                                          if k in ("CC0_Head_Only/Torso", "CC0_Head_Only/BG")))
                for r in rows]
        report["blocks"][block] = {"frames": len(rows), "max": worst, "where": {k: v for k, v in where.items() if v},
                                   "poke_by": {k: v for r in rows for k, v in r["poke_by"].items()},
                                   "through_by": {k: max(r["through_by"].get(k, 0) for r in rows)
                                                  for k in {k for r in rows for k in r["through_by"]}},
                                   "head_through_arm_armour_by_phase": [[p, alt, n] for p, alt, n in face if n]}
        print(f"## {block}: {worst} {report['blocks'][block]['where']} ({time.time() - t0:.0f} s)", flush=True)
    out = HERE / ("armour_crossings.json" if BLOCKS == uv.BLOCKS else "armour_crossings_partial.json")
    core.backup(out)
    out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", out)


main()
