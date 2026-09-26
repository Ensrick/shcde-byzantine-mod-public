"""Stage B2 celebrate, equipped: the spear pumped overhead (1-4), then the shield raised high and pumped (5-8).

Carrier (../CARRIER_PIKEMAN.md, "Celebrate"): slots 128-191, 8 facings, delay 4 (5 updates per entry);
per unit one of two tables: 1,2,3,4,3,2,1,2,3,4,3,2 (a ping-pong over 1-4) or 5,5,6,6,7,7,8,8 twice
(looping 8 back to 5).

Author direction (2026-09-25): phases 1-4, the right hand pumps the SPEAR overhead, point up; phases 5-8,
the left arm raises the SHIELD high and pumps it on a high / middle / low / middle beat. In both the
other hand keeps its item in a relaxed carry (the B2 idle's carry).
Pose targets on the B2 idle phase 1 (b2/idle.json; run b2_idle.py first). Right hand: grip-wrap's
power grip (wrist within 8 deg of straight, knuckle row along the shaft):
  1-4  the spear point up in the right hand, pumped from shoulder height to overhead, the fist above the
       helmet at the top; the shaft leans back as the forearm tips up, 25 deg at the top
       (b2_common.place_spear_line), and the right shoulder rises with the arm; the gaze lifts with it;
       played 1-4-1;
  5-8  the shield rides the left forearm high above the left shoulder, facing forward and a little up,
       its strap centre pumping high, middle, low, middle (b2_common.place_shield), the knees giving on
       the low beat; loops 8 to 5. The spear stays in the idle's carry, re-solved as the chest moves.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b2_celebrate.py
then:  py -3 art/hoplite/actions/b1_sheet.py celebrate b2
"""

import json
import math
import sys
from pathlib import Path

import numpy as np
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402

STATE = "celebrate"
# spear pump: grip from the right shoulder joint (fwd, right, up) m; shaft tilt from vertical (forward,
# out to the right) in degrees, point up (negative forward = the tip leans back). The power grip holds a
# shaft about 69 deg off the forearm, so as the fist rises from shoulder height to overhead the forearm
# tips up and the shaft leans back with it, 25 deg at the top (the author's call, 2026-09-25). The
# shoulder rises with the arm (SHRUG, deg of clavicle lift), which puts the fist above the helmet at
# the top without the raised arm touching it
SPEAR = {1: ((0.30, 0.14, 0.02), (-5.0, 0.0)), 2: ((0.33, 0.12, 0.16), (-12.0, 0.0)),
         3: ((0.36, 0.11, 0.30), (-19.0, 0.0)), 4: ((0.37, 0.11, 0.41), (-25.0, 0.0))}
SHRUG = {1: 0.0, 2: 6.0, 3: 14.0, 4: 22.0}
TWIST = (-20.0, 85.0)              # forearm twist kept on the thumb-up side through the pump (deg)
# shield raise: strap centre from the left shoulder joint (fwd, right, up) m and face tilt up (deg). The
# forearm runs out to the left across the board's back, so the board stands above it, beside the head
# rather than over the face; the strap rides near the elbow, so the pump is the upper arm lifting
SHIELD = {5: ((0.04, -0.21, 0.18), 12.0), 6: ((0.05, -0.26, 0.12), 10.0), 7: ((0.06, -0.28, 0.06), 8.0),
          8: ((0.05, -0.26, 0.12), 10.0)}
FOREARM = (0.0, -1.0, 0.4)        # out to the left and up: the board's lower edge swings away from the shoulder
FACE_LEFT = 20.0                   # deg the raised board's face turns out to the left, its back off the shoulder
LOOK = {1: 4.0, 2: 6.0, 3: 8.0, 4: 10.0, 5: 10.0, 6: 9.0, 7: 8.0, 8: 9.0}     # gaze lift (deg)
LEAN = {1: 0.0, 2: -1.0, 3: -2.0, 4: -3.0, 5: -2.0, 6: -1.0, 7: 0.0, 8: -1.0}  # chest pitch from the idle (deg)
BOB = {7: -0.015, 6: -0.005, 8: -0.005}                                         # pelvis, m (knees give)
POLE = (0.0, 1.0, -0.6)           # spear elbow out to the right and down
CONE = 10.0                        # deg the pumped spear may turn off its line for a straight wrist
BUTT_CLEAR = 0.005
TABLES = [[1, 2, 3, 4, 3, 2, 1, 2, 3, 4, 3, 2], [5, 5, 6, 6, 7, 7, 8, 8, 5, 5, 6, 6, 7, 7, 8, 8]]


def idle_phase1():
    data = json.loads((b2.DATA / "idle.json").read_text(encoding="utf-8"))["actions"]["Hoplite_B2_Idle_Phases"]
    return {n: (Quaternion(data["rotation_quaternion"][n][0]),
                Vector(data["location"][n][0]) if n in b1.MOVE else Vector((0.0, 0.0, 0.0))) for n in b1.BODY}


def unit(fwd, right, up):
    return Vector((-right, -fwd, up))


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    b2.attach_spear_to_palm(ctx)
    refs = b1.references(ctx)
    base = idle_phase1()
    canon = refs["canonical_ankles"]
    ref_carry = b2.carry_reference(ctx, refs["guard_pose"])
    b1.apply_pose(ctx, base)
    idle_tilt = b1.sagittal_deg(ctx.rig, "spine_03")
    phases, spear_rep, shield_rep = [], {}, {}
    for k in range(1, 9):
        pose = b2.set_chest_pitch(ctx, base, idle_tilt + LEAN[k], refs["gaze_target"] + LOOK[k])
        if k in BOB:
            pose = dict(pose)
            pose["pelvis"] = (pose["pelvis"][0], pose["pelvis"][1] + b1.pelvis_shift(ctx, pose, BOB[k]))
        pose = b1.place_feet(ctx, pose, {"l": canon["l"], "r": canon["r"]})
        if k in SPEAR:
            offset, (tilt_fwd, tilt_out) = SPEAR[k]
            b1.apply_pose(ctx, pose)
            b1.rotate_local(ctx.rig, "clavicle_r", Vector((0.0, 1.0, 0.0)), math.radians(SHRUG[k]))
            pose = b1.capture(ctx.rig)
            grip = b1.unit_point(ctx, pose, *offset, origin="upperarm_r")
            axis = unit(math.tan(math.radians(tilt_fwd)), math.tan(math.radians(tilt_out)), 1.0).normalized()
            pose, rep = b2.place_spear_line(ctx, pose, grip, axis, unit(*POLE).normalized(), cone_deg=CONE,
                                            axis_weight=3.0, twist_range=TWIST, twist_max=95.0)
            spear_rep[k] = {n: v for n, v in rep.items() if n != "spear"}
            butt, tip = b2.spear_points(ctx, rep["spear"])
            lean = (tip - butt).normalized()
            socket = ctx.rig.matrix_world @ ctx.rig.pose.bones["hand_r"].matrix @ b2.L(b2.PALM)
            co, _ = b1.ac.world_mesh(ctx.props[b1.HELMET])
            spear_rep[k].update(lean_back_deg=round(math.degrees(math.atan2(lean.y, lean.z)), 1),
                                fist_above_helmet_m=round(socket.translation.z - float(co[:, 2].max()), 3))
        else:
            # the spear stays in the idle's carry: re-solved on the moved chest, the butt kept off the ground
            grip, pole = b2.carry_target(ctx, pose, ref_carry)
            grip = grip + Vector((0.0, 0.0, max(0.0, b1.CONTACT_Z + BUTT_CLEAR - (grip.z - ctx.grip_height))))
            pose, rep = b2.place_spear_line(ctx, pose, grip, b2.UP, pole)
            if rep["wrist_bend_deg"] > b2.WRIST_LIMIT - 0.5:
                pose, rep = b2.place_spear_line(ctx, pose, grip, b2.UP, pole, cone_deg=3.0)
            spear_rep[k] = {n: v for n, v in rep.items() if n != "spear"}
            offset, face_up = SHIELD[k]
            a, turn = math.radians(face_up), math.radians(FACE_LEFT)
            front = unit(math.cos(a) * math.cos(turn), -math.cos(a) * math.sin(turn), math.sin(a)).normalized()
            forearm = unit(*FOREARM).normalized()
            up = (forearm - front * forearm.dot(front)).cross(front).normalized()   # board up (strap +X = forearm)
            held = pose
            for push in np.arange(0.0, 0.061, 0.02):        # forward until the board clears the shoulder
                centre = b1.unit_point(ctx, held, offset[0] + push, offset[1], offset[2], origin="upperarm_l")
                pose, shield_rep[k] = b2.place_shield(ctx, held, centre, front, up)
                shield_rep[k]["pushed_forward_m"] = round(float(push), 2)
                if not b2.prop_overlaps(ctx, pose)["shield_body"]:
                    break
        phases.append(pose)

    ppm = b2.game_ppm(ctx, refs["guard_pose"])
    masks = b2.arm_masks(ctx)
    overlaps = {k: b2.prop_overlaps(ctx, phases[k - 1], masks) for k in range(1, 9)}
    tips, rims, butts = {}, {}, {}
    for k in range(1, 9):
        b1.apply_pose(ctx, phases[k - 1])
        butt, tip = b2.spear_points(ctx)
        co, _ = b1.ac.world_mesh(ctx.props[b2.SHIELD])
        tips[k], butts[k], rims[k] = round(tip.z, 2), round((butt.z - b1.GROUND_Z) * 1000, 1), round(float(co[:, 2].max()), 2)
    steps = {f"{a}-{b}": round(float(np.linalg.norm(b1.joints(ctx, phases[a - 1]) - b1.joints(ctx, phases[b - 1]),
                                                     axis=1).max()) * ppm, 1)
             for a, b in ((1, 2), (2, 3), (3, 4), (5, 6), (6, 7), (7, 8), (8, 5))}
    grip = b2.grip_checks(ctx, phases)
    checks = {"grip": grip, "stance_match_mm": max(b1.stance_match(ctx, p, canon) for p in phases),
              "spear_arm": spear_rep, "shield_arm": shield_rep, "spear_tip_m": tips, "spear_butt_mm": butts,
              "shield_top_m": rims, "overlap_pairs": overlaps, "largest_joint_move_px": steps,
              "lowest_point_mm": [b1.lowest_mm(ctx, p) for p in phases], "game_px_per_m": round(ppm, 2)}
    meta = {"base": b2.BASE.name, "method": "pose targets on the B2 idle phase 1", "spear": {str(k): v for k, v in SPEAR.items()},
            "shield": {str(k): v for k, v in SHIELD.items()}, "forearm_across_board": FOREARM, "look_deg": LOOK,
            "chest_pitch_deg": LEAN, "pelvis_bob_m": BOB, "checks": checks,
            "carrier": "slots 128-191, 8 phases x 8 facings, delay 4; 1,2,3,4,3,2,... or 5,5,6,6,7,7,8,8,..."}
    b2.save_state(STATE, {"Hoplite_B2_Celebrate_Phases": (list(range(1, 9)), phases)}, meta)
    names = {1: "spear up", 2: "pump", 3: "pump", 4: "pump top", 5: "shield high", 6: "shield mid", 7: "shield low",
             8: "shield mid"}
    block = b1.render_views(ctx, STATE, phases, [f"{k}  {names[k]}" for k in range(1, 9)], ppm={"g1": ppm, "g3": ppm})
    approved = b2.approved_poses(ctx, b1.GUARD_IDLE, [16])
    compare = b2.render_compare(ctx, STATE, approved, ["guard f16"], [phases[0]], ["B2 1 spear up"], ppm,
                                "approved guard idle vs B2 celebrate phase 1")
    b1.PPM["mp4"] = 200.0
    movie = b1.render_mp4(ctx, STATE, phases, [(k - 1, 5) for t in TABLES for k in t], loops=2, name="b2_celebrate")
    b1.write_render_manifest(STATE, [block, compare], {
        "title": "Hoplite B2 celebrate, equipped, power grip: spear pumped 1-4, shield raised and pumped 5-8 "
                 "(carrier 128-191)",
        "notes": [f"Power grip: wrist {min(grip['wrist_bend_deg']):.1f}-{grip['wrist_bend_deg_max']:.1f} deg from "
                  f"straight (limit 8), knuckle row {grip['knuckle_deg_max']:.1f} deg off the shaft at most (limit 5).",
                  "Pose targets on the B2 idle phase 1. 1-4: the spear point up in the right hand, pumped from shoulder "
                  f"height to overhead (tip {tips[1]}-{tips[4]} m; the fist {spear_rep[4]['fist_above_helmet_m'] * 100:.0f} "
                  f"cm above the helmet at the top), the shaft leaning back "
                  + " / ".join(f"{spear_rep[k]['lean_back_deg']:.0f}" for k in SPEAR)
                  + " deg, played 1-4-1; the shield stays in the idle's carry.",
                  "5-8: the shield raised on the left forearm above the left shoulder, facing forward and a little up, "
                  f"pumping high, middle, low, middle (top of the board {rims[5]} / {rims[6]} / {rims[7]} m), looping 8 "
                  f"to 5; the spear stays in the idle's carry (butt {min(butts[k] for k in range(5, 9))}-"
                  f"{max(butts[k] for k in range(5, 9))} mm above the ground).",
                  f"Game views at {ppm:.1f} px/m. Movie: both tables in turn at 5 updates per entry, 40 fps."],
        "movie": movie, "per_row": 8})
    print("## checks", {k: v for k, v in checks.items() if k not in ("overlap_pairs", "spear_arm", "shield_arm", "grip")})
    print("## grip", grip)
    for k in range(1, 9):
        print(f"## phase {k}: spear {spear_rep.get(k)}; shield {shield_rep.get(k)}; overlaps {overlaps[k]}")


if __name__ == "__main__":
    main()
