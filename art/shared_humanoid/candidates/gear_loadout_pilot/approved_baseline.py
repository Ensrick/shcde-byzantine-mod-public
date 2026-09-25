"""Intersection counts of the APPROVED spearman (untouched) for the same pairs the loadouts report."""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import bpy  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2] / "tools"))  # art/tools holds gear_kit.py
import gear_kit as gk  # noqa: E402

rig = bpy.data.objects[gk.RIG_NAME]
O = bpy.data.objects
scene = bpy.context.scene
BODY = [O[n] for n in ("Male_Peasant_Arms", "Male_Peasant_Body", "Male_Peasant_Legs", "Male_Peasant_Feet",
                       "CC0_Head_Only", "Byzantine_Padded_Sleeve_L", "Byzantine_Padded_Sleeve_R",
                       "Byzantine_Mail_Gorget", "Byzantine_Quilted_Cuirass")]
PROPS = [O[n] for n in ("Byzantine_Right_Hand_Spear", "Byzantine_Left_Forearm_Shield", "Shield_Leather_Forearm_Band",
                        "Shield_Band_lower_Rivet", "Shield_Band_upper_Rivet", "Byzantine_Fitted_Helmet")]
cuirass = O["Byzantine_Quilted_Cuirass"]
pairs = [(p, b) for p in PROPS for b in BODY] + [(cuirass, b) for b in BODY[:2] + BODY[5:7]]
standing = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
t = gk.FrameTrees()
res = {f"{a.name}|{b.name}": {"standing": t.overlap(a, b)} for a, b in pairs}
for name, last in (("Byzantine_Spear_Guard_Idle", 60), ("Byzantine_Walk_Carry", 32), ("Byzantine_Spear_Underarm_Thrust", 36)):
    gk.play(rig, bpy.data.actions[name])
    for f in range(last + 1):
        scene.frame_set(f)
        t = gk.FrameTrees()
        for a, b in pairs:
            n = t.overlap(a, b)
            k = f"{a.name}|{b.name}"
            if n > res[k].get(name, [-1])[0]:
                res[k][name] = [n, f]
rig.animation_data_clear()
for k, v in res.items():
    if v["standing"] or any(x[0] for key, x in v.items() if key != "standing"):
        print(f"## APPROVED {k}: standing {v['standing']} | idle {v['Byzantine_Spear_Guard_Idle']} | walk "
              f"{v['Byzantine_Walk_Carry']} | thrust {v['Byzantine_Spear_Underarm_Thrust']}")
(HERE / "out" / "gear" / "approved_baseline.json").write_text(json.dumps(res, indent=1))
