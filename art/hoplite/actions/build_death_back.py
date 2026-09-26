"""Stage B1 backward death: UAL1 Death01, 24 phases (23 of motion, then the body on the ground).

Carrier (../CARRIER_PIKEMAN.md, "Deaths"): slots 602-793 (clean) and 794-985 (the arrow variant, B2),
8 facings, delay 2, phases 1-23 once each, then phase 24 held for 60 entries before the fade.
Death01 (Stage A, phases.json): the knees buckle f0-f14, the body topples backward f15-f27, the pelvis
lands at f28, the back at f33, the head at f35-f36, the arms at f37, the legs settle by f45.

The upright layer and the carry-pose arms fade out between the buckle (f14) and the landing (f28), so
the body on the ground keeps the donor's shape. Phases are spaced by motion with a 30 % share of time,
so the topple keeps some acceleration. Spear and shield release are B2.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/shared_humanoid.blend --python art/hoplite/actions/build_death_back.py
then:  py -3 art/hoplite/actions/b1_sheet.py death_back
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402

STATE = "death_back"
DONOR = ("UAL1", "Death01")
KEEP = {"core": 1.0, "legs": 1.0, "spine": 0.7, "neck": 0.5, "arm_r": 0.3, "arm_l": 0.3}
LAST = 45                  # still from here; the carrier holds phase 24
FADE = (14, 28)            # posture layer fades from the knee buckle to the pelvis landing
PHASES = 24
TIME_WEIGHT = 0.3


def main():
    ctx = b1.Ctx()
    refs = b1.references(ctx)
    action, first, _last = ctx.retarget(*DONOR)
    donor = b1.sample(ctx, action, range(first, LAST + 1))
    ref = donor[0]
    pres, upright = b1.upright(ctx, ref, refs["tilt_targets"])
    posture = b1.posture_from(ref, pres, refs["arms"])
    layered = []
    for t, pose in enumerate(donor):
        w = 1.0 - b1.smoothstep(FADE[0], FADE[1], t)
        post, keep = b1.fade(posture, KEEP, ref, w)
        layered.append(b1.layer(pose, ref, post, keep))
    layered = b1.calibrate(ctx, layered, refs["calibration_dz"])
    locked, lock = b1.lock_feet(ctx, layered, pins=refs["canonical_ankles"])
    grounded, floor = b1.body_floor(ctx, locked)
    picks, travel = b1.pick_by_motion(ctx, grounded, PHASES, start=0, end=LAST, time_weight=TIME_WEIGHT)
    phases = [b1.interp(grounded, t) for t in picks]

    pelvis_z = []
    for pose in phases:
        b1.apply_pose(ctx, pose)
        pelvis_z.append(round((ctx.rig.matrix_world @ ctx.rig.pose.bones["pelvis"].head).z, 3))
    checks = {
        "upright": upright, "feet": lock, "floor": floor,
        "stance_match_mm_phase1": b1.stance_match(ctx, phases[0], refs["canonical_ankles"]),
        "lowest_point_mm_per_phase": [b1.lowest_mm(ctx, p) for p in phases],
        "skirt_lowest_mm_per_phase": [b1.skirt_mm(ctx, p) for p in phases],
        "pelvis_z_per_phase": pelvis_z,
        "max_step_deg": b1.max_step_deg(phases), "motion_m": round(travel, 3),
    }
    meta = {"donor": {"library": DONOR[0], "clip": DONOR[1], "frames": [first, LAST]}, "keep": KEEP,
            "posture_fade_frames": FADE, "time_weight": TIME_WEIGHT,
            "phase_source_frames": [round(t, 2) for t in picks], "checks": checks,
            "carrier": "slots 602-793 (and 794-985 with the arrow, B2), 24 phases x 8 facings, delay 2, "
                       "1-23 once, 24 held 60 entries"}
    b1.save_state(STATE, {"Hoplite_B1_Death_Back": (list(range(first, LAST + 1)), grounded),
                          "Hoplite_B1_Death_Back_Phases": (list(range(1, PHASES + 1)), phases)}, meta)
    labels = [f"{i + 1}  f{t:.1f}" for i, t in enumerate(picks)]
    block = b1.render_views(ctx, STATE, phases, labels)
    b1.write_render_manifest(STATE, [block], {
        "title": "Hoplite B1 death, backward fall: 24 phases (carrier 602-793 and 794-985)",
        "notes": [f"Donor UAL1 Death01 f0-f{LAST}; phases spaced by motion with {TIME_WEIGHT:.0%} time; phase 24 "
                  f"(f{picks[-1]:.0f}) is held as the body on the ground.",
                  f"Upright layer and carry-pose arms fade out f{FADE[0]}-f{FADE[1]}; keep {KEEP} before the fade.",
                  f"Feet pinned to the canonical stance until they lift: drift {lock['planted_drift_mm']} mm; "
                  f"body kept above ground (lift up to {floor['body_lift_max_mm']} mm; lowest before "
                  f"{floor['lowest_before_mm']} mm). Spear and shield release: B2."],
        "per_row": 12})
    print("## checks", checks)


if __name__ == "__main__":
    main()
