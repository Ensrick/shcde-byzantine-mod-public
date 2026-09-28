"""The sword attacks (melee.py, look 2) checked: in every phase of the thrust (1-16) and the swing (17-32), the sword
against everything else he shows (his body and clothes, the helmet, the melee shield, the belt scabbard), the melee
shield against his body (his legs, feet, body and clothes, the helmet, the belt scabbard, the sword arm's sleeve; not
the shield arm that holds it), the sword arm's sleeve against his torso and the helmet (its seam with the coat at the
shoulder left out; the guard itself presses it into the coat's side, so only the helmet is summed up), his right
wrist, and the largest turn of any bone from each phase to the next.

The sword's clearance (mm): the distance from its axis, every centimetre along it, to the nearest surface of each
mesh, less the blade's half-width (20 mm); the fist's own 9 cm either side of the grip left out. Below 0 it touches or
passes through that mesh. The shield: the triangle pairs of its mesh that cross each mesh (0 is clear). The wrist:
its bend off the power grip's straight wrist (b2_common.wrist_bend; the grip's standard is 8 degrees). Writes
gear/melee_check.json, or with "now" (Sol's attacks: melee.py's taken back out after vanguard_gear.install)
gear/melee_check_now.json.

  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/melee_check.py [-- now]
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

FIST, BLADE = 0.09, 0.020              # m: the fist's own span either side of the grip; the blade's half-width
HOLDING = ("Male_Peasant_Arms", "Byzantine_Padded_Sleeve_L")     # the shield arm (the arms mesh: both hands)
SLEEVE, HELMET = "Byzantine_Padded_Sleeve_R", "Vanguard_War_Helmet"     # the sword arm's sleeve against these
TORSO = ("Male_Peasant_Body", "Sol_Lamellar_Coat", "Sol_Lamellar_Plates", HELMET)
SHOULDER = 0.15                        # m from the shoulder joint: the sleeve's seam with the coat left out


def tree(o):
    co, tr = gk.world_mesh(o)
    return BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True)


def main():
    side = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "new"
    assert side in ("now", "new") and vanguard_gear.LOOK == "2", "run in look 2 with now or new"
    scene = bpy.context.scene
    vanguard_gear.install("sample")
    import b2_common as b2
    import kits
    import melee
    import scabbard
    if side == "now":
        melee.strip()                            # Sol's attacks, as look 2 had them before melee.py
    built = melee._STATE["report"] if side == "new" else {}
    ctx = kits._ctx()
    shield = bpy.data.objects[melee.SHIELD]
    zs = [v.co.z for v in c.SWORD.data.vertices]
    report = {"side": side, "fist_mm": FIST * 1000, "attacks": {}}
    for attack, (name, first) in melee.ACTIONS.items():
        poses = c.b1.sample(ctx, bpy.data.actions[name], list(range(first, first + 16)))
        c.ac.play(c.RIG, bpy.data.actions[name])
        c.ac.play(shield, bpy.data.actions[melee.SHIELD_PATH])
        kits.show(0)
        c.SHIELD.hide_render = True                  # the attacks' own shield, on its path
        shield.hide_render = False
        rows = {}
        for i, phase in enumerate(range(first, first + 16)):
            scene.frame_set(phase)
            scabbard.sync()
            grip = c.sockets.body_socket_world(c.RIG, "hand_r", c.PALM).translation
            m = c.SWORD.matrix_world
            axis = [m @ Vector((0.0, 0.0, z / 100.0)) for z in range(int(min(zs) * 100), int(max(zs) * 100) + 1)]
            axis = [p for p in axis if (p - grip).length > FIST]
            worst, crossed, sleeve = (1.0, None), {}, {}
            st = tree(shield)
            sl_co, sl_tr = gk.world_mesh(bpy.data.objects[SLEEVE])
            sl = BVHTree.FromPolygons(sl_co.tolist(), sl_tr.tolist(), all_triangles=True)
            shoulder = c.RIG.matrix_world @ c.RIG.pose.bones["upperarm_r"].head
            away = [(Vector(sl_co[tri].mean(axis=0).tolist()) - shoulder).length > SHOULDER for tri in sl_tr]
            for o in scene.objects:
                if (o.type != "MESH" or o.hide_render or o.name in (c.SWORD.name, "Ground")
                        or o.name.startswith(("Vanguard_Death", "SM_"))):
                    continue
                t = st if o == shield else tree(o)
                for p in axis:
                    hit = t.find_nearest(p, 0.1)
                    if hit[0] is not None and hit[3] - BLADE < worst[0]:
                        worst = (hit[3] - BLADE, o.name)
                if o != shield and o.name not in HOLDING and (n := len(st.overlap(t))):
                    crossed[o.name] = n
                if o.name in TORSO and (n := sum(1 for a, _b in sl.overlap(t) if away[a])):
                    sleeve[o.name] = n
            step = c.b1.pose_angle(poses[i], poses[(i + 1) % 16]) if i < 15 else None
            rows[phase] = {"sword_clearance_mm": round(worst[0] * 1000, 1), "nearest": worst[1],
                           "shield_crosses": crossed, "sword_sleeve_crosses": sleeve,
                           "wrist_deg": round(b2.wrist_bend(ctx, "r"), 1),
                           "step_to_next_deg": None if step is None else round(step, 1)}
        low = min(rows.values(), key=lambda r: r["sword_clearance_mm"])
        report["attacks"][attack] = {
            "phases": [first, first + 15], "least_sword_clearance_mm": low["sword_clearance_mm"],
            "nearest": low["nearest"], "shield_crossing_phases": [p for p, r in rows.items() if r["shield_crosses"]],
            "sleeve_helmet_phases": [p for p, r in rows.items() if HELMET in r["sword_sleeve_crosses"]],
            "wrist_deg_most": max(r["wrist_deg"] for r in rows.values()),
            "seam_deg": round(c.b1.pose_angle(poses[-1], poses[0]), 2), "phases_detail": rows,
            "keys": {k: v for k, v in built.get(attack, {}).items() if isinstance(k, str)}}
        r = report["attacks"][attack]
        print(f"## {attack} ({side}): the sword clears by {r['least_sword_clearance_mm']} mm at least "
              f"({r['nearest']}); the shield crosses him in {r['shield_crossing_phases'] or 'no phase'}; the sword "
              f"arm's sleeve meets the helmet in {r['sleeve_helmet_phases'] or 'no phase'}; the wrist up to "
              f"{r['wrist_deg_most']} deg; the seam {r['seam_deg']} deg")
    out = HERE / ("melee_check.json" if side == "new" else "melee_check_now.json")
    out.write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")


main()
