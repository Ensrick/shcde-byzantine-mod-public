"""Look 2's helmet and leather skirt (faolan_helmet.py) checked over his states. Read only.

  states  every frame of the walk, run, idle, rest, celebrate, melee and the three deaths: the skirt's crossings
          (triangle pairs) with his body, the quiver's strap, the quiver and the shield on his back, where down the
          leather they are (its "skirt_t", 0 at the band, 1 at the foot), the helmet's with his head, and his arms
          and sleeves into his face (head, eyes, eyebrows) or helmet
  shot    the level shot solved as build_shot.py solves it (look 2: look2_shot's draw), every phase: the same, and
          the skirt against the string, the arrow and the bow
With SENTINEL_LOOK=1 the same for his helmet now (the outfit's Byzantine_Fitted_Helmet: its bowl and the mail that
hangs from it), for the comparison.

  set SENTINEL_LOOK=2
  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend \
       -Script art/sentinel/gear/skirt_check.py -Tag skirt_check -ScriptArgs states    (or shot; add ",curtain" or
       ",lappets" for that skirt, else SENTINEL_SKIRT's)
Writes art/sentinel/_work/skirt_check_<mode>_<kind>.json (kind "look1" for look 1).
"""

import json
import os
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ART / "tools"))
for _kind in ("lappets", "curtain"):
    if _kind in sys.argv:
        os.environ["SENTINEL_SKIRT"] = _kind
import sentinel_gear as sg  # noqa: E402
import faolan_helmet as fh  # noqa: E402
import anim_cookbook as ac  # noqa: E402

BODY = ["Male_Peasant_Body", "Male_Peasant_Arms", "Male_Peasant_Legs", "Male_Peasant_Feet", "Byzantine_Quilted_Cuirass",
        "Byzantine_Padded_Sleeve_L", "Byzantine_Padded_Sleeve_R", "Byzantine_Mail_Gorget",
        "Byzantine_Mail_Front_Slit_Liner", "CC0_Head_Only", "CC0_Eyes", "CC0_Eyebrows"]
KIT = ["Hip_Quiver_Strap", "Sentinel_Hip_Quiver", "Sentinel_Shield_Back"]
STATES = [("walk", "Sentinel_Walk", range(1, 33)), ("run", "Sentinel_Run", range(1, 33)),
          ("idle", "Sentinel_Idle_Shared", range(1, 17)), ("rest", "Sentinel_Standing_Rest", range(1, 16)),
          ("celebrate", "Sentinel_Celebrate", range(1, 13)), ("melee", "Sentinel_Melee", range(1, 13))]


def tree(obj):
    co, tr = ac.world_mesh(obj)
    return BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True), co, tr


def hanging():
    """What hangs from his helmet: look 2's skirt, or look 1's helmet with its mail."""
    return bpy.data.objects[fh.SKIRT_NAME if sg.LOOK == "2" else sg.HELMET]


def skirt_rows(skirt):
    """Each vertex's share down the leather (the skirt's "skirt_t"; look 1's helmet: none, all 0)."""
    t = np.zeros(len(skirt.data.vertices))
    if "skirt_t" in skirt.data.attributes:
        skirt.data.attributes["skirt_t"].data.foreach_get("value", t)
    return t


def crossings(skirt, t_vert, others):
    ts, sco, str_ = tree(skirt)
    t_tri = t_vert[str_].mean(axis=1)
    out, where = {}, []
    for n in others:
        o = bpy.data.objects.get(n)
        if o is None or o.hide_render and n in KIT:
            continue
        pairs = ts.overlap(tree(o)[0])
        if pairs:
            out[n] = len(pairs)
            where.extend(float(t_tri[i]) for i, _j in pairs)
    return out, where


def helmet_head():
    h = bpy.data.objects.get(fh.NAME)
    if h is None:
        return 0
    return len(tree(h)[0].overlap(tree(bpy.data.objects["CC0_Head_Only"])[0]))


def arms_head():
    """His arms and their sleeves crossing his face (head, eyes, eyebrows) or his helmet (triangle pairs)."""
    arms = [bpy.data.objects[n] for n in ("Male_Peasant_Arms", "Byzantine_Padded_Sleeve_L", "Byzantine_Padded_Sleeve_R")]
    helmet = bpy.data.objects.get(fh.NAME if sg.LOOK == "2" else sg.HELMET)
    head = [bpy.data.objects[n] for n in ("CC0_Head_Only", "CC0_Eyes", "CC0_Eyebrows")] + ([helmet] if helmet else [])
    heads = [tree(o)[0] for o in head]
    return sum(len(tree(a)[0].overlap(h)) for a in arms for h in heads)


def summary(rows):
    worst = max(rows, key=lambda r: sum(r["skirt"].values()))
    where = [w for r in rows for w in r["where"]]
    return {"frames": len(rows), "skirt_frames": sum(1 for r in rows if r["skirt"]),
            "skirt_max": sum(worst["skirt"].values()), "worst": {"frame": worst["frame"], "pairs": worst["skirt"]},
            "skirt_t_range": [round(min(where), 2), round(max(where), 2)] if where else None,
            "skirt_t_median": round(float(np.median(where)), 2) if where else None,
            "helmet_head_max": max(r["helmet_head"] for r in rows),
            "arms_head_frames": sum(1 for r in rows if r["arms_head"]),
            "arms_head_max": max(r["arms_head"] for r in rows),
            "per_frame": [[r["frame"], r["skirt"], r["arms_head"]] for r in rows if r["skirt"] or r["arms_head"]]}


def states():
    scene = bpy.context.scene
    rig = bpy.data.objects[fh.RIG]
    skirt = hanging()
    t_vert = skirt_rows(skirt)
    deaths = json.loads((HERE.parent / "deaths_report.json").read_text(encoding="utf-8"))["kinds"]
    runs = list(STATES) + [(f"death_{k}", spec["action"], range(1, spec["phases"] + 1)) for k, spec in deaths.items()
                           if k != "ladder"]
    report = {}
    for label, action, frames in runs:
        ac.play(rig, bpy.data.actions[action])
        rows = []
        for f in frames:
            scene.frame_set(f)
            bpy.context.view_layer.update()
            s, where = crossings(skirt, t_vert, BODY + KIT)
            rows.append({"frame": f, "skirt": s, "where": where, "helmet_head": helmet_head(), "arms_head": arms_head()})
        report[label] = summary(rows)
        r = report[label]
        print(f"## {label}: skirt crosses in {r['skirt_frames']} of {r['frames']} frames, at most {r['skirt_max']} "
              f"(frame {r['worst']['frame']}: {r['worst']['pairs']}), down the leather {r['skirt_t_range']} "
              f"(median {r['skirt_t_median']}); helmet/head at most {r['helmet_head_max']}; arms into his head or "
              f"helmet in {r['arms_head_frames']} frames, at most {r['arms_head_max']}", flush=True)
    return report


def shot():
    sys.path.insert(0, str(HERE.parent / "b3"))
    import build_shot as bs
    sen = bs.Sentinel()
    base = bs.shot_phases("level")
    prm = sen.search_grip(base, [sen.body_pose(s, pt)[0] for _b, _p, s, pt in base])
    frames, _rest = sen.solve("level", prm)
    skirt = hanging()
    t_vert = skirt_rows(skirt)
    rows = []
    for f in frames:
        sen.show(f)
        s, where = crossings(skirt, t_vert, BODY + KIT)
        k, _w = crossings(skirt, t_vert, [o.name for o in (sen.string, sen.arrow, sen.bow) if o is not None])
        ah = arms_head()
        rows.append({"frame": f"{f['block']} {f['phase']}", "skirt": s, "where": where, "kit": k,
                     "helmet_head": helmet_head(), "arms_head": ah})
        if s or k or ah:
            print(f"## {f['block']} {f['phase']}: skirt {s} kit {k} arms into his head or helmet {ah}", flush=True)
    report = summary(rows)
    report["kit_frames"] = sum(1 for r in rows if r["kit"])
    report["kit_max"] = max((sum(r["kit"].values()) for r in rows), default=0)
    report["kit_worst"] = max(rows, key=lambda r: sum(r["kit"].values()))["kit"]
    print(f"## shot: skirt crosses in {report['skirt_frames']} of {report['frames']} phases, at most {report['skirt_max']} "
          f"({report['worst']}); string/arrow/bow in {report['kit_frames']} (at most {report['kit_max']}); helmet/head "
          f"at most {report['helmet_head_max']}; arms into his head or helmet in {report['arms_head_frames']} phases, "
          f"at most {report['arms_head_max']}", flush=True)
    return report


def main():
    mode = "shot" if "shot" in sys.argv else "states"
    sg.dress()
    out = shot() if mode == "shot" else states()
    kind = fh.SKIRT_KIND if sg.LOOK == "2" else "look1"
    out = {"kind": kind, "skirt": {k: (list(v) if isinstance(v, tuple) else v) for k, v in fh.SKIRT.items()},
           "result": out}
    path = HERE.parent / "_work" / f"skirt_check_{mode}_{kind}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("## wrote", path)


main()
