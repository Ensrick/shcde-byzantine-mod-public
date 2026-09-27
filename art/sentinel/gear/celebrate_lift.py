"""The celebrate's lift, re-pathed so the recurve bow clears his body (the lead, 2026-09-27: "Re-path the bow during
the lift so it clears the torso").

Sol's celebrate raises the bow hand from the guard to over his head in phases 3-8. Held in the B3 fist
(sentinel_gear.hold_bows), the 1.20 m bow's line runs up and back across his body there: through his torso in
phases 4-5 (1,430 triangle pairs at phase 5) and through the shield on his back in 6-7 (1,617 at phase 6). A bow
in a fist lies along the fist, so the fix turns the hand at the wrist (the fist and the bow together) and moves it
out a little, the arm re-solved to reach it (br_common.hinge_limb), the hand's turn kept.

This script searches that: per phase, every lean of the bow round its own axis (12 directions, 0-80 deg) and every
move of the hand (outward, forward, up and their mixes, 0-12 cm) that the arm reaches, keeping those that clear
his torso, legs, head, the gear on his back and his right arm; then the path through the phases with the least
turning and moving and the smoothest change from phase to phase (dynamic programming). It writes
art/sentinel/gear/data/celebrate_lift.json, which sentinel_gear.lift_celebrate() applies at render time.

  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend \
       -Script art/sentinel/gear/celebrate_lift.py -Tag celebrate_lift
"""

import json
import math
import sys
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
import br_common as br  # noqa: E402
import anim_cookbook as ac  # noqa: E402

OUT = HERE / "data" / "celebrate_lift.json"
PHASES = (2, 3, 4, 5, 6, 7, 8, 9)       # the lift (3-8) and a phase either side to ease in and out
STEP = 3.0                              # the path's cost per cm the hand's move changes between phases
AVOID = ["Male_Peasant_Body", "Male_Peasant_Legs", "Byzantine_Quilted_Cuirass", "CC0_Head_Only", "Byzantine_Fitted_Helmet",
         "Byzantine_Mail_Gorget", "Byzantine_Mail_Front_Slit_Liner", "Sentinel_Shield_Back", "Sentinel_Hip_Quiver",
         "Byzantine_Padded_Sleeve_R", "Male_Peasant_Arms"]
MOVES = [(0, 0, 0)] + [tuple(v) for v in ((1, 0, 0), (0, -1, 0), (0, 0, 1), (1, -1, 0), (1, 0, 1), (0, -1, 1), (1, -1, 1))]
REACH_MM = 3.0                     # the arm may fall this short of a moved hand
WRIST_MAX = 35.0                   # deg of the hand's swing from the grip file's straight wrist
VERIFY = 150                       # the cheapest candidates of a phase measured again on the posed rig


def rig_objects():
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    return rig, bpy.data.objects["Sentinel_Bow_Celebrate"]


_RIGHT = {}


def right_arm(obj):
    """The arms mesh's right-arm vertices (most weight on a right-side bone): the left one moves with the bow."""
    if obj.name not in _RIGHT:
        names = {g.index: g.name for g in obj.vertex_groups}
        side = np.zeros(len(obj.data.vertices), dtype=bool)
        for v in obj.data.vertices:
            if v.groups:
                g = max(v.groups, key=lambda g: g.weight)
                side[v.index] = names[g.group].endswith("_r")
        _RIGHT[obj.name] = side
    return _RIGHT[obj.name]


def avoid_trees(W):
    out = {}
    for name in AVOID:
        o = bpy.data.objects.get(name)
        if o is None:
            continue
        co, tr = ac.world_mesh(o)
        if name == "Male_Peasant_Arms":
            tr = tr[right_arm(o)[tr].all(axis=1)]
        out[name] = BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True)
    return out


def main():
    rig, bow = rig_objects()
    sg.dress(lift=False)                            # the kit on, then Sol's bow path back: the bow is placed below
    sg.unhold_bows()                                # exactly as hold_bows places it (on_fist from Sol's path)
    scene = bpy.context.scene
    sock = sg.fist_socket()
    ac.play(rig, bpy.data.actions["Sentinel_Celebrate"])
    ac.play(bow, bpy.data.actions["Sentinel_Bow_Celebrate_Path"])
    W = rig.matrix_world.copy()
    me = bow.data
    co_local = np.array([tuple(v.co) for v in me.vertices])
    tris = np.array([(p.vertices[0], p.vertices[i], p.vertices[i + 1]) for p in me.polygons
                     for i in range(1, len(p.vertices) - 1)])
    grip = br.load_grip()
    signs = br.hinge_signs(br.Pose(rig).fk({}))

    def crossings(world, trees):
        co = (np.c_[co_local, np.ones(len(co_local))] @ np.array(world).T)[:, :3]
        tree = BVHTree.FromPolygons(co.tolist(), tris.tolist(), all_triangles=True)
        return sum(len(tree.overlap(t)) for t in trees.values())

    cands = {}
    sol = {}
    for f in PHASES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        trees = avoid_trees(W)
        basis = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
        pose0 = br.Pose(rig).fk(basis)
        hand = pose0.m["hand_l"].copy()                 # armature space
        wrist = hand.translation.copy()
        before = bow.matrix_world.copy()                # Sol's path
        held = sg.on_fist(before, W @ hand @ sock)      # the bow on the fist (hold_bows)
        axis_a = (W.inverted().to_3x3() @ (held.to_3x3() @ Vector((0.0, 0.0, 1.0)))).normalized()
        e1 = axis_a.orthogonal().normalized()
        e2 = axis_a.cross(e1)
        sol[f] = {"crossings": crossings(held, trees), "axis": list(axis_a),
                  "wrist_deg": round(br.wrist_bend(pose0, "l", grip["l"]["straight"]), 1)}
        rows = []
        for k in range(12):
            lean_to = e1 * math.cos(math.radians(30 * k)) + e2 * math.sin(math.radians(30 * k))
            hinge = axis_a.cross(lean_to).normalized()
            for deg in range(0, 90, 10):
                if deg == 0 and k:
                    continue
                turn = Matrix.Translation(wrist) @ Matrix.Rotation(math.radians(deg), 4, hinge) @ Matrix.Translation(-wrist)
                for mv in MOVES:
                    for cm in ((0,) if mv == (0, 0, 0) else (4, 8, 12)):
                        d = Vector(mv).normalized() * (cm / 100.0) if cm else Vector()
                        new_hand = Matrix.Translation(d) @ turn @ hand
                        pose = pose0.clone()
                        if cm:                          # (a lean alone turns the hand at the wrist, the arm kept)
                            elbow = pose.head("lowerarm_l") - pose.head("upperarm_l")
                            short, _bend = br.hinge_limb(pose, "upperarm_l", "lowerarm_l", new_hand.translation, elbow,
                                                         signs["upperarm_l"])
                            if short * 1000 > REACH_MM:
                                continue
                        pose.set("hand_l", new_hand)
                        bend = br.wrist_bend(pose, "l", grip["l"]["straight"])
                        if bend > max(WRIST_MAX, sol[f]["wrist_deg"]):
                            continue
                        world = sg.on_fist(before, W @ new_hand @ sock)
                        if crossings(world, trees):
                            continue
                        axis_b = (new_hand.to_3x3() @ hand.to_3x3().inverted() @ axis_a).normalized()
                        rows.append({"lean_deg": deg, "lean_to": [round(v, 4) for v in lean_to], "move_cm": cm,
                                     "move_dir": list(mv), "offset_m": list(d), "axis": list(axis_b),
                                     "wrist_deg": round(bend, 1),
                                     "basis": {n: [list(r) for r in m] for n, m in
                                               pose.basis(["upperarm_l", "lowerarm_l", "hand_l"]).items()}})
        # the meshes the arm deforms (the body's shoulder, the sleeve) were measured on Sol's arm above: each
        # candidate is measured again on the rig posed with it, and only those still clear are kept
        rig.animation_data.action = None
        kept = []
        for r in sorted(rows, key=lambda r: r["lean_deg"] + 2.0 * r["move_cm"])[:VERIFY]:
            for n, m in basis.items():
                rig.pose.bones[n].matrix_basis = m
            for n, m in r["basis"].items():
                rig.pose.bones[n].matrix_basis = Matrix(m)
            bpy.context.view_layer.update()
            fist = W @ rig.pose.bones["hand_l"].matrix @ sock
            if not crossings(sg.on_fist(before, fist), avoid_trees(W)):
                kept.append(r)
        ac.play(rig, bpy.data.actions["Sentinel_Celebrate"])
        cands[f] = kept
        print(f"## phase {f}: Sol's hold crosses {sol[f]['crossings']} pairs, wrist {sol[f]['wrist_deg']} deg; "
              f"{len(rows)} clear candidates on Sol's arm, {len(kept)} still clear posed", flush=True)
    # the path: the least lean, move and extra wrist bend per phase, and the least change of the bow's line and the
    # hand's move from one phase to the next beyond Sol's own change, from Sol's phase 2 and back to his phase 9
    # (anchors: no lean, no move)
    for f in (PHASES[0] - 1, PHASES[-1] + 1):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        held = sg.on_fist(bow.matrix_world.copy(), W @ rig.pose.bones["hand_l"].matrix @ sock)
        axis_a = (W.inverted().to_3x3() @ (held.to_3x3() @ Vector((0.0, 0.0, 1.0)))).normalized()
        sol[f] = {"axis": list(axis_a)}
        cands[f] = [{"lean_deg": 0, "move_cm": 0, "offset_m": [0.0, 0.0, 0.0], "axis": list(axis_a), "wrist_deg": 0.0}]
    steps = (PHASES[0] - 1,) + PHASES + (PHASES[-1] + 1,)
    cost = {f: [r["lean_deg"] + 2.0 * r["move_cm"] + 0.5 * max(0.0, r["wrist_deg"] - sol[f].get("wrist_deg", 0.0))
                for r in cands[f]] for f in steps}
    best = {steps[0]: [(c, None) for c in cost[steps[0]]]}
    for a, b in zip(steps, steps[1:]):
        sol_turn = math.degrees(Vector(sol[a]["axis"]).angle(Vector(sol[b]["axis"])))
        row = []
        for j, rb in enumerate(cands[b]):
            pick = None
            for i, ra in enumerate(cands[a]):
                turn = math.degrees(Vector(ra["axis"]).angle(Vector(rb["axis"])))
                step = (Vector(ra["offset_m"]) - Vector(rb["offset_m"])).length * 100.0
                c = best[a][i][0] + cost[b][j] + 2.0 * max(0.0, turn - sol_turn - 10.0) + STEP * step
                if pick is None or c < pick[0]:
                    pick = (c, i)
            row.append(pick)
        best[b] = row
    end = 0                                           # (the anchor at phase 9)
    chosen = {}
    for f in reversed(steps):
        chosen[f] = cands[f][end]
        end = best[f][end][1]
    out = {"note": "sentinel_gear.lift_celebrate: per phase of Sentinel_Celebrate, the left arm's new rotation keys "
                   "(upperarm_l, lowerarm_l, hand_l basis matrices) and what they do; made by celebrate_lift.py",
           "phases": {}}
    for f in PHASES:
        c = chosen[f]
        out["phases"][str(f)] = {k: c[k] for k in ("lean_deg", "lean_to", "move_cm", "move_dir", "wrist_deg", "basis")}
        out["phases"][str(f)]["sol"] = {"crossings": sol[f]["crossings"], "wrist_deg": sol[f]["wrist_deg"]}
        print(f"## chosen phase {f}: lean {c['lean_deg']} deg, move {c['move_cm']} cm {c['move_dir']}, wrist "
              f"{c['wrist_deg']} deg (Sol's {sol[f]['wrist_deg']})", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("## wrote", OUT)


main()
