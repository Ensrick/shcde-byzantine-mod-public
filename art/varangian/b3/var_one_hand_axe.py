"""Varangian B3 loadout 3: one-handed axe and round shield.

The author (2026-09-26): "Oh, and I wanted some that have a one-handed axe and a round shield." Medium
speed, better melee. Sol's first pass (art/varangian/, one small swing filling both blocks, the legs
still) is left as it is.

Carrier: the Swordsman's melee (art/hoplite/CARRIER_SWORDSMAN.md, state 106): two 12-phase variants that
alternate, 3 updates per table entry, the swish at counter 4 and the hit sound at phase 7 in both.
Variant 0 (slots 224-319, table 1,2,3,4,4,5,6,7,8,9,9,9,10,11,12; also attacking buildings) is the
overhead chop: 1 guard (axe up in front, shield forward), 2-3 the axe raised, 4 (held two entries)
cocked over the right shoulder, 5-6 the chop down with the weight driving forward, 7 contact at head
height, 8 chopping down, 9 (held three entries) the blow's end low in front, 10-12 back to the guard.
Variant 1 (slots 320-415, table 1,2,3,4,5,6,7,7,7,8,9,10,11,12) is the lunge block done as a diagonal
cut with a lunging step: 2-5 the axe drawn back over the right shoulder, the chest wound up, 6 the cut,
7 (held three entries) contact at full lunge, front-left, 8-9 down through to the front, 10-12 the foot
back and the guard. The shield opens to his left as the axe arm cuts across. The doc's first axe option
for this block, a forehand sweep, was tried: with a straight wrist the axe could not lie level (it rose
30-45 deg) and the arm crossed through the shield at the sweep's end.

Method: var_one_hand.py (one-handed weapon, shield on the left forearm); the key grips were found by
the lab's grip search. In the armour (art/varangian/gear/armour.py) the raise and the chop first passed his
right elbow through his chin and neck, from in front of him in the guard to behind his neck when cocked: the
cocked key L now has the elbow out to his side (the fist 10 cm further out, the haft 15 deg further back and
turned 15 deg, the forearm rolled the other way; as the sword's), and the raise, L and the chop (variant 0 phases
2-6) are solved keeping his arms clear of his head and neck (var_common.HEAD).

Run from the repository root (add "lab" for the key poses only, "quick" for the checks only):
  blender --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_varangian.blend \
      --python art/varangian/b3/var_one_hand_axe.py
then:  py -3 art/varangian/b3/var_sheet.py one_hand_axe
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import var_common as vc  # noqa: E402
import var_one_hand as vo  # noqa: E402

# Key poses and phases: see var_one_hand.Loadout.
KEYS = {
    "G": {"body": {"pelvis": (0.0, 0.0, -0.03), "chest_yaw": 10.0, "chest_pitch": 4.0},
          "grip": (0.50, 0.06, -0.18), "axis": (0.45, 0.05, 0.89), "edge": (1.0, 0.0, 0.0),
          "pole_r": (-0.2, 1.0, -1.0), "shield": ((0.26, -0.05, -0.14), 36.0, 4.0)},
    "L": {"body": {"pelvis": (-0.04, 0.0, -0.01), "hip_yaw": -8.0, "chest_yaw": -16.0, "chest_pitch": -4.0,
                   "gaze": 2.0, "shrug": {"r": 0.03}},
          "grip": (0.08, 0.02, 0.52), "axis": (-0.819, 0.049, 0.572), "edge": (0.572, -0.016, 0.82),
          "pole_r": (0.2, 1.0, 0.3), "shield": ((0.28, 0.0, -0.10), 30.0, 6.0), "twist_r": (30.0, 110.0)},
    "C": {"body": {"pelvis": (0.06, 0.0, -0.06), "hip_yaw": 10.0, "chest_yaw": 22.0, "chest_pitch": 10.0, "gaze": -2.0},
          "grip": (0.44, -0.10, -0.32), "axis": (0.90, -0.05, 0.42), "edge": (0.4, 0.0, -0.9),
          "pole_r": (0.2, 0.4, 1.0), "shield": ((0.16, -0.16, -0.14), 52.0, 2.0)},
    "F": {"body": {"pelvis": (0.02, -0.02, -0.10), "hip_yaw": 14.0, "chest_yaw": 28.0, "chest_pitch": 18.0,
                   "side": 3.0, "gaze": -8.0},
          "grip": (0.20, -0.10, -0.50), "axis": (0.95, 0.05, -0.20), "edge": (0.2, 0.0, -0.95),
          "pole_r": (0.3, 0.3, 1.0), "shield": ((0.20, -0.20, -0.20), 60.0, 0.0)},
    "W": {"body": {"pelvis": (-0.05, 0.02, -0.03), "hip_yaw": -16.0, "chest_yaw": -26.0, "chest_pitch": -2.0,
                   "feet": {"l": (0.0, 0.0, 0.02)}},
          "grip": (0.22, 0.24, 0.42), "axis": (-0.55, 0.45, 0.70), "edge": (0.3, 0.0, 1.0),
          "pole_r": (0.0, 1.0, 0.2), "shield": ((0.26, -0.02, -0.10), 30.0, 4.0)},
    "S": {"body": {"pelvis": (0.12, -0.02, -0.09), "hip_yaw": 16.0, "chest_yaw": 24.0, "chest_pitch": 10.0, "gaze": -2.0,
                   "feet": {"l": (0.24, 0.03, 0.0)}},
          "grip": (0.44, -0.24, -0.24), "axis": (0.72, -0.35, 0.60), "edge": (0.5, -0.3, -0.8),
          "pole_r": (0.2, 0.6, 0.8), "shield": ((0.12, -0.22, -0.14), 62.0, 2.0)},
    "T": {"body": {"pelvis": (0.08, -0.03, -0.10), "hip_yaw": 18.0, "chest_yaw": 28.0, "chest_pitch": 18.0,
                   "side": 3.0, "gaze": -8.0, "feet": {"l": (0.24, 0.03, 0.0)}},
          "grip": (0.20, -0.12, -0.50), "axis": (0.92, -0.20, -0.30), "edge": (0.2, -0.2, -0.95),
          "pole_r": (0.3, 0.3, 1.0), "shield": ((0.12, -0.24, -0.10), 68.0, 4.0)},
}
PHASES = {0: [("G",), ("G", "L", 0.35, 0.36), ("G", "L", 0.70, 0.72), ("L",), ("L", "C", 0.22, 0.42),
              ("L", "C", 0.62, 0.80), ("C",), ("C", "F", 0.62, 0.62), ("F",), ("F", "G", 0.32, 0.30),
              ("F", "G", 0.68, 0.66), ("F", "G", 0.90, 0.90)],
          1: [("G",), ("G", "W", 0.30, 0.33), ("G", "W", 0.62, 0.66), ("G", "W", 0.88, 0.90), ("W",),
              ("W", "S", 0.55, 0.70), ("S",), ("S", "T", 0.50, 0.50), ("T",), ("T", "G", 0.38, 0.35),
              ("T", "G", 0.72, 0.70), ("T", "G", 0.92, 0.92)]}
NAMES = {0: ["guard", "raise", "raise", "cocked", "chop", "chop", "contact", "chop", "blow's end", "recover",
             "recover", "recover"],
         1: ["guard", "wind-up", "wind-up", "wind-up", "wound up", "cut", "contact", "through", "cut's end",
             "recover", "recover", "recover"]}


def weapon_note(cks):
    return (f"Axe: haft {vc.HAND_AXE['haft']:.2f} m, bearded head; the right fist in the B3 power grip near the "
            f"butt, wrist at most {max(cks[v]['wrist_deg_max'] for v in cks):.1f} deg from straight (limit 8), "
            f"knuckle row {max(cks[v]['knuckle_deg_max'] for v in cks):.1f} deg off the haft.")


LOADOUT = vo.Loadout(
    state="one_hand_axe", title="Varangian B3, loadout 3: one-handed axe and round shield", weapon="axe",
    build_weapon=vc.varangian_hand_axe, reach=(-vc.HAND_AXE["grip"], vc.HAND_AXE["haft"] - vc.HAND_AXE["grip"]),
    keys=KEYS, phases=PHASES, names=NAMES,
    variants={0: ("Varangian_B3_Hand_Axe_Chop", f"variant 0: overhead chop (slots {vo.SLOTS[0]}; also attacking buildings)"),
              1: ("Varangian_B3_Hand_Axe_Cut", f"variant 1: diagonal cut with a lunging step (slots {vo.SLOTS[1]})")},
    weapon_note=weapon_note, shield_radius=0.40, meta={"hand_axe": vc.HAND_AXE}, head={0: (2, 3, 4, 5, 6)})

if __name__ == "__main__":
    vo.run(LOADOUT)
