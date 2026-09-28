"""Icon Bearer blessing: 32 phases x 8 facings (Bedouin healer heal, state 7, slots 384-639), his special:
he raises the icon and blesses with the right hand, the whole body taking part.

Carrier (art/hoplite/CARRIER_BEDOUIN_HEALER.md, "Heal"): slot = 8 x phase + 376 + facing, phases 1-32, 3
updates an entry, 1-32 in a loop (2.4 s) while he heals; 32 flows into 1. The native gesture: both hands
rise, palms out (1-8), stay raised with a slow sway (9-24), lower (25-32). Frames 1-12 also stand in for the
unreachable climb state.

  - Body: the idle's breathing (UAL1 Idle_Loop round its loop, as ib_idle) under the blessing, so phase 1
    is the idle's phase 1 and the loop closes on it. 1-8 he straightens, the chest lifts and leans back a
    little and his eyes go up to the icon; 9-24 a slow sway from side to side; 25-32 he settles back.
  - Icon: the left fist rises from the walk's hold to above his shoulder (RAISED, the highest place where the
    wrist stays straight: 1.56 m), the pole tipped a little forward, swaying with him; the left arm one
    smooth loop (ib_common.smooth_left).
  - Blessing: the right hand comes up in front of his right shoulder, palm out, and traces a cross in the
    air (up, down, across and back, 9-24), then goes down again.

Run from the repository root (add "quick" for the checks only, "data" to save without the review renders):
  blender --background -t 2 --factory-startup --python-exit-code 1 art/icon_bearer/outfit_icon_bearer_brass.blend \
      --python art/icon_bearer/ib_bless.py
then:  py -3 art/icon_bearer/ib_sheet.py bless
"""

import math
import sys
from pathlib import Path

import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ib_common as ib  # noqa: E402
from ib_common import b1, b2, b3, vc, uvec  # noqa: E402
import ib_banner as bn  # noqa: E402
import ib_walk as iw  # noqa: E402
import ib_idle as ii  # noqa: E402
import b3_dig as d3  # noqa: E402  (hermite_loop, read only)

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUICK = "quick" in ARGS
NAME = "bless"
PHASES = 32
RAISED = uvec(fwd=0.32, right=-0.24, up=1.50)        # the left fist raised (standing world): the wrist straight
BLESS = uvec(fwd=0.24, right=0.30, up=1.60)          # the right wrist blessing (standing world): raised by his head
# per key phase: raise share (0 rest, 1 up), pelvis (fwd, right, up m), chest lean back (deg), side bend (deg,
# + toward his left), gaze up (deg), pole tilt forward and to his left (deg)
KEYS = {1: dict(s=0.0, pel=(0.0, 0.0, 0.0), back=0.0, side=0.0, gaze=0.0),
        4: dict(s=0.55, pel=(-0.005, 0.0, 0.008), back=2.5, side=0.0, gaze=7.0),
        8: dict(s=1.0, pel=(-0.01, 0.0, 0.015), back=5.0, side=0.0, gaze=12.0),
        11: dict(s=1.0, pel=(-0.01, -0.015, 0.015), back=5.0, side=2.0, gaze=13.0),
        15: dict(s=1.0, pel=(-0.01, -0.02, 0.015), back=4.0, side=3.0, gaze=11.0),
        18: dict(s=1.0, pel=(-0.01, 0.0, 0.015), back=4.5, side=0.0, gaze=12.0),
        21: dict(s=1.0, pel=(-0.01, 0.02, 0.015), back=4.0, side=-3.0, gaze=11.0),
        24: dict(s=1.0, pel=(-0.01, 0.015, 0.015), back=5.0, side=-2.0, gaze=12.0),
        28: dict(s=0.45, pel=(-0.005, 0.005, 0.007), back=2.0, side=-0.5, gaze=5.0)}
FOLLOW = 0.8                 # share of the chest's lean back and side bend the raised pole follows (sways with him)
# the blessing hand's cross in the air: its offset (up, right m) from BLESS at key phases; between them eased
CROSS = {8: (0.0, 0.0), 11: (0.10, 0.0), 15: (-0.09, 0.0), 18: (0.0, -0.09), 21: (0.0, 0.09), 24: (0.0, 0.0)}
POLE_R = uvec(fwd=-0.2, right=0.8, up=-0.6).normalized()     # the right elbow: down and out
WRIST_EXT = 25.0                                           # deg the blessing hand bends back (palm out)
RIGHT_OPEN = 0.12                                          # the right digits' share of the grip curl (open hand)


def keyed(name):
    """Values of one key through the loop (a closed cubic through the keyed phases)."""
    vals = {k: np.atleast_1d(np.asarray(v[name], dtype=float)) for k, v in KEYS.items()}
    return d3.hermite_loop(vals, period=PHASES)


def spine_turn(ctx, axis, deg, split=(0.3, 0.35, 0.35)):
    for bone, w in zip(("spine_01", "spine_02", "spine_03"), split):
        b1.rotate_local(ctx.rig, bone, axis, math.radians(deg) * w)


ARM_R = ("upperarm_r", "lowerarm_r", "hand_r")


def bless_arm(ctx, pose, wrist, twist=None, pole=POLE_R):
    """The right arm blessing on `pose`: the wrist to `wrist` (world) with the elbow toward `pole`, the
    forearm turned about its own axis so the thumb points to his left (palm out; `twist` deg when given),
    the wrist bent back WRIST_EXT. Returns ({bone: local rotation}, twist)."""
    b1.apply_pose(ctx, pose)
    rig = ctx.rig
    pb = rig.pose.bones
    to_rig = rig.matrix_world.inverted().to_3x3()
    up_b, lo_b = pb["upperarm_r"], pb["lowerarm_r"]
    b1.aim(rig, "upperarm_r", lo_b.head.copy(), up_b.head + (to_rig @ pole).normalized() * (lo_b.head - up_b.head).length)
    b1.solve_limb(ctx, b1.ARMS["r"], wrist, None)
    mw = rig.matrix_world
    axis = to_rig @ (mw.to_3x3() @ (pb["hand_r"].head - lo_b.head)).normalized()
    if twist is None:
        best = (-9.0, 0.0)
        for a in range(-180, 180, 5):
            b1.rotate_local(rig, "lowerarm_r", axis, math.radians(a))
            thumb = (mw @ pb["thumb_01_r"].head - mw @ pb["hand_r"].head).normalized()
            if (score := thumb.dot(uvec(right=-1.0))) > best[0]:
                best = (score, a)
            b1.rotate_local(rig, "lowerarm_r", axis, -math.radians(a))
        twist = best[1]
    b1.rotate_local(rig, "lowerarm_r", axis, math.radians(twist))
    side = to_rig @ (mw.to_3x3() @ pb["hand_r"].matrix.to_3x3().col[0]).normalized()
    b1.rotate_local(rig, "hand_r", side, -math.radians(WRIST_EXT))
    return {n: pb[n].rotation_quaternion.copy() for n in ARM_R}, twist


def eased_between(keys, k):
    """(a, b, t) for phase k between the keyed phases a <= k <= b (t eased), clamped to the first and last."""
    ks = sorted(keys)
    if k <= ks[0]:
        return ks[0], ks[0], 0.0
    if k >= ks[-1]:
        return ks[-1], ks[-1], 0.0
    for a, b in zip(ks, ks[1:]):
        if a <= k <= b:
            t = (k - a) / (b - a)
            return a, b, t * t * (3.0 - 2.0 * t)


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, f"open {ib.OUTFIT.relative_to(ib.ART.parent).as_posix()}"
    refs = b1.references(ctx)
    body = vc.Body(ctx, refs)
    grip_check = ib.setup(ctx)
    ib.relaxed_right(ctx, RIGHT_OPEN)
    ib.refresh_digits(ctx)                     # the saved digits are the open hand the review shows
    b1.apply_pose(ctx, body.base)
    sword = ib.attach_sword(ctx)
    chest0 = iw.chest(ctx, body.base)
    carry_l, raised_l = chest0.inverted() @ iw.GRIP, chest0.inverted() @ RAISED
    bless_l = chest0.inverted() @ BLESS

    # the idle's breathing body (ib_idle's donor, its loop, feet on the canonical stance)
    action, first, last = ctx.retarget(*ii.DONOR)
    times = [first + (last - first) * k / PHASES for k in range(PHASES)]
    donor = b1.sample(ctx, action, times)
    ref = donor[b1.closest_to_mean(donor)]
    pres, upright = b1.upright_full(ctx, ref, refs["chain_rot"])
    posture = b1.posture_from(ref, pres)
    layered = b1.calibrate(ctx, [b1.layer(p, ref, posture, ii.KEEP) for p in donor], refs["calibration_dz"])
    canon = {s: Vector(v) for s, v in refs["canonical_ankles"].items()}

    s, pel, back, side, gaze = (keyed(n) for n in ("s", "pel", "back", "side", "gaze"))
    tilt = [(-FOLLOW * float(b[0]), FOLLOW * float(d[0])) for b, d in zip(back, side)]      # (forward, to his left)
    share = [min(1.0, max(0.0, float(v[0]))) for v in s]
    bodies = []
    for k, pose in enumerate(layered):
        b1.apply_pose(ctx, pose)
        rig = ctx.rig
        pb = rig.pose.bones["pelvis"]
        to_rig = rig.matrix_world.inverted().to_3x3()
        pb.matrix = Matrix.Translation(to_rig @ uvec(fwd=pel[k][0], right=pel[k][1], up=pel[k][2])) @ pb.matrix
        spine_turn(ctx, b1.LAT, -back[k][0])                       # the chest back
        spine_turn(ctx, uvec(fwd=1.0), side[k][0])                  # bend toward his left (+)
        for bone, w in (("neck_01", 0.45), ("Head", 0.55)):         # eyes up to the icon
            b1.rotate_local(rig, bone, b1.LAT, -math.radians(gaze[k][0] * w))
        bodies.append(b1.place_feet(ctx, b1.capture(rig), canon))

    # the blessing arm: solved at the cross's key phases (one forearm turn for all), then each phase's arm
    # eased between its neighbouring keys and blended with the idle's hanging arm by the raise share
    keys_arm, twist = {}, None
    for kk, (du, dr) in sorted(CROSS.items()):
        wrist = iw.chest(ctx, bodies[kk - 1]) @ bless_l + uvec(up=du, right=dr)
        keys_arm[kk], twist = bless_arm(ctx, bodies[kk - 1], wrist, twist)
    frames = []
    for k, pose in enumerate(bodies):
        a, b, t = eased_between(CROSS, k + 1)
        arm = {n: keys_arm[a][n].slerp(keys_arm[b][n], t) for n in ARM_R}
        out = dict(pose)
        for n in ARM_R:
            out[n] = (pose[n][0].slerp(arm[n], share[k]), pose[n][1])
        bodies[k] = out
        rot = (Matrix.Rotation(math.radians(tilt[k][0]), 4, uvec(right=-1.0))
               @ Matrix.Rotation(math.radians(tilt[k][1]), 4, uvec(fwd=-1.0)))
        frames.append(Matrix.Translation(iw.chest(ctx, pose) @ carry_l.lerp(raised_l, share[k])) @ rot)
    poses, reps = ib.path_left(ctx, bodies, frames, window=float(next((a[7:] for a in ARGS if a.startswith("window=")), 0)))
    turns = twist

    icon = ib.build_icon(ctx)
    inv = ctx.rig.matrix_world.inverted()
    mats = [inv @ f for f in frames]
    place = b2.PhaseObjects(ctx, {icon: mats})

    def pose_at(k):
        b1.apply_pose(ctx, poses[k])
        place(k)

    cols = bn.body_colliders(ctx, PHASES, pose_at, gear=sword)      # the banner over the loop (3 updates a phase)
    place.restore()
    nodes, banner = bn.simulate(frames, 3 / 40.0, True, cols)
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
        hand_r = {o.name: n for o in ctx.skinned + list(ctx.props.values())
                  if not o.hide_render and o.name not in (arms.name, "Byzantine_Padded_Sleeve_R")
                  and (n := b2.overlap_count(o, arms, masks["hand_r"]))}
        ck.append({"icon_body": touch, "sword_body": {f"{o.name}|{part}": n for o in sword
                                                       for part, n in ib.overlaps(ctx, o, skip=("IB_Spathion", "IB_Scabbard")).items()},
                   "right_hand_body": hand_r, "icon_right_hand": b2.overlap_count(icon, arms, masks["hand_r"]),
                   "coat": ib.coat_checks(ctx, (arms, masks)), "lowest_mm": b1.lowest_mm(ctx, p),
                   "stance_mm": b1.stance_match(ctx, p, refs["canonical_ankles"]),
                   "banner": bn.checks(ctx, icon, sword)})
    hook.restore()
    elbow_l, elbow_r = b3.elbow_path(ctx, poses, side="l"), b3.elbow_path(ctx, poses, side="r")
    steps = ib.joint_steps(ctx, poses)
    lg = {"wrist_deg_max": max(r["wrist_deg"] for r in reps), "knuckle_deg_max": max(r["knuckle_deg"] for r in reps),
          "miss_mm_max": max(r["miss_mm"] for r in reps), "wrist_deg": [r["wrist_deg"] for r in reps]}
    checks = {"left_grip": lg, "left_elbow": {k: v for k, v in elbow_l.items() if k != "step_mm"},
              "right_elbow": {k: v for k, v in elbow_r.items() if k != "step_mm"}, "forearm_turn_r_deg": turns,
              "joint_step_px": steps, "per_phase": ck, "upright": upright, "left_grip_mirror": grip_check,
              "banner": banner}
    for k in ("left_grip", "left_elbow", "right_elbow", "forearm_turn_r_deg", "joint_step_px"):
        print(f"## {k}", checks[k])
    print("## share", [round(v, 2) for v in share])
    print("## right elbow steps", elbow_r["step_mm"])
    print("## per phase", ck)
    if QUICK:
        return
    ib.save_state(NAME, {"Icon_Bearer_Bless_Phases": (list(range(1, PHASES + 1)), poses, {"icon": mats},
                                                      {"banner_nodes_icon_space": bn.rows(nodes)})},
                  {"donor": {"library": ii.DONOR[0], "clip": ii.DONOR[1], "frames": [first, last]},
                   "keys": {str(k): v for k, v in KEYS.items()}, "raised_fist_world": list(RAISED),
                   "bless_wrist_world": list(BLESS), "wrist_extension_deg": WRIST_EXT, "icon": ib.ICON,
                   "banner": ib.BANNER,
                   "checks": checks,
                   "carrier": "state 7 (heal), slots 384-639, 32 phases x 8 facings, 3 updates an entry, 1-32 in a "
                              "loop; frames 1-12 also stand in for the unreachable climb"},
                  finger_policy=f"left hand: the B3 power grip mirrored; right hand: {RIGHT_OPEN * 100:.0f} % of the way "
                                f"to it (open, blessing)")
    if iw.DATA_ONLY:
        hook.restore()
        return
    names = {1: "rest", 4: "raise", 8: "raised", 11: "cross up", 15: "cross down", 18: "cross left",
             21: "cross right", 24: "hold", 28: "lower"}
    labels = [f"{k + 1}" + (f" {names[k + 1]}" if k + 1 in names else "") for k in range(PHASES)]
    block = vc.render_block(ctx, NAME, poses, labels, "bless", "phases 1-32 (slots 384-639)", hook)
    hook.restore()
    b1.PPM["mp4"] = 150.0
    seq = [(k, 3) for k in range(PHASES)] * 3
    movie = b1.render_mp4(ctx, NAME, poses, seq, loops=1, name=f"ib_{NAME}", hook=hook)
    hook.restore()
    notes = [f"1-8 he straightens, the chest lifts and leans back {KEYS[8]['back']:.0f} deg, his eyes go up to the icon; "
             f"the icon rises from the walk's hold to above his shoulder (fist {RAISED.z:.2f} m up, the pole following "
             f"{FOLLOW:.0%} of his lean and sway) and the right hand comes up in front of his right shoulder, palm "
             f"out. 9-24 the right hand traces a cross in the air (up 11, down 15, across 18 and 21) while he sways "
             f"from side to side with the icon; 25-32 back to the idle's pose (phase 1 is the idle's phase 1).",
             f"Left fist on the pole: wrist at most {lg['wrist_deg_max']:.1f} deg (limit 8), knuckle row "
             f"{lg['knuckle_deg_max']:.1f} deg, grip within {lg['miss_mm_max']:.0f} mm; elbows' largest steps: left "
             f"{elbow_l['step_mm_max']} mm, right {elbow_r['step_mm_max']} mm. The icon touches the body in "
             f"{sum(1 for c in ck if c['icon_body'])} and the sword in {sum(1 for c in ck if c['sword_body'])} of "
             f"{PHASES} phases. Largest joint move per phase {max(steps)} game px.",
             "Movie: 1-32 three times, 3 updates an entry (2.4 s a loop), 40 per second.",
             bn.note(banner, sum(1 for c in ck if c["banner"]["meets"]), PHASES, "phases",
                     "lifts with the raise, swings as he sways with it and settles as he lowers it"),
             ib.coat_note(ck, "the arms and the tunic's sleeves under the armpits and at the shoulders, where the "
                              "arms already meet the tunic (most as the right arm rises), and the mail collar and the "
                              "helmet's mail at the neck")]
    vc.write_manifest(NAME, "sheet", [block], "Icon Bearer blessing: 32 phases (Bedouin healer heal, slots 384-639)",
                      notes, per_row=16)
    print("## movie", movie)


if __name__ == "__main__":
    main()
