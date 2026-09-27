"""The ready javelin in the javelin kit's idles (idles.py, look 2) checked against everything else he shows: his body
and clothes, the helmet, the shield, the spares and the belt scabbard. For each phase, the shaft's surface clearance
(mm): the distance from its axis, every centimetre from the butt to the point, to the nearest surface of each mesh,
less the shaft's radius (13 mm); the fist's own 9 cm either side of the grip left out. Below 0 the shaft touches or
passes through that mesh. Writes gear/idles_check.json.

  set VANGUARD_LOOK=2
  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/idles_check.py
"""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import core_common as c  # noqa: E402
import gear_kit as gk  # noqa: E402
import vanguard_gear  # noqa: E402

OUT = HERE / "idles_check.json"
RADIUS = 0.013                         # m: the shaft (25.7 mm across at the butt, 21 mm under the socket)
FIST = 0.09                            # m either side of the grip's centre: the fist's own contact
# (action, its javelin path): the idle (loop A, the guard, 1-16; loop B, 17-32) as install_guard() writes it, and the
# spin clip
ACTIONS = (("Vanguard_Idle_Javelin", "Vanguard_Idle_Javelin_Javelin_Path", 32),
           ("Vanguard_Idle_Javelin_Spin", "Vanguard_Idle_Javelin_Spin_Javelin_Path", 16))


def main():
    assert vanguard_gear.LOOK == "2", "run with VANGUARD_LOOK=2"
    scene = bpy.context.scene
    vanguard_gear.install("sample")
    import idles
    import kits
    idles.build()
    kits.show(3)
    skip = {c.JAVELIN.name, c.SWORD.name, "Ground"}
    report = {"radius_mm": RADIUS * 1000, "fist_mm": FIST * 1000, "hold": idles.HOLDS["javelin"],
              "spin": {"cone_deg": idles.SPIN_CONE, "reach_m": idles.SPIN_REACH}, "actions": {}}
    for name, path, phases in ACTIONS:
        c.ac.play(c.RIG, bpy.data.actions[name])
        c.ac.play(c.JAVELIN, bpy.data.actions[path])
        rows = {}
        for phase in range(1, phases + 1):
            scene.frame_set(phase)
            m = c.JAVELIN.matrix_world
            axis = [m @ Vector((0.0, 0.0, z / 100.0)) for z in range(-76, 96) if abs(z) > FIST * 100]
            worst = (1.0, None, None)
            for o in scene.objects:
                if (o.type != "MESH" or o.hide_render or o.name in skip
                        or o.name.startswith(("Vanguard_Death", "SM_", "Vanguard_Kite_Shield_Melee"))):
                    continue
                co, tr = gk.world_mesh(o)
                tree = BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True)
                for p in axis:
                    hit = tree.find_nearest(p, 0.1)
                    if hit[0] is not None and hit[3] - RADIUS < worst[0]:
                        worst = (hit[3] - RADIUS, o.name, round(p.z, 2))
            rows[phase] = {"clearance_mm": round(worst[0] * 1000, 1), "nearest": worst[1], "at_z_m": worst[2]}
        low = min(rows.values(), key=lambda r: r["clearance_mm"])
        report["actions"][name] = {"least_clearance_mm": low["clearance_mm"], "nearest": low["nearest"],
                                   "phases": rows}
        print(f"## {name}: least {low['clearance_mm']} mm ({low['nearest']} at z {low['at_z_m']})")
    OUT.write_text(json.dumps(report, indent=1), encoding="utf-8")


main()
