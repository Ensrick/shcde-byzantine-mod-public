"""Stage B2 walk: the equipped Hoplite on the uniform-scale base, 16 phases + 16 x frames per stride.

Same motion method as build_walk.py (UAL1 Walk_Loop, 32 samples evenly in time, feet locked to a
moving ground), with the full upright layer from the approved guard idle.

Right hand: grip-wrap's power grip, fingers static. The spear is weapon-led: vertical, its grip at the
standing carry (b2_common.CARRY, grip-wrap's neutral arm) carried by the chest (spine_03) plus 15 % of
the donor's own hand swing; the right arm is re-solved each sample for the straightest wrist
(place_spear_line). The fist keeps the idle's height above the chest; the grip slides along the shaft
(a lower grip height) so the butt clears the ground by 10 mm at the lowest sample. The shield arm keeps
the approved carry pose with a little of the donor's swing.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b2_walk.py
then:  py -3 art/hoplite/actions/b1_sheet.py walk b2
       py -3 art/hoplite/actions/b1_sheet.py walk b2 hands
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
SWING = 0.15               # share of the donor's hand swing (relative to the chest) the spear grip keeps
BUTT_CLEAR = 0.010         # the butt's clearance above the ground at the lowest sample
CONE = 3.0
APPROVED = ("Byzantine_Walk_Carry", [0, 8, 16, 24])
CLOSEUPS = list(range(0, PHASES, 2))       # 8 phases through the stride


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
    ref_carry = b2.carry_reference(ctx, refs["guard_pose"])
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

    # spear: the carry grip riding the chest, plus a little of the donor's hand swing
    swing_src = [b1.layer(p, ref, posture, dict(KEEP, arm_r=1.0)) for p in donor]
    rel = np.array([-(point(ctx, p, "hand_r") - point(ctx, p, "spine_03")).y for p in swing_src])
    rel -= rel.mean()
    phases_all, reports, grips = [], [], []
    for k, pose in enumerate(locked):
        grip, pole = b2.carry_target(ctx, pose, ref_carry)
        grip = grip + Vector((0.0, -SWING * rel[k], 0.0))
        out, rep = b2.place_spear_line(ctx, pose, grip, b2.UP, pole)
        if rep["wrist_bend_deg"] > b2.WRIST_LIMIT - 0.5:
            out, rep = b2.place_spear_line(ctx, pose, grip, b2.UP, pole, cone_deg=CONE)
        phases_all.append(out)
        reports.append(rep)
        grips.append(grip)
    # grip height: the butt clears the ground at the lowest sample; the fist stays where the carry puts it
    low = min(b2.spear_points(ctx, r["spear"])[0].z for r in reports)
    slide = max(0.0, b1.CONTACT_Z + BUTT_CLEAR - low)
    b2.attach_spear_to_palm(ctx, b2.GRIP_HEIGHT - slide)
    phases, xs = phases_all[0::2], phases_all[1::2]
    ppm = b2.game_ppm(ctx, refs["guard_pose"])
    pairs = {}
    for name in ("Male_Peasant_Legs", "Male_Peasant_Feet"):
        worst = 0
        for pose in phases_all:
            b1.apply_pose(ctx, pose)
            worst = max(worst, b1.ac.overlap_pairs(ctx.props[b2.SHIELD], bpy_obj(name)))
        pairs[name] = worst
    masks = b2.arm_masks(ctx)
    spear_body = max(b2.prop_overlaps(ctx, p, masks)["spear_body"] for p in phases_all)
    grip = b2.grip_checks(ctx, phases_all)
    approved = b2.approved_poses(ctx, *APPROVED)
    fist = np.array([list(g) for g in grips])
    checks = {"spear_moved_to_palm_mm": moved, "grip": grip, "grip_height_m": round(ctx.grip_height, 4),
              "grip_slide_m": round(slide, 4), "upright": upright, "feet": lock,
              "ground_speed_mm_per_sample": round(speed * 1000, 1), "stride_per_cycle_m": round(speed * SAMPLES, 3),
              "props": b2.prop_report(ctx, phases_all), "shield_overlap_pairs_max": pairs,
              "spear_body_pairs_max": spear_body,
              "spear_arm": {"axis_off_deg_max": max(r["axis_off_deg"] for r in reports),
                            "elbow_bend_deg": [min(r["elbow_bend_deg"] for r in reports),
                                               max(r["elbow_bend_deg"] for r in reports)],
                            "forearm_twist_deg": [min(r["forearm_twist_deg"] for r in reports),
                                                  max(r["forearm_twist_deg"] for r in reports)],
                            "swivel_deg": [min(r["swivel_deg"] for r in reports), max(r["swivel_deg"] for r in reports)],
                            "grip_miss_mm_max": max(r["grip_miss_mm"] for r in reports),
                            "fist_travel_m": [round(float(v), 3) for v in fist.max(axis=0) - fist.min(axis=0)],
                            "hand_swing_m": round(float(SWING * (rel.max() - rel.min())), 3)},
              "max_step_deg": b1.max_step_deg(phases_all, cyclic=True), "game_px_per_m": round(ppm, 2)}
    meta = {"base": b2.BASE.name, "grip_file": b2.GRIP_FILE.name, "carry": b2.CARRY,
            "donor": {"library": DONOR[0], "clip": DONOR[1], "frames": [first, last]},
            "keep": KEEP, "swing_share": SWING, "sample_times": [round(t, 3) for t in times],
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
                                "approved walk carry (placeholder grip) vs B2 walk (power grip), same moments")
    hands = b2.render_hand_closeups(ctx, STATE, [phases[p] for p in CLOSEUPS],
                                    [f"phase {p}  wrist {grip['wrist_bend_deg'][2 * p]:.1f}" for p in CLOSEUPS],
                                    heading="walk: right fist at 8 phases through the stride")
    b1.PPM["mp4"] = 200.0
    movie = b1.render_mp4(ctx, STATE, phases_all, [(k, 2 if k % 2 == 0 else 1) for k in range(SAMPLES)], loops=4,
                          name="b2_walk")
    grip_note = (f"Power grip: wrist {min(grip['wrist_bend_deg']):.1f}-{grip['wrist_bend_deg_max']:.1f} deg from "
                 f"straight (limit 8), knuckle row {grip['knuckle_deg_max']:.1f} deg off the shaft at most (limit 5), "
                 f"all 32 samples; spear gripped {ctx.grip_height:.3f} m above the butt.")
    b1.write_render_manifest(STATE, [block_p, block_x, compare], {
        "title": "Hoplite B2 walk, equipped, power grip: 16 phases + 16 x frames per stride (carrier 0-127 + x)",
        "notes": [grip_note,
                  f"Spear vertical at the idle's carry grip, riding the chest plus {SWING:.0%} of the donor's hand "
                  f"swing; butt {checks['props']['spear_butt_mm']} mm above ground; shield low edge "
                  f"{checks['props']['shield_low_mm']} mm.",
                  f"UAL1 Walk_Loop, 32 samples evenly in time; upright layer from the approved guard idle; keep {KEEP}. "
                  f"Feet locked to a ground moving {speed * 1000:.1f} mm per sample (stride {speed * SAMPLES:.2f} m per "
                  f"cycle); drift {lock['planted_drift_mm']} mm. Game views at {ppm:.1f} px/m."],
        "movie": movie, "per_row": 16})
    b2.write_hands_manifest(STATE, [hands], "Hoplite B2 walk: the right fist on the spear (power grip)",
                            [grip_note, "Tiles centred on the grip socket; the finger-side camera is clipped 5 mm short "
                                        "of the hand so the body, left arm and shield do not hide it."], per_row=8)
    print("## checks", {k: v for k, v in checks.items() if k != "grip"})
    print("## grip", grip)


def bpy_obj(name):
    import bpy
    return bpy.data.objects[name]


if __name__ == "__main__":
    main()
