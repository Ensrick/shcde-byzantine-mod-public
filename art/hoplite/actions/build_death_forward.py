"""Stage B1 forward death: collapse to the knee, then fall face down; 24 phases.

Carrier (../CARRIER_PIKEMAN.md, "Deaths"): slots 986-1177 (state 113, killed in melee by most unit
types), 8 facings, delay 2, phases 1-23 once, then 24 held for 60 entries.

No free UAL clip falls forward (DONORS.md), so this chains whole-body donor poses with an authored
topple (playbook 4, rungs 1 and 5):
  f0-f21   UAL1 Fixing_Kneeling f0-f21: from the canonical stance down onto the right knee, the torso
           bending forward to 45 degrees and the hands reaching down and forward;
  f21-f33  topple: an ease-in blend (accelerating) from that kneel to a face-down pose;
  f33-f40  the body lies still (phase 24 is held by the carrier).
The face-down pose is UAL1 Swim_Fwd_Loop f16 (the flattest frame, arms reaching forward), moved so its
knees land where the kneel's knees were and lifted onto the ground (the swimmer floats 0.25 m low).
The upright layer fades out f6-f18 as the body folds. Spear and shield release are B2.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/shared_humanoid.blend --python art/hoplite/actions/build_death_forward.py
then:  py -3 art/hoplite/actions/b1_sheet.py death_forward
"""

import sys
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402

STATE = "death_forward"
KNEEL = ("UAL1", "Fixing_Kneeling", 21)
PRONE = ("UAL1", "Swim_Fwd_Loop", 16)
KEEP = {"core": 1.0, "legs": 1.0, "spine": 0.7, "neck": 0.5, "arm_r": 0.3, "arm_l": 0.3}
FADE = (6, 18)
TOPPLE = (21, 33)
LAST = 40
PHASES = 24
TIME_WEIGHT = 0.3


def knees_xy(ctx, pose):
    b1.apply_pose(ctx, pose)
    mw = ctx.rig.matrix_world
    return sum(((mw @ ctx.rig.pose.bones[n].head).xy for n in ("calf_l", "calf_r")), Vector((0.0, 0.0))) / 2


def move_pelvis_world(ctx, pose, delta):
    """Shift the whole body by a world-space vector (converted to the pelvis's local location)."""
    b1.apply_pose(ctx, pose)
    arm = ctx.rig.matrix_world.inverted().to_3x3() @ Vector(delta)
    local = b1.parent_frame(ctx.rig, "pelvis").to_3x3().inverted() @ arm
    out = dict(pose)
    out["pelvis"] = (pose["pelvis"][0], pose["pelvis"][1] + local)
    return out


def main():
    ctx = b1.Ctx()
    refs = b1.references(ctx)
    kneel_action, _f, _l = ctx.retarget(KNEEL[0], KNEEL[1])
    donor = b1.sample(ctx, kneel_action, range(0, KNEEL[2] + 1))
    prone_action, _f, _l = ctx.retarget(PRONE[0], PRONE[1])
    prone = b1.sample(ctx, prone_action, [PRONE[2]])[0]

    ref = donor[0]
    pres, upright = b1.upright(ctx, ref, refs["tilt_targets"])
    posture = b1.posture_from(ref, pres, refs["arms"])
    kneel = []
    for t, pose in enumerate(donor):
        w = 1.0 - b1.smoothstep(FADE[0], FADE[1], t)
        post, keep = b1.fade(posture, KEEP, ref, w)
        kneel.append(b1.layer(pose, ref, post, keep))
    kneel = b1.calibrate(ctx, kneel, refs["calibration_dz"])
    kneel, lock = b1.lock_feet(ctx, kneel, pins=refs["canonical_ankles"])

    # face-down pose: knees where the kneel's knees are, solid body resting on the ground
    last = kneel[-1]
    shift = knees_xy(ctx, last) - knees_xy(ctx, prone)
    prone = move_pelvis_world(ctx, prone, (shift.x, shift.y, 0.0))
    lift = b1.CONTACT_Z - (b1.lowest_mm(ctx, prone) / 1000.0 + b1.GROUND_Z)
    prone = move_pelvis_world(ctx, prone, (0.0, 0.0, lift))

    frames = list(range(0, LAST + 1))
    feet = {}
    for key, pose in (("kneel", last), ("prone", prone)):
        b1.apply_pose(ctx, pose)
        mw = ctx.rig.matrix_world
        feet[key] = {s: (mw @ ctx.rig.pose.bones[f"foot_{s}"].head, ctx.rig.pose.bones[f"foot_{s}"].matrix.to_quaternion())
                     for s in "lr"}
    seq = list(kneel)
    for t in range(TOPPLE[0] + 1, LAST + 1):
        s = min(1.0, (t - TOPPLE[0]) / (TOPPLE[1] - TOPPLE[0]))
        s = s * s                                     # ease in: the fall accelerates into the ground
        pose = {n: (last[n][0].slerp(prone[n][0], s), last[n][1].lerp(prone[n][1], s)) for n in last}
        # legs: the ankles travel from the kneel's feet to the face-down feet by a two-bone solve, so the
        # legs swing back along the ground instead of through it
        b1.apply_pose(ctx, pose)
        for side in "lr":
            (a0, r0), (a1, r1) = feet["kneel"][side], feet["prone"][side]
            goal, rot = a0.lerp(a1, s), r0.slerp(r1, s)
            b1.solve_leg(ctx, side, goal, rot)
            under = b1.CONTACT_Z - b1.sole_min(ctx, side)
            if under > 0.0:
                b1.solve_leg(ctx, side, goal + Vector((0.0, 0.0, under)), rot)
        seq.append(b1.capture(ctx.rig))
    grounded, floor = b1.body_floor(ctx, seq)
    picks, travel = b1.pick_by_motion(ctx, grounded, PHASES, start=0, end=LAST, time_weight=TIME_WEIGHT)
    phases = [b1.interp(grounded, t) for t in picks]

    checks = {
        "upright": upright, "feet": lock, "floor": floor, "prone_shift_m": [round(shift.x, 3), round(shift.y, 3)],
        "prone_lift_m": round(lift, 3),
        "stance_match_mm_phase1": b1.stance_match(ctx, phases[0], refs["canonical_ankles"]),
        "lowest_point_mm_per_phase": [b1.lowest_mm(ctx, p) for p in phases],
        "skirt_lowest_mm_per_phase": [b1.skirt_mm(ctx, p) for p in phases],
        "max_step_deg": b1.max_step_deg(phases), "motion_m": round(travel, 3),
    }
    meta = {"sources": {"kneel": f"{KNEEL[0]} {KNEEL[1]} f0-f{KNEEL[2]}", "face_down": f"{PRONE[0]} {PRONE[1]} f{PRONE[2]}",
                        "topple": f"ease-in blend f{TOPPLE[0]}-f{TOPPLE[1]}, then still to f{LAST}"},
            "keep": KEEP, "posture_fade_frames": FADE, "time_weight": TIME_WEIGHT,
            "phase_source_frames": [round(t, 2) for t in picks], "checks": checks,
            "carrier": "slots 986-1177, 24 phases x 8 facings, delay 2, 1-23 once, 24 held 60 entries"}
    b1.save_state(STATE, {"Hoplite_B1_Death_Forward": (frames, grounded),
                          "Hoplite_B1_Death_Forward_Phases": (list(range(1, PHASES + 1)), phases)}, meta)
    labels = [f"{i + 1}  f{t:.1f}" for i, t in enumerate(picks)]
    block = b1.render_views(ctx, STATE, phases, labels)
    b1.write_render_manifest(STATE, [block], {
        "title": "Hoplite B1 death, forward fall: 24 phases (carrier 986-1177)",
        "notes": [f"UAL1 Fixing_Kneeling f0-f{KNEEL[2]} (down onto the right knee), then an ease-in topple "
                  f"f{TOPPLE[0]}-f{TOPPLE[1]} to UAL1 Swim_Fwd_Loop f{PRONE[2]} placed face down on the ground; still "
                  f"to f{LAST}.",
                  f"Phases by motion with {TIME_WEIGHT:.0%} time; upright layer fades f{FADE[0]}-f{FADE[1]}; keep {KEEP}.",
                  f"Feet pinned to the canonical stance until they move: drift {lock['planted_drift_mm']} mm. Body kept "
                  f"above ground (lift up to {floor['body_lift_max_mm']} mm). Spear and shield release: B2."],
        "per_row": 12})
    print("## checks", checks)


if __name__ == "__main__":
    main()
