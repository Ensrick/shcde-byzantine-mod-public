"""Icon Bearer walk: 16 phases and 16 x frames (Bedouin healer carrier, slots 0-127 + x), the icon upright
in the left hand, feet locked, the left arm solved as one smooth loop.

Carrier (art/hoplite/CARRIER_BEDOUIN_HEALER.md): the walk (states 101 with a walk flag, 105, 122) draws slots
0-127, 16 phases x 8 facings, with x frames halfway between phases; about 2 updates a phase, 32 updates
(0.8 s) a cycle. The native walk is a calm stride.

Method (the Hoplite B3 walk's, art/hoplite/actions/b3_walk.py): UAL1 Walk_Loop sampled 32 times evenly, on
the approved upright posture, feet locked to a moving ground. The right arm keeps the donor's swing (no
spear carry here); the left fist rides the chest at his left side, a little forward, plus a little of the
donor's hand swing, the pole vertical; the fist's turn on the pole and the elbow swivel are fitted by a
smooth loop and every sample solved again at them (ib_common.smooth_left). The spathion hangs sheathed at
his left hip.

Run from the repository root (add "quick" for the checks only):
  blender --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_icon_bearer.blend \
      --python art/icon_bearer/ib_walk.py
then:  py -3 art/icon_bearer/ib_sheet.py walk
"""

import statistics
import sys
from pathlib import Path

import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ib_common as ib  # noqa: E402
from ib_common import b1, b2, b3, vc, uvec  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUICK = "quick" in ARGS
NAME = "walk"
PHASES, SAMPLES, EASE = 16, 32, 3
DONOR = ("UAL1", "Walk_Loop")
KEEP = {"core": 1.0, "legs": 1.0, "spine": 0.7, "neck": 0.5, "arm_r": 0.7, "arm_l": 0.2}
# the left fist on the pole, standing (world): the upper arm hanging, the forearm level and forward, so the
# vertical pole leaves the fist with the wrist straight (searched standing: 0.2 deg); it rides the chest
GRIP = uvec(fwd=0.26, right=-0.18, up=1.18)
SWING_L = 0.12                                   # share of the donor's left-hand swing the fist keeps


def ground_speed(ctx, poses, plant_height=0.02):
    """The median forward speed of the soles near the ground (m per sample), as b3_walk.ground_speed."""
    mw = ctx.rig.matrix_world
    rows = []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        rows.append({s: (mw @ ctx.rig.pose.bones[f"foot_{s}"].head, b1.sole_min(ctx, s)) for s in "lr"})
    n = len(rows)
    speeds = [rows[(i + 1) % n][s][0].y - rows[i][s][0].y for i in range(n) for s in "lr"
              if rows[i][s][1] - b1.GROUND_Z < plant_height and rows[(i + 1) % n][s][1] - b1.GROUND_Z < plant_height]
    return statistics.median(speeds)


def chest(ctx, pose):
    b1.apply_pose(ctx, pose)
    return ctx.rig.matrix_world @ ctx.rig.pose.bones["spine_03"].matrix


def point(ctx, pose, bone):
    b1.apply_pose(ctx, pose)
    return ctx.rig.matrix_world @ ctx.rig.pose.bones[bone].head


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open art/outfits/outfit_icon_bearer.blend"
    refs = b1.references(ctx)
    body = vc.Body(ctx, refs)
    grip_check = ib.setup(ctx)
    b1.apply_pose(ctx, body.base)
    sword = ib.attach_sword(ctx)
    grip_local = chest(ctx, body.base).inverted() @ GRIP

    # the body: the donor on the upright posture, the arms its own, feet locked to a moving ground
    action, first, last = ctx.retarget(*DONOR)
    times = [first + (last - first) * k / SAMPLES for k in range(SAMPLES)]
    donor = b1.sample(ctx, action, times)
    ref = donor[b1.closest_to_mean(donor)]
    pres, upright = b1.upright_full(ctx, ref, refs["chain_rot"])
    posture = b1.posture_from(ref, pres)
    layered = b1.calibrate(ctx, [b1.layer(p, ref, posture, KEEP) for p in donor], refs["calibration_dz"])
    speed = ground_speed(ctx, layered)
    locked, lock = b1.lock_feet(ctx, layered, step_world=(0.0, speed, 0.0), cyclic=True, ease=EASE, plant_height=0.02)

    # the left fist: the standing grip carried by the chest, plus a little of the donor's hand swing
    swing_src = [b1.layer(p, ref, posture, dict(KEEP, arm_l=1.0)) for p in donor]
    rel = np.array([-(point(ctx, p, "hand_l") - point(ctx, p, "spine_03")).y for p in swing_src])
    rel -= rel.mean()
    frames = [Matrix.Translation(chest(ctx, p) @ grip_local + uvec(fwd=SWING_L * float(rel[k])))
              for k, p in enumerate(locked)]
    poses, reps, first_pass = ib.smooth_left(ctx, locked, frames)

    # the icon's place per sample, and the checks
    icon = ib.build_icon(ctx)
    inv = ctx.rig.matrix_world.inverted()
    mats = [inv @ f for f in frames]
    hook = b2.PhaseObjects(ctx, {icon: mats})
    arms, masks = vc.hand_masks(ctx)
    ck = []
    for k, p in enumerate(poses):
        b1.apply_pose(ctx, p)
        hook(k)
        touch = ib.overlaps(ctx, icon, skip=(arms.name,))
        if n := b2.overlap_count(icon, arms, ~masks["hand_l"]):
            touch["arms without the left hand"] = n
        ck.append({"icon_body": touch, "sword_body": {f"{o.name}|{part}": n for o in sword
                                                       for part, n in ib.overlaps(ctx, o, skip=("IB_Spathion", "IB_Scabbard")).items()},
                   "icon_sword": sum(b2.overlap_count(icon, o) for o in sword),
                   "butt_mm": round((frames[k].translation.z - ib.ICON["grip_z"] - b1.GROUND_Z) * 1000),
                   "lowest_mm": b1.lowest_mm(ctx, p)})
    hook.restore()
    elbow = b3.elbow_path(ctx, poses, side="l")
    steps = ib.joint_steps(ctx, poses)
    checks = {"left_grip": {"wrist_deg_max": max(r["wrist_deg"] for r in reps),
                            "knuckle_deg_max": max(r["knuckle_deg"] for r in reps),
                            "miss_mm_max": max(r["miss_mm"] for r in reps),
                            "rolls": [r["roll_deg"] for r in reps], "swivels": [r["swivel_deg"] for r in reps],
                            "first_rolls": [round(f["roll_deg"]) for f in first_pass],
                            "first_swivels": [round(f["swivel_deg"]) for f in first_pass]},
              "left_elbow": {k: v for k, v in elbow.items() if k != "step_mm"}, "feet": lock,
              "stride_per_cycle_m": round(speed * SAMPLES, 3), "joint_step_px": steps, "per_sample": ck,
              "upright": upright, "left_grip_mirror": grip_check}
    for k in ("left_grip", "left_elbow", "stride_per_cycle_m", "joint_step_px"):
        print(f"## {k}", checks[k])
    print("## feet", lock.get("planted_drift_mm"), "## per sample", ck)
    if QUICK:
        return
    ib.save_state(NAME, {"Icon_Bearer_Walk": ([round(t, 4) for t in times], poses, {"icon": mats}),
                         "Icon_Bearer_Walk_Phases": (list(range(PHASES)), poses[0::2], {"icon": mats[0::2]}),
                         "Icon_Bearer_Walk_X": (list(range(PHASES)), poses[1::2], {"icon": mats[1::2]})},
                  {"donor": {"library": DONOR[0], "clip": DONOR[1], "frames": [first, last]}, "keep": KEEP,
                   "grip_standing_world": list(GRIP), "swing_share": SWING_L, "icon": ib.ICON,
                   "sword": {k: list(v) for k, v in ib.SWORD_AT.items()}, "checks": checks,
                   "carrier": "slots 0-127 (+x), 16 phases x 8 facings; x frames halfway between phases"})
    hook_p = b2.PhaseObjects(ctx, {icon: mats[0::2]})
    hook_x = b2.PhaseObjects(ctx, {icon: mats[1::2]})
    blocks = [vc.render_block(ctx, NAME, poses[0::2], [f"{p}" for p in range(PHASES)], "phase", "phases 0-15", hook_p),
              vc.render_block(ctx, NAME, poses[1::2], [f"{p}x" for p in range(PHASES)], "x",
                              "x frames (halfway to the next phase)", hook_x)]
    hook_x.restore()
    b1.PPM["mp4"] = 170.0
    movie = b1.render_mp4(ctx, NAME, poses, [(k, 2 if k % 2 == 0 else 1) for k in range(SAMPLES)], loops=4,
                          name=f"ib_{NAME}", hook=hook)
    hook.restore()
    lg = checks["left_grip"]
    icon_hits = sum(1 for c in ck if c["icon_body"])
    notes = [f"Icon upright in the left hand (B3 power grip, mirrored): wrist at most {lg['wrist_deg_max']:.1f} deg "
             f"from straight (limit 8), knuckle row {lg['knuckle_deg_max']:.1f} deg off the pole, grip within "
             f"{lg['miss_mm_max']:.0f} mm; left elbow's largest step {elbow['step_mm_max']} mm (chest frame). Icon "
             f"touches the body in {icon_hits} of {SAMPLES} samples; pole butt {min(c['butt_mm'] for c in ck)} mm and up "
             f"off the ground.",
             f"UAL1 Walk_Loop, 32 samples, feet locked (drift {lock.get('planted_drift_mm')} mm), stride "
             f"{checks['stride_per_cycle_m']} m a cycle; right arm the donor's swing (70 %), right hand relaxed. "
             f"Spathion sheathed at the left hip. Largest joint move per sample {max(steps)} game px.",
             "Movie: each phase 2 updates, each x frame 1 (40 per second), four cycles."]
    vc.write_manifest(NAME, "sheet", blocks, "Icon Bearer walk: 16 phases + 16 x frames (Bedouin healer, slots "
                      "0-127 + x)", notes, per_row=16)
    print("## movie", movie)


if __name__ == "__main__":
    main()
