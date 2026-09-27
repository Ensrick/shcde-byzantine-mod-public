"""The celebrate as the renders pose it (sentinel_gear.dress), phase by phase: the held bow's crossings with every
body mesh and the gear on his back (triangle pairs; the arms' triangles within 7 cm of the grip are the fist on it
and are left out), the left arm's crossings with his torso, and the left wrist's bend from the grip file's straight
wrist. "nolift" measures it on Sol's arm (sentinel_gear.dress(lift=False)). Read only.

  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend \
       -Script art/sentinel/gear/celebrate_check.py -Tag celebrate_check [-ScriptArgs nolift]
"""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ART / "border_rider"))
sys.path.insert(0, str(ART / "tools"))
import sentinel_gear as sg  # noqa: E402
import br_common as br  # noqa: E402
import anim_cookbook as ac  # noqa: E402

BODY = ["Male_Peasant_Body", "Male_Peasant_Arms", "Male_Peasant_Legs", "Byzantine_Quilted_Cuirass",
        "Byzantine_Padded_Sleeve_L", "Byzantine_Padded_Sleeve_R", "CC0_Head_Only", "Byzantine_Fitted_Helmet",
        "Byzantine_Mail_Gorget", "Byzantine_Mail_Front_Slit_Liner", "Sentinel_Shield_Back", "Sentinel_Hip_Quiver"]
TORSO = ["Male_Peasant_Body", "Byzantine_Quilted_Cuirass", "Male_Peasant_Legs", "Sentinel_Shield_Back",
         "Sentinel_Hip_Quiver"]
FIST = 0.07


def tree(obj, keep=None):
    co, tr = ac.world_mesh(obj)
    if keep is not None:
        tr = tr[keep(co)[tr].all(axis=1)]
    return BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True), co, tr


def main():
    lift = "nolift" not in sys.argv
    sg.dress(lift=lift)
    scene = bpy.context.scene
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    bow = bpy.data.objects["Sentinel_Bow_Celebrate"]
    ac.play(rig, bpy.data.actions["Sentinel_Celebrate"])
    ac.play(bow, bpy.data.actions["Sentinel_Bow_Celebrate_Path"])
    W = rig.matrix_world
    grip = br.load_grip()
    rows = {}
    for f in range(1, 13):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        btree, bco, btr = tree(bow)
        g = np.array(bow.matrix_world @ sg.GRIP_CENTRE)
        near = np.linalg.norm(bco[btr].mean(axis=1) - g, axis=1) <= FIST
        cross = {}
        for name in BODY:
            o = bpy.data.objects.get(name)
            if o is None:
                continue
            t, _co, _tr = tree(o)
            pairs = [(i, j) for i, j in btree.overlap(t) if not (name == "Male_Peasant_Arms" and near[i])]
            if pairs:
                cross[name] = len(pairs)
        # the left arm (the vertices on the figure's left, +X in the rig) against his torso and back gear
        inv = np.array(W.inverted())
        arm, _aco, _atr = tree(bpy.data.objects["Male_Peasant_Arms"],
                               keep=lambda co: (np.c_[co, np.ones(len(co))] @ inv.T)[:, 0] > 0.12)
        arm_cross = {}
        for name in TORSO:
            o = bpy.data.objects.get(name)
            if o is None:
                continue
            t, _co, _tr = tree(o)
            n = len(arm.overlap(t))
            if n:
                arm_cross[name] = n
        pose = br.Pose(rig).fk({pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones})
        rows[f] = {"bow": cross, "left_arm": arm_cross,
                   "wrist_deg": round(br.wrist_bend(pose, "l", grip["l"]["straight"]), 1)}
        print(f"## phase {f}: bow {sum(cross.values())} {cross}; left arm {arm_cross}; wrist {rows[f]['wrist_deg']} deg",
              flush=True)
    out = HERE.parent / "_work" / f"celebrate_check_{'lift' if lift else 'nolift'}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print("## stripped", sg.undress())


main()
