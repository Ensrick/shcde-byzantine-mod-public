"""The rebuilt throw (kits.throw_action, kits.throw_path) checked: it starts and ends on the idle's ready hold,
keeps Sol's phases 13-23, moves smoothly, holds the javelin in the right fist from phase 1 to the release, and
the javelin and the right arm stay clear of the body, the shield and the spares. Writes gear/throw_check.json (look
1; VANGUARD_LOOK=2: gear/throw_check_look2.json, the throw rebuilt from look 2's guard).

  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/throw_check.py
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import core_common as c  # noqa: E402
import gear_kit as gk  # noqa: E402
import vanguard_gear  # noqa: E402

OUT = HERE / ("throw_check.json" if vanguard_gear.LOOK == "1" else f"throw_check_look{vanguard_gear.LOOK}.json")


def pose_diff(a, b):
    """Largest bone rotation difference (deg) between two captured poses."""
    return round(max(math.degrees(a[n][0].rotation_difference(b[n][0]).angle) for n in a), 2)


def tree(objs):
    cos, trs, base = [], [], 0
    for o in objs:
        co, tr = gk.world_mesh(o)
        cos.append(co)
        trs.append(tr + base)
        base += len(co)
    return BVHTree.FromPolygons(np.vstack(cos).tolist(), np.vstack(trs).tolist(), all_triangles=True)


def main():
    scene = bpy.context.scene
    vanguard_gear.install("sample")
    import kits
    ctx = kits._ctx()
    new = c.b1.sample(ctx, bpy.data.actions[kits.THROW], range(1, 33))
    sol = c.b1.sample(ctx, kits._sol(kits.THROW), range(1, 33))
    ready = c.b1.sample(ctx, bpy.data.actions[kits.READY[0]], [kits.READY[1]])[0]
    steps_new = [pose_diff(new[i], new[(i + 1) % 32]) for i in range(32)]
    steps_sol = [pose_diff(sol[i], sol[(i + 1) % 32]) for i in range(32)]
    right_arm = set(c.b1.ARMS["r"])
    report = {"ready_hold": list(kits.READY),
              "phase1_vs_ready_deg": pose_diff(new[0], ready), "phase32_vs_ready_deg": pose_diff(new[31], ready),
              "sol_phase1_vs_ready_deg": pose_diff(sol[0], ready),
              "phases_13_23_vs_sol_deg": max(pose_diff(new[i], sol[i]) for i in range(12, 23)),
              "phases_13_23_vs_sol_but_the_right_arm_deg": max(
                  pose_diff({n: v for n, v in new[i].items() if n not in right_arm},
                            {n: v for n, v in sol[i].items() if n not in right_arm}) for i in range(12, 23)),
              "aim_solve": {str(k): v for k, v in (kits._STATE.get("aim") or {}).items()},
              "largest_step_deg": {"rebuilt": max(steps_new), "sol": max(steps_sol)},
              "step_per_phase_deg": {"rebuilt": steps_new, "sol": steps_sol}}
    # the javelin in the right fist, then Sol's flight
    c.ac.play(c.RIG, bpy.data.actions[kits.THROW])
    c.ac.play(c.JAVELIN, bpy.data.actions[kits.THROW_PATH])
    kits.spares(3)
    fist, touches = {}, {}
    arms = bpy.data.objects["Male_Peasant_Arms"]
    skip = {c.JAVELIN.name, arms.name, c.SWORD.name, "Ground", *(s.name for s in c.SPARES)}
    body = [o for o in scene.objects if o.type == "MESH" and not o.hide_render and o.name not in skip
            and not o.name.startswith(("Vanguard_Death", "SM_", "Vanguard_Kite_Shield_Melee"))]
    for phase in range(1, 33):
        scene.frame_set(phase)
        palm = c.sockets.body_socket_world(c.RIG, "hand_r", c.PALM)
        fist[phase] = round((c.JAVELIN.matrix_world.translation - palm.translation).length * 1000, 1)
        if phase < kits.RELEASE_PHASE:
            jav = tree([c.JAVELIN])
            hits = {}
            for o in body + [s for s in c.SPARES if not s.hide_render]:
                n = len(jav.overlap(tree([o])))
                if n:
                    hits[o.name] = n
            if hits:
                touches[phase] = hits
    report["javelin_off_the_fist_mm"] = {"to_the_release": max(fist[p] for p in range(1, kits.RELEASE_PHASE)),
                                         "per_phase": fist}
    report["javelin_touches_before_release"] = touches
    # the shaft's clearance before the release: its axis every cm from the butt to the point, the fist's 9 cm
    # either side of the grip left out, to every mesh he shows (his arms too), less the shaft's 13 mm radius
    clear = {}
    for phase in range(1, kits.RELEASE_PHASE):
        scene.frame_set(phase)
        m = c.JAVELIN.matrix_world
        axis = [m @ Vector((0.0, 0.0, z / 100.0)) for z in range(-76, 96) if abs(z) > 9]
        worst = (1.0, None)
        for o in body + [arms] + [s for s in c.SPARES if not s.hide_render]:
            co, tr = gk.world_mesh(o)
            bvh = BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True)
            for p in axis:
                hit = bvh.find_nearest(p, 0.1)
                if hit[0] is not None and hit[3] - 0.013 < worst[0]:
                    worst = (hit[3] - 0.013, o.name)
        clear[phase] = {"mm": round(worst[0] * 1000, 1), "nearest": worst[1]}
    report["javelin_clearance_before_release"] = {"least_mm": min(v["mm"] for v in clear.values()), "per_phase": clear}
    # where the point (+Z) aims: degrees off his forward (-Y), on this throw's path and on Sol's own
    forward = Vector((0.0, -1.0, 0.0))
    aims = {}
    for tag, path in (("rebuilt", kits.THROW_PATH), ("sol", kits.THROW_PATH + "_Sol")):
        c.ac.play(c.RIG, bpy.data.actions[kits.THROW if tag == "rebuilt" else kits.THROW + "_Sol"])
        c.ac.play(c.JAVELIN, bpy.data.actions[path])
        aims[tag] = {}
        for phase in range(1, 33):
            scene.frame_set(phase)
            point = c.JAVELIN.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))
            aims[tag][phase] = round(math.degrees(point.angle(forward)), 1)
            if tag == "rebuilt":
                aims.setdefault("rebuilt_off_aim", {})[phase] = round(math.degrees(point.angle(kits.AIM)), 1)
    report["point_off_forward_deg"] = aims
    OUT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## throw", json.dumps({k: v for k, v in report.items()
                                  if k not in ("step_per_phase_deg", "point_off_forward_deg", "aim_solve",
                                               "javelin_clearance_before_release")}))
    print("## clearance", json.dumps(report["javelin_clearance_before_release"]))
    print("## aim solve", json.dumps(report["aim_solve"]))
    print("## point off forward", json.dumps(report["point_off_forward_deg"]))


main()
