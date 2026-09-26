"""Isolated B4 alert-idle candidate for the author's 2026-09-26 in-game notes.

Keep B3 intact. The head and neck glance right, pause, return to centre, pause,
then glance left and return. The chest does not turn with the glance. The 30
poses are reviewed at six game updates each (4.5 seconds at 40 Hz), without the
Pikeman's front-only ping-pong table. Eight facing sprites and independent
playback by the new-unit runtime are still required before in-game acceptance.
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

b2.DATA = b1.DATA = b1.ACTIONS / "b4"
b2.WORK = b1.WORK = b1.ACTIONS / "_work" / "b4"

STATE = "alert"
PHASES = 30
BREATH = 0.20                        # retain only a very small body motion
# + yaw is to his left, so the first look (right) is negative.
GLANCE = {1: 0.0, 3: 0.0, 8: -28.0, 11: -28.0, 15: 0.0,
          18: 0.0, 23: 28.0, 26: 28.0, 30: 0.0}
GLANCE_SPLIT = {"neck_01": 0.35, "Head": 0.65}
UPDATES_PER_PHASE = 6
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

    # Subtle breathing; the guard's own head yaw is removed, then only neck/head turn.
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
            "review_playback": {"updates_per_phase": UPDATES_PER_PHASE, "updates_per_second": 40,
                                "facings_required": 8},
            "carrier": "custom new-unit idle; cannot use the Pikeman's front-only ping-pong idle table"}
    b2.save_state(STATE, {"Hoplite_B4_Alert_Phases": (list(range(1, PHASES + 1)), phases)}, meta)
    labels = [f"{k + 1}  {heads[k]:+.0f}" for k in range(PHASES)]
    block = b1.render_views(ctx, STATE, phases, labels, views=("3q", *(f"g{i}" for i in range(8))),
                            ppm={f"g{i}": ppm for i in range(8)})
    block["heading"] = "B4 phases 1-30 (head and neck yaw, + to his left)"
    b1.PPM["mp4"] = 200.0
    seq = [(p - 1, UPDATES_PER_PHASE) for p in range(1, PHASES + 1)]
    movie = b1.render_mp4(ctx, STATE, phases, seq, loops=2, name="b4_alert")
    b1.write_render_manifest(STATE, [block], {
        "title": "Hoplite B4 alert idle: slow head-only right/left glance, 8-facing runtime pending",
        "notes": [f"Head and neck only: right {abs(GLANCE[11]):.0f} deg, back to centre, pause, left "
                  f"{GLANCE[26]:.0f} deg, back to centre. Breathing at "
                  f"{BREATH:.0%} of B2's (chest travel {checks['breathing_chest_travel_mm']['b3']} mm, B2 "
                  f"{checks['breathing_chest_travel_mm']['b2']} mm).",
                  f"Power grip (B3 digits): wrist {min(grip['wrist_bend_deg']):.1f}-{grip['wrist_bend_deg_max']:.1f} deg, "
                  f"knuckle row {grip['knuckle_deg_max']:.1f} deg; spear arm held at one hand turn and elbow swivel.",
                  f"Movie: 30 phases at {UPDATES_PER_PHASE} updates per phase / 40 updates per second, twice; "
                  "requires new-unit playback rather than the Pikeman idle table."],
        "movie": movie, "per_row": 15})
    print("## checks", {k: v for k, v in checks.items() if k not in ("grip",)})
    print("## grip", {k: v for k, v in grip.items() if k != "knuckle_deg"})


if __name__ == "__main__":
    main()
