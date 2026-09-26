"""Stage B2 idle: the equipped Hoplite on the uniform-scale base, 30 front-facing phases.

Same motion method as build_idle.py (UAL2 Idle_Shield_Loop, one half-breath spaced by motion, upright
layer matched bone by bone to the approved guard idle, staggered stance pinned), now on the
uniform-scale spearman with helmet, cuirass, shield and spear.

Right hand: grip-wrap's power grip (b2_common, power_grip_hand_local.json), fingers static. The carry is
grip-wrap's neutral arm (b2_common.CARRY: elbow 92 deg, forearm 13 deg above level, fist about 20 cm
above the placeholder carry), set on the approved guard idle and carried by the chest (spine_03) through
the breath; the spear stands vertical and the arm is re-solved each phase for the straightest wrist
(place_spear_line). The butt is kept at least 5 mm above the ground. The left arm keeps the approved
carry pose with a little of the donor's breathing.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b2_idle.py
then:  py -3 art/hoplite/actions/b1_sheet.py idle b2
       py -3 art/hoplite/actions/b1_sheet.py idle b2 hands
"""

import sys
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402

STATE = "idle"
DONOR = ("UAL2", "Idle_Shield_Loop")
KEEP = {"core": 1.0, "legs": 1.0, "spine": 0.7, "neck": 0.5, "arm_r": 0.2, "arm_l": 0.3}
PHASES = 30
BUTT_CLEAR = 0.005
CONE = 3.0                 # deg: the spear may lean this far where a vertical one needs a bent wrist
TABLE = (list(range(1, 16)) + list(range(15, 0, -1)) + list(range(1, 31)) + list(range(30, 14, -1))
         + list(range(16, 31)) + list(range(29, 0, -1)))
APPROVED = ("Byzantine_Spear_Guard_Idle", [0, 16, 45])
CLOSEUPS = [0, 7, 14, 21, 29]


def carry(ctx, pose, ref):
    """The spear arm on one phase: the carry grip riding the chest, the spear vertical, butt clear."""
    grip, pole = b2.carry_target(ctx, pose, ref)
    lift = max(0.0, b1.CONTACT_Z + BUTT_CLEAR - (grip.z - ctx.grip_height))
    grip = grip + Vector((0.0, 0.0, lift))
    out, rep = b2.place_spear_line(ctx, pose, grip, b2.UP, pole)
    if rep["wrist_bend_deg"] > b2.WRIST_LIMIT - 0.5:
        out, rep = b2.place_spear_line(ctx, pose, grip, b2.UP, pole, cone_deg=CONE)
    return out, rep, lift


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    moved = b2.attach_spear_to_palm(ctx)
    refs = b1.references(ctx)
    ref_carry = b2.carry_reference(ctx, refs["guard_pose"])
    action, first, last = ctx.retarget(*DONOR)
    donor = b1.sample(ctx, action, range(first, last + 1))
    ref_i = b1.closest_to_mean(donor[:-1])
    ref = donor[ref_i]
    pres, upright = b1.upright_full(ctx, ref, refs["chain_rot"])
    posture = b1.posture_from(ref, pres, refs["arms"])
    layered = b1.calibrate(ctx, [b1.layer(p, ref, posture, KEEP) for p in donor], refs["calibration_dz"])
    locked, lock = b1.lock_feet(ctx, layered, pins=refs["canonical_ankles"])
    leans = []
    for pose in locked[:-1]:
        b1.apply_pose(ctx, pose)
        leans.append(b1.lean_deg(ctx.rig))
    lo = min(range(len(leans)), key=lambda i: leans[i])
    hi = max(range(lo, len(leans)), key=lambda i: leans[i])
    picks, travel = b1.pick_by_motion(ctx, locked, PHASES, start=lo, end=hi)
    phases, lifts, reports = [], [], []
    for t in picks:
        pose, rep, lift = carry(ctx, b1.interp(locked, t), ref_carry)
        phases.append(pose)
        lifts.append(round(lift * 1000, 1))
        reports.append(rep)

    ppm = b2.game_ppm(ctx, refs["guard_pose"])
    approved = b2.approved_poses(ctx, *APPROVED)
    grip = b2.grip_checks(ctx, phases)
    b1.apply_pose(ctx, phases[0])
    pb = ctx.rig.pose.bones
    fist = ctx.rig.matrix_world @ pb["middle_01_r"].head
    b1.apply_pose(ctx, refs["guard_pose"])
    fist_approved = ctx.rig.matrix_world @ pb["middle_01_r"].head
    checks = {"spear_moved_to_palm_mm": moved, "grip": grip, "grip_height_m": round(ctx.grip_height, 4),
              "carry": {k: v for k, v in ref_carry["report"].items() if k not in ("grip", "spear")},
              "spear_arm": {"axis_off_deg_max": max(r["axis_off_deg"] for r in reports),
                            "elbow_bend_deg": [min(r["elbow_bend_deg"] for r in reports),
                                               max(r["elbow_bend_deg"] for r in reports)],
                            "forearm_twist_deg": [min(r["forearm_twist_deg"] for r in reports),
                                                  max(r["forearm_twist_deg"] for r in reports)],
                            "grip_miss_mm_max": max(r["grip_miss_mm"] for r in reports),
                            "body_pen_max": max(r["body_pen"] for r in reports)},
              "fist_above_approved_cm": round((fist.z - fist_approved.z) * 100, 1),
              "upright": upright, "lean_range_deg": [round(min(leans), 2), round(max(leans), 2)],
              "half_breath_frames": [lo, hi], "feet": lock,
              "stance_match_mm": b1.stance_match(ctx, phases[0], refs["canonical_ankles"]),
              "props": b2.prop_report(ctx, phases), "butt_lift_mm_max": max(lifts),
              "game_px_per_m": round(ppm, 2), "calibration_dz_mm": round(refs["calibration_dz"] * 1000, 1),
              "max_step_deg": b1.max_step_deg(phases)}
    meta = {"base": b2.BASE.name, "grip_file": b2.GRIP_FILE.name, "carry": b2.CARRY,
            "donor": {"library": DONOR[0], "clip": DONOR[1], "frames": [first, last]},
            "keep": KEEP, "phase_source_frames": [round(t, 3) for t in picks], "checks": checks,
            "carrier": "slots 192-221, 1 facing (front), delay 0, ping-pong tables"}
    b2.save_state(STATE, {"Hoplite_B2_Idle": (list(range(first, last + 1)), locked),
                          "Hoplite_B2_Idle_Phases": (list(range(1, PHASES + 1)), phases)}, meta)
    labels = [f"{i + 1}  f{t:.1f}" for i, t in enumerate(picks)]
    block = b1.render_views(ctx, STATE, phases, labels, ppm={"g1": ppm, "g3": ppm})
    compare = b2.render_compare(ctx, STATE, approved, [f"guard f{f}" for f in APPROVED[1]],
                                [phases[0], phases[14], phases[29]], ["B2 phase 1", "B2 phase 15", "B2 phase 30"],
                                ppm, "approved guard idle (placeholder grip) vs B2 idle (power grip)")
    hands = b2.render_hand_closeups(ctx, STATE, [phases[i] for i in CLOSEUPS],
                                    [f"phase {i + 1}  wrist {grip['wrist_bend_deg'][i]:.1f}" for i in CLOSEUPS],
                                    heading="idle: right fist, phases " + ", ".join(str(i + 1) for i in CLOSEUPS))
    b1.PPM["mp4"] = 200.0
    movie = b1.render_mp4(ctx, STATE, phases, [(p - 1, 1) for p in TABLE], name="b2_idle")
    grip_note = (f"Power grip: wrist {min(grip['wrist_bend_deg']):.1f}-{grip['wrist_bend_deg_max']:.1f} deg from "
                 f"straight (limit 8), knuckle row {grip['knuckle_deg_max']:.1f} deg off the shaft at most (limit 5); "
                 f"spear gripped {ctx.grip_height:.3f} m above the butt.")
    b1.write_render_manifest(STATE, [block, compare], {
        "title": "Hoplite B2 idle, equipped, power grip: 30 front-facing phases (carrier 192-221, played back and forth)",
        "notes": [grip_note,
                  f"Carry: grip-wrap's neutral arm (elbow {checks['carry']['elbow_bend_deg']:.0f} deg, forearm 13 deg "
                  f"above level), fist {checks['fist_above_approved_cm']} cm above the approved placeholder carry; "
                  f"spear vertical, butt {checks['props']['spear_butt_mm']} mm above ground.",
                  f"Donor UAL2 Idle_Shield_Loop, half-breath f{lo}-f{hi}; keep {KEEP}. Upright layer from the approved "
                  f"guard idle; lean {checks['lean_range_deg']} deg; feet pinned (drift {lock['planted_drift_mm']} mm).",
                  f"Shield low edge {checks['props']['shield_low_mm']} mm. Game views at {ppm:.1f} px/m, the scale "
                  f"every B2 state shares (the approved guard idle's helmet top 84.5 px above the pivot)."],
        "movie": movie, "per_row": 15})
    b2.write_hands_manifest(STATE, [hands], "Hoplite B2 idle: the right fist on the spear (power grip)",
                            [grip_note, "Tiles centred on the grip socket; the finger-side camera is clipped 5 mm short "
                                        "of the hand so the body, left arm and shield do not hide it."], per_row=5)
    print("## checks", {k: v for k, v in checks.items() if k != "grip"})
    print("## grip", grip)


if __name__ == "__main__":
    main()
