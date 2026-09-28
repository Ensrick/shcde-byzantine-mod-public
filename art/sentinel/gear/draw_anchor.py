"""Find look 2's full-draw anchor (look2_shot.ANCHOR): where on his cheek or jaw the draw fist closes so that its hand
touches his face without going into it and the draw arm clears his head, helmet and leather skirt. Read only; writes
art/sentinel/gear/data/draw_anchor.json.

At full draw (build_shot's draw 8: his body as built, the bow as Sol's anchor places it, for the string's line the
fist turns about; his face, helmet and skirt as look2_shot takes them), each candidate is a point off the skin of the
right side of his face, from his cheek to under his jaw, SPACES apart along the skin's normal. For each, the draw arm is solved for every fist turn and elbow
swivel build_shot's solve knows, at build_shot's costs (the wrist from straight, the elbow up behind) and
look2_shot.arm_cost; the cheapest is kept. The VERIFY cheapest candidates are then posed on the rig and measured with
the meshes: the draw arm and its sleeve crossing his face, the helmet or the skirt (triangle pairs), and the hand's
least distance from his face (touching: TOUCH or less). Of those clear and touching, the cheapest wins; each also
pays NEAR per cm from Sol's anchor. Each is paid and measured at full draw and again at release 5's creep (the
fist CREEP of the draw further back, the same turn and swivel).

"refine" searches round the anchor in data/draw_anchor.json instead (REFINE, finer), with the bow where the grip
search now puts it for that anchor: moving the anchor moves the bow, and the grip search may cant it otherwise.

  set SENTINEL_LOOK=2
  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend \
       -Script art/sentinel/gear/draw_anchor.py -Tag draw_anchor [-ScriptArgs refine]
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
ART = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ART / "sentinel" / "b3"))
import sentinel_gear as sg  # noqa: E402
import faolan_helmet as fh  # noqa: E402
import look2_shot as ls  # noqa: E402
import build_shot as bs  # noqa: E402

OUT = HERE / "data" / "draw_anchor.json"
SPACES = (0.03, 0.035, 0.04, 0.045, 0.05, 0.055, 0.06)     # m off his skin along its normal (the fist's socket)
# the head frame's box of his skin tried: the right of his face from his cheek to under his jaw. (A first search up to
# his cheekbone found anchors there clear only with the fist by his eye and the forearm level with his helmet's band,
# the hand 8 mm off his face; under the cheek the forearm clears the skirt by running down and back to a low elbow.)
REGION = {"x": (-0.20, -0.03), "y": (-0.14, 0.0), "z": (-0.07, 0.04)}
SKIN_STEP = 0.012                                    # m between the skin points tried
VERIFY = 60
TOUCH = 0.004                                        # m: the hand's skin this near his face or nearer counts as touching
NEAR = 0.5                                           # cost per cm from Sol's anchor
CREEP = 0.04                                         # release 5's creep: the fist 4 % of the draw further back
REFINE = 0.035                                       # m round the current anchor ("refine")


def tree(parts, Winv):
    """One BVH over (object, vertex filter or None) parts, armature space."""
    cos, trs, off = [], [], 0
    for o, keep in parts:
        co, tr = ls._mesh(o, Winv)
        if keep is not None:
            tr = tr[keep[tr].all(axis=1)]
        cos.append(co)
        trs.append(tr + off)
        off += len(co)
    return BVHTree.FromPolygons(np.vstack(cos).tolist(), np.vstack(trs).tolist(), all_triangles=True)


def side_mask(obj, bones):
    names = {g.index: g.name for g in obj.vertex_groups}
    out = np.zeros(len(obj.data.vertices), dtype=bool)
    for v in obj.data.vertices:
        if v.groups:
            out[v.index] = names[max(v.groups, key=lambda g: g.weight).group] in bones
    return out


def main():
    t0 = time.time()
    assert sg.LOOK == "2", "set SENTINEL_LOOK=2"
    refine = "refine" in sys.argv and OUT.exists()
    sen = bs.Sentinel()                                 # (dresses look 2: the helmet and skirt are on)
    base = bs.shot_phases("level")
    spec = dict(bs.HOLD)
    pose, _rep = sen.body_pose(spec, 0.0)               # full draw's body (draw 8), arms at rest
    HFi = (pose.m["Head"] @ fh.HF).inverted()
    sol_hf = HFi @ (pose.m["Head"] @ sen.pose0.m["Head"].inverted() @ bs.ANCHOR_REST)    # (build_shot's own)
    centre = ls.anchor_hf().copy() if refine else None
    if not refine:                                      # a first shot at Sol's anchor: his face, helmet and skirt with
        ls.set_anchor(sol_hf)                           # the arms placed, as look2_shot takes them
    prm = sen.search_grip(base, [sen.body_pose(s, pt)[0] for _b, _p, s, pt in base])
    frames, _rest = sen.solve("level", prm)
    f8 = next(f for f in frames if (f["block"], f["phase"]) == ("draw", 8))
    pose._look2_obstacles = f8["pose"]._look2_obstacles
    bow = f8["bow"]                                     # the bow as the grip search turns and cants it (the fist
    z_b = bow.to_3x3().col[2].normalized()              # turns about its string)
    back = bow.to_3x3().col[1].normalized() * CREEP * (sen.draw_length(f8["pose"], 0.0, prm) - bs.BRACE)
    lift = min(1.0, 1.0 / 0.8) * bs.ELBOW_UP
    print(f"## grip {prm}; {'refining round ' + str(tuple(round(v, 3) for v in centre)) if refine else 'the whole box'}",
          flush=True)
    # his skin there
    sen.apply(pose)
    Winv = sen.rig.matrix_world.inverted()
    co, tr = ls._mesh(bpy.data.objects["CC0_Head_Only"], Winv)
    fn = np.cross(co[tr[:, 1]] - co[tr[:, 0]], co[tr[:, 2]] - co[tr[:, 0]])
    vn = np.zeros_like(co)
    for k in range(3):
        np.add.at(vn, tr[:, k], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-9)
    H = np.array(HFi)
    P = co @ H[:3, :3].T + H[:3, 3]
    if refine:                                         # (round the current anchor: its skin within REFINE)
        inside = np.linalg.norm(P - np.array(centre), axis=1) < REFINE + max(SPACES)
    else:
        inside = np.all([(P[:, i] >= REGION[a][0]) & (P[:, i] <= REGION[a][1]) for i, a in enumerate("xyz")], axis=0)
    radial = P[:, :2] - np.array([0.0, fh.fit()["centre_hf_m"][1]])
    nh = vn @ H[:3, :3].T
    outer = (nh[:, :2] * radial).sum(axis=1) > 0.0     # (outer skin: facing away from his head's axis)
    idx = np.nonzero(inside & outer)[0]
    chosen = []
    step = SKIN_STEP / 2.0 if refine else SKIN_STEP
    for j in idx[np.argsort(P[idx, 2])]:               # thinned to SKIN_STEP
        if all((Vector(co[j]) - Vector(co[c])).length >= step for c in chosen[-60:]):
            chosen.append(j)
    print(f"## {len(chosen)} skin points x {len(SPACES)} spacings ({time.time() - t0:.0f} s); Sol's anchor HF "
          f"{tuple(round(v, 3) for v in sol_hf)}", flush=True)
    rows = []
    for n_done, j in enumerate(chosen):
        if n_done % 10 == 0:
            print(f"##   skin point {n_done} of {len(chosen)} ({time.time() - t0:.0f} s)", flush=True)
        for d in SPACES:
            A = Vector(co[j]) + Vector(vn[j]) * d
            if refine and (HFi @ A - centre).length > REFINE:
                continue
            high = A.z - 0.06
            # build_shot's own costs first (cheap); the arm_cost (dear, never negative) only while they can still win.
            # Paid at full draw and again at the creep (release 5: the fist CREEP of the draw further back)
            cheap = []
            for roll in bs.ROLLS:
                hand = bs.frame_z(A, z_b, roll, bs.TARGET) @ sen.sock_r.inverted()
                for sw in bs.SWIVELS:
                    pc = pose.clone()
                    r = sen.arm(pc, "r", hand, sw)
                    if r["short_mm"] > 1.0:
                        continue
                    c = r["wrist_deg"] + 5.0 * max(r["wrist_deg"] - bs.WRIST_SOFT, 0.0)
                    c += lift * 100.0 * max(high - pc.head("lowerarm_r").z, 0.0)
                    cheap.append((c, roll, sw, pc, hand, r["wrist_deg"]))
            best = None
            for c, roll, sw, pc, hand, wrist in sorted(cheap, key=lambda x: x[0]):
                if best is not None and c >= best[0]:
                    break
                c += sen.arm_cost("r", pose, pc, hand)
                if best is not None and c >= best[0]:
                    continue
                hand2 = bs.frame_z(A - back, z_b, roll, bs.TARGET) @ sen.sock_r.inverted()
                pc2 = pose.clone()
                sen.arm(pc2, "r", hand2, sw)
                c += sen.arm_cost("r", pose, pc2, hand2)
                if best is None or c < best[0]:
                    best = (c, roll, sw, pc, wrist, pc2)
            if best is None:
                continue
            a_hf = HFi @ A
            rows.append({"cost": best[0] + NEAR * (a_hf - sol_hf).length * 100.0, "solve_cost": best[0],
                         "anchor_hf": a_hf, "space": d, "roll": best[1], "swivel": best[2], "pose": best[3],
                         "wrist_deg": best[4], "creep_pose": best[5]})
    rows.sort(key=lambda r: r["cost"])
    print(f"## {len(rows)} anchors solved ({time.time() - t0:.0f} s); cheapest {rows[0]['cost']:.1f}", flush=True)
    arms, sleeve = bpy.data.objects["Male_Peasant_Arms"], bpy.data.objects["Byzantine_Padded_Sleeve_R"]
    right = side_mask(arms, set(pose.subtree("upperarm_r")))
    hand_v = np.nonzero(side_mask(arms, set(pose.subtree("hand_r"))))[0]
    face = [(bpy.data.objects[n], None) for n in ls.FACE]
    gear = [(bpy.data.objects[fh.NAME], None), (bpy.data.objects[fh.SKIRT_NAME], None)]
    kept = []
    for r in rows[:VERIFY]:
        cross = {"arm_face_pairs": 0, "arm_helmet_skirt_pairs": 0}
        for posed in (r["creep_pose"], r["pose"]):     # (at the creep, then at full draw: its hand measured below)
            sen.apply(posed)
            t_arm = tree([(arms, right), (sleeve, None)], Winv)
            cross["arm_face_pairs"] += len(t_arm.overlap(tree(face, Winv)))
            cross["arm_helmet_skirt_pairs"] += len(t_arm.overlap(tree(gear, Winv)))
        aco, _atr = ls._mesh(arms, Winv)
        th = tree([(bpy.data.objects["CC0_Head_Only"], None)], Winv)
        hits = [th.find_nearest(Vector(p), 0.2) for p in aco[hand_v]]
        gap = min((h[3] for h in hits if h[0] is not None), default=0.2)
        r["verified"] = {**cross, "hand_to_face_mm": round(gap * 1000, 1)}
        kept.append(r)
        print(f"## anchor HF {tuple(round(v, 3) for v in r['anchor_hf'])} (off {r['space']}): cost {r['cost']:.1f}, roll "
              f"{r['roll']}, swivel {r['swivel']}, wrist {r['wrist_deg']:.1f}; {r['verified']}", flush=True)
    good = [r for r in kept if not r["verified"]["arm_face_pairs"] and not r["verified"]["arm_helmet_skirt_pairs"]]
    touching = [r for r in good if r["verified"]["hand_to_face_mm"] <= TOUCH * 1000]
    pick = (touching or good or kept)[0]
    out = {"note": "look2_shot.ANCHOR: the draw fist's grip socket at full draw, in the head frame (faolan_helmet.HF: "
                   "x his left, y back, z up, m); made by draw_anchor.py",
           "anchor_hf_m": [round(v, 5) for v in pick["anchor_hf"]],
           "sol_anchor_hf_m": [round(v, 5) for v in sol_hf],
           "moved_from_sol_m": round((pick["anchor_hf"] - sol_hf).length, 4),
           "off_skin_m": pick["space"], "full_draw": {"roll": pick["roll"], "swivel": pick["swivel"],
                                                     "wrist_deg": round(pick["wrist_deg"], 1),
                                                     "cost": round(pick["solve_cost"], 1)},
           "verified": pick["verified"], "clear_and_touching": pick in touching,
           "tried": {"skin_points": len(chosen), "spacings_m": list(SPACES), "solved": len(rows), "verified": len(kept),
                     "clear": len(good), "clear_and_touching": len(touching)}}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("## wrote", OUT, json.dumps(out), flush=True)


main()
