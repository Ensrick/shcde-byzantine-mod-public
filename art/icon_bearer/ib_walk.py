"""Icon Bearer walk: 16 phases and 16 x frames (Bedouin healer carrier, slots 0-127 + x), the icon upright
in the left hand, feet locked, the left arm solved as one smooth loop. build() and publish() also make the
run (ib_run.py).

Carrier (art/hoplite/CARRIER_BEDOUIN_HEALER.md): the walk (states 101 with a walk flag, 105, 122) draws slots
0-127, 16 phases x 8 facings, with x frames halfway between phases; about 2 updates a phase, 32 updates
(0.8 s) a cycle. The native walk is a calm stride.

Method (the Hoplite B3 walk's, art/hoplite/actions/b3_walk.py): the donor clip sampled 32 times evenly, on
the approved upright posture, feet locked to a moving ground. The right arm keeps the donor's swing (no
spear carry here); the left fist rides the chest at his left side, a little forward, plus a little of the
donor's hand swing, the pole upright (or tipped forward by the spec); the fist's turn on the pole and the
elbow swivel are fitted by a smooth loop and every sample solved again at them (ib_common.smooth_left). The
spathion hangs sheathed at his left hip.

Run from the repository root (add "quick" for the checks only, "data" to save without the review renders):
  blender --background -t 2 --factory-startup --python-exit-code 1 art/icon_bearer/outfit_icon_bearer_brass.blend \
      --python art/icon_bearer/ib_walk.py
then:  py -3 art/icon_bearer/ib_sheet.py walk
"""

import math
import statistics
import sys
from pathlib import Path

import numpy as np
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ib_common as ib  # noqa: E402
import ib_banner as bn  # noqa: E402
from ib_common import b1, b2, b3, vc, uvec  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUICK = "quick" in ARGS
DATA_ONLY = "data" in ARGS                  # saved without the review renders (every Icon Bearer builder reads it)
PHASES, SAMPLES, EASE = 16, 32, 3
# the left fist on the pole, standing (world): the upper arm hanging, the forearm level and forward, so the
# vertical pole leaves the fist with the wrist straight (searched standing: 0.2 deg); it rides the chest
GRIP = uvec(fwd=0.26, right=-0.18, up=1.18)
WALK = {"name": "walk", "action": "Icon_Bearer_Walk", "donor": ("UAL1", "Walk_Loop"),
        "keep": {"core": 1.0, "legs": 1.0, "spine": 0.7, "neck": 0.5, "arm_r": 0.7, "arm_l": 0.2},
        "grip": GRIP, "swing_l": 0.12, "tilt_deg": 0.0, "lean_deg": None, "pelvis_up": 0.0, "mp4_ppm": 170.0,
        "updates": (1, 1), "cycle_s": 0.8, "slots": "0-127 + x",
        "title": "Icon Bearer walk: 16 phases + 16 x frames (Bedouin healer, slots 0-127 + x)",
        "carrier": "slots 0-127 (+x), 16 phases x 8 facings, x frames halfway between phases; about 2 updates a "
                   "phase (32 a cycle)",
        "coat_where": "the arms and the tunic's sleeves under the armpits and at the shoulders, where the arms already "
                      "meet the tunic, the right elbow's sleeve at the coat's side by the waist as the arm swings, and "
                      "the mail collar and the helmet's mail at the neck; the hem follows the thighs and meets nothing"}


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


def build(spec):
    """The gait loop: 32 samples, the icon in the left hand. Returns a dict of what publish() needs."""
    ctx = b1.Ctx()
    assert ctx.uniform, f"open {ib.OUTFIT.relative_to(ib.ART.parent).as_posix()}"
    refs = b1.references(ctx)
    body = vc.Body(ctx, refs)
    grip_check = ib.setup(ctx)
    b1.apply_pose(ctx, body.base)
    sword = ib.attach_sword(ctx)
    grip_local = chest(ctx, body.base).inverted() @ spec["grip"]
    keep, up = spec["keep"], spec["pelvis_up"]

    # the body: the donor on the upright posture, the arms its own, feet locked to a moving ground
    action, first, last = ctx.retarget(*spec["donor"])
    times = [first + (last - first) * k / SAMPLES for k in range(SAMPLES)]
    donor = b1.sample(ctx, action, times)
    ref = donor[b1.closest_to_mean(donor)]
    pres, upright = b1.upright_full(ctx, ref, refs["chain_rot"])
    posture = b1.posture_from(ref, pres)
    layered = b1.calibrate(ctx, [b1.layer(p, ref, posture, keep) for p in donor], refs["calibration_dz"])
    if up:                                       # hips raised in the world: lock_feet then straightens the knees
        layered = [dict(p, pelvis=(p["pelvis"][0], p["pelvis"][1] + b1.pelvis_shift(ctx, p, up))) for p in layered]
    speed = ground_speed(ctx, layered, 0.02 + up)
    locked, lock = b1.lock_feet(ctx, layered, step_world=(0.0, speed, 0.0), cyclic=True, ease=EASE,
                                plant_height=0.02 + up)
    if spec["lean_deg"] is not None:
        locked = [b1.set_lean(ctx, p, spec["lean_deg"], refs["gaze_target"]) for p in locked]

    # the left fist: the standing grip carried by the chest, plus a little of the donor's hand swing
    swing_src = [b1.layer(p, ref, posture, dict(keep, arm_l=1.0)) for p in donor]
    rel = np.array([-(point(ctx, p, "hand_l") - point(ctx, p, "spine_03")).y for p in swing_src])
    rel -= rel.mean()
    tilt = Matrix.Rotation(math.radians(spec["tilt_deg"]), 4, uvec(right=-1.0))      # the top forward
    frames = [Matrix.Translation(chest(ctx, p) @ grip_local + uvec(fwd=spec["swing_l"] * float(rel[k]))) @ tilt
              for k, p in enumerate(locked)]
    poses, reps, first_pass = ib.smooth_left(ctx, locked, frames)

    # the standard's place per sample; the banner's cloth over the loop, in the air of his pace (ib_banner.WIND_SHARE)
    icon = ib.build_icon(ctx)
    inv = ctx.rig.matrix_world.inverted()
    mats = [inv @ f for f in frames]
    place = b2.PhaseObjects(ctx, {icon: mats})

    def pose_at(k):
        b1.apply_pose(ctx, poses[k])
        place(k)

    cols = bn.body_colliders(ctx, SAMPLES, pose_at, gear=sword)
    place.restore()
    ground_mps = speed * SAMPLES / spec["cycle_s"]
    nodes, banner = bn.simulate(frames, spec["cycle_s"] / SAMPLES, True, cols, wind=np.array(uvec(fwd=-ground_mps)))
    banner["air_mps"] = round(ground_mps, 2)
    print("## banner", banner)
    hook = ib.BannerHook(b2.PhaseObjects(ctx, {icon: mats}), icon, nodes)
    arms, masks = vc.hand_masks(ctx)
    ck = []
    for k, p in enumerate(poses):
        b1.apply_pose(ctx, p)
        hook(k)
        touch = ib.overlaps(ctx, icon, skip=(arms.name,))
        if n := b2.overlap_count(icon, arms, ~masks["hand_l"]):
            touch["arms without the left hand"] = n
        butt = frames[k] @ Matrix.Translation((0.0, 0.0, -ib.ICON["grip_z"]))
        ck.append({"icon_body": touch, "sword_body": {f"{o.name}|{part}": n for o in sword
                                                       for part, n in ib.overlaps(ctx, o, skip=("IB_Spathion", "IB_Scabbard")).items()},
                   "icon_sword": sum(b2.overlap_count(icon, o) for o in sword), "coat": ib.coat_checks(ctx, (arms, masks)),
                   "butt_mm": round((butt.translation.z - b1.GROUND_Z) * 1000), "lowest_mm": b1.lowest_mm(ctx, p),
                   "banner": bn.checks(ctx, icon, sword)})
    hook.restore()
    elbow = b3.elbow_path(ctx, poses, side="l")
    steps = ib.joint_steps(ctx, poses)
    heel = []
    for p in poses:
        b1.apply_pose(ctx, p)
        heel.append(max((ctx.rig.matrix_world @ ctx.rig.pose.bones[f"foot_{s}"].head).z for s in "lr"))
    checks = {"left_grip": {"wrist_deg_max": max(r["wrist_deg"] for r in reps),
                            "knuckle_deg_max": max(r["knuckle_deg"] for r in reps),
                            "miss_mm_max": max(r["miss_mm"] for r in reps),
                            "rolls": [r["roll_deg"] for r in reps], "swivels": [r["swivel_deg"] for r in reps],
                            "first_rolls": [round(f["roll_deg"]) for f in first_pass],
                            "first_swivels": [round(f["swivel_deg"]) for f in first_pass]},
              "left_elbow": {k: v for k, v in elbow.items() if k != "step_mm"}, "feet": lock,
              "stride_per_cycle_m": round(speed * SAMPLES, 3), "joint_step_px": steps, "per_sample": ck,
              "ankle_height_max_m": round(max(heel), 3), "upright": upright, "left_grip_mirror": grip_check,
              "banner": banner}
    for k in ("left_grip", "left_elbow", "stride_per_cycle_m", "joint_step_px", "ankle_height_max_m"):
        print(f"## {k}", checks[k])
    print("## feet", lock.get("planted_drift_mm"), "## per sample", ck)
    return {"ctx": ctx, "poses": poses, "mats": mats, "icon": icon, "hook": hook, "checks": checks, "times": times,
            "frames": (first, last), "elbow": elbow, "steps": steps, "ck": ck, "lock": lock, "nodes": nodes}


def publish(spec, r, extra_note=""):
    """Save the state, render the phases and x frames (three-quarter, facings 1 and 3), the movie and the
    sheet manifest."""
    ctx, poses, mats, icon, hook = r["ctx"], r["poses"], r["mats"], r["icon"], r["hook"]
    checks, ck, elbow, steps, lock, nodes = r["checks"], r["ck"], r["elbow"], r["steps"], r["lock"], r["nodes"]
    name, act = spec["name"], spec["action"]

    def banner(rows_):
        return {"banner_nodes_icon_space": bn.rows(rows_)}

    ib.save_state(name, {act: ([round(t, 4) for t in r["times"]], poses, {"icon": mats}, banner(nodes)),
                         f"{act}_Phases": (list(range(PHASES)), poses[0::2], {"icon": mats[0::2]}, banner(nodes[0::2])),
                         f"{act}_X": (list(range(PHASES)), poses[1::2], {"icon": mats[1::2]}, banner(nodes[1::2]))},
                  {"donor": {"library": spec["donor"][0], "clip": spec["donor"][1], "frames": list(r["frames"])},
                   "keep": spec["keep"], "grip_standing_world": list(spec["grip"]), "swing_share": spec["swing_l"],
                   "pole_tilt_deg": spec["tilt_deg"], "lean_deg": spec["lean_deg"], "pelvis_up_m": spec["pelvis_up"],
                   "icon": ib.ICON, "banner": ib.BANNER, "cycle_s": spec["cycle_s"],
                   "sword": {k: list(v) for k, v in ib.SWORD_AT.items()}, "checks": checks,
                   "carrier": spec["carrier"]})
    if DATA_ONLY:
        hook.restore()
        return
    hook_p = ib.BannerHook(b2.PhaseObjects(ctx, {icon: mats[0::2]}), icon, nodes[0::2])
    hook_x = ib.BannerHook(b2.PhaseObjects(ctx, {icon: mats[1::2]}), icon, nodes[1::2])
    blocks = [vc.render_block(ctx, name, poses[0::2], [f"{p}" for p in range(PHASES)], "phase", "phases 0-15", hook_p),
              vc.render_block(ctx, name, poses[1::2], [f"{p}x" for p in range(PHASES)], "x",
                              "x frames (halfway to the next phase)", hook_x)]
    hook_x.restore()
    b1.PPM["mp4"] = spec["mp4_ppm"]
    up_p, up_x = spec["updates"]
    movie = b1.render_mp4(ctx, name, poses, [(k, up_p if k % 2 == 0 else up_x) for k in range(SAMPLES)], loops=4,
                          name=f"ib_{name}", hook=hook)
    hook.restore()
    lg = checks["left_grip"]
    icon_hits = sum(1 for c in ck if c["icon_body"])
    sword_hits = sum(1 for c in ck if c["sword_body"])
    banner_hits = sum(1 for c in ck if c["banner"]["meets"])
    pole = "upright" if not spec["tilt_deg"] else f"tipped {spec['tilt_deg']:.0f} deg forward"
    notes = [f"Icon {pole} in the left hand (B3 power grip, mirrored): wrist at most {lg['wrist_deg_max']:.1f} deg from "
             f"straight (limit 8), knuckle row {lg['knuckle_deg_max']:.1f} deg off the pole, grip within "
             f"{lg['miss_mm_max']:.0f} mm; left elbow's largest step {elbow['step_mm_max']} mm (chest frame). The icon "
             f"touches the body in {icon_hits} and the sword in {sword_hits} of {SAMPLES} samples; the pole's butt "
             f"{min(c['butt_mm'] for c in ck)} mm and up off the ground.",
             f"{spec['donor'][0]} {spec['donor'][1]}, 32 samples, feet locked (drift {lock.get('planted_drift_mm')} mm), "
             f"stride {checks['stride_per_cycle_m']} m a cycle; right arm the donor's swing "
             f"({spec['keep']['arm_r']:.0%}), right hand relaxed. Spathion sheathed at the left hip. Largest joint move "
             f"per sample {max(steps)} game px.{extra_note}",
             f"Movie: each phase {up_p} update{'s' if up_p > 1 else ''}, each x frame {up_x} ({(up_p + up_x) * PHASES} "
             f"updates a cycle, 40 per second), four cycles.",
             bn.note(checks["banner"], banner_hits, SAMPLES, "samples",
                     f"sways with his stride, pushed back a little by the air of his pace "
                     f"({checks['banner']['air_mps']} m/s)"),
             ib.coat_note(ck, spec["coat_where"])]
    vc.write_manifest(name, "sheet", blocks, spec["title"], notes, per_row=16)
    print("## movie", movie)


def main():
    r = build(WALK)
    if not QUICK:
        publish(WALK, r)


if __name__ == "__main__":
    main()
