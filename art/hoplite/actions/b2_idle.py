"""Stage B2 idle: the equipped Hoplite on the uniform-scale base, 30 front-facing phases.

Same motion method as build_idle.py (UAL2 Idle_Shield_Loop, one half-breath spaced by motion, upright
layer matched bone by bone to the approved guard idle, staggered stance pinned), now on the
uniform-scale spearman with helmet, cuirass, shield and spear. The spear rides the palm socket
(attach_spear_to_palm); the arms keep the approved carry pose with a little of the donor's breathing,
and the spear butt is kept at least 5 mm above the ground by lifting the grip along the shaft.
The review adds an approved-vs-new strip at true game size and a game-timed movie.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b2_idle.py
then:  py -3 art/hoplite/actions/b1_sheet.py idle b2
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
TABLE = (list(range(1, 16)) + list(range(15, 0, -1)) + list(range(1, 31)) + list(range(30, 14, -1))
         + list(range(16, 31)) + list(range(29, 0, -1)))
APPROVED = ("Byzantine_Spear_Guard_Idle", [0, 16, 45])


def clear_butt(ctx, pose):
    """Lift the grip along world Z (spear kept parallel) until the butt clears the ground."""
    b1.apply_pose(ctx, pose)
    butt, tip = b2.spear_points(ctx)
    short = b1.CONTACT_Z + BUTT_CLEAR - butt.z
    if short <= 0.0:
        return pose, 0.0
    frame = b2.spear_world(ctx)
    grip = (frame @ b2.L(b2.GRIP)).translation + Vector((0.0, 0.0, short))
    out, _rep = b2.place_spear(ctx, pose, grip, tip - butt, frame, rolls=[0])
    return out, short


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    moved = b2.attach_spear_to_palm(ctx)
    refs = b1.references(ctx)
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
    phases, lifts = [], []
    for t in picks:
        pose, lift = clear_butt(ctx, b1.interp(locked, t))
        phases.append(pose)
        lifts.append(round(lift * 1000, 1))

    ppm = b2.game_ppm(ctx, refs["guard_pose"])
    approved = b2.approved_poses(ctx, *APPROVED)
    checks = {"spear_moved_to_palm_mm": moved, "upright": upright,
              "lean_range_deg": [round(min(leans), 2), round(max(leans), 2)], "half_breath_frames": [lo, hi],
              "feet": lock, "stance_match_mm": b1.stance_match(ctx, phases[0], refs["canonical_ankles"]),
              "props": b2.prop_report(ctx, phases), "butt_lift_mm_max": max(lifts),
              "game_px_per_m": round(ppm, 2), "calibration_dz_mm": round(refs["calibration_dz"] * 1000, 1),
              "max_step_deg": b1.max_step_deg(phases)}
    meta = {"base": b2.BASE.name, "donor": {"library": DONOR[0], "clip": DONOR[1], "frames": [first, last]},
            "keep": KEEP, "phase_source_frames": [round(t, 3) for t in picks], "checks": checks,
            "carrier": "slots 192-221, 1 facing (front), delay 0, ping-pong tables"}
    b2.save_state(STATE, {"Hoplite_B2_Idle": (list(range(first, last + 1)), locked),
                          "Hoplite_B2_Idle_Phases": (list(range(1, PHASES + 1)), phases)}, meta)
    labels = [f"{i + 1}  f{t:.1f}" for i, t in enumerate(picks)]
    block = b1.render_views(ctx, STATE, phases, labels, ppm={"g1": ppm, "g3": ppm})
    compare = b2.render_compare(ctx, STATE, approved, [f"guard f{f}" for f in APPROVED[1]],
                                [phases[0], phases[14], phases[29]], ["B2 phase 1", "B2 phase 15", "B2 phase 30"],
                                ppm, "approved guard idle (square stance) vs B2 idle (staggered stance)")
    b1.PPM["mp4"] = 200.0
    movie = b1.render_mp4(ctx, STATE, phases, [(p - 1, 1) for p in TABLE], name="b2_idle")
    b1.write_render_manifest(STATE, [block, compare], {
        "title": "Hoplite B2 idle, equipped: 30 front-facing phases (carrier 192-221, played back and forth)",
        "notes": [f"Uniform-scale base; spear moved {moved} mm onto the palm socket (grip-wrap's grip replaces it). "
                  f"Donor UAL2 Idle_Shield_Loop, half-breath f{lo}-f{hi}; keep {KEEP}.",
                  f"Upright layer: spine, neck and head take the approved guard idle's full orientation (no chest turn "
                  f"or side tilt); lean {checks['lean_range_deg']} deg. Feet pinned "
                  f"to the staggered stance (drift {lock['planted_drift_mm']} mm).",
                  f"Spear butt {checks['props']['spear_butt_mm']} mm above ground (grip lifted up to {max(lifts)} mm); "
                  f"shield low edge {checks['props']['shield_low_mm']} mm. Game views at {ppm:.1f} px/m, the scale "
                  f"every B2 state shares: the approved guard idle's helmet top sits 84.5 px above the pivot, like "
                  f"the native Pikeman's."],
        "movie": movie, "per_row": 15})
    print("## checks", checks)


if __name__ == "__main__":
    main()
