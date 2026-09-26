"""Stage B1 walk: UAL1 Walk_Loop, 16 phases per stride plus the 16 midpoint `x` frames.

Carrier (../CARRIER_PIKEMAN.md, "Walk"): slots 0-127 plus 0x-127x, 8 facings. The phase advances once
per movement step (about 3 updates at the Pikeman's speed 2, so 1.2 s per 16-phase cycle), and one
cycle is one full stride of two steps. Because the ground moves under the feet at a constant rate,
the phases must be evenly spaced in time (the one exception to playbook 5.9's "space by motion"), and
each `x` frame is the pose halfway between phase p and p + 1.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/shared_humanoid.blend --python art/hoplite/actions/build_walk.py
then:  py -3 art/hoplite/actions/b1_sheet.py walk
"""

import statistics
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402

STATE = "walk"
DONOR = ("UAL1", "Walk_Loop")
KEEP = {"core": 1.0, "legs": 1.0, "spine": 0.7, "neck": 0.5, "arm_r": 0.25, "arm_l": 0.35}
PHASES = 16
SAMPLES = 2 * PHASES               # phase p at sample 2p, its x frame at sample 2p + 1
EASE = 3                           # samples (1.25 frames each) to ease a pin in and out


def ground_speed(ctx, poses):
    """Backward speed of a planted foot per sample, from the donor's low-sole samples (median)."""
    mw = ctx.rig.matrix_world
    n = len(poses)
    rows = []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        rows.append({s: (mw @ ctx.rig.pose.bones[f"foot_{s}"].head, b1.sole_min(ctx, s)) for s in "lr"})
    speeds = []
    for i in range(n):
        for s in "lr":
            (p0, z0), (p1, z1) = rows[i][s], rows[(i + 1) % n][s]
            if z0 - b1.GROUND_Z < 0.02 and z1 - b1.GROUND_Z < 0.02:
                speeds.append(p1.y - p0.y)
    return statistics.median(speeds), len(speeds)


def seam(ctx, poses):
    """Acceleration of pelvis and head across the loop seam against the rest of the cycle (m/sample^2)."""
    pts = np.array([b1.joints(ctx, p)[[0, 2]] for p in poses])      # pelvis, Head
    vel = np.roll(pts, -1, axis=0) - pts
    acc = np.linalg.norm(vel - np.roll(vel, 1, axis=0), axis=2)      # acc[i]: change of velocity at sample i
    return {"seam_mm": [round(float(v) * 1000, 2) for v in acc[0]],
            "median_mm": [round(float(v) * 1000, 2) for v in np.median(acc, axis=0)],
            "max_mm": [round(float(v) * 1000, 2) for v in acc.max(axis=0)]}


def main():
    ctx = b1.Ctx()
    refs = b1.references(ctx)
    action, first, last = ctx.retarget(*DONOR)
    cycle = last - first
    times = [first + cycle * k / SAMPLES for k in range(SAMPLES)]
    donor = b1.sample(ctx, action, times)
    ref_i = b1.closest_to_mean(donor)
    ref = donor[ref_i]
    pres, upright = b1.upright(ctx, ref, refs["tilt_targets"])
    posture = b1.posture_from(ref, pres, refs["arms"])
    layered = b1.calibrate(ctx, [b1.layer(p, ref, posture, KEEP) for p in donor], refs["calibration_dz"])
    speed, used = ground_speed(ctx, layered)
    step = (0.0, speed, 0.0)
    seam_before = seam(ctx, layered)
    locked, lock = b1.lock_feet(ctx, layered, step_world=step, cyclic=True, ease=EASE)
    seam_after = seam(ctx, locked)
    phases, xs = locked[0::2], locked[1::2]

    leans = []
    for pose in locked:
        b1.apply_pose(ctx, pose)
        leans.append(b1.lean_deg(ctx.rig))
    checks = {
        "upright": upright, "lean_range_deg": [round(min(leans), 2), round(max(leans), 2)],
        "ground_speed_m_per_sample": round(speed, 5), "ground_speed_samples": used,
        "stride_per_cycle_m": round(speed * SAMPLES, 3),
        "feet": lock, "seam_before": seam_before, "seam_after": seam_after,
        "max_step_deg": b1.max_step_deg(locked, cyclic=True),
        "max_step_deg_before_lock": b1.max_step_deg(layered, cyclic=True),
        "loop_last_to_first_deg": round(b1.pose_angle(locked[-1], locked[0]), 2),
        "joints_phase0": b1.knee_elbow(ctx, phases[0]),
    }
    meta = {"donor": {"library": DONOR[0], "clip": DONOR[1], "frames": [first, last], "reference_sample": ref_i},
            "keep": KEEP, "sample_times": [round(t, 3) for t in times], "checks": checks,
            "carrier": "slots 0-127 (+x), 16 phases x 8 facings, one phase per movement step"}
    b1.save_state(STATE, {"Hoplite_B1_Walk": ([round(t, 4) for t in times] + [last], locked + [locked[0]]),
                          "Hoplite_B1_Walk_Phases": (list(range(PHASES)), phases),
                          "Hoplite_B1_Walk_X": (list(range(PHASES)), xs)}, meta)
    block_p = b1.render_views(ctx, STATE, phases, [f"{p}  f{times[2 * p]:.1f}" for p in range(PHASES)], tag="phase")
    block_x = b1.render_views(ctx, STATE, xs, [f"{p}x  f{times[2 * p + 1]:.2f}" for p in range(PHASES)], tag="x")
    block_p["heading"], block_x["heading"] = "phases 0-15", "x frames (halfway to the next phase)"
    movie = b1.render_mp4(ctx, STATE, locked, [(k, 2 if k % 2 == 0 else 1) for k in range(SAMPLES)], loops=4)
    b1.write_render_manifest(STATE, [block_p, block_x], {
        "title": "Hoplite B1 walk: 16 phases + 16 x frames per stride (carrier 0-127 + x, one phase per step)",
        "notes": [f"Donor UAL1 Walk_Loop f0-f40, 32 samples evenly in time (phase p = f{2.5:.1f}p, x = +1.25); "
                  f"keep {KEEP}.",
                  f"Upright layer per bone {upright['turn_deg']}; lean {checks['lean_range_deg']} deg. "
                  f"Ground moves {speed * 1000:.1f} mm per sample: stride {checks['stride_per_cycle_m']} m per cycle.",
                  f"Feet locked to the moving ground: planted drift {lock['planted_drift_mm']} mm, sole min "
                  f"{lock['sole_min_mm']} mm, pelvis drop {lock['pelvis_drop_max_mm']} mm. Seam acceleration pelvis/head "
                  f"{seam_after['seam_mm']} mm against median {seam_after['median_mm']}.",
                  "Arms: approved carry pose (B2 replaces). Movie: phases 2 updates, x frames 1, at 40 fps."],
        "movie": movie, "per_row": 16})
    print("## checks", checks)


if __name__ == "__main__":
    main()
