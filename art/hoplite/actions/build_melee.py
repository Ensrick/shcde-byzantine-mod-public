"""Stage B1 melee: 8 key poses, thrust (1-4) and overhead blow (5-8), in one guard stance.

Carrier (../CARRIER_PIKEMAN.md, "Melee"): 8 phases x 8 facings at three pitches (the pitch blocks
are B2), delay 2, four variants in turn: 2,3,4,4,3,2,1 / 1,2,3,4,4,4,4,3,3,2,2,1,1,1,1 / 2,3,4,4,3,2,1 /
5,6,6,7,7,8,8,8,8,8,8,3,2,1,1. 1 guard, 2-3 draw back, 4 thrust at full extension (hit beat),
5 = 1, 6 raise, 7 cocked high (hit beat in variant 3), 8 strike. Phase 8 also leads into 3.

Sources (DONORS.md): the guard and the thrust drive from UAL1 Punch_Cross (f0, f8); the lead-foot
step, the draw-back chest turn and the overhead blow from UAL2 OverhandThrow (f0-f10, without its
throwing follow-through). One posture serves every phase: Punch_Cross f0 made upright, so the overhead
blow shares the guard's crouch and pelvis, and phase 5 is phase 1 exactly. Arms: the right arm is the
donors' (B2 replaces it with the weapon-led spear line); the left arm holds the carry pose still
(B2 adds the shield layer).

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/shared_humanoid.blend --python art/hoplite/actions/build_melee.py
then:  py -3 art/hoplite/actions/b1_sheet.py melee
"""

import sys
from pathlib import Path

import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402

STATE = "melee"
KEEP = {"core": 1.0, "legs": 1.0, "spine": 0.65, "neck": 0.5, "arm_r": 1.0, "arm_l": 0.0}
KEEP_DRAW = dict(KEEP, spine=0.4, neck=0.3)       # share of OverhandThrow's wind-up turn in the draw back
PELVIS_KEEP = {3: (0.6, 0.5), 6: (0.6, 0.5), 7: (0.6, 0.5), 8: (0.8, 0.5)}  # (turn, travel)
STEP_TRAVEL = 0.5                                 # share of the step's pelvis travel kept in the thrust
LEAN = {1: 3.0, 2: 0.0, 3: -5.0, 4: 12.0, 6: -2.0, 7: -8.0, 8: 14.0}   # degrees, + forward (authored)
PC_STRIKE, OT_COCKED, OT_STRIKE, OT_LANDED = 8, 8, 10, 6
RIGHT_LEG = ("thigh_r", "calf_r", "foot_r", "ball_r", "ball_leaf_r")
VARIANTS = [[2, 3, 4, 4, 3, 2, 1], [1, 2, 3, 4, 4, 4, 4, 3, 3, 2, 2, 1, 1, 1, 1], [2, 3, 4, 4, 3, 2, 1],
            [5, 6, 6, 7, 7, 8, 8, 8, 8, 8, 8, 3, 2, 1, 1]]
TRANSITIONS = [(1, 2), (2, 3), (3, 4), (5, 6), (6, 7), (7, 8), (8, 3)]


def ankle(ctx, pose, side):
    b1.apply_pose(ctx, pose)
    return ctx.rig.matrix_world @ ctx.rig.pose.bones[f"foot_{side}"].head


def midpoint(ctx, seq, first, last):
    picks, _travel = b1.pick_by_motion(ctx, seq[first:last + 1], 3)
    return first + picks[1]


def half_step(ctx, seq, last):
    """Fractional frame where the lead (left) ankle has covered half of its forward travel."""
    travel = [-(ankle(ctx, seq[k], "l").y - ankle(ctx, seq[0], "l").y) for k in range(last + 1)]
    goal = 0.5 * travel[last]
    for k in range(last):
        if travel[k] <= goal <= travel[k + 1]:
            return k + (goal - travel[k]) / max(travel[k + 1] - travel[k], 1e-9)
    return last / 2.0


def halfway(a, b):
    return {n: (a[n][0].slerp(b[n][0], 0.5), a[n][1].lerp(b[n][1], 0.5)) for n in a}


def main():
    ctx = b1.Ctx()
    refs = b1.references(ctx)
    pc_action, _f, _l = ctx.retarget("UAL1", "Punch_Cross")
    ot_action, _f, _l = ctx.retarget("UAL2", "OverhandThrow")
    pc0, pc8 = b1.sample(ctx, pc_action, [0, PC_STRIKE])
    ot = b1.sample(ctx, ot_action, range(0, OT_STRIKE + 1))
    ot0 = ot[0]

    pres, upright = b1.upright(ctx, pc0, refs["tilt_targets"])
    carry_l = {n: q for n, q in refs["arms"].items() if b1.REGION[n] == "arm_l"}
    posture = b1.posture_from(pc0, pres, carry_l)
    posture["pelvis"] = pc0["pelvis"][0].copy()
    loc = {n: pc0[n][1].copy() for n in b1.MOVE}

    guard = b1.layer(pc0, pc0, posture, KEEP, loc)
    thrust = b1.layer(pc8, pc0, posture, KEEP, loc)
    ot_proc = [b1.layer(p, ot0, posture, KEEP, loc) for p in ot]
    step_mid = half_step(ctx, ot, OT_LANDED)
    raise_mid = midpoint(ctx, ot_proc, 0, OT_COCKED)
    draw3 = b1.layer(ot[OT_LANDED], ot0, posture, KEEP_DRAW, loc)

    def pelvis(pose, donor, phase):
        """Guard pelvis plus a share of OverhandThrow's pelvis turn and travel (PELVIS_KEEP)."""
        turn, travel = PELVIS_KEEP[phase]
        out = dict(pose)
        out["pelvis"] = (b1.ac.layered_rotation(pc0["pelvis"][0], ot0["pelvis"][0], donor["pelvis"][0], turn),
                         Vector(b1.ac.layered_location(pc0["pelvis"][1], ot0["pelvis"][1], donor["pelvis"][1], travel)))
        return out

    # thrust pelvis: Punch_Cross's drive (f0 to f8) plus part of the step's forward travel, not the step's
    # wind-up counter-turn (that belongs to the draw back)
    landed = ot_proc[OT_LANDED]
    thrust_low = dict(landed)
    thrust_low["pelvis"] = (thrust["pelvis"][0],
                            thrust["pelvis"][1] + (ot[OT_LANDED]["pelvis"][1] - ot0["pelvis"][1]) * STEP_TRAVEL)

    upper = ("spine", "neck", "arm_r", "arm_l")
    p3 = pelvis(b1.mix({**{r: draw3 for r in ("spine", "neck")}, "arm_r": guard, "arm_l": guard, "rest": landed}),
                ot[OT_LANDED], 3)
    between = halfway(guard, p3)          # phase 2: halfway in chest turn and pelvis, the lead foot mid-step
    p = {
        1: guard,
        2: b1.mix({"spine": between, "neck": between, "arm_r": between, "arm_l": between, "pelvis": between,
                   "rest": b1.interp(ot_proc, step_mid)}),
        3: p3,
        4: b1.mix({**{r: thrust for r in upper}, **{b: thrust for b in RIGHT_LEG}, "rest": thrust_low}),
        6: pelvis(b1.interp(ot_proc, raise_mid), b1.interp(ot, raise_mid), 6),
        7: pelvis(ot_proc[OT_COCKED], ot[OT_COCKED], 7),
        8: pelvis(ot_proc[OT_STRIKE], ot[OT_STRIKE], 8),
    }
    for k in p:
        p[k] = b1.calibrate(ctx, [p[k]], refs["calibration_dz"])[0]
        p[k] = b1.set_lean(ctx, p[k], LEAN[k], refs["gaze_target"])

    # feet: the canonical stance; the step and the thrust's rear-heel pivot move from it by the donors'
    # own displacements (OverhandThrow's step, Punch_Cross's heel lift)
    canon = {s: Vector(v) for s, v in refs["canonical_ankles"].items()}
    raw = {k: b1.calibrate(ctx, [v], refs["calibration_dz"])[0] for k, v in
           {"ot0": ot0, "pc0": pc0, "pc8": pc8, "mid": b1.interp(ot, step_mid), "mid6": b1.interp(ot, raise_mid),
            "land": ot[OT_LANDED], "cock": ot[OT_COCKED], "strike": ot[OT_STRIKE]}.items()}
    base_l = ankle(ctx, raw["ot0"], "l")
    step = {k: canon["l"] + (ankle(ctx, raw[k], "l") - base_l) for k in ("mid", "mid6", "land", "cock", "strike")}
    heel = canon["r"] + (ankle(ctx, raw["pc8"], "r") - ankle(ctx, raw["pc0"], "r"))
    feet = {1: ({"l": canon["l"], "r": canon["r"]}, ("l", "r")),
            2: ({"l": step["mid"], "r": canon["r"]}, ("r",)),
            3: ({"l": step["land"], "r": canon["r"]}, ("l", "r")),
            4: ({"l": step["land"], "r": heel}, ("l", "r")),
            6: ({"l": step["mid6"], "r": canon["r"]}, ("r",)),
            7: ({"l": step["cock"], "r": canon["r"]}, ("l", "r")),
            8: ({"l": step["strike"], "r": canon["r"]}, ("l", "r"))}
    for k, (targets, planted) in feet.items():
        p[k] = b1.place_feet(ctx, p[k], targets, planted)
    p[5] = {n: (q.copy(), l.copy()) for n, (q, l) in p[1].items()}
    phases = [p[k] for k in range(1, 9)]

    # checks
    moves = {}
    for a, b in TRANSITIONS:
        ja, jb = b1.joints(ctx, p[a]), b1.joints(ctx, p[b])
        moves[f"{a}-{b}"] = round(float(np.linalg.norm(ja - jb, axis=1).max()) * b1.PPM["g1"], 1)
    hand = {k: b1.joints(ctx, p[k])[3] for k in (1, 4, 7, 8)}
    twist, lean = {}, {}
    for k in (1, 3, 4, 7, 8):
        b1.apply_pose(ctx, p[k])
        r, l = (ctx.rig.pose.bones[x].head for x in ("upperarm_r", "upperarm_l"))
        twist[k] = round(float(np.degrees(np.arctan2((l - r).y, (l - r).x))), 1)
        lean[k] = round(b1.lean_deg(ctx.rig), 1)
    soles = {}
    for k in range(1, 9):
        b1.apply_pose(ctx, p[k])
        soles[k] = round((min(b1.sole_min(ctx, s) for s in "lr") - b1.GROUND_Z) * 1000, 1)
    checks = {
        "upright": upright, "stance_match_mm_phase1": b1.stance_match(ctx, p[1], refs["canonical_ankles"]),
        "phase5_equals_1_deg": b1.pose_angle(p[5], p[1]), "sole_min_mm": soles,
        "largest_joint_move_px_60ppm": moves,
        "right_hand_travel_m": {"thrust_1_to_4": round((hand[4] - hand[1])[1] * -1, 3),
                                "overhead_7_to_8": round((hand[8] - hand[7])[1] * -1, 3)},
        "chest_yaw_deg": twist, "lean_deg": lean,
        "draw_mid_frame": round(step_mid, 2), "raise_mid_frame": round(raise_mid, 2),
        "lead_step_m": round((step["land"] - canon["l"]).length, 3),
        "joints_phase4": b1.knee_elbow(ctx, p[4]),
    }
    sources = {1: "Punch_Cross f0 (guard)", 2: f"halfway to 3; lead foot at OverhandThrow f{step_mid:.1f} (half step)",
               3: f"step OverhandThrow f{OT_LANDED} (landed), chest 0.4 of its turn",
               4: f"Punch_Cross f{PC_STRIKE} upper body and pelvis drive on the landed step", 5: "phase 1",
               6: f"OverhandThrow f{raise_mid:.1f} (raise)", 7: f"OverhandThrow f{OT_COCKED} (cocked)",
               8: f"OverhandThrow f{OT_STRIKE} (strike)"}
    meta = {"donors": {"thrust": "UAL1 Punch_Cross", "step_and_overhead": "UAL2 OverhandThrow"},
            "keep": KEEP, "keep_draw_back": KEEP_DRAW, "pelvis_keep_turn_travel": PELVIS_KEEP,
            "thrust_step_travel": STEP_TRAVEL, "lean_targets_deg": LEAN, "phase_sources": sources, "checks": checks,
            "hit_beats": "phase 4 (variants 0-2) and phase 7 (variant 3; the strike frame 8 follows)",
            "carrier": "slots 290-481, 8 phases x 8 facings x 3 pitches (pitch blocks are B2), delay 2"}
    b1.save_state(STATE, {"Hoplite_B1_Melee_Phases": (list(range(1, 9)), phases)}, meta)
    labels = [f"{k}  {'guard' if k in (1, 5) else ['', '', 'draw', 'draw', 'thrust', '', 'raise', 'cocked', 'strike'][k]}"
              for k in range(1, 9)]
    block = b1.render_views(ctx, STATE, phases, labels)
    sequence = [(k - 1, 3) for v in VARIANTS for k in v]
    movie = b1.render_mp4(ctx, STATE, phases, sequence, loops=3)
    b1.write_render_manifest(STATE, [block], {
        "title": "Hoplite B1 melee: thrust 1-4 and overhead blow 5-8 (carrier 290-481, level pitch)",
        "notes": [f"Phase sources: " + "; ".join(f"{k} {v}" for k, v in sources.items()) + ".",
                  f"Keep {KEEP}; draw back takes 0.4 of OverhandThrow's chest turn; lean targets {LEAN}. Lead step "
                  f"{checks['lead_step_m']} m. Right hand forward: thrust {checks['right_hand_travel_m']['thrust_1_to_4']} m, "
                  f"overhead {checks['right_hand_travel_m']['overhead_7_to_8']} m.",
                  f"Chest yaw {twist} deg, lean {lean} deg. Largest joint move per played step (px): {moves}.",
                  "Right arm = donors (B2: weapon-led spear line); left arm = carry pose held still (B2: shield "
                  "layer). Hit beats: phase 4, and phase 7 in variant 3. Movie: the 4 variants in turn at 3 updates "
                  "per entry, 40 fps."],
        "movie": movie, "per_row": 8})
    print("## checks", checks)


if __name__ == "__main__":
    main()
