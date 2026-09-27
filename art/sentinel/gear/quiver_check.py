"""The quiver checked in the look the run has (SENTINEL_LOOK "1", Sol's place, or "2", the hip quiver): Read only.

  states  every frame of the walk, run, idle, rest, celebrate, melee and the three deaths: the quiver's crossings
          with his body (triangle pairs), and for look 2 the strap's with his arms and sleeves
  shot    the level shot solved as build_shot.py solves it: at draw 1 and 2 (the hand takes an arrow from the
          quiver) and release 8 (the hand goes back to it), where the draw fist is against its target among the
          fletchings (b3 QUIVER_TOP) and the quiver's mouth, the arm's reach and wrist, and the draw arm's crossings
          with the quiver away from the fist; over the whole shot the quiver's crossings with his body

  set SENTINEL_LOOK=2
  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend \
       -Script art/sentinel/gear/quiver_check.py -Tag quiver_check -ScriptArgs states    (or shot)
Writes art/sentinel/_work/quiver_check_<mode>_look<look>.json.
"""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ART / "tools"))
import sentinel_gear as sg  # noqa: E402
import anim_cookbook as ac  # noqa: E402

BODY = ["Male_Peasant_Body", "Male_Peasant_Arms", "Male_Peasant_Legs", "Male_Peasant_Feet", "Byzantine_Quilted_Cuirass",
        "Byzantine_Padded_Sleeve_L", "Byzantine_Padded_Sleeve_R", "Byzantine_Mail_Gorget",
        "Byzantine_Mail_Front_Slit_Liner", "Byzantine_Fitted_Helmet", "CC0_Head_Only"]
ARMS = ["Male_Peasant_Arms", "Byzantine_Padded_Sleeve_L", "Byzantine_Padded_Sleeve_R"]
STRAP = "Hip_Quiver_Strap"
STATES = [("walk", "Sentinel_Walk", range(1, 33)), ("run", "Sentinel_Run", range(1, 33)),
          ("idle", "Sentinel_Idle_Shared", range(1, 17)), ("rest", "Sentinel_Standing_Rest", range(1, 16)),
          ("celebrate", "Sentinel_Celebrate", range(1, 13)), ("melee", "Sentinel_Melee", range(1, 13))]


def tree(obj):
    co, tr = ac.world_mesh(obj)
    return BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True), co, tr


def pairs(a, names):
    ta = tree(a)[0]
    out = {}
    for n in names:
        o = bpy.data.objects.get(n)
        if o is None or o is a:
            continue
        k = len(ta.overlap(tree(o)[0]))
        if k:
            out[n] = k
    return out


def states():
    scene = bpy.context.scene
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    quiver = bpy.data.objects["Sentinel_Hip_Quiver"]
    strap = bpy.data.objects.get(STRAP)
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
            q = pairs(quiver, BODY)
            s = pairs(strap, ARMS) if strap is not None else {}
            rows.append({"frame": f, "quiver": q, "strap": s})
        worst_q = max(rows, key=lambda r: sum(r["quiver"].values()))
        worst_s = max(rows, key=lambda r: sum(r["strap"].values()))
        report[label] = {"quiver_max": sum(worst_q["quiver"].values()), "quiver_worst": worst_q,
                         "quiver_frames": sum(1 for r in rows if r["quiver"]),
                         "strap_max": sum(worst_s["strap"].values()), "strap_worst": worst_s,
                         "frames": len(rows)}
        print(f"## {label}: quiver crosses in {report[label]['quiver_frames']} of {len(rows)} frames, at most "
              f"{report[label]['quiver_max']} pairs (frame {worst_q['frame']}: {worst_q['quiver']})"
              + (f"; strap at most {report[label]['strap_max']} (frame {worst_s['frame']}: {worst_s['strap']})"
                 if strap is not None else ""), flush=True)
    return report


def shot():
    sys.path.insert(0, str(HERE.parent / "b3"))
    import build_shot as bs
    sen = bs.Sentinel()
    base = bs.shot_phases("level")
    prm = sen.search_grip(base, [sen.body_pose(s, pt)[0] for _b, _p, s, pt in base])
    frames, _rest = sen.solve("level", prm)
    arms = bpy.data.objects["Male_Peasant_Arms"]
    body_objs = [o for o in sen.body if o.name != STRAP]     # (the strap meets the case by design)
    report = {"phases": {}}
    worst = (0, None)
    for f in frames:
        sen.show(f)
        label = f"{f['block']} {f['phase']}"
        fist = sen.H @ (f["pose"].m["hand_r"] @ sen.sock_r).translation
        q = sen.H @ sen.quiver_frame(f["pose"])
        target = q @ Vector((0.0, 0.0, bs.QUIVER_TOP))
        mouth = q @ Vector((0.0, 0.0, 0.21))
        body = bs.crossings_away(sen.quiver, body_objs, [fist], 0.12)     # (as build_shot's quiver/body check)
        if body > worst[0]:
            worst = (body, label)
        if label in ("draw 1", "draw 2", "release 8"):
            # the draw arm against the quiver, away from the fist (the fist closes among the fletchings)
            ta, aco, atr = tree(arms)
            qt = tree(sen.quiver)[0]
            far = np.linalg.norm(aco[atr].mean(axis=1) - np.array(fist), axis=1) > 0.10
            arm_q = sum(1 for i, _j in ta.overlap(qt) if far[i])
            rep = f["rep"]["arm_r"]
            report["phases"][label] = {"fist_to_target_mm": round((fist - target).length * 1000, 1),
                                       "fist_to_mouth_mm": round((fist - mouth).length * 1000, 1),
                                       "arm_short_mm": round(rep["short_mm"], 1), "wrist_deg": round(rep["wrist_deg"], 1),
                                       "elbow_deg": round(rep["elbow_deg"], 1), "arm_quiver_pairs": arm_q,
                                       "quiver_body_pairs": body}
            print(f"## {label}: {report['phases'][label]}", flush=True)
    report["quiver_body_max"] = {"pairs": worst[0], "phase": worst[1]}
    print(f"## whole shot: quiver/body at most {worst[0]} pairs ({worst[1]})")
    return report


def main():
    mode = "shot" if "shot" in sys.argv else "states"
    if mode == "states":
        sg.dress()
    out = shot() if mode == "shot" else states()
    path = HERE.parent / "_work" / f"quiver_check_{mode}_look{sg.LOOK}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("## look", sg.LOOK, "wrote", path)


main()
