"""Stage B1 idle: UAL2 Idle_Shield_Loop in the staggered stance, 30 front-facing phases.

Carrier (../CARRIER_PIKEMAN.md, "Idle"): slots 192-221, one facing (front), delay 0, played by the
tables 1-15, 15-1, 1-30, 30-15, 16-30, 29-1 (or 1-30, 30-1 and a hold). Every frame is shown forwards
and backwards, so the 30 phases are one monotonic half-breath, from the donor's lean minimum to its
maximum, spaced by motion (playbook 5.9).

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/shared_humanoid.blend --python art/hoplite/actions/build_idle.py
then:  py -3 art/hoplite/actions/b1_sheet.py idle
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402

STATE = "idle"
DONOR = ("UAL2", "Idle_Shield_Loop")
KEEP = {"core": 1.0, "legs": 1.0, "spine": 0.7, "neck": 0.5, "arm_r": 0.2, "arm_l": 0.5}
PHASES = 30
TABLE = (list(range(1, 16)) + list(range(15, 0, -1)) + list(range(1, 31)) + list(range(30, 14, -1))
         + list(range(16, 31)) + list(range(29, 0, -1)))      # bit 0 clear, 120 entries, delay 0


def main():
    ctx = b1.Ctx()
    refs = b1.references(ctx)
    action, first, last = ctx.retarget(*DONOR)
    donor = b1.sample(ctx, action, range(first, last + 1))
    ref_i = b1.closest_to_mean(donor[:-1])
    ref = donor[ref_i]
    pres, upright = b1.upright(ctx, ref, refs["tilt_targets"])
    posture = b1.posture_from(ref, pres, refs["arms"])
    layered = b1.calibrate(ctx, [b1.layer(p, ref, posture, KEEP) for p in donor], refs["calibration_dz"])
    locked, lock = b1.lock_feet(ctx, layered, cyclic=False, pins=refs["canonical_ankles"])

    leans = []
    for pose in locked[:-1]:
        b1.apply_pose(ctx, pose)
        leans.append(b1.lean_deg(ctx.rig))
    lo = min(range(len(leans)), key=lambda i: leans[i])
    hi = max(range(lo, len(leans)), key=lambda i: leans[i])
    picks, travel = b1.pick_by_motion(ctx, locked, PHASES, start=lo, end=hi)
    phases = [b1.interp(locked, t) for t in picks]

    b1.apply_pose(ctx, phases[0])
    checks = {
        "upright": upright,
        "lean_target_deg": round(refs["lean_target"], 2), "gaze_target_deg": round(refs["gaze_target"], 2),
        "lean_range_deg": [round(min(leans), 2), round(max(leans), 2)],
        "half_breath_frames": [lo, hi], "motion_m": round(travel, 4),
        "feet": lock, "stance_match_mm": b1.stance_match(ctx, phases[0], refs["canonical_ankles"]),
        "loop_first_last_deg": round(b1.pose_angle(locked[0], locked[-1]), 3),
        "max_step_deg": b1.max_step_deg(phases),
        "joints_phase1": b1.knee_elbow(ctx, phases[0]),
        "head_top_px_facing3": b1.head_top_px(ctx, phases[0], 3),
        "calibration_dz_mm": round(refs["calibration_dz"] * 1000, 1),
    }
    meta = {"donor": {"library": DONOR[0], "clip": DONOR[1], "frames": [first, last], "reference_frame": ref_i},
            "keep": KEEP, "phase_source_frames": [round(t, 3) for t in picks], "checks": checks,
            "carrier": "slots 192-221, 1 facing (front), delay 0, ping-pong tables"}
    b1.save_state(STATE, {"Hoplite_B1_Idle": (list(range(first, last + 1)), locked),
                          "Hoplite_B1_Idle_Phases": (list(range(1, PHASES + 1)), phases)}, meta)
    labels = [f"{i + 1}  f{t:.1f}" for i, t in enumerate(picks)]
    block = b1.render_views(ctx, STATE, phases, labels)
    movie = b1.render_mp4(ctx, STATE, phases, [(p - 1, 1) for p in TABLE])
    b1.write_render_manifest(STATE, [block], {
        "title": "Hoplite B1 idle: 30 front-facing phases (carrier 192-221, played back and forth)",
        "notes": [f"Donor UAL2 Idle_Shield_Loop, one half-breath f{lo}-f{hi} spaced by motion; keep {KEEP}.",
                  f"Upright layer (approved guard tilt per bone): {upright['turn_deg']}; lean "
                  f"{checks['lean_range_deg']} deg (guard {checks['lean_target_deg']}), gaze {upright['gaze_after']} deg "
                  f"(guard {checks['gaze_target_deg']}).",
                  f"Feet pinned to the canonical stance: drift {lock['planted_drift_mm']} mm, sole min "
                  f"{lock['sole_min_mm']} mm above ground; head top {checks['head_top_px_facing3']} px above the pivot "
                  f"(native Pikeman helmet top 84-85 px). Arms: approved carry pose (B2 replaces)."],
        "movie": movie, "per_row": 15})
    print("## checks", checks)


if __name__ == "__main__":
    main()
