"""Stage B3 alert idle (item 5): on guard, a casual glance left, then right, then straight ahead, over very
subtle breathing. It replaces the idle for the carrier's idle slots 192-221 (b3_idle.py stays as item 1's
record of the pinky fix).

The author (2026-09-26): "The breathing animation isn't necessary, but it might prove useful if you make
it a bit more subtle ... You just have him stand up, and casually turn his head to glance left, and then
right, and then looking straight ahead for the majority."

Carrier (../CARRIER_PIKEMAN.md, "Idle"): 30 front-facing phases, 1 update per entry, played by two
tables that run the phases forwards and backwards: 1-15, 15-1, 1-30, 30-15, 16-30, 29-1 (3.0 s) and
1-30, 30-1, then phase 1 held for 36 entries (2.4 s). So every stretch of phases must read both ways, and
the first half is played far more often than the second.

  - Breathing: b2_idle's half-breath (UAL2 Idle_Shield_Loop spaced by motion over the 30 phases), kept at
    BREATH of its size around phase 1.
  - Glance: phases 1-12 look straight ahead (the guard's own slight head turn taken out). From 13 the head
    turns to his left (GLANCE), holds, swings across to his right, holds and comes back to the front by
    30; the neck and a little of the chest turn with it (GLANCE_SPLIT), eased in and out. Played
    backwards the glance runs right, then left.
  - Spear arm: b2_idle's carry, solved once at phase 1 and then held at that hand turn and elbow swivel
    (b3_common.place_spear_fixed) while the chest carries the grip, so the arm cannot hop between arms.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b3_alert.py
then:  py -3 art/hoplite/actions/b1_sheet.py alert b3
"""

import math
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b3_common as b3  # noqa: E402
import b2_idle  # noqa: E402

STATE = "alert"
PHASES = 30
BREATH = 0.35                        # share of b2_idle's breathing kept
# head turn to his left (+) and right (-) per key phase (deg); phases between are eased (smoothstep)
GLANCE = {12: 0.0, 17: 35.0, 19: 35.0, 24: -35.0, 26: -35.0, 30: 0.0}
GLANCE_SPLIT = {"spine_03": 0.12, "neck_01": 0.33, "Head": 0.55}
TABLES = {"A": list(range(1, 16)) + list(range(15, 0, -1)) + list(range(1, 31)) + list(range(30, 14, -1))
          + list(range(16, 31)) + list(range(29, 0, -1)),
          "B": list(range(1, 31)) + list(range(30, 0, -1)) + [1] * 36}
ARMS = ("arm_r",)                    # re-solved to the spear; everything else is blended toward phase 1


def glance_deg(k):
    """Head turn at phase k (1-based): eased between the keyed phases, 0 before the first."""
    keys = sorted(GLANCE)
    if k <= keys[0]:
        return GLANCE[keys[0]]
    for a, b in zip(keys, keys[1:]):
        if a <= k <= b:
            t = (k - a) / (b - a)
            s = t * t * (3.0 - 2.0 * t)
            return GLANCE[a] + (GLANCE[b] - GLANCE[a]) * s
    return GLANCE[keys[-1]]


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    b2.attach_spear_to_palm(ctx)
    refs = b1.references(ctx)
    ref_carry = b2.carry_reference(ctx, refs["guard_pose"])
    action, first, last = ctx.retarget(*b2_idle.DONOR)
    donor = b1.sample(ctx, action, range(first, last + 1))
    ref = donor[b1.closest_to_mean(donor[:-1])]
    pres, upright = b1.upright_full(ctx, ref, refs["chain_rot"])
    posture = b1.posture_from(ref, pres, refs["arms"])
    layered = b1.calibrate(ctx, [b1.layer(p, ref, posture, b2_idle.KEEP) for p in donor], refs["calibration_dz"])
    locked, lock = b1.lock_feet(ctx, layered, pins=refs["canonical_ankles"])
    leans = []
    for pose in locked[:-1]:
        b1.apply_pose(ctx, pose)
        leans.append(b1.lean_deg(ctx.rig))
    lo = min(range(len(leans)), key=lambda i: leans[i])
    hi = max(range(lo, len(leans)), key=lambda i: leans[i])
    picks, _travel = b1.pick_by_motion(ctx, locked, PHASES, start=lo, end=hi)
    breath = [b1.interp(locked, t) for t in picks]

    # subtle breathing: every bone but the spear arm blended toward phase 1; then the glance, measured
    # from straight ahead (the guard's own head turn, AHEAD_DEG to his left, is taken out)
    base = breath[0]
    b1.apply_pose(ctx, base)
    g = b1.gaze(ctx.rig)
    ahead = math.degrees(math.atan2(g.x, -g.y))
    bodies = []
    for k, pose in enumerate(breath):
        out = {n: (base[n][0].slerp(q, BREATH), base[n][1].lerp(loc, BREATH)) for n, (q, loc) in pose.items()}
        b1.apply_pose(ctx, out)
        yaw = math.radians(glance_deg(k + 1) - ahead)
        for bone, share in GLANCE_SPLIT.items():
            b1.rotate_local(ctx.rig, bone, b1.UP, yaw * share)
        bodies.append(b1.capture(ctx.rig))
    bodies = [b1.place_feet(ctx, p, {s: Vector(v) for s, v in refs["canonical_ankles"].items()}) for p in bodies]

    # the spear arm: solved once at phase 1, then held at that hand turn and elbow swivel
    grip0, pole0 = b2.carry_target(ctx, bodies[0], ref_carry)
    _p, rep0 = b2.place_spear_line(ctx, bodies[0], grip0, b2.UP, pole0)
    phases, reports = [], []
    for pose in bodies:
        grip, pole = b2.carry_target(ctx, pose, ref_carry)
        lift = max(0.0, b1.CONTACT_Z + b2_idle.BUTT_CLEAR - (grip.z - ctx.grip_height))
        out, rep = b3.place_spear_fixed(ctx, pose, grip + Vector((0.0, 0.0, lift)), b2.UP, pole,
                                        rep0["roll_deg"], rep0["swivel_deg"])
        phases.append(out)
        reports.append(rep)

    ppm = b2.game_ppm(ctx, refs["guard_pose"])
    grip = b2.grip_checks(ctx, phases)
    heads = []
    for pose in phases:
        b1.apply_pose(ctx, pose)
        g = b1.gaze(ctx.rig)
        heads.append(round(math.degrees(math.atan2(g.x, -g.y)), 1))       # + to his left
    b1.apply_pose(ctx, breath[0])
    chest0 = ctx.rig.matrix_world @ ctx.rig.pose.bones["spine_03"].head
    b1.apply_pose(ctx, breath[-1])
    breath_full = (ctx.rig.matrix_world @ ctx.rig.pose.bones["spine_03"].head - chest0).length
    checks = {"grip": grip, "grip_height_m": round(ctx.grip_height, 4),
              "head_turn_deg": heads, "breathing_chest_travel_mm": {"b2": round(breath_full * 1000, 1),
                                                                     "b3": round(breath_full * BREATH * 1000, 1)},
              "elbow_path": {s: {k: v for k, v in b3.elbow_path(ctx, phases, s, cyclic=False).items() if k != "step_mm"}
                             for s in "rl"},
              "upright": upright, "feet": lock, "props": b2.prop_report(ctx, phases),
              "stance_match_mm": b1.stance_match(ctx, phases[0], refs["canonical_ankles"]),
              "overlaps": {k + 1: o["parts"] for k, p in enumerate(phases)
                           if (o := b2.prop_overlaps(ctx, p))["spear_body"] + o["shield_body"]},
              "guard_head_turn_deg_taken_out": round(ahead, 1),
              "max_step_deg": b1.max_step_deg(phases), "game_px_per_m": round(ppm, 2)}
    meta = {"base": b2.BASE.name, "grip_file": b2.GRIP_FILE.name, "carry": b2.CARRY,
            "donor": {"library": b2_idle.DONOR[0], "clip": b2_idle.DONOR[1], "frames": [first, last]},
            "keep": b2_idle.KEEP, "breath_share": BREATH, "glance_deg": {str(k): v for k, v in GLANCE.items()},
            "glance_split": GLANCE_SPLIT, "phase_source_frames": [round(t, 3) for t in picks], "checks": checks,
            "spear_arm": {"roll_deg": rep0["roll_deg"], "swivel_deg": rep0["swivel_deg"]},
            "carrier": "slots 192-221 (the idle tables), 1 facing (front), delay 0, ping-pong tables A and B"}
    b2.save_state(STATE, {"Hoplite_B3_Alert_Phases": (list(range(1, PHASES + 1)), phases)}, meta)
    labels = [f"{k + 1}  {heads[k]:+.0f}" for k in range(PHASES)]
    block = b1.render_views(ctx, STATE, phases, labels, ppm={"g1": ppm, "g3": ppm})
    block["heading"] = "phases 1-30 (label: head turn, deg, + to his left)"
    b1.PPM["mp4"] = 200.0
    seq = [(p - 1, 1) for p in TABLES["A"] + TABLES["B"]]
    movie = b1.render_mp4(ctx, STATE, phases, seq, loops=2, name="b3_alert")
    b1.write_render_manifest(STATE, [block], {
        "title": "Hoplite B3 alert idle: glance left, right, then ahead over subtle breathing (30 phases, carrier 192-221)",
        "notes": [f"Phases 1-12 straight ahead; 13-30 glance to his left ({GLANCE[19]:.0f} deg), across to his right "
                  f"and back to the front, eased; the neck and a little of the chest turn with the head. Breathing at "
                  f"{BREATH:.0%} of B2's (chest travel {checks['breathing_chest_travel_mm']['b3']} mm, B2 "
                  f"{checks['breathing_chest_travel_mm']['b2']} mm).",
                  f"Power grip (B3 digits): wrist {min(grip['wrist_bend_deg']):.1f}-{grip['wrist_bend_deg_max']:.1f} deg, "
                  f"knuckle row {grip['knuckle_deg_max']:.1f} deg; spear arm held at one hand turn and elbow swivel.",
                  "Movie: the carrier's idle table A (1-15, 15-1, 1-30, 30-15, 16-30, 29-1), then table B (1-30, 30-1, "
                  "1 held), 1 update per entry at 40 per second, twice."],
        "movie": movie, "per_row": 15})
    print("## checks", {k: v for k, v in checks.items() if k not in ("grip",)})
    print("## grip", {k: v for k, v in grip.items() if k != "knuckle_deg"})


if __name__ == "__main__":
    main()
