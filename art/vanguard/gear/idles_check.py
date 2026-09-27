"""The weapon in the right hand in the idles (idles.py, look 2) checked against everything else he shows: his body and
clothes, the helmet, the shield, the spares and the belt scabbard; and his right wrist. For each phase, the weapon's
surface clearance (mm): the distance from its axis, every centimetre along it, to the nearest surface of each mesh,
less its half-thickness (the javelin's shaft 13 mm, the Magpie's blade 20 mm); the fist's own 9 cm either side of the
grip left out. Below 0 the weapon touches or passes through that mesh. The wrist: its bend off the power grip's
straight wrist (b2_common.wrist_bend; the grip's standard is 8 degrees). Writes gear/idles_check.json.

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
FIST = 0.09                            # m either side of the grip's centre: the fist's own contact
# (action, its javelin path or None, phases, kit): the javelin kit's idle (loop A, the guard, 1-16; loop B, 17-32) as
# install_guard() writes it and its spin; the sword kit's loop B and its clips
ACTIONS = (("Vanguard_Idle_Javelin", "Vanguard_Idle_Javelin_Javelin_Path", 32, 3),
           ("Vanguard_Idle_Javelin_Spin", "Vanguard_Idle_Javelin_Spin_Javelin_Path", 16, 3),
           ("Vanguard_Idle_Sword_Relaxed", None, 16, 0),
           ("Vanguard_Idle_Sword_Glance", None, 32, 0),
           ("Vanguard_Idle_Sword_Swing", None, 32, 0))


def weapon_axis(obj, grip):
    """Points every cm along the weapon's own Z over its mesh's length, the fist's span about `grip` left out."""
    zs = [v.co.z for v in obj.data.vertices]
    m = obj.matrix_world
    pts = [m @ Vector((0.0, 0.0, z / 100.0)) for z in range(int(min(zs) * 100), int(max(zs) * 100) + 1)]
    return [p for p in pts if (p - grip).length > FIST]


def main():
    assert vanguard_gear.LOOK == "2", "run with VANGUARD_LOOK=2"
    scene = bpy.context.scene
    vanguard_gear.install("sample")
    import b2_common as b2
    import idles
    import kits
    idles.build()
    report = {"fist_mm": FIST * 1000, "holds": idles.HOLDS,
              "spin": {"cone_deg": idles.SPIN_CONE, "reach_m": idles.SPIN_REACH}, "actions": {}}
    for name, path, phases, kit in ACTIONS:
        c.ac.play(c.RIG, bpy.data.actions[name])
        weapon, radius = (c.JAVELIN, 0.013) if path else (c.SWORD, 0.020)
        if path:
            c.ac.play(c.JAVELIN, bpy.data.actions[path])
        kits.show(kit)
        skip = {c.JAVELIN.name, c.SWORD.name, "Ground"}
        rows = {}
        for phase in range(1, phases + 1):
            scene.frame_set(phase)
            grip = c.sockets.body_socket_world(c.RIG, "hand_r", c.PALM).translation
            axis = weapon_axis(weapon, grip)
            worst = (1.0, None, None)
            for o in scene.objects:
                if (o.type != "MESH" or o.hide_render or o.name in skip
                        or o.name.startswith(("Vanguard_Death", "SM_", "Vanguard_Kite_Shield_Melee"))):
                    continue
                co, tr = gk.world_mesh(o)
                tree = BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True)
                for p in axis:
                    hit = tree.find_nearest(p, 0.1)
                    if hit[0] is not None and hit[3] - radius < worst[0]:
                        worst = (hit[3] - radius, o.name, round(p.z, 2))
            rows[phase] = {"clearance_mm": round(worst[0] * 1000, 1), "nearest": worst[1], "at_z_m": worst[2],
                           "wrist_deg": round(b2.wrist_bend(idles._ctx(), "r"), 1)}
        low = min(rows.values(), key=lambda r: r["clearance_mm"])
        report["actions"][name] = {"least_clearance_mm": low["clearance_mm"], "nearest": low["nearest"],
                                   "wrist_deg_most": max(r["wrist_deg"] for r in rows.values()), "phases": rows}
        print(f"## {name}: least {low['clearance_mm']} mm ({low['nearest']} at z {low['at_z_m']}); wrist up to "
              f"{report['actions'][name]['wrist_deg_most']} deg")
    OUT.write_text(json.dumps(report, indent=1), encoding="utf-8")


main()
