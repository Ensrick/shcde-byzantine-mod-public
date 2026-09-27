"""Where the hip quiver (hip_quiver.py) can hang: what his right arm, legs and coat reach round the right hip, in the
pelvis bone's frame (the rig's rest pose axes: -Y forward, +X his left), over every frame of the walk, run, idle,
rest and celebrate (with its lift), and separately the melee; then every placement of the slim case (hip_quiver.CASE;
the fletchings 0.14 m above the mouth, 35 mm round) over a grid of mouths, forward and inward leans, with its
clearance. Prints the placements clear of the core states by 8 mm or more, the most forward mouths first, and each
one's clearance in the melee. Read only.

  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend \
       -Script art/sentinel/gear/quiver_place.py -Tag quiver_place

Found (2026-09-27): 1,155 of 5,880 placements clear the core states by 8 mm; the melee's axe arm, drawn back at
phase 3, sweeps past the hip, and only placements with the mouth behind the hip's middle and the case leaning 45 deg
come near clearing it (6 mm at best), which is Sol's back-quiver look again. PLACE (mouth (-0.26, -0.09, 1.05), 35 deg
forward, 10 deg in) keeps 30 mm from the core states, the case at his side outside the thigh; the melee comes 52 mm
into it.
"""

import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ART / "tools"))
import sentinel_gear as sg  # noqa: E402
import anim_cookbook as ac  # noqa: E402
import hip_quiver as hq  # noqa: E402

MESHES = ["Male_Peasant_Arms", "Male_Peasant_Legs", "Male_Peasant_Body", "Byzantine_Quilted_Cuirass",
          "Byzantine_Padded_Sleeve_R", "Male_Peasant_Feet"]
ACTIONS = [("walk", "Sentinel_Walk", range(1, 33)), ("run", "Sentinel_Run", range(1, 33)),
           ("idle", "Sentinel_Idle_Shared", range(1, 17)), ("rest", "Sentinel_Standing_Rest", range(1, 16)),
           ("celebrate", "Sentinel_Celebrate", range(1, 13)), ("melee", "Sentinel_Melee", range(1, 13))]
FLETCH = (0.14, 0.035)                 # the fletchings above the mouth: length, radius


def cloud():
    """The points (rest pose armature space) his right arm, legs and coat reach round the right hip, per action."""
    scene = bpy.context.scene
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    rest_pelvis = rig.data.bones["pelvis"].matrix_local.copy()
    out = {}
    for label, action, frames in ACTIONS:
        ac.play(rig, bpy.data.actions[action])
        pts = []
        for f in frames:
            scene.frame_set(f)
            bpy.context.view_layer.update()
            to_rest = np.array(rest_pelvis @ (rig.matrix_world @ rig.pose.bones["pelvis"].matrix).inverted())
            for name in MESHES:
                o = bpy.data.objects.get(name)
                if o is None:
                    continue
                co, _ = ac.world_mesh(o)
                p = (np.c_[co, np.ones(len(co))] @ to_rest.T)[:, :3]
                pts.append(p[(p[:, 0] < 0.0) & (np.abs(p[:, 2] - 0.85) < 0.5)])
        out[label] = np.vstack(pts)
    return out


def tree(pts):
    cells = np.round(pts / 0.005).astype(np.int32)                  # one point per 5 mm cell
    _, keep = np.unique(cells, axis=0, return_index=True)
    t = KDTree(len(keep))
    for i, p in enumerate(pts[keep]):
        t.insert(p.tolist(), i)
    t.balance()
    return t


def clearance(kd, mouth, axis):
    worst = 9.0
    for s in np.arange(0.0, hq.CASE["length"] + 1e-6, 0.01):
        worst = min(worst, kd.find(mouth - axis * s)[2] - hq.CASE["radius"])
    for s in np.arange(0.0, FLETCH[0] + 1e-6, 0.01):
        worst = min(worst, kd.find(mouth + axis * s)[2] - FLETCH[1])
    return worst


def main():
    sg.dress(lift=True)
    pts = cloud()
    core = tree(np.vstack([p for k, p in pts.items() if k != "melee"]))
    melee = tree(pts["melee"])
    rows = []
    for mx in (-0.20, -0.22, -0.24, -0.26, -0.28, -0.30):
        for my in (-0.15, -0.12, -0.09, -0.06, -0.03, 0.0, 0.03):
            for mz in (0.90, 0.95, 1.00, 1.05):
                for fwd in (10, 20, 25, 30, 35, 40, 45):
                    for inward in (-10, -5, 0, 5, 10):
                        f, i = math.radians(fwd), math.radians(inward)
                        axis = Vector((math.sin(i), -math.sin(f), math.cos(f) * math.cos(i))).normalized()
                        mouth = Vector((mx, my, mz))
                        rows.append((clearance(core, mouth, axis), clearance(melee, mouth, axis), mx, my, mz, fwd, inward))
    ok = sorted((r for r in rows if r[0] >= 0.008), key=lambda r: (r[3], -r[5], -r[2]))
    m = max(rows, key=lambda r: r[1])
    print(f"## {len(rows)} placements, {len(ok)} clear of the core states by 8 mm; the melee's best: "
          f"{m[1] * 1000:.0f} mm at mouth ({m[2]}, {m[3]}, {m[4]}), forward {m[5]}, in {m[6]} (core {m[0] * 1000:.0f} mm)")
    for r in ok[:30]:
        print(f"##   core {r[0] * 1000:.0f} mm, melee {r[1] * 1000:.0f} mm: mouth ({r[2]}, {r[3]}, {r[4]}), "
              f"forward {r[5]}, in {r[6]}")
    pm = hq.PLACE
    a = hq.axis()
    print(f"## PLACE {pm}: core {clearance(core, Vector(pm['mouth']), a) * 1000:.0f} mm, "
          f"melee {clearance(melee, Vector(pm['mouth']), a) * 1000:.0f} mm")


main()
