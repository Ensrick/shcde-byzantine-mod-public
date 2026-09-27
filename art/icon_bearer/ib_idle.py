"""Icon Bearer idle: 32 phases x 8 facings (Bedouin healer carrier, slots 640-895), standing with the icon
upright in the left hand, breathing, with a glance up at the icon in the middle of the loop.

Carrier (art/hoplite/CARRIER_BEDOUIN_HEALER.md, "Idle"): slot = 8 x phase + 632 + facing, phases 1-32,
3 updates an entry. State 1 (no enemy within 400) plays phase 1 held 9 entries, 2-8, 9 held 6, 10-25, 26
held 6, 27-32, and loops, so 32 flows into 1. State 2 (an enemy within 400) plays 1-9, 9 held 4 more, 8-1,
1 held 4 more, so 1-9 must read both ways. The native idle stands with the arms crossed, breathing.

  - Body: UAL1 Idle_Loop sampled 32 times evenly round its loop, on the approved upright posture, its arms
    its own (the right hangs relaxed), feet pinned to the canonical stance.
  - Glance: from phase 9 his eyes go up to the icon above his left shoulder (LOOK: head, neck and a little
    of the chest), hold through the middle and come back by 25, eased; 1-9 and 26-32 look ahead, so state
    2's short loop is breathing only.
  - Icon: the walk's hold (ib_walk.GRIP riding the chest, the pole upright), the left arm solved as one
    smooth loop (ib_common.smooth_left).

Run from the repository root (add "quick" for the checks only):
  blender --background -t 2 --factory-startup --python-exit-code 1 art/icon_bearer/outfit_icon_bearer_brass.blend \
      --python art/icon_bearer/ib_idle.py
then:  py -3 art/icon_bearer/ib_sheet.py idle
"""

import math
import sys
from pathlib import Path

from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ib_common as ib  # noqa: E402
from ib_common import b1, b2, b3, vc  # noqa: E402
import ib_walk as iw  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUICK = "quick" in ARGS
NAME = "idle"
PHASES = 32
DONOR = ("UAL1", "Idle_Loop")
KEEP = {"core": 1.0, "legs": 1.0, "spine": 0.8, "neck": 0.6, "arm_r": 0.8, "arm_l": 0.2}
GLANCE = {9: 0.0, 14: 1.0, 21: 1.0, 25: 0.0}        # share of LOOK per key phase; eased between
LOOK = {"up": 22.0, "left": 14.0}                    # deg at the top of the glance
LOOK_SPLIT = {"spine_03": 0.2, "neck_01": 0.35, "Head": 0.45}
TABLES = {"state 1": [1] * 9 + list(range(2, 9)) + [9] * 6 + list(range(10, 26)) + [26] * 6 + list(range(27, 33)),
          "state 2": list(range(1, 10)) + [9] * 4 + list(range(8, 0, -1)) + [1] * 4}


def glance(k):
    keys = sorted(GLANCE)
    if k <= keys[0] or k >= keys[-1]:
        return 0.0
    for a, b in zip(keys, keys[1:]):
        if a <= k <= b:
            t = (k - a) / (b - a)
            return GLANCE[a] + (GLANCE[b] - GLANCE[a]) * t * t * (3.0 - 2.0 * t)
    return 0.0


PARTS = {"arm_l": "left arm", "arm_r": "right arm", "Male_Peasant_Body": "tunic", "Male_Peasant_Legs": "legs",
         "Byzantine_Mail_Gorget": "mail collar", "Byzantine_Fitted_Helmet": "helmet",
         "Byzantine_Padded_Sleeve_L": "left sleeve", "Byzantine_Padded_Sleeve_R": "right sleeve",
         "CC0_Head_Only": "head"}


def coat_max(ck):
    """Per part the coat meets (shell and plates together), the most triangle pairs in any phase."""
    out = {}
    for c in ck:
        per = {}
        for key, n in c["coat"].items():
            part = key.split("|", 1)[1]
            part = PARTS.get(part, part)
            per[part] = per.get(part, 0) + n
        for part, n in per.items():
            out[part] = max(out.get(part, 0), n)
    return out


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, f"open {ib.OUTFIT.relative_to(ib.ART.parent).as_posix()}"
    refs = b1.references(ctx)
    body = vc.Body(ctx, refs)
    grip_check = ib.setup(ctx)
    b1.apply_pose(ctx, body.base)
    sword = ib.attach_sword(ctx)
    grip_local = iw.chest(ctx, body.base).inverted() @ iw.GRIP

    # the body: the donor's loop on the upright posture, feet pinned to the canonical stance
    action, first, last = ctx.retarget(*DONOR)
    times = [first + (last - first) * k / PHASES for k in range(PHASES)]
    donor = b1.sample(ctx, action, times)
    ref = donor[b1.closest_to_mean(donor)]
    pres, upright = b1.upright_full(ctx, ref, refs["chain_rot"])
    posture = b1.posture_from(ref, pres)
    layered = b1.calibrate(ctx, [b1.layer(p, ref, posture, KEEP) for p in donor], refs["calibration_dz"])
    canon = {s: Vector(v) for s, v in refs["canonical_ankles"].items()}
    bodies = []
    for k, pose in enumerate(layered):
        b1.apply_pose(ctx, pose)
        s = glance(k + 1)
        for bone, share in LOOK_SPLIT.items():
            b1.rotate_local(ctx.rig, bone, b1.LAT, -math.radians(LOOK["up"] * s * share))
            b1.rotate_local(ctx.rig, bone, b1.UP, math.radians(LOOK["left"] * s * share))
        bodies.append(b1.place_feet(ctx, b1.capture(ctx.rig), canon))

    # the icon: the walk's hold riding the chest, the pole upright; the left arm as one smooth loop
    frames = [Matrix.Translation(iw.chest(ctx, p) @ grip_local) for p in bodies]
    poses, reps, first_pass = ib.smooth_left(ctx, bodies, frames)
    icon = ib.build_icon(ctx)
    inv = ctx.rig.matrix_world.inverted()
    mats = [inv @ f for f in frames]
    hook = b2.PhaseObjects(ctx, {icon: mats})
    arms, masks = vc.hand_masks(ctx)
    ck, pitch = [], []
    for k, p in enumerate(poses):
        b1.apply_pose(ctx, p)
        hook(k)
        pitch.append(round(b1.gaze_pitch_deg(ctx.rig), 1))
        touch = ib.overlaps(ctx, icon, skip=(arms.name,))
        if n := b2.overlap_count(icon, arms, ~masks["hand_l"]):
            touch["arms without the left hand"] = n
        ck.append({"icon_body": touch, "sword_body": {f"{o.name}|{part}": n for o in sword
                                                       for part, n in ib.overlaps(ctx, o, skip=("IB_Spathion", "IB_Scabbard")).items()},
                   "icon_sword": sum(b2.overlap_count(icon, o) for o in sword), "coat": ib.coat_checks(ctx, (arms, masks)),
                   "lowest_mm": b1.lowest_mm(ctx, p), "stance_mm": b1.stance_match(ctx, p, refs["canonical_ankles"])})
    hook.restore()
    elbow = b3.elbow_path(ctx, poses, side="l")
    steps = ib.joint_steps(ctx, poses)
    lg = {"wrist_deg_max": max(r["wrist_deg"] for r in reps), "knuckle_deg_max": max(r["knuckle_deg"] for r in reps),
          "miss_mm_max": max(r["miss_mm"] for r in reps)}
    checks = {"left_grip": lg, "left_elbow": {k: v for k, v in elbow.items() if k != "step_mm"}, "gaze_pitch_deg": pitch,
              "joint_step_px": steps, "per_phase": ck, "upright": upright, "left_grip_mirror": grip_check}
    for k in ("left_grip", "left_elbow", "gaze_pitch_deg", "joint_step_px"):
        print(f"## {k}", checks[k])
    print("## per phase", ck)
    if QUICK:
        return
    ib.save_state(NAME, {"Icon_Bearer_Idle_Phases": (list(range(1, PHASES + 1)), poses, {"icon": mats})},
                  {"donor": {"library": DONOR[0], "clip": DONOR[1], "frames": [first, last]}, "keep": KEEP,
                   "glance": {str(k): v for k, v in GLANCE.items()}, "look_deg": LOOK, "look_split": LOOK_SPLIT,
                   "grip_standing_world": list(iw.GRIP), "icon": ib.ICON, "checks": checks,
                   "carrier": "slots 640-895, 32 phases x 8 facings, 3 updates an entry; state 1 loops 1-32 with holds "
                              "at 1, 9 and 26, state 2 ping-pongs 1-9"})
    labels = [f"{k + 1}" + (" look" if glance(k + 1) > 0.5 else "") for k in range(PHASES)]
    block = vc.render_block(ctx, NAME, poses, labels, "idle", "phases 1-32 (slots 640-895)", hook)
    hook.restore()
    b1.PPM["mp4"] = 170.0
    seq = [(p - 1, 3) for p in TABLES["state 1"]] * 2 + [(p - 1, 3) for p in TABLES["state 2"]] * 2
    movie = b1.render_mp4(ctx, NAME, poses, seq, loops=1, name=f"ib_{NAME}", hook=hook)
    hook.restore()
    notes = [f"UAL1 Idle_Loop round its loop on the upright posture, feet on the canonical stance (within "
             f"{max(c['stance_mm'] for c in ck)} mm); right arm the donor's, hanging relaxed. From 9 his eyes go up to "
             f"the icon (head, neck and a little of the chest: up {LOOK['up']:.0f}, left {LOOK['left']:.0f} deg), hold "
             f"14-21 and come back by 25; 1-9 is breathing only (state 2's loop).",
             f"Icon upright in the left hand as in the walk: wrist at most {lg['wrist_deg_max']:.1f} deg (limit 8), "
             f"knuckle row {lg['knuckle_deg_max']:.1f} deg, grip within {lg['miss_mm_max']:.0f} mm; left elbow's largest "
             f"step {elbow['step_mm_max']} mm. The icon touches the body in {sum(1 for c in ck if c['icon_body'])} and the "
             f"sword in {sum(1 for c in ck if c['sword_body'])} of {PHASES} phases. Largest joint move per phase "
             f"{max(steps)} game px.",
             "Movie: state 1's table twice (1 held 9, 2-8, 9 held 6, 10-25, 26 held 6, 27-32), then state 2's twice "
             "(1-9, 9 held, 8-1, 1 held), 3 updates an entry, 40 per second.",
             "Outfit: the Fire Siphoner's brass lamellar coat and helmet (ib_outfit.py), his own hands. The coat "
             "meets " + ", ".join(f"{p} ({n})" for p, n in sorted(coat_max(ck).items())) + " triangle pairs at "
             "most: the arms and the tunic's sleeves under the armpits and at the shoulders, where the arms "
             "already meet the tunic, and the mail collar, the helmet's mail and the tunic's neck at the collar."]
    vc.write_manifest(NAME, "sheet", [block], "Icon Bearer idle: 32 phases (Bedouin healer, slots 640-895)", notes,
                      per_row=16)
    print("## movie", movie)


if __name__ == "__main__":
    main()
