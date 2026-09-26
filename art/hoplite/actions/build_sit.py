"""Stage B1 sit down and rest: 32 front-facing phases.

Carrier (../CARRIER_PIKEMAN.md, "Sit down and rest"): slots 222-253, one facing (front), delay 2.
Phases 1-12 go from standing to seated on the ground and are played 12 to 1 to stand up; the rest
tables loop 12-32, with 32 flowing back into 12. Phase 1 must match the idle pose.

Sources:
  1-12   UAL2 LayToIdle played backwards, f46 (standing) to f20 (seated on the ground, leaning back on
         the left hand), blended in over its first frames from the B1 idle's phase 1, so the sit starts
         exactly on the idle pose (needs b1/idle.json: run build_idle.py first);
  12-32  a seated breathing loop: one full breath of UAL2 Idle_Shield_Loop (lean minimum f7 to the next
         minimum f44), spine, neck and arms only, layered on the held seated pose. Phase 12 is the seated
         pose itself, and 32 is one step before it.
The upright layer and the carry-pose arms fade out while sitting down. Spear and shield: B2.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/shared_humanoid.blend --python art/hoplite/actions/build_sit.py
then:  py -3 art/hoplite/actions/b1_sheet.py sit
"""

import json
import math
import sys
from pathlib import Path

import numpy as np
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402

STATE = "sit"
SIT = ("UAL2", "LayToIdle", 46, 20)            # played from 46 back to 20
BREATH = ("UAL2", "Idle_Shield_Loop", 7, 44)   # lean minimum to the next minimum
KEEP = {"core": 1.0, "legs": 1.0, "spine": 0.7, "neck": 0.5, "arm_r": 0.3, "arm_l": 0.3}
KEEP_SEATED = {"core": 0.0, "legs": 0.0, "spine": 0.7, "neck": 0.5, "arm_r": 0.3, "arm_l": 0.3}
FADE = (4, 16)          # posture fade, in samples of the backwards timeline
BLEND_IN = 6            # samples to blend from the idle pose into the donor
SIT_PHASES, LOOP_PHASES = 12, 21
TIME_WEIGHT = 0.3
UNTURN = 0.85           # share of the donor's sideways turn removed by the end of the sit-down
UNTURN_RAMP = (2, 22)   # samples of the backwards timeline over which the counter-turn eases in


def hip_yaw(ctx, pose):
    b1.apply_pose(ctx, pose)
    d = ctx.rig.pose.bones["thigh_l"].head - ctx.rig.pose.bones["thigh_r"].head
    return math.degrees(math.atan2(d.y, d.x))


def unturn(ctx, seq):
    """Counter-rotate the hips about the vertical so the seated pose faces the front like the stance."""
    yaw0, yaw1 = hip_yaw(ctx, seq[0]), hip_yaw(ctx, seq[-1])
    total = (yaw1 - yaw0 + 180.0) % 360.0 - 180.0
    out = []
    for i, pose in enumerate(seq):
        angle = -math.radians(total) * UNTURN * b1.smoothstep(UNTURN_RAMP[0], UNTURN_RAMP[1], i)
        b1.apply_pose(ctx, pose)
        b1.rotate_local(ctx.rig, "pelvis", b1.UP, angle)
        out.append(b1.capture(ctx.rig))
    return out, round(total, 1)


def idle_phase1():
    data = json.loads((b1.DATA / "idle.json").read_text(encoding="utf-8"))["actions"]["Hoplite_B1_Idle_Phases"]
    return {n: (Quaternion(data["rotation_quaternion"][n][0]),
                Vector(data["location"][n][0]) if n in b1.MOVE else Vector((0.0, 0.0, 0.0))) for n in b1.BODY}


def main():
    ctx = b1.Ctx()
    refs = b1.references(ctx)
    lay_action, _f, _l = ctx.retarget(SIT[0], SIT[1])
    frames = list(range(SIT[2], SIT[3] - 1, -1))
    donor = b1.sample(ctx, lay_action, frames)
    ref = donor[0]
    pres, upright = b1.upright(ctx, ref, refs["tilt_targets"])
    posture = b1.posture_from(ref, pres, refs["arms"])
    seq = []
    for i, pose in enumerate(donor):
        w = 1.0 - b1.smoothstep(FADE[0], FADE[1], i)
        post, keep = b1.fade(posture, KEEP, ref, w)
        seq.append(b1.layer(pose, ref, post, keep))
    seq = b1.calibrate(ctx, seq, refs["calibration_dz"])
    seq, turned = unturn(ctx, seq)
    seq, lock = b1.lock_feet(ctx, seq, pins=refs["canonical_ankles"])
    start = idle_phase1()
    for i in range(BLEND_IN):
        s = b1.smoothstep(0, BLEND_IN, i)
        seq[i] = {n: (start[n][0].slerp(seq[i][n][0], s), start[n][1].lerp(seq[i][n][1], s)) for n in seq[i]}
    seq, floor = b1.body_floor(ctx, seq)
    picks, travel = b1.pick_by_motion(ctx, seq, SIT_PHASES, time_weight=TIME_WEIGHT)
    sit = [b1.interp(seq, t) for t in picks]
    seated = sit[-1]

    breath_action, _f, _l = ctx.retarget(BREATH[0], BREATH[1])
    b_first, b_last = BREATH[2], BREATH[3]
    b_frames = [b_first + (b_last - b_first) * k / LOOP_PHASES for k in range(LOOP_PHASES)]
    breath = b1.sample(ctx, breath_action, b_frames)
    b_ref = breath[0]
    post_seated = {n: q for n, (q, _l) in seated.items()}
    loc_seated = {n: seated[n][1] for n in b1.MOVE}
    loop = [b1.layer(p, b_ref, post_seated, KEEP_SEATED, loc_seated) for p in breath]
    phases = sit + loop[1:]

    steps = [b1.pose_angle(a, b) for a, b in zip(loop, loop[1:] + loop[:1])]
    checks = {
        "upright": upright, "feet": lock, "floor": floor, "donor_turn_deg": turned,
        "seated_hip_yaw_vs_stance_deg": round(hip_yaw(ctx, seated) - hip_yaw(ctx, phases[0]), 1),
        "phase1_vs_idle_deg": round(b1.pose_angle(phases[0], start), 3),
        "stance_match_mm_phase1": b1.stance_match(ctx, phases[0], refs["canonical_ankles"]),
        "phase12_equals_loop_start_deg": round(b1.pose_angle(phases[11], loop[0]), 3),
        "loop_step_32_to_12_deg": round(steps[-1], 3), "loop_step_median_deg": round(float(np.median(steps)), 3),
        "lowest_point_mm": [b1.lowest_mm(ctx, p) for p in (phases[0], phases[5], phases[11], phases[20], phases[31])],
        "skirt_lowest_mm_seated": b1.skirt_mm(ctx, seated),
        "max_step_deg_sit": b1.max_step_deg(sit),
    }
    meta = {"sources": {"sit_down": f"{SIT[0]} {SIT[1]} f{SIT[2]} back to f{SIT[3]}, blended from the B1 idle phase 1",
                        "seated_loop": f"{BREATH[0]} {BREATH[1]} f{b_first}-f{b_last} spine/neck/arms on the seated pose"},
            "keep_sit_down": KEEP, "keep_seated": KEEP_SEATED, "posture_fade_samples": FADE,
            "time_weight": TIME_WEIGHT, "sit_phase_source_frames": [round(frames[0] - t, 2) for t in picks],
            "loop_source_frames": [round(f, 2) for f in b_frames], "checks": checks,
            "carrier": "slots 222-253, 1 facing (front), delay 2; 1-12 sit (12-1 stand), 12-32 seated loop"}
    b1.save_state(STATE, {"Hoplite_B1_Sit_Down": (list(range(len(seq))), seq),
                          "Hoplite_B1_Sit_Phases": (list(range(1, len(phases) + 1)), phases)}, meta)
    labels = [f"{i + 1}  f{frames[0] - t:.1f}" for i, t in enumerate(picks)] + \
             [f"{12 + k}  breath {k}/{LOOP_PHASES}" for k in range(1, LOOP_PHASES)]
    block = b1.render_views(ctx, STATE, phases, labels)
    b1.write_render_manifest(STATE, [block], {
        "title": "Hoplite B1 sit down and rest: 32 front-facing phases (carrier 222-253)",
        "notes": [f"1-12: UAL2 LayToIdle backwards f{SIT[2]}-f{SIT[3]}, starting on the idle's phase 1 "
                  f"({checks['phase1_vs_idle_deg']} deg off); played 12-1 to stand up.",
                  f"12-32: one breath of Idle_Shield_Loop (f{b_first}-f{b_last}) on the seated pose; 32 to 12 turns "
                  f"{checks['loop_step_32_to_12_deg']} deg against a median step of {checks['loop_step_median_deg']}.",
                  f"Feet pinned to the canonical stance until they move; body kept above ground (lift up to "
                  f"{floor['body_lift_max_mm']} mm). Seated skirt reaches {checks['skirt_lowest_mm_seated']} mm "
                  f"(garment issue). Spear and shield: B2."],
        "per_row": 16})
    print("## checks", checks)


if __name__ == "__main__":
    main()
