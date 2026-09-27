"""Where the belt scabbard hangs (look 2, scabbard.py): the grip's place and the blade's direction at his left hip,
chosen so the scabbard and the sheathed Magpie clear his skirt, legs and feet, the shield and the spares over the
idle, walk, run and throw (javelin kit, the sword sheathed) and the sword thrust and swing (sword kit, the scabbard
empty). In the deaths it turns about its mouth to rest on the ground (scabbard.lifted); the report gives how far
above the ground its lowest point then stays (its body reaches half its width below the axis).

Both hang rigidly from the pelvis, so a candidate is the scabbard's own mesh (and the sword's) put through the
pelvis's world frame at each pose: GRIPS (forward, right, up, m, standing) and the blade BACK degrees back from
upright and OUT degrees out from his side. The candidate with the fewest crossings, then the most clearance, wins;
ties go to the one nearest scabbard.AT.

Writes art/vanguard/gear/scabbard_fit.json, which scabbard.py reads.

  set VANGUARD_LOOK=2
  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/fit_scabbard.py
"""

import json
import math
import os
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import core_common as c  # noqa: E402  (puts art/tools on the path)
import gear_kit as gk  # noqa: E402

assert os.environ.get("VANGUARD_LOOK") == "2", "run with VANGUARD_LOOK=2 (the scabbard is look 2's)"
import vanguard_gear  # noqa: E402

OUT = HERE / "scabbard_fit.json"
GRIPS = [(f, r, u) for f in (0.06, 0.10) for r in (-0.19, -0.21, -0.23) for u in (1.03, 1.06)]
BACKS = (25.0, 32.0, 40.0)
OUTS = (4.0, 8.0, 12.0)
POSES = ([("idle", "Vanguard_Idle_Javelin", f, 3) for f in range(1, 33, 4)]
         + [("walk", "Vanguard_Walk_Javelin", f, 3) for f in range(1, 34, 2)]
         + [("run", "Vanguard_Run_Javelin", f, 3) for f in range(1, 34, 2)]
         + [("throw", "Vanguard_Throw", f, 3) for f in range(1, 33, 2)]
         + [("thrust", "Vanguard_Sword_Thrust", f, 0) for f in range(1, 17)]
         + [("swing", "Vanguard_Sword_Swing", f, 0) for f in range(1, 17)])
DEATHS = ("arrow", "back", "forward")
GROUND = 0.006


def tree(objs):
    cos, trs, base = [], [], 0
    for o in objs:
        co, tr = gk.world_mesh(o)
        cos.append(co)
        trs.append(np.asarray(tr) + base)
        base += len(co)
    return BVHTree.FromPolygons(np.vstack(cos).tolist(), np.vstack(trs).tolist(), all_triangles=True)


def direction(back, out):
    """The blade's direction, standing: down, `back` degrees toward his back, `out` degrees toward his left."""
    b, o = math.radians(back), math.radians(out)
    return (-math.sin(b) * math.cos(o), -math.sin(o), -math.cos(b) * math.cos(o))     # (forward, right, up)


def main():
    import scabbard
    scene = bpy.context.scene
    vanguard_gear.install("sample")
    import kits
    rig = c.RIG
    scab, sword = bpy.data.objects[scabbard.SCABBARD], bpy.data.objects[scabbard.SHEATHED]
    local = {o.name: np.array([tuple(v.co) for v in o.data.vertices]) for o in (scab, sword)}
    tris = {o.name: np.array([t.vertices[:] for t in (o.data.calc_loop_triangles() or o.data.loop_triangles)])
            for o in (scab, sword)}
    rest_pelvis = None
    kept = rig.data.pose_position
    rig.data.pose_position = "REST"
    bpy.context.view_layer.update()
    rest_pelvis = (rig.matrix_world @ rig.pose.bones[scabbard.BONE].matrix).copy()
    rig.data.pose_position = kept
    cands = [(g, b, o) for g in GRIPS for b in BACKS for o in OUTS]
    frames = {}
    for g, b, o in cands:
        scabbard.AT = {"grip": g, "blade": direction(b, o)}
        frames[(g, b, o)] = rest_pelvis.inverted() @ rig.matrix_world @ scabbard.standing_frame()   # in the pelvis
    worst = {cd: {"pairs": 0, "near_mm": 9e9, "where": None} for cd in cands}
    others_names = {"skirt and body": ["Male_Peasant_Body"], "legs": ["Male_Peasant_Legs"], "feet": ["Male_Peasant_Feet"],
                    "shield": [c.SHIELD.name, "Vanguard_Kite_Shield_Melee"], "spares": [s.name for s in c.SPARES[1:]]}
    for state, action, frame, count in POSES:
        if action not in bpy.data.actions:
            continue
        c.ac.play(rig, bpy.data.actions[action])
        if action == "Vanguard_Sword_Thrust" or action == "Vanguard_Sword_Swing":
            melee = bpy.data.objects["Vanguard_Kite_Shield_Melee"]
            path = bpy.data.actions.get("Vanguard_Kite_Shield_Melee_Path")
            if path:
                c.ac.play(melee, path)
        kits.show(count)
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        pelvis = rig.matrix_world @ rig.pose.bones[scabbard.BONE].matrix
        trees = {}
        for k, names in others_names.items():
            objs = [bpy.data.objects[n] for n in names if bpy.data.objects.get(n) is not None
                    and not bpy.data.objects[n].hide_render]
            if objs:
                trees[k] = tree(objs)
        for cd in cands:
            m = np.array(pelvis @ frames[cd])
            pts, tri, base = [], [], 0
            for name in ((scab.name, sword.name) if count else (scab.name,)):
                p = (np.hstack([local[name], np.ones((len(local[name]), 1))]) @ m.T)[:, :3]
                pts.append(p)
                tri.append(tris[name] + base)
                base += len(p)
            pts, tri = np.vstack(pts), np.vstack(tri)
            mine = BVHTree.FromPolygons(pts.tolist(), tri.tolist(), all_triangles=True)
            w = worst[cd]
            for k, t in trees.items():
                pairs = len(mine.overlap(t))
                near = min((t.find_nearest(Vector(q), 0.3)[3] or 0.3) for q in pts[::6])
                if pairs:
                    w["pairs"] += pairs
                if near * 1000 < w["near_mm"]:
                    w["near_mm"], w["where"] = round(near * 1000, 1), f"{k}, {state} {frame}"

    def score(cd):
        g, b, o = cd
        w = worst[cd]
        default = abs(b - 27.0) / 10 + abs(o - 6.0) / 10 + abs(g[1] + 0.20) * 10
        return (-w["pairs"], min(w["near_mm"], 25.0), -default)

    best = max(cands, key=score)
    # the deaths: the lowest point above the ground
    scabbard.AT = {"grip": best[0], "blade": direction(best[1], best[2])}
    local_frame = frames[best]
    lows = {}
    for kind in DEATHS:
        for kit in ("javelin3", "sword"):
            spec = kits.death(kind, kit)
            c.ac.play(rig, bpy.data.actions[spec["action"]])
            low = 9.0
            for frame in range(1, 25):
                scene.frame_set(frame)
                bpy.context.view_layer.update()
                m = np.array(scabbard.lifted(rig.matrix_world @ rig.pose.bones[scabbard.BONE].matrix @ local_frame))
                for name in (scab.name, sword.name):
                    p = (np.hstack([local[name], np.ones((len(local[name]), 1))]) @ m.T)[:, :3]
                    low = min(low, float(p[:, 2].min()))
            lows[f"{kind} {kit}"] = round((low - GROUND) * 1000, 1)
    ranked = sorted(cands, key=score, reverse=True)[:8]
    report = {"at": {"grip": list(best[0]), "blade": [round(v, 5) for v in direction(best[1], best[2])],
                     "back_deg": best[1], "out_deg": best[2]},
              "bone": scabbard.BONE,
              "worst": worst[best],
              "deaths_lowest_above_ground_mm": lows,
              "ranked": [{"grip": list(cd[0]), "back_deg": cd[1], "out_deg": cd[2], **worst[cd]} for cd in ranked],
              "note": "pairs: triangle pairs crossing summed over the poses; near_mm: the least distance from the "
                      "scabbard's (and, sheathed, the sword's) vertices to the skirt and body, legs, feet, shield "
                      "and spares (capped at 25 mm for ranking)"}
    if OUT.exists():
        n = 1
        while OUT.with_name(f"{OUT.name}.bak.v{n}").exists():
            n += 1
        OUT.rename(OUT.with_name(f"{OUT.name}.bak.v{n}"))
    OUT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## best", json.dumps(report["at"]), json.dumps(report["worst"]), json.dumps(lows))
    for r in report["ranked"]:
        print("## ranked", json.dumps(r))


main()
