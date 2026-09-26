"""Stage B3 idle: the B2 idle (b2_idle.py) with B3's grip, the pinky curled round the shaft (item 1).

Motion, carry and checks are b2_idle's: UAL2 Idle_Shield_Loop, one half-breath spaced by motion, the
spear vertical at grip-wrap's neutral carry, the arm re-solved each phase for the straightest wrist.
Later B3 states start from this file's phase 1 (the standing guard with the B3 grip).

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b3_idle.py
then:  py -3 art/hoplite/actions/b1_sheet.py idle b3
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b3_common  # noqa: E402,F401  (B3 grip, b3/ and _work/b3/)
import b2_idle  # noqa: E402

STATE = "idle"


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    moved = b2.attach_spear_to_palm(ctx)
    refs = b1.references(ctx)
    ref_carry = b2.carry_reference(ctx, refs["guard_pose"])
    action, first, last = ctx.retarget(*b2_idle.DONOR)
    donor = b1.sample(ctx, action, range(first, last + 1))
    ref = donor[b1.closest_to_mean(donor[:-1])]
    pres, upright = b1.upright_full(ctx, ref, refs["chain_rot"])
    posture = b1.posture_from(ref, pres, refs["arms"])
    layered = b1.calibrate(ctx, [b1.layer(p, ref, posture, b2_idle.KEEP) for p in donor], refs["calibration_dz"])
    locked, lock = b1.lock_feet(ctx, layered, pins=refs["canonical_ankles"])
    leans = []
    for pose in locked[:-1]:
        b1.apply_pose(ctx, pose)
        leans.append(b1.lean_deg(ctx.rig))
    lo = min(range(len(leans)), key=lambda i: leans[i])
    hi = max(range(lo, len(leans)), key=lambda i: leans[i])
    picks, _travel = b1.pick_by_motion(ctx, locked, b2_idle.PHASES, start=lo, end=hi)
    phases, reports = [], []
    for t in picks:
        pose, rep, _lift = b2_idle.carry(ctx, b1.interp(locked, t), ref_carry)
        phases.append(pose)
        reports.append(rep)

    ppm = b2.game_ppm(ctx, refs["guard_pose"])
    grip = b2.grip_checks(ctx, phases)
    checks = {"spear_moved_to_palm_mm": moved, "grip": grip, "grip_height_m": round(ctx.grip_height, 4),
              "spear_arm": {"axis_off_deg_max": max(r["axis_off_deg"] for r in reports),
                            "grip_miss_mm_max": max(r["grip_miss_mm"] for r in reports),
                            "body_pen_max": max(r["body_pen"] for r in reports)},
              "upright": upright, "feet": lock, "props": b2.prop_report(ctx, phases),
              "stance_match_mm": b1.stance_match(ctx, phases[0], refs["canonical_ankles"]),
              "game_px_per_m": round(ppm, 2), "max_step_deg": b1.max_step_deg(phases)}
    meta = {"base": b2.BASE.name, "grip_file": b2.GRIP_FILE.name, "carry": b2.CARRY,
            "donor": {"library": b2_idle.DONOR[0], "clip": b2_idle.DONOR[1], "frames": [first, last]},
            "keep": b2_idle.KEEP, "phase_source_frames": [round(t, 3) for t in picks], "checks": checks,
            "carrier": "slots 192-221, 1 facing (front), delay 0, ping-pong tables"}
    b2.save_state(STATE, {"Hoplite_B3_Idle": (list(range(first, last + 1)), locked),
                          "Hoplite_B3_Idle_Phases": (list(range(1, b2_idle.PHASES + 1)), phases)}, meta)
    labels = [f"{i + 1}" for i in range(len(phases))]
    block = b1.render_views(ctx, STATE, phases, labels, ppm={"g1": ppm, "g3": ppm})
    b1.PPM["mp4"] = 200.0
    movie = b1.render_mp4(ctx, STATE, phases, [(p - 1, 1) for p in b2_idle.TABLE], name="b3_idle")
    b1.write_render_manifest(STATE, [block], {
        "title": "Hoplite B3 idle: B2's idle with the pinky curled round the shaft (30 phases, carrier 192-221)",
        "notes": [f"Power grip, B3 digits: wrist {min(grip['wrist_bend_deg']):.1f}-{grip['wrist_bend_deg_max']:.1f} deg "
                  f"from straight (limit 8), knuckle row {grip['knuckle_deg_max']:.1f} deg off the shaft at most "
                  f"(limit 5). The fist close-up before / after: review/b3_pinky_hands.png.",
                  f"Game views at {ppm:.1f} px/m; the movie plays the Pikeman's idle table at 40 updates per second."],
        "movie": movie, "per_row": 15})
    print("## checks", {k: v for k, v in checks.items() if k != "grip"})
    print("## grip", grip)


if __name__ == "__main__":
    main()
