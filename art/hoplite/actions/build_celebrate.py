"""Stage B1 celebrate: 8 phases, spear pump (1-4) and a raised, pumping fist (5-8).

Carrier (../CARRIER_PIKEMAN.md, "Celebrate"): slots 128-191, 8 facings, delay 4 (5 updates per entry).
Per unit, one of two tables: 5,5,6,6,7,7,8,8 twice (the free arm raised and shaken, looping 8 to 5) or
1,2,3,4,3,2,1,2,3,4,3,2 (the pike pumped, a ping-pong over 1-4). Troops cheer for about 15 s after a
victory.

No free clip cheers overhead (DONORS.md), so these are pose targets (playbook 5.6) on the B1 idle's
phase 1 (needs b1/idle.json: run build_idle.py first):
  1-4  the right (spear) hand rises from the carry pose to overhead, the gaze lifting with it;
  5-8  the free left hand, raised overhead, pumps high, middle, low, middle, the knees giving a little on
       the low beat; the right arm keeps the carry pose.
Which arm cheers and what it holds is the author's call (carrier doc); the spear, shield and grips are B2.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/shared_humanoid.blend --python art/hoplite/actions/build_celebrate.py
then:  py -3 art/hoplite/actions/b1_sheet.py celebrate
"""

import json
import sys
from pathlib import Path

import numpy as np
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402

STATE = "celebrate"
# per phase: hand target from its shoulder joint (fwd, right, up) in metres, lean and gaze (deg), pelvis bob (m)
SPEC = {
    1: {"hand": None, "lean": None, "gaze": None, "bob": 0.0},
    2: {"side": "r", "hand": (0.32, 0.14, 0.00), "lean": 2.0, "gaze": 2.0, "bob": 0.0},
    3: {"side": "r", "hand": (0.26, 0.14, 0.28), "lean": 0.0, "gaze": 6.0, "bob": 0.0},
    4: {"side": "r", "hand": (0.12, 0.10, 0.45), "lean": -3.0, "gaze": 10.0, "bob": 0.0},
    5: {"side": "l", "hand": (0.10, -0.10, 0.46), "lean": -2.0, "gaze": 10.0, "bob": 0.005},
    6: {"side": "l", "hand": (0.10, -0.10, 0.35), "lean": -1.0, "gaze": 9.0, "bob": -0.005},
    7: {"side": "l", "hand": (0.14, -0.08, 0.22), "lean": 0.0, "gaze": 8.0, "bob": -0.015},
    8: {"side": "l", "hand": (0.16, -0.10, 0.35), "lean": -1.0, "gaze": 9.0, "bob": -0.005},
}                                  # overhead targets stay within the arm's reach, so the elbow keeps a bend
ELBOW_HINT = {"r": (-0.6, 0.3, -0.4), "l": (0.6, 0.3, -0.4)}   # elbows out, back and down


def idle_phase1():
    data = json.loads((b1.DATA / "idle.json").read_text(encoding="utf-8"))["actions"]["Hoplite_B1_Idle_Phases"]
    return {n: (Quaternion(data["rotation_quaternion"][n][0]),
                Vector(data["location"][n][0]) if n in b1.MOVE else Vector((0.0, 0.0, 0.0))) for n in b1.BODY}


def main():
    ctx = b1.Ctx()
    refs = b1.references(ctx)
    base = idle_phase1()
    canon = refs["canonical_ankles"]
    phases, reach = [], {}
    for k in range(1, 9):
        s = SPEC[k]
        pose = dict(base)
        if s["lean"] is not None:
            pose = b1.set_lean(ctx, pose, 2.93 + s["lean"], refs["gaze_target"] + s["gaze"])
        if s["hand"] is not None:
            side = s["side"]
            goal = b1.unit_point(ctx, pose, *s["hand"], origin=f"upperarm_{side}")
            b1.apply_pose(ctx, pose)
            reach[k] = round(b1.solve_limb(ctx, b1.ARMS[side], goal, bend_hint=ELBOW_HINT[side]) * 1000, 1)
            pose = b1.capture(ctx.rig)
        if s["bob"]:
            pose = dict(pose)
            pose["pelvis"] = (pose["pelvis"][0], pose["pelvis"][1] + b1.pelvis_shift(ctx, pose, s["bob"]))
        phases.append(b1.place_feet(ctx, pose, {"l": canon["l"], "r": canon["r"]}))

    steps = {f"{a}-{b}": round(float(np.linalg.norm(b1.joints(ctx, phases[a - 1]) - b1.joints(ctx, phases[b - 1]),
                                                     axis=1).max()) * b1.PPM["g1"], 1)
             for a, b in ((1, 2), (2, 3), (3, 4), (5, 6), (6, 7), (7, 8), (8, 5))}
    hand_z = {k: round(b1.joints(ctx, phases[k - 1])[3 if SPEC[k].get("side") != "l" else 4][2], 2) for k in range(1, 9)}
    checks = {"phase1_vs_idle_deg": round(b1.pose_angle(phases[0], base), 3),
              "stance_match_mm": max(b1.stance_match(ctx, p, canon) for p in phases),
              "lowest_point_mm": [b1.lowest_mm(ctx, p) for p in phases], "hand_out_of_reach_mm": reach,
              "raised_hand_height_m": hand_z, "largest_joint_move_px": steps}
    meta = {"method": "pose targets on the B1 idle phase 1", "spec": {str(k): v for k, v in SPEC.items()},
            "checks": checks,
            "carrier": "slots 128-191, 8 phases x 8 facings, delay 4; 5,5,6,6,7,7,8,8 or 1,2,3,4,3,2,1,2,..."}
    b1.save_state(STATE, {"Hoplite_B1_Celebrate_Phases": (list(range(1, 9)), phases)}, meta)
    names = {1: "rest", 2: "pump", 3: "pump", 4: "pump top", 5: "fist high", 6: "fist mid", 7: "fist low", 8: "fist mid"}
    block = b1.render_views(ctx, STATE, phases, [f"{k}  {names[k]}" for k in range(1, 9)])
    b1.write_render_manifest(STATE, [block], {
        "title": "Hoplite B1 celebrate: spear pump 1-4 and raised fist 5-8 (carrier 128-191)",
        "notes": ["Pose targets on the B1 idle phase 1 (no free clip cheers overhead). 1-4: the right (spear) hand "
                  "rises to overhead, gaze lifting to +10 deg, played 1-4-1. 5-8: the free left hand pumps overhead, "
                  "high-mid-low-mid, the knees giving 15 mm on the low beat, looping 8 to 5.",
                  f"Raised hand heights (m): {hand_z}. Largest joint move per step (px): {steps}.",
                  "Feet on the canonical stance. Which arm cheers and what it holds is the author's call; spear, shield "
                  "and grips are B2."],
        "per_row": 8})
    print("## checks", checks)


if __name__ == "__main__":
    main()
