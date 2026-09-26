"""Stage B2 walk: the equipped Hoplite on the uniform-scale base, 16 phases + 16 x frames per stride.

Same motion method as build_walk.py (UAL1 Walk_Loop, 32 samples evenly in time, feet locked to a
moving ground), with the full upright layer from the approved guard idle. The spear is weapon-led:
held vertical at the approved carry grip, raised WALK_LIFT so its butt clears the ground at every
sample, riding the chest's bob plus 15 % of the donor's own hand swing; the right arm is solved to it.
The shield arm keeps the approved carry pose with a little of the donor's swing.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b2_walk.py
then:  py -3 art/hoplite/actions/b1_sheet.py walk b2
"""

import statistics
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402

STATE = "walk"
DONOR = ("UAL1", "Walk_Loop")
KEEP = {"core": 1.0, "legs": 1.0, "spine": 0.7, "neck": 0.5, "arm_r": 0.25, "arm_l": 0.2}
PHASES, SAMPLES, EASE = 16, 32, 3
WALK_LIFT = 0.05           # the spear rides 5 cm higher than at the idle, as the approved walk did
SWING = 0.15               # share of the donor's hand swing (relative to the chest) the spear grip keeps
APPROVED = ("Byzantine_Walk_Carry", [0, 8, 16, 24])


def ground_speed(ctx, poses):
    mw = ctx.rig.matrix_world
    rows = []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        rows.append({s: (mw @ ctx.rig.pose.bones[f"foot_{s}"].head, b1.sole_min(ctx, s)) for s in "lr"})
    speeds = [rows[(i + 1) % len(rows)][s][0].y - rows[i][s][0].y for i in range(len(rows)) for s in "lr"
              if rows[i][s][1] - b1.GROUND_Z < 0.02 and rows[(i + 1) % len(rows)][s][1] - b1.GROUND_Z < 0.02]
    return statistics.median(speeds)


def point(ctx, pose, bone, tail=False):
    b1.apply_pose(ctx, pose)
    pb = ctx.rig.pose.bones[bone]
    return ctx.rig.matrix_world @ (pb.tail if tail else pb.head)


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    moved = b2.attach_spear_to_palm(ctx)
    refs = b1.references(ctx)
    action, first, last = ctx.retarget(*DONOR)
    times = [first + (last - first) * k / SAMPLES for k in range(SAMPLES)]
    donor = b1.sample(ctx, action, times)
    ref_i = b1.closest_to_mean(donor)
    ref = donor[ref_i]
    pres, upright = b1.upright_full(ctx, ref, refs["chain_rot"])
    posture = b1.posture_from(ref, pres, refs["arms"])
    layered = b1.calibrate(ctx, [b1.layer(p, ref, posture, KEEP) for p in donor], refs["calibration_dz"])
    speed = ground_speed(ctx, layered)
    locked, lock = b1.lock_feet(ctx, layered, step_world=(0.0, speed, 0.0), cyclic=True, ease=EASE)

    # spear: the approved carry grip, relative to the chest, raised for walking, plus a little swing
    guard = refs["guard_pose"]
    b1.apply_pose(ctx, guard)
    carry = b2.spear_world(ctx)
    grip0 = (carry @ b2.L(b2.GRIP)).translation
    chest0 = point(ctx, guard, "spine_03")
    swing_src = [b1.layer(p, ref, posture, dict(KEEP, arm_r=1.0)) for p in donor]
    rel = np.array([-(point(ctx, p, "hand_r") - point(ctx, p, "spine_03")).y for p in swing_src])
    rel -= rel.mean()
    phases_all, reports = [], []
    for k, pose in enumerate(locked):
        grip = grip0 + (point(ctx, pose, "spine_03") - chest0) + Vector((0.0, -SWING * rel[k], WALK_LIFT))
        out, rep = b2.place_spear(ctx, pose, grip, (0.0, 0.0, 1.0), carry, rolls=range(-30, 31, 10))
        phases_all.append(out)
        reports.append(rep)
    phases, xs = phases_all[0::2], phases_all[1::2]
    ppm = b2.game_ppm(ctx, refs["guard_pose"])
    pairs = {}
    for name in ("Male_Peasant_Legs", "Male_Peasant_Feet"):
        worst = 0
        for pose in phases_all:
            b1.apply_pose(ctx, pose)
            worst = max(worst, b1.ac.overlap_pairs(ctx.props[b2.SHIELD], bpy_obj(name)))
        pairs[name] = worst
    approved = b2.approved_poses(ctx, *APPROVED)
    checks = {"spear_moved_to_palm_mm": moved, "upright": upright, "feet": lock,
              "ground_speed_mm_per_sample": round(speed * 1000, 1), "stride_per_cycle_m": round(speed * SAMPLES, 3),
              "props": b2.prop_report(ctx, phases_all), "shield_overlap_pairs_max": pairs,
              "spear_arm": {"wrist_bend_deg_max": max(r["wrist_bend_deg"] for r in reports),
                            "spear_miss_mm_max": max(r["spear_miss_mm"] for r in reports),
                            "hand_swing_m": round(float(SWING * (rel.max() - rel.min())), 3)},
              "max_step_deg": b1.max_step_deg(phases_all, cyclic=True), "game_px_per_m": round(ppm, 2)}
    meta = {"base": b2.BASE.name, "donor": {"library": DONOR[0], "clip": DONOR[1], "frames": [first, last]},
            "keep": KEEP, "walk_lift_m": WALK_LIFT, "swing_share": SWING, "sample_times": [round(t, 3) for t in times],
            "checks": checks, "carrier": "slots 0-127 (+x), 16 phases x 8 facings, one phase per movement step"}
    b2.save_state(STATE, {"Hoplite_B2_Walk": ([round(t, 4) for t in times] + [last], phases_all + [phases_all[0]]),
                          "Hoplite_B2_Walk_Phases": (list(range(PHASES)), phases),
                          "Hoplite_B2_Walk_X": (list(range(PHASES)), xs)}, meta)
    game = {"g1": ppm, "g3": ppm}
    block_p = b1.render_views(ctx, STATE, phases, [f"{p}  f{times[2 * p]:.1f}" for p in range(PHASES)], tag="phase",
                              ppm=game)
    block_x = b1.render_views(ctx, STATE, xs, [f"{p}x  f{times[2 * p + 1]:.2f}" for p in range(PHASES)], tag="x",
                              ppm=game)
    block_p["heading"], block_x["heading"] = "phases 0-15", "x frames (halfway to the next phase)"
    compare = b2.render_compare(ctx, STATE, approved, [f"approved f{f}" for f in APPROVED[1]],
                                [phases[0], phases[4], phases[8], phases[12]],
                                ["B2 phase 0", "B2 phase 4", "B2 phase 8", "B2 phase 12"], ppm,
                                "approved walk carry vs B2 walk (same moments of the stride)")
    b1.PPM["mp4"] = 200.0
    movie = b1.render_mp4(ctx, STATE, phases_all, [(k, 2 if k % 2 == 0 else 1) for k in range(SAMPLES)], loops=4,
                          name="b2_walk")
    b1.write_render_manifest(STATE, [block_p, block_x, compare], {
        "title": "Hoplite B2 walk, equipped: 16 phases + 16 x frames per stride (carrier 0-127 + x)",
        "notes": [f"UAL1 Walk_Loop, 32 samples evenly in time; upright layer from the approved guard idle; keep {KEEP}.",
                  f"Spear weapon-led: vertical at the approved carry grip raised {WALK_LIFT * 100:.0f} cm, riding the "
                  f"chest plus {SWING:.0%} of the donor's hand swing; butt {checks['props']['spear_butt_mm']} mm above "
                  f"ground; shield low edge {checks['props']['shield_low_mm']} mm.",
                  f"Feet locked to a ground moving {speed * 1000:.1f} mm per sample (stride {speed * SAMPLES:.2f} m per "
                  f"cycle); drift {lock['planted_drift_mm']} mm. Game views at {ppm:.1f} px/m, the shared B2 scale "
                  f"(approved guard idle's helmet top at the native 84.5 px)."],
        "movie": movie, "per_row": 16})
    print("## checks", checks)


def bpy_obj(name):
    import bpy
    return bpy.data.objects[name]


if __name__ == "__main__":
    main()
