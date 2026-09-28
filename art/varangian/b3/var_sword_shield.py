"""Varangian B3 loadout 2: sword and round shield.

The author (2026-09-26): "... the other half having a sword and shield" (round shield), medium speed,
better melee. Sol's first pass (art/varangian/, one short poke filling both blocks, the legs still) is
left as it is.

Carrier: the Swordsman's melee (art/hoplite/CARRIER_SWORDSMAN.md, state 106), the stock unit's own
weapon: two 12-phase variants that alternate, 3 updates per table entry, the swish at counter 4 and the
hit sound at phase 7 in both. Variant 0 (slots 224-319, table 1,2,3,4,4,5,6,7,8,9,9,9,10,11,12; also
attacking buildings) is the overhead cut: 1 guard (sword up in front, shield forward), 2-3 the sword
raised, 4 (held two entries) cocked over the right shoulder, 5-6 the cut down with the weight driving
forward, 7 contact at head height, 8 cutting down, 9 (held three entries) the blow's end low in front,
10-12 back to the guard. Variant 1 (slots 320-415, table 1,2,3,4,5,6,7,7,7,8,9,10,11,12) is the stock
lunge: 2-5 the sword drawn back to the right hip, the weight back, 6 the thrust with a lunging step,
7 (held three entries) full extension, 8-9 the sword drawn back a little, 10-12 the foot back and the
guard. The shield rides the left forearm (the Hoplite's strap socket) and stays forward, opening to his
left as the sword arm drives through.

Method: var_one_hand.py (one-handed weapon, shield on the left forearm); the key grips were found by
the lab's grip search. In the armour (art/varangian/gear/armour.py) the raise and the cut first passed his
right elbow through his chin and neck, from in front of him in the guard to behind his neck when cocked: the
cocked key L now has the elbow out to his side (the fist 10 cm further out, the blade 15 deg further back and
turned 15 deg, the forearm rolled the other way, found by a scan of blade lines and fist places), and the raise,
L and the cut (variant 0 phases 2-6) are solved keeping his arms clear of his head and neck (var_common.HEAD).

Run from the repository root (add "lab" for the key poses only, "quick" for the checks only):
  blender --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_varangian.blend \
      --python art/varangian/b3/var_sword_shield.py
then:  py -3 art/varangian/b3/var_sheet.py sword_shield
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import var_common as vc  # noqa: E402
import var_one_hand as vo  # noqa: E402

# Key poses and phases: see var_one_hand.Loadout.
KEYS = {
    "G": {"body": {"pelvis": (0.0, 0.0, -0.03), "chest_yaw": 10.0, "chest_pitch": 4.0},
          "grip": (0.42, 0.10, -0.30), "axis": (0.55, 0.05, 0.83), "edge": (1.0, 0.0, 0.0),
          "pole_r": (-0.2, 1.0, -1.0), "shield": ((0.26, -0.05, -0.14), 36.0, 4.0)},
    "L": {"body": {"pelvis": (-0.04, 0.0, -0.01), "hip_yaw": -8.0, "chest_yaw": -16.0, "chest_pitch": -4.0,
                   "gaze": 2.0, "shrug": {"r": 0.03}},
          "grip": (0.08, 0.06, 0.48), "axis": (-0.819, 0.049, 0.572), "edge": (0.572, -0.016, 0.82),
          "pole_r": (0.2, 1.0, 0.3), "shield": ((0.28, 0.0, -0.10), 30.0, 6.0), "twist_r": (30.0, 110.0)},
    "C": {"body": {"pelvis": (0.06, 0.0, -0.06), "hip_yaw": 10.0, "chest_yaw": 22.0, "chest_pitch": 10.0, "gaze": -2.0},
          "grip": (0.48, -0.10, -0.24), "axis": (0.90, -0.05, 0.42), "edge": (0.4, 0.0, -0.9),
          "pole_r": (0.2, 0.4, 1.0), "shield": ((0.16, -0.16, -0.14), 52.0, 2.0)},
    "F": {"body": {"pelvis": (0.02, -0.02, -0.10), "hip_yaw": 14.0, "chest_yaw": 28.0, "chest_pitch": 18.0,
                   "side": 3.0, "gaze": -8.0},
          "grip": (0.28, -0.14, -0.42), "axis": (0.95, 0.05, -0.20), "edge": (0.2, 0.0, -0.95),
          "pole_r": (0.3, 0.3, 1.0), "shield": ((0.20, -0.20, -0.20), 60.0, 0.0)},
    "W": {"body": {"pelvis": (-0.05, 0.02, -0.04), "hip_yaw": -14.0, "chest_yaw": -22.0, "chest_pitch": 2.0,
                   "feet": {"l": (0.0, 0.0, 0.02)}},
          "grip": (0.10, 0.22, -0.32), "axis": (0.85, 0.15, 0.50), "edge": (0.0, -1.0, 0.0),
          "pole_r": (-0.5, 0.8, -0.2), "shield": ((0.26, -0.08, -0.08), 34.0, 4.0)},
    "S": {"body": {"pelvis": (0.14, -0.02, -0.10), "hip_yaw": 16.0, "chest_yaw": 26.0, "chest_pitch": 10.0, "gaze": -2.0,
                   "feet": {"l": (0.26, 0.03, 0.0)}},
          "grip": (0.42, -0.24, -0.26), "axis": (0.93, -0.06, 0.36), "edge": (0.0, -1.0, 0.0),
          "pole_r": (0.0, 1.0, -0.2), "shield": ((0.12, -0.16, -0.12), 55.0, 2.0)},
    "T": {"body": {"pelvis": (0.08, -0.02, -0.08), "hip_yaw": 8.0, "chest_yaw": 14.0, "chest_pitch": 6.0,
                   "feet": {"l": (0.26, 0.03, 0.0)}},
          "grip": (0.44, -0.16, -0.30), "axis": (0.70, 0.15, 0.70), "edge": (0.0, -1.0, 0.0),
          "pole_r": (-0.2, 1.0, -0.6), "shield": ((0.22, -0.12, -0.12), 44.0, 3.0)},
}
PHASES = {0: [("G",), ("G", "L", 0.35, 0.36), ("G", "L", 0.70, 0.72), ("L",), ("L", "C", 0.22, 0.42),
              ("L", "C", 0.62, 0.80), ("C",), ("C", "F", 0.62, 0.62), ("F",), ("F", "G", 0.32, 0.30),
              ("F", "G", 0.68, 0.66), ("F", "G", 0.90, 0.90)],
          1: [("G",), ("G", "W", 0.30, 0.33), ("G", "W", 0.62, 0.66), ("G", "W", 0.88, 0.90), ("W",),
              ("W", "S", 0.55, 0.70), ("S",), ("S", "T", 0.45, 0.45), ("T",), ("T", "G", 0.38, 0.35),
              ("T", "G", 0.72, 0.70), ("T", "G", 0.92, 0.92)]}
NAMES = {0: ["guard", "raise", "raise", "cocked", "cut", "cut", "contact", "cut", "blow's end", "recover",
             "recover", "recover"],
         1: ["guard", "draw", "draw", "draw", "drawn back", "thrust", "full lunge", "withdraw", "withdraw",
             "recover", "recover", "recover"]}


def weapon_note(cks):
    return (f"Sword: blade {vc.SWORD['blade']:.2f} m; the right fist in the B3 power grip, wrist at most "
            f"{max(cks[v]['wrist_deg_max'] for v in cks):.1f} deg from straight (limit 8), knuckle row "
            f"{max(cks[v]['knuckle_deg_max'] for v in cks):.1f} deg off the grip.")


LOADOUT = vo.Loadout(
    state="sword_shield", title="Varangian B3, loadout 2: sword and round shield", weapon="sword",
    build_weapon=vc.varangian_sword, reach=(-0.10, vc.SWORD["guard_z"] + 0.022 + vc.SWORD["blade"]),
    keys=KEYS, phases=PHASES, names=NAMES,
    variants={0: ("Varangian_B3_Sword_Cut", f"variant 0: overhead cut (slots {vo.SLOTS[0]}; also attacking buildings)"),
              1: ("Varangian_B3_Sword_Lunge", f"variant 1: lunging thrust (slots {vo.SLOTS[1]})")},
    weapon_note=weapon_note, shield_radius=0.40, meta={"sword": vc.SWORD}, head={0: (2, 3, 4, 5, 6)})

if __name__ == "__main__":
    vo.run(LOADOUT)
