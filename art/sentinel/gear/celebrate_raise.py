"""Look 2: the celebrate's raised bow arm (phases 9-12) clear of his head, helmet and leather skirt (the lead,
2026-09-27: "The celebrate: its raised bow arm (frames 9-12) must clear his head and the skirt too").

In Sol's celebrate (with the lift of celebrate_lift.py through phase 9) the bow hand is raised high over his head in
phases 9-12, the upper arm up beside his head: it meets his own head (14-21 triangle pairs) and, in look 2, crosses
the leather skirt (up to 258 pairs with the sleeve). The fix moves the wrist out and forward from his head and
re-solves the arm to reach it (br_common.hinge_limb, the elbow's swivel searched), the hand turned with the forearm
so the wrist keeps Sol's bend (the bow on the fist follows it, sentinel_gear.on_fist).

Per phase, every move of the wrist in MOVES (the chest's frame: out to his left, forward, up) and SWIVEL of the elbow
about the shoulder-wrist line that the arm reaches is tried, cheapest first (MOVE_COST per cm moved, a little per deg
of swivel), and measured on the rig posed with it: the left arm and its sleeve must cross nothing of his face, the
helmet or the skirt, nor the bow on the fist his body, head, helmet, skirt or the gear on his back; his shoulder's
skin against the skirt is counted and paid for (BODY_COST per pair). The first KEEP clear ones of each phase go to the
path with the least cost and the least change from phase to phase (dynamic programming, from phase 8 as it is).
Writes art/sentinel/gear/data/celebrate_raise.json, which sentinel_gear.lift_celebrate() applies in look 2.

  set SENTINEL_LOOK=2
  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend \
       -Script art/sentinel/gear/celebrate_raise.py -Tag celebrate_raise
"""

import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ART / "border_rider"))
sys.path.insert(0, str(ART / "tools"))
import sentinel_gear as sg  # noqa: E402
import faolan_helmet as fh  # noqa: E402
import br_common as br  # noqa: E402
import anim_cookbook as ac  # noqa: E402

OUT = HERE / "data" / "celebrate_raise.json"
PHASES = (9, 10, 11, 12)
MOVES = [(o, f, u) for o in (0.0, 0.04, 0.08, 0.12, 0.16) for f in (-0.04, 0.0, 0.04, 0.08) for u in (-0.04, 0.0, 0.04)]
SWIVELS = [float(s) for s in range(-60, 61, 15)]
REACH_MM = 3.0
MOVE_COST = 2.0                   # per cm the wrist moves
SWIVEL_COST = 0.05                # per deg of swivel
BODY_COST = 1.0                   # per pair of his shoulder's skin crossing the skirt
STEP = 3.0                        # per cm the move changes from phase to phase
ELBOW_STEP = 3.0                  # per cm the elbow moves from phase to phase beyond Sol's own move
KEEP = 16
TRY = 200                         # the cheapest this many per phase are measured on the rig at most
FACE = ["CC0_Head_Only", "CC0_Eyes", "CC0_Eyebrows", fh.NAME, fh.SKIRT_NAME]
AVOID = ["Male_Peasant_Body", "Male_Peasant_Legs", "Byzantine_Quilted_Cuirass", "CC0_Head_Only", fh.NAME,
         fh.SKIRT_NAME, "Byzantine_Mail_Gorget", "Byzantine_Mail_Front_Slit_Liner", "Sentinel_Shield_Back",
         "Sentinel_Hip_Quiver", "Hip_Quiver_Strap", "Byzantine_Padded_Sleeve_R"]


def world_tree(names, keep=None):
    """One BVH (world space) over the named meshes; `keep`: {name: vertex mask} to take only some triangles."""
    cos, trs, off = [], [], 0
    for n in names:
        o = bpy.data.objects.get(n)
        if o is None:
            continue
        co, tr = ac.world_mesh(o)
        if keep and n in keep:
            tr = tr[keep[n][tr].all(axis=1)]
        cos.append(co)
        trs.append(tr + off)
        off += len(co)
    return BVHTree.FromPolygons(np.vstack(cos).tolist(), np.vstack(trs).tolist(), all_triangles=True)


def left_arm(rig):
    """The arms mesh's left-arm vertices (most weight on a bone of the left arm)."""
    o = bpy.data.objects["Male_Peasant_Arms"]
    names = {g.index: g.name for g in o.vertex_groups}
    chain = set(br.Pose(rig).subtree("upperarm_l"))
    return np.array([bool(v.groups) and names[max(v.groups, key=lambda g: g.weight).group] in chain
                     for v in o.data.vertices])


def main():
    t0 = time.time()
    assert sg.LOOK == "2", "set SENTINEL_LOOK=2"
    sg.RAISE["on"] = False                         # (from the lift alone, not an earlier run of this)
    sg.dress()                                     # (the lift of phases 2-9 and the held bows included)
    rig = bpy.data.objects[fh.RIG]
    bow = bpy.data.objects["Sentinel_Bow_Celebrate"]
    scene = bpy.context.scene
    act = bpy.data.actions["Sentinel_Celebrate"]
    ac.play(rig, act)
    ac.play(bow, bpy.data.actions["Sentinel_Bow_Celebrate_Path"])
    W = rig.matrix_world.copy()
    sock = sg.fist_socket()
    grip = br.load_grip()
    signs = br.hinge_signs(br.Pose(rig).fk({}))
    left = left_arm(rig)
    me = bow.data
    bow_co = np.array([tuple(v.co) for v in me.vertices])
    bow_tr = np.array([(p.vertices[0], p.vertices[i], p.vertices[i + 1]) for p in me.polygons
                       for i in range(1, len(p.vertices) - 1)])
    cands, sol = {}, {}
    for f in PHASES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        basis = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
        pose0 = br.Pose(rig).fk(basis)
        held_now = bow.matrix_world.copy()                             # on the fist (hold_bows)
        chest = pose0.m["spine_03"].to_3x3() @ pose0.rest["spine_03"].to_3x3().inverted()
        out_dir, fwd, up = chest @ Vector((1.0, 0.0, 0.0)), chest @ Vector((0.0, -1.0, 0.0)), Vector((0.0, 0.0, 1.0))
        wrist0 = pose0.head("hand_l")
        keep_wrist = pose0.m["lowerarm_l"].to_3x3().inverted() @ pose0.m["hand_l"].to_3x3()
        elbow0 = pose0.head("lowerarm_l") - pose0.head("upperarm_l")
        sol[f] = {"wrist_deg": round(br.wrist_bend(pose0, "l", grip["l"]["straight"]), 1)}
        rows = []
        for o, fw, u in MOVES:
            d = out_dir * o + fwd * fw + up * u
            wrist = wrist0 + d
            axis = (wrist - pose0.head("upperarm_l")).normalized()
            for sw in SWIVELS:
                pose = pose0.clone()
                pole = Matrix.Rotation(math.radians(sw), 3, axis) @ elbow0
                short, _bend = br.hinge_limb(pose, "upperarm_l", "lowerarm_l", wrist, pole, signs["upperarm_l"])
                if short * 1000 > REACH_MM:
                    continue
                rot = (pose.m["lowerarm_l"].to_3x3() @ keep_wrist).to_4x4()
                pose.set("hand_l", Matrix.Translation(pose.head("hand_l")) @ rot)
                rows.append({"cost": MOVE_COST * d.length * 100.0 + SWIVEL_COST * abs(sw), "move": [round(v, 4) for v in d],
                             "swivel": sw, "pose": pose,
                             "elbow": list(pose.head("lowerarm_l") - pose.head("upperarm_l"))})
        sol[f]["elbow"] = list(elbow0)
        rows.sort(key=lambda r: r["cost"])
        kept, tried = [], 0
        for r in rows[:TRY]:
            if len(kept) >= KEEP:
                break
            tried += 1
            for n, m in basis.items():
                rig.pose.bones[n].matrix_basis = m
            for n, m in r["pose"].basis(["upperarm_l", "lowerarm_l", "hand_l"]).items():
                rig.pose.bones[n].matrix_basis = m
            rig.animation_data.action = None
            bpy.context.view_layer.update()
            world = sg.on_fist(held_now, W @ rig.pose.bones["hand_l"].matrix @ sock)
            co = (np.c_[bow_co, np.ones(len(bow_co))] @ np.array(world).T)[:, :3]
            bow_hits = len(BVHTree.FromPolygons(co.tolist(), bow_tr.tolist(), all_triangles=True).overlap(world_tree(AVOID)))
            arm_hits = len(world_tree(["Male_Peasant_Arms", "Byzantine_Padded_Sleeve_L"],
                                      {"Male_Peasant_Arms": left}).overlap(world_tree(FACE)))
            body_hits = len(world_tree(["Male_Peasant_Body"]).overlap(world_tree([fh.SKIRT_NAME])))
            pb = rig.pose.bones
            wrist_deg = br.wrist_bend(br.Pose(rig).fk({p.name: p.matrix_basis.copy() for p in pb}), "l",
                                      grip["l"]["straight"])
            ac.play(rig, act)
            scene.frame_set(f)
            if tried == 1 and r["move"] == [0.0, 0.0, 0.0]:
                sol[f].update({"arm_pairs": arm_hits, "body_skirt_pairs": body_hits, "bow_pairs": bow_hits})
            if bow_hits or arm_hits:
                continue
            r.update({"body_skirt_pairs": body_hits, "wrist_deg": round(wrist_deg, 1),
                      "basis": {n: [list(row) for row in m]
                                for n, m in r["pose"].basis(["upperarm_l", "lowerarm_l", "hand_l"]).items()}})
            r["cost"] += BODY_COST * body_hits
            kept.append(r)
        cands[f] = kept
        print(f"## phase {f}: Sol's arm {sol[f]}; {tried} measured, {len(kept)} clear ({time.time() - t0:.0f} s)", flush=True)
        for r in kept[:3]:
            print(f"##   move {r['move']} swivel {r['swivel']} wrist {r['wrist_deg']} shoulder/skirt "
                  f"{r['body_skirt_pairs']} cost {r['cost']:.1f}", flush=True)
        assert kept, f"no clear arm for phase {f}"
    # the path: phase 8 as it is, then 9-12 with the least cost and the least change from phase to phase: of the
    # wrist's move, and of the elbow's place beyond Sol's own change (ELBOW_STEP per cm)
    steps = [8] + list(PHASES)
    scene.frame_set(8)
    bpy.context.view_layer.update()
    p8 = br.Pose(rig).fk({pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones})
    sol[8] = {"elbow": list(p8.head("lowerarm_l") - p8.head("upperarm_l"))}
    cands[8] = [{"cost": 0.0, "move": [0.0, 0.0, 0.0], "elbow": sol[8]["elbow"]}]
    best = {8: [(0.0, None)]}
    for a, b in zip(steps, steps[1:]):
        sol_step = (Vector(sol[b]["elbow"]) - Vector(sol[a]["elbow"])).length
        row = []
        for rb in cands[b]:
            pick = None
            for i, ra in enumerate(cands[a]):
                c = best[a][i][0] + rb["cost"] + STEP * (Vector(ra["move"]) - Vector(rb["move"])).length * 100.0
                c += ELBOW_STEP * max(0.0, (Vector(ra["elbow"]) - Vector(rb["elbow"])).length - sol_step) * 100.0
                if pick is None or c < pick[0]:
                    pick = (c, i)
            row.append(pick)
        best[b] = row
    end = int(np.argmin([c for c, _i in best[steps[-1]]]))
    chosen = {}
    for f in reversed(steps):
        chosen[f] = cands[f][end]
        end = best[f][end][1] if best[f][end][1] is not None else 0
    out = {"note": "sentinel_gear.lift_celebrate, look 2: per phase of Sentinel_Celebrate, the left arm's rotation keys "
                   "(upperarm_l, lowerarm_l, hand_l basis matrices) that keep the raised bow arm clear of his head, "
                   "helmet and skirt; made by celebrate_raise.py (these replace celebrate_lift.json's phase 9)",
           "phases": {}}
    for f in PHASES:
        c = chosen[f]
        out["phases"][str(f)] = {"move_m": c["move"], "swivel_deg": c["swivel"], "wrist_deg": c["wrist_deg"],
                                 "shoulder_skirt_pairs": c["body_skirt_pairs"], "basis": c["basis"], "sol": sol[f]}
        print(f"## chosen phase {f}: move {c['move']} m, swivel {c['swivel']}, wrist {c['wrist_deg']} deg "
              f"(Sol's {sol[f]['wrist_deg']}), shoulder/skirt {c['body_skirt_pairs']}", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("## wrote", OUT)


main()
