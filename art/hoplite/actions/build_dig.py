"""Stage B1 dig moat: a 15-phase shovel loop (also played backwards to fill).

Carrier (../CARRIER_PIKEMAN.md, "Dig moat"): slots 482-601, 8 facings, delay 3 (60 updates per pass),
1 to 15 in a loop; 1 recover from the throw, 2-10 dig in, 11-13 lift the load, 14-15 throw with the
soil flying in 15. Fill plays 15 to 1. The dig sound is on counter 5 (phase 6).

Sources:
  2-10   UAL2 Farm_Harvest f6-f30 (bending down to the ground), spaced by motion, with the pelvis and
         spine at keep 0.55 so the bend stops near 55 degrees instead of the donor's hands-on-the-ground
         92 (a long-handled shovel; the native digger's head drops about 20 %);
  11-13  Farm_Harvest f36-f48 (the lift);
  14-15  authored pose targets (no free donor throws): 14 loads the shovel at the right hip with the
         chest turned right, 15 flings it forward-left with the chest turned left; hands placed by a
         two-bone arm solve, lean and turn by the playbook's lean and turn edits;
  1      authored recover between the fling and the next dig-in.
The feet stay on the canonical stance. Shovel prop and grips (shaft_2h) and the stowed spear and
shield are B2; the arms here only show where the hands go.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/shared_humanoid.blend --python art/hoplite/actions/build_dig.py
then:  py -3 art/hoplite/actions/b1_sheet.py dig
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402

STATE = "dig"
DONOR = ("UAL2", "Farm_Harvest")
KEEP = {"core": 0.55, "legs": 1.0, "spine": 0.55, "neck": 0.5, "arm_r": 1.0, "arm_l": 1.0}
DIG_IN, LIFT = (6, 30), (36, 48)
# authored poses: lower-body donor frame, lean (deg, + forward), chest turn (deg, + right shoulder forward),
# right and left hand targets (fwd, right, up) in metres from the pelvis
AUTHORED = {
    14: {"frame": 48, "lean": 45.0, "twist": -25.0, "hand_r": (0.20, 0.30, -0.05), "hand_l": (0.45, 0.20, -0.20)},
    15: {"frame": 58, "lean": 20.0, "twist": 35.0, "hand_r": (0.40, -0.05, 0.40), "hand_l": (0.65, -0.20, 0.45)},
    1: {"frame": 64, "lean": 8.0, "twist": 10.0, "hand_r": (0.25, 0.05, 0.20), "hand_l": (0.45, 0.00, 0.05)},
}
# where the hands go on the donor-driven phases: down the shaft line while digging in, up for the lift
HAND_PATH = {2: ((0.25, 0.10, 0.15), (0.45, 0.00, -0.05)), 10: ((0.35, 0.10, -0.15), (0.55, 0.00, -0.40)),
             11: ((0.33, 0.12, -0.12), (0.52, 0.02, -0.36)), 13: ((0.25, 0.15, 0.05), (0.45, 0.05, -0.15))}
TRANSITIONS = [(13, 14), (14, 15), (15, 1), (1, 2), (10, 11)]
TIME_WEIGHT = 0.3


def hands(ctx, pose, right, left):
    for side, offset in (("r", right), ("l", left)):
        goal = b1.unit_point(ctx, pose, *offset)
        b1.apply_pose(ctx, pose)
        b1.solve_limb(ctx, b1.ARMS[side], goal, bend_hint=(0.0, 0.5, -0.5))
        pose = b1.capture(ctx.rig)
    return pose


def authored(ctx, base, spec, gaze):
    pose = b1.set_lean(ctx, base, spec["lean"], gaze)
    pose = b1.set_twist(ctx, pose, spec["twist"])
    return hands(ctx, pose, spec["hand_r"], spec["hand_l"])


def hand_path(phase):
    keys = sorted(HAND_PATH)
    lo = max(k for k in keys if k <= phase)
    hi = min(k for k in keys if k >= phase)
    a = 0.0 if hi == lo else (phase - lo) / (hi - lo)
    mix = lambda p, q: tuple(x + (y - x) * a for x, y in zip(p, q))
    return mix(HAND_PATH[lo][0], HAND_PATH[hi][0]), mix(HAND_PATH[lo][1], HAND_PATH[hi][1])


def main():
    ctx = b1.Ctx()
    refs = b1.references(ctx)
    action, first, last = ctx.retarget(*DONOR)
    donor = b1.sample(ctx, action, range(first, last + 1))
    ref = donor[0]
    pres, upright = b1.upright(ctx, ref, refs["tilt_targets"])
    posture = b1.posture_from(ref, pres)
    seq = b1.calibrate(ctx, [b1.layer(p, ref, posture, KEEP) for p in donor], refs["calibration_dz"])
    seq, lock = b1.lock_feet(ctx, seq, pins=refs["canonical_ankles"])

    dig, _t1 = b1.pick_by_motion(ctx, seq, 9, start=DIG_IN[0], end=DIG_IN[1], time_weight=TIME_WEIGHT)
    lift, _t2 = b1.pick_by_motion(ctx, seq, 3, start=LIFT[0], end=LIFT[1], time_weight=TIME_WEIGHT)
    p = {k + 2: b1.interp(seq, t) for k, t in enumerate(dig)}
    p.update({k + 11: b1.interp(seq, t) for k, t in enumerate(lift)})
    for k in range(2, 14):
        p[k] = hands(ctx, p[k], *hand_path(k))
    for k, spec in AUTHORED.items():
        p[k] = authored(ctx, seq[spec["frame"]], spec, refs["gaze_target"])
    canon = refs["canonical_ankles"]
    for k in p:
        p[k] = b1.place_feet(ctx, p[k], {"l": canon["l"], "r": canon["r"]})
    phases = [p[k] for k in range(1, 16)]

    moves = {}
    for a, b in TRANSITIONS:
        ja, jb = b1.joints(ctx, p[a]), b1.joints(ctx, p[b])
        moves[f"{a}-{b}"] = round(float(np.linalg.norm(ja - jb, axis=1).max()) * b1.PPM["g1"], 1)
    steps = [round(float(np.linalg.norm(b1.joints(ctx, phases[i]) - b1.joints(ctx, phases[(i + 1) % 15]),
                                        axis=1).max()) * b1.PPM["g1"], 1) for i in range(15)]
    leans = []
    for pose in phases:
        b1.apply_pose(ctx, pose)
        leans.append(round(b1.lean_deg(ctx.rig), 1))
    checks = {"upright": upright, "feet": lock, "lean_per_phase": leans,
              "largest_joint_move_px_per_step": steps, "named_transitions_px": moves,
              "stance_match_mm_phase1": b1.stance_match(ctx, phases[0], canon),
              "lowest_point_mm": [b1.lowest_mm(ctx, q) for q in phases],
              "hand_heights_m": [round(b1.joints(ctx, q)[3][2], 2) for q in phases]}
    sources = {1: f"authored recover (lower body f{AUTHORED[1]['frame']})",
               **{k + 2: f"Farm_Harvest f{t:.1f}" for k, t in enumerate(dig)},
               **{k + 11: f"Farm_Harvest f{t:.1f}" for k, t in enumerate(lift)},
               14: f"authored load (lower body f{AUTHORED[14]['frame']})",
               15: f"authored fling (lower body f{AUTHORED[15]['frame']})"}
    meta = {"donor": {"library": DONOR[0], "clip": DONOR[1]}, "keep": KEEP, "authored": AUTHORED,
            "hand_path": HAND_PATH,
            "phase_sources": sources, "checks": checks,
            "carrier": "slots 482-601, 15 phases x 8 facings, delay 3, 1-15 loop (fill 15-1), sound at phase 6"}
    b1.save_state(STATE, {"Hoplite_B1_Dig_Phases": (list(range(1, 16)), phases)}, meta)
    names = {1: "recover", 11: "lift", 12: "lift", 13: "lift", 14: "load", 15: "fling"}
    labels = [f"{k}  {names.get(k, 'dig in')}" for k in range(1, 16)]
    block = b1.render_views(ctx, STATE, phases, labels)
    b1.write_render_manifest(STATE, [block], {
        "title": "Hoplite B1 dig moat: 15-phase shovel loop (carrier 482-601; fill plays it backwards)",
        "notes": [f"2-10 UAL2 Farm_Harvest f{DIG_IN[0]}-f{DIG_IN[1]} and 11-13 f{LIFT[0]}-f{LIFT[1]}, spaced by motion; "
                  f"spine keep {KEEP['spine']} (bend to {max(leans)} deg). 14 load, 15 fling, 1 recover are authored "
                  f"pose targets.",
                  f"Lean per phase {leans}.",
                  f"Largest joint move per step (px): {steps}; the loop step 15-1 is {moves['15-1']} px.",
                  "Feet on the canonical stance. Arms show hand placement only: the shovel, its two-hand grip and the "
                  "stowed spear and shield are B2."],
        "per_row": 15})
    print("## checks", checks)


if __name__ == "__main__":
    main()
