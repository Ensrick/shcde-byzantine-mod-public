"""The hip quiver's place for the shared motions (look2_stowed.py), searched as quiver_place.py searched its place for
the other states. Read only: no .blend is saved.

At the hip quiver's place (hip_quiver.PLACE) his right arm crosses the quiver on the ladder as the hand goes to the
lower rungs, and the dig's bend brings his coat's hem into it. Here every place round it (GRID: the mouth moved back,
out and up or down, the case leaning less forward or out) is tried over the motion's phases (the ladder: the climb and
the fall's first phase, before the gear comes off; the dig: all 16), the case a little fatter than it is (INFLATE, a
margin), against his body, the kit on his back and the dig's shovel. The scene is set up as stowed_check.py sets it.

  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/outfits/outfit_sentinel.blend \
      -Script art/sentinel/gear/stowed_place.py -Tag stowed_place_ladder -ScriptArgs ladder     (or dig)
  pwsh -File art/sentinel/gear/run_blender.ps1 -Script art/sentinel/gear/stowed_place.py -Tag stowed_place_pick \
      -ScriptArgs pick
The search writes _work/stowed_place/<motion>.json: every place tried, with its crossings (triangle pairs) per phase.
pick writes data/stowed_place.json, look2_stowed's place per motion: of the places clear with at least MIN_CLEAR of
their grid neighbours clear too (so a small change in the motion does not bring the crossing back), the least change
from the hip quiver's own place (a cm of the mouth's move, or 5 deg of lean), then the least drop.
"""

import itertools
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stowed_check as sc  # noqa: E402  (the paths, the motion from the arguments, the wrapped dress_stowed)
import hip_quiver as hq  # noqa: E402
import anim_cookbook as ac  # noqa: E402

GRID = {"dy": (0.0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.14, 0.16), "dx": (-0.06, -0.03, 0.0, 0.02),
        "dz": (-0.09, -0.06, -0.03, 0.0, 0.03), "forward_deg": (50.0, 42.0, 35.0, 28.0, 20.0, 12.0, 5.0, 0.0, -10.0),
        "in_deg": (10.0, 0.0, 20.0)}
INFLATE = 0.006                      # m added to the case's radius
PHASES = {"ladder": [("ladder_climb", range(1, 13)), ("ladder_fall", range(1, 2))], "dig": [("dig", range(1, 17))]}
OBSTACLES = [n for n in sc.BODY if not n.startswith("CC0_")]
OUT = HERE.parent / "_work" / "stowed_place"
PICKED = HERE / "data" / "stowed_place.json"
MIN_CLEAR = 5


def case_frame(dx, dy, dz, forward_deg, in_deg):
    """hip_quiver.case_frame at the place moved by (dx, dy, dz) m (armature space: +X his left, +Y back, +Z up) and
    leaning forward_deg and in_deg."""
    saved = dict(hq.PLACE)
    m = saved["mouth"]
    hq.PLACE.update(mouth=(m[0] + dx, m[1] + dy, m[2] + dz), forward_deg=forward_deg, in_deg=in_deg)
    try:
        return np.array(hq.case_frame())
    finally:
        hq.PLACE.clear()
        hq.PLACE.update(saved)


def main():
    import unit_sentinel_motions as usm
    sc.wrap_dress_stowed()
    posing = usm.Posing()
    motion = sc.MODE
    posing.pose(PHASES[motion][0][0], 1, False)
    quiver = sc.KIT["hip_quiver"]
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    me = quiver.data
    V = np.array([v.co[:] for v in me.vertices])
    k = (hq.CASE["radius"] + INFLATE) / hq.CASE["radius"]
    V[:, :2] *= k
    me.calc_loop_triangles()
    tris = [t.vertices[:] for t in me.loop_triangles]
    kit = [o for key, o in sc.KIT.items() if key != "hip_quiver"]
    kit += [o for o in bpy.data.objects if "shovel" in o.name.lower() and o.type == "MESH" and o.users_scene]
    phases = []
    for block, rng in PHASES[motion]:
        for p in rng:
            posing.pose(block, p, False)
            bpy.context.view_layer.update()
            pb = rig.pose.bones["pelvis"]
            deform = np.array(rig.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted())
            trees = []
            for o in [bpy.data.objects[n] for n in OBSTACLES] + kit:
                if o.hide_render:
                    continue
                co, tr = ac.world_mesh(o)
                trees.append((o.name, BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True)))
            phases.append((f"{block} {p}", deform, trees))
    rows = []
    t0 = time.time()
    keys = list(GRID)
    for values in itertools.product(*(GRID[k] for k in keys)):
        place = dict(zip(keys, values))
        M0 = case_frame(**place)
        hits = {}
        for label, deform, trees in phases:
            M = deform @ M0
            pts = V @ M[:3, :3].T + M[:3, 3]
            tq = BVHTree.FromPolygons(pts.tolist(), tris, all_triangles=True)
            n = {name: len(tq.overlap(t)) for name, t in trees}
            n = {name: c for name, c in n.items() if c}
            if n:
                hits[label] = n
        change = (100 * float(np.linalg.norm([place["dx"], place["dy"], place["dz"]]))
                  + abs(35.0 - place["forward_deg"]) / 5.0 + abs(10.0 - place["in_deg"]) / 5.0)
        rows.append({"place": place, "change": round(change, 2), "hits": sum(sum(h.values()) for h in hits.values()),
                     "phases": hits})
    rows.sort(key=lambda r: (r["hits"] > 0, r["change"], r["hits"]))
    clear = [r for r in rows if not r["hits"]]
    print(f"## {motion}: {len(rows)} places in {time.time() - t0:.0f} s, {len(clear)} clear", flush=True)
    for r in (clear[:8] or rows[:8]):
        print("##  ", json.dumps({k: v for k, v in r.items() if k != "phases"}), flush=True)
    now = next(r for r in rows if r["place"] == {"dx": 0.0, "dy": 0.0, "dz": 0.0, "forward_deg": 35.0, "in_deg": 10.0})
    print("## the hip quiver's own place:", now["hits"], json.dumps(now["phases"]), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{motion}.json").write_text(json.dumps({"motion": motion, "grid": GRID, "inflate_m": INFLATE, "rows": rows}),
                                        encoding="utf-8")


def pick():
    out = {"note": "look2_stowed's hip quiver place per shared motion: the mouth moved by (dx, dy, dz) m from "
                   "hip_quiver.PLACE's (armature space: +X his left, +Y back, +Z up) and the case's lean; picked by "
                   "stowed_place.py pick from its search", "inflate_m": INFLATE, "min_clear_neighbours": MIN_CLEAR}
    for motion in PHASES:
        data = json.loads((OUT / f"{motion}.json").read_text(encoding="utf-8"))
        grid = data["grid"]
        keys = list(grid)
        rows = {tuple(r["place"][k] for k in keys): r for r in data["rows"]}

        def neighbours(t):
            for i, k in enumerate(keys):
                j = grid[k].index(t[i])
                for d in (-1, 1):
                    if 0 <= j + d < len(grid[k]):
                        yield t[:i] + (grid[k][j + d],) + t[i + 1:]
        best = min(((r["change"], abs(r["place"]["dz"]), t) for t, r in rows.items() if not r["hits"]
                    and sum(1 for n in neighbours(t) if not rows[n]["hits"]) >= MIN_CLEAR))
        place = dict(zip(keys, best[2]))
        out[motion] = dict(place, change=best[0], tried=len(rows), clear=sum(1 for r in rows.values() if not r["hits"]))
        print("## picked", motion, json.dumps(out[motion]), flush=True)
    PICKED.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


if "pick" in sys.argv:
    pick()
else:
    main()
