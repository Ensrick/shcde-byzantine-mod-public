"""Stage B3 walk (item 2): B2's walk with a smooth elbow, and B3's grip (item 1).

The author: "the elbow seems to be wiggling, almost like when ragdolls are clipping." b2_walk solved the
spear arm afresh on every sample (place_spear_line). With the spear vertical and the fist in place, a
nearly flat valley of arms holds it with an equally straight wrist (the hand turning round the shaft
trades against the elbow swivel), and neighbouring samples picked different arms from it, so the elbow
jumped and came back while the fist hardly moved. The donor is not involved: the right arm is fully
re-solved, and the shield arm, which keeps the donor's swing, was already smooth.

Fix (b3_common.smooth_spear_arm): the first pass's hand rolls and elbow swivels are fitted by a smooth
loop (their mean and two harmonics over the 32 samples) and every sample is solved again at exactly
those values. Motion, carry, grip slide and checks are otherwise b2_walk's: UAL1 Walk_Loop, 32 samples
evenly in time, feet locked to a moving ground, the spear vertical at the idle's carry riding the chest
plus 15 % of the donor's hand swing.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b3_walk.py
then:  py -3 art/hoplite/actions/b1_sheet.py walk b3
"""

import statistics
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b3_common as b3  # noqa: E402
import b2_walk  # noqa: E402

WALK = {"state": "walk", "donor": ("UAL1", "Walk_Loop"), "keep": b2_walk.KEEP, "swing": b2_walk.SWING,
        "butt_clear": b2_walk.BUTT_CLEAR, "harmonics": 2, "name": "Walk", "mp4_ppm": 200.0,
        "carrier": "slots 0-127 (+x), 16 phases x 8 facings, one phase per movement step"}
PHASES, SAMPLES, EASE = 16, 32, 3


def ground_speed(ctx, poses, plant_height=0.02):
    """b2_walk.ground_speed with the plant height given: the median forward speed of the soles near the
    ground (m per sample)."""
    mw = ctx.rig.matrix_world
    rows = []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        rows.append({s: (mw @ ctx.rig.pose.bones[f"foot_{s}"].head, b1.sole_min(ctx, s)) for s in "lr"})
    n = len(rows)
    speeds = [rows[(i + 1) % n][s][0].y - rows[i][s][0].y for i in range(n) for s in "lr"
              if rows[i][s][1] - b1.GROUND_Z < plant_height and rows[(i + 1) % n][s][1] - b1.GROUND_Z < plant_height]
    return statistics.median(speeds)


def build(spec, grip_offset=None, axis_of=None, adjust=None, pre_lock_adjust=None):
    """A walk-like loop: the donor on the upright layer with feet locked (each pose then passed through
    `adjust(ctx, pose)` when given), the spear arm on the chest's carry (plus `grip_offset(ctx, pose)`, a
    world vector, when given) along `axis_of(ctx, pose)` (default vertical), solved smoothly. Returns
    (ctx, times, poses, reports, checks, ppm). New run candidates may opt into
    pre-lock posture, vertical bob scaling and ground alignment; defaults keep
    the existing walk/jog path unchanged."""
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    moved = b2.attach_spear_to_palm(ctx)
    refs = b1.references(ctx)
    ref_carry = b2.carry_reference(ctx, refs["guard_pose"])
    action, first, last = ctx.retarget(*spec["donor"])
    times = [first + (last - first) * k / SAMPLES for k in range(SAMPLES)]
    donor = b1.sample(ctx, action, times)
    ref = donor[b1.closest_to_mean(donor)]
    pres, upright = b1.upright_full(ctx, ref, refs["chain_rot"])
    posture = b1.posture_from(ref, pres, refs["arms"])
    keep = spec["keep"]
    layered = b1.calibrate(ctx, [b1.layer(p, ref, posture, keep) for p in donor], refs["calibration_dz"])
    if spec.get("pelvis_up"):              # hips raised in the world: lock_feet then straightens the knees
        layered = [dict(p, pelvis=(p["pelvis"][0], p["pelvis"][1] + b1.pelvis_shift(ctx, p, spec["pelvis_up"])))
                   for p in layered]
    if pre_lock_adjust:
        layered = [pre_lock_adjust(ctx, p) for p in layered]
    if "pelvis_bob_keep" in spec:
        heights = []
        for pose in layered:
            b1.apply_pose(ctx, pose)
            heights.append((ctx.rig.matrix_world @ ctx.rig.pose.bones["pelvis"].head).z)
        mean_height = sum(heights) / len(heights)
        layered = [dict(p, pelvis=(p["pelvis"][0], p["pelvis"][1] + b1.pelvis_shift(
            ctx, p, (mean_height - z) * (1.0 - spec["pelvis_bob_keep"]))))
            for p, z in zip(layered, heights)]
    ground_alignment = 0.0
    if spec.get("align_lowest_sole"):
        sole_heights = []
        for pose in layered:
            b1.apply_pose(ctx, pose)
            sole_heights.extend(b1.sole_min(ctx, side) for side in "lr")
        lowest = min(sole_heights)
        ground_alignment = b1.CONTACT_Z - lowest
        layered = [dict(p, pelvis=(p["pelvis"][0], p["pelvis"][1]
                   + b1.pelvis_shift(ctx, p, ground_alignment))) for p in layered]
    plant_height = spec.get("plant_height", 0.02 + spec.get("pelvis_up", 0.0))
    speed = ground_speed(ctx, layered, plant_height)
    locked, lock = b1.lock_feet(ctx, layered, step_world=(0.0, speed, 0.0), cyclic=True, ease=EASE,
                                plant_height=plant_height, plant_speed=spec.get("plant_speed", 0.015))
    if adjust:
        locked = [adjust(ctx, p) for p in locked]

    # the carry grip riding the chest, plus a little of the donor's hand swing
    swing_src = [b1.layer(p, ref, posture, dict(keep, arm_r=1.0)) for p in donor]
    rel = np.array([-(b2_walk.point(ctx, p, "hand_r") - b2_walk.point(ctx, p, "spine_03")).y for p in swing_src])
    rel -= rel.mean()
    grips, poles, axes = [], [], []
    for k, pose in enumerate(locked):
        grip, pole = b2.carry_target(ctx, pose, ref_carry)
        grip = grip + Vector((0.0, -spec["swing"] * rel[k], 0.0))
        if grip_offset:
            grip = grip + grip_offset(ctx, pose)
        grips.append(grip)
        poles.append(pole)
        axes.append(axis_of(ctx, pose) if axis_of else b2.UP)
    if axis_of:                                  # the loop's own shaft line (one line: the chest barely turns)
        axis = Vector(np.mean([list(a) for a in axes], axis=0)).normalized()
    else:
        axis = b2.UP
    poses, reports, first_poses, first_reports = b3.smooth_spear_arm(ctx, locked, grips, poles, axis,
                                                                     harmonics=spec["harmonics"])
    # grip height: the butt clears the ground at the lowest sample; the fist stays where the carry puts it
    low = min(b2.spear_points(ctx, r["spear"])[0].z for r in reports)
    slide = max(0.0, b1.CONTACT_Z + spec["butt_clear"] - low)
    b2.attach_spear_to_palm(ctx, b2.GRIP_HEIGHT - slide)
    ppm = b2.game_ppm(ctx, refs["guard_pose"])
    masks = b2.arm_masks(ctx)
    pairs = {}
    for name in ("Male_Peasant_Legs", "Male_Peasant_Feet"):
        worst = 0
        for pose in poses:
            b1.apply_pose(ctx, pose)
            worst = max(worst, b1.ac.overlap_pairs(ctx.props[b2.SHIELD], b2_walk.bpy_obj(name)))
        pairs[name] = worst
    grip = b2.grip_checks(ctx, poses)
    fist = np.array([list(g) for g in grips])
    checks = {"spear_moved_to_palm_mm": moved, "grip": grip, "grip_height_m": round(ctx.grip_height, 4),
              "grip_slide_m": round(slide, 4), "upright": upright, "feet": lock,
              "ground_speed_mm_per_sample": round(speed * 1000, 1), "stride_per_cycle_m": round(speed * SAMPLES, 3),
              "props": b2.prop_report(ctx, poses), "shield_overlap_pairs_max": pairs,
              "spear_body_pairs_max": max(b2.prop_overlaps(ctx, p, masks)["spear_body"] for p in poses),
              "elbow_path": {"first_pass": b3.elbow_path(ctx, first_poses), "smooth": b3.elbow_path(ctx, poses),
                             "shield_arm": b3.elbow_path(ctx, poses, side="l")},
              "first_pass_wrist_deg_max": max(r["wrist_bend_deg"] for r in first_reports),
              "spear_arm": {"axis_off_deg_max": max(r["axis_off_deg"] for r in reports),
                            "shaft_axis": [round(v, 4) for v in axis],
                            "roll_deg": [r["roll_deg"] for r in reports],
                            "swivel_deg": [r["swivel_deg"] for r in reports],
                            "first_pass_roll_deg": [r["roll_deg"] for r in first_reports],
                            "first_pass_swivel_deg": [r["swivel_deg"] for r in first_reports],
                            "elbow_bend_deg": [min(r["elbow_bend_deg"] for r in reports),
                                               max(r["elbow_bend_deg"] for r in reports)],
                            "forearm_twist_deg": [min(r["forearm_twist_deg"] for r in reports),
                                                  max(r["forearm_twist_deg"] for r in reports)],
                            "grip_miss_mm_max": max(r["grip_miss_mm"] for r in reports),
                            "body_pen_max": max(r["body_pen"] for r in reports),
                            "fist_travel_m": [round(float(v), 3) for v in fist.max(axis=0) - fist.min(axis=0)],
                            "hand_swing_m": round(float(spec["swing"] * (rel.max() - rel.min())), 3)},
              "max_step_deg": b1.max_step_deg(poses, cyclic=True), "game_px_per_m": round(ppm, 2)}
    if spec.get("align_lowest_sole"):
        checks["ground_alignment_dz_m"] = round(ground_alignment, 6)
    return ctx, (first, last, times), poses, reports, checks, ppm


def publish(ctx, spec, frames, poses, checks, ppm, notes):
    """Save the state, render the phases and x frames (three-quarter, facings 1 and 3) and the movie."""
    first, last, times = frames
    state, name = spec["state"], spec["name"]
    phases, xs = poses[0::2], poses[1::2]
    meta = {"base": b2.BASE.name, "grip_file": b2.GRIP_FILE.name, "carry": b2.CARRY,
            "donor": {"library": spec["donor"][0], "clip": spec["donor"][1], "frames": [first, last]},
            "keep": spec["keep"], "swing_share": spec["swing"], "sample_times": [round(t, 3) for t in times],
            "checks": checks, "carrier": spec["carrier"]}
    b2.save_state(state, {f"Hoplite_B3_{name}": ([round(t, 4) for t in times] + [last], poses + [poses[0]]),
                          f"Hoplite_B3_{name}_Phases": (list(range(PHASES)), phases),
                          f"Hoplite_B3_{name}_X": (list(range(PHASES)), xs)}, meta)
    game = {"g1": ppm, "g3": ppm}
    block_p = b1.render_views(ctx, state, phases, [f"{p}" for p in range(PHASES)], tag="phase", ppm=game)
    block_x = b1.render_views(ctx, state, xs, [f"{p}x" for p in range(PHASES)], tag="x", ppm=game)
    block_p["heading"], block_x["heading"] = "phases 0-15", "x frames (halfway to the next phase)"
    b1.PPM["mp4"] = spec["mp4_ppm"]
    movie = b1.render_mp4(ctx, state, poses, [(k, 2 if k % 2 == 0 else 1) for k in range(SAMPLES)], loops=4,
                          name=f"b3_{state}")
    b1.write_render_manifest(state, [block_p, block_x], {"title": spec["title"], "notes": notes, "movie": movie,
                                                          "per_row": 16})


def main():
    quick = "quick" in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])   # checks only
    spec = dict(WALK, title="Hoplite B3 walk: the elbow path smoothed (16 phases + 16 x frames, carrier 0-127 + x)")
    ctx, frames, poses, reports, checks, ppm = build(spec)
    grip, path = checks["grip"], checks["elbow_path"]
    notes = [f"Right elbow in the chest's frame, largest step between neighbouring samples: "
             f"{path['first_pass']['step_mm_max']} mm before (B2's per-sample solve), {path['smooth']['step_mm_max']} mm "
             f"now (median {path['smooth']['step_mm_median']}); largest kink {path['first_pass']['kink_mm_max']} -> "
             f"{path['smooth']['kink_mm_max']} mm; forearm turn per sample {path['first_pass']['forearm_turn_step_deg_max']}"
             f" -> {path['smooth']['forearm_turn_step_deg_max']} deg. Shield arm: {path['shield_arm']['step_mm_max']} mm.",
             f"Power grip (B3 digits): wrist {min(grip['wrist_bend_deg']):.1f}-{grip['wrist_bend_deg_max']:.1f} deg from "
             f"straight (limit 8), knuckle row {grip['knuckle_deg_max']:.1f} deg (limit 5), all 32 samples; spear "
             f"gripped {checks['grip_height_m']:.3f} m above the butt, butt {checks['props']['spear_butt_mm']} mm above "
             f"ground.",
             f"UAL1 Walk_Loop, 32 samples; feet locked (drift {checks['feet']['planted_drift_mm']} mm). Game views at "
             f"{ppm:.1f} px/m. The movie holds each phase 2 updates and each x frame 1 (40 per second)."]
    if not quick:
        publish(ctx, spec, frames, poses, checks, ppm, notes)
    print("## elbow_path", {k: {kk: vv for kk, vv in v.items() if kk != "step_mm"} for k, v in path.items()})
    print("## steps first", path["first_pass"]["step_mm"])
    print("## steps smooth", path["smooth"]["step_mm"])
    print("## roll", checks["spear_arm"]["first_pass_roll_deg"], "->", checks["spear_arm"]["roll_deg"])
    print("## swivel", checks["spear_arm"]["first_pass_swivel_deg"], "->", checks["spear_arm"]["swivel_deg"])
    print("## grip", grip)
    print("## first pass wrist max", checks["first_pass_wrist_deg_max"])
    print("## checks", {k: v for k, v in checks.items() if k not in ("grip", "elbow_path", "spear_arm")})


if __name__ == "__main__":
    main()
