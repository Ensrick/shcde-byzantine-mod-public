"""Stage B3 celebrate (item 7, the cheer): the spear and the shield raised together, the spear arm wider.

The author (2026-09-26): "have him raise his spear and shield at the same time, not one, then the other
... and have him bring his arm out a little wider when he raises the spear." B2 pumped the spear in 1-4
and raised the shield in 5-8, the other item left in its carry.

Carrier (../CARRIER_PIKEMAN.md, "Celebrate"): slots 128-191, 8 facings, delay 4 (5 updates per entry);
per unit one of two tables: 1,2,3,4,3,2,1,2,3,4,3,2 (a ping-pong over 1-4) or 5,5,6,6,7,7,8,8 twice
(looping 8 back to 5).

Both tables now lift both arms together. b2_celebrate's method, on the alert idle's phase 1
(b3/alert.json):
  1-4  the spear (point up, right hand, grip-wrap's power grip) and the shield (on the left forearm, facing
       forward and a little up) rise together from shoulder height to high, the spear's grip moving out
       to his right as it rises (SPEAR: 16 cm out at 1, 24 cm at the top; the shaft leaning out with it)
       and the right shoulder lifting with the arm; played 1-4-1;
  5-8  both held high and pumped together on a high / middle / low / middle beat, the knees giving on the
       low beat; loops 8 to 5.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b3_celebrate.py
then:  py -3 art/hoplite/actions/b1_sheet.py celebrate b3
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
import b3_common as b3  # noqa: E402
import b2_celebrate as c2  # noqa: E402

STATE = "celebrate"
# spear: grip from the right shoulder joint (fwd, right, up) m; shaft tilt from vertical (forward, out to
# his right) deg, point up (negative forward = the tip leans back); the grip moves out as it rises
SPEAR = {1: ((0.28, 0.16, 0.02), (-5.0, 2.0)), 2: ((0.30, 0.18, 0.16), (-11.0, 4.0)),
         3: ((0.31, 0.21, 0.29), (-17.0, 6.0)), 4: ((0.31, 0.24, 0.40), (-23.0, 8.0)),
         5: ((0.31, 0.24, 0.40), (-23.0, 8.0)), 6: ((0.31, 0.22, 0.32), (-18.0, 6.0)),
         7: ((0.30, 0.20, 0.24), (-14.0, 5.0)), 8: ((0.31, 0.22, 0.32), (-18.0, 6.0))}
SHRUG = {1: 0.0, 2: 6.0, 3: 14.0, 4: 20.0, 5: 20.0, 6: 15.0, 7: 10.0, 8: 15.0}
# shield: strap centre from the left shoulder joint (fwd, right, up) m and face tilt up (deg), rising with
# the spear in 1-4 and pumping with it in 5-8
SHIELD = {1: ((0.08, -0.20, -0.14), 6.0), 2: ((0.07, -0.23, -0.04), 8.0), 3: ((0.06, -0.25, 0.07), 10.0),
          4: ((0.05, -0.26, 0.16), 12.0), 5: ((0.05, -0.26, 0.16), 12.0), 6: ((0.05, -0.26, 0.10), 10.0),
          7: ((0.06, -0.27, 0.04), 8.0), 8: ((0.05, -0.26, 0.10), 10.0)}
LOOK = {1: 4.0, 2: 6.0, 3: 8.0, 4: 10.0, 5: 10.0, 6: 9.0, 7: 8.0, 8: 9.0}      # gaze lift (deg)
LEAN = {1: 0.0, 2: -1.0, 3: -2.0, 4: -3.0, 5: -3.0, 6: -2.0, 7: -1.0, 8: -2.0}  # chest pitch from the idle (deg)
BOB = {6: -0.005, 7: -0.015, 8: -0.005}                                          # pelvis, m (knees give)
NAMES = {1: "both up", 2: "rising", 3: "rising", 4: "top", 5: "top", 6: "pump mid", 7: "pump low", 8: "pump mid"}


def alert_phase1():
    data = json.loads((b3.DATA / "alert.json").read_text(encoding="utf-8"))["actions"]["Hoplite_B3_Alert_Phases"]
    return {n: (Quaternion(data["rotation_quaternion"][n][0]),
                Vector(data["location"][n][0]) if n in b1.MOVE else Vector((0.0, 0.0, 0.0))) for n in b1.BODY}


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    b2.attach_spear_to_palm(ctx)
    refs = b1.references(ctx)
    base = alert_phase1()
    canon = refs["canonical_ankles"]
    b1.apply_pose(ctx, base)
    idle_tilt = b1.sagittal_deg(ctx.rig, "spine_03")
    phases, spear_rep, shield_rep = [], {}, {}
    for k in range(1, 9):
        pose = b2.set_chest_pitch(ctx, base, idle_tilt + LEAN[k], refs["gaze_target"] + LOOK[k])
        if k in BOB:
            pose = dict(pose)
            pose["pelvis"] = (pose["pelvis"][0], pose["pelvis"][1] + b1.pelvis_shift(ctx, pose, BOB[k]))
        pose = b1.place_feet(ctx, pose, {"l": canon["l"], "r": canon["r"]})
        # the spear, raised with the shoulder lifting
        offset, (tilt_fwd, tilt_out) = SPEAR[k]
        b1.apply_pose(ctx, pose)
        b1.rotate_local(ctx.rig, "clavicle_r", Vector((0.0, 1.0, 0.0)), math.radians(SHRUG[k]))
        pose = b1.capture(ctx.rig)
        grip = b1.unit_point(ctx, pose, *offset, origin="upperarm_r")
        axis = c2.unit(math.tan(math.radians(tilt_fwd)), math.tan(math.radians(tilt_out)), 1.0).normalized()
        pose, rep = b2.place_spear_line(ctx, pose, grip, axis, c2.unit(*c2.POLE).normalized(), cone_deg=c2.CONE,
                                        axis_weight=3.0, twist_range=c2.TWIST, twist_max=95.0)
        butt, tip = b2.spear_points(ctx, rep["spear"])
        socket = ctx.rig.matrix_world @ ctx.rig.pose.bones["hand_r"].matrix @ b2.L(b2.PALM)
        co, _ = b1.ac.world_mesh(ctx.props[b1.HELMET])
        spear_rep[k] = {n: v for n, v in rep.items() if n != "spear"}
        spear_rep[k].update(fist_out_m=round(-(socket.translation - ctx.rig.matrix_world @ ctx.rig.pose.bones["spine_03"].head).x, 3),
                            fist_above_helmet_m=round(socket.translation.z - float(co[:, 2].max()), 3))
        # the shield, raised at the same time
        offset, face_up = SHIELD[k]
        a, turn = math.radians(face_up), math.radians(c2.FACE_LEFT)
        front = c2.unit(math.cos(a) * math.cos(turn), -math.cos(a) * math.sin(turn), math.sin(a)).normalized()
        forearm = c2.unit(*c2.FOREARM).normalized()
        up = (forearm - front * forearm.dot(front)).cross(front).normalized()
        held = pose
        for push in np.arange(0.0, 0.121, 0.02):        # forward until the board clears the head and shoulder
            centre = b1.unit_point(ctx, held, offset[0] + push, offset[1], offset[2], origin="upperarm_l")
            pose, shield_rep[k] = b2.place_shield(ctx, held, centre, front, up)
            shield_rep[k]["pushed_forward_m"] = round(float(push), 2)
            if not b2.prop_overlaps(ctx, pose)["shield_body"]:
                break
        phases.append(pose)

    ppm = b2.game_ppm(ctx, refs["guard_pose"])
    masks = b2.arm_masks(ctx)
    overlaps = {k: {n: v for n, v in b2.prop_overlaps(ctx, phases[k - 1], masks).items() if v}
                for k in range(1, 9)}
    tips, rims = {}, {}
    for k in range(1, 9):
        b1.apply_pose(ctx, phases[k - 1])
        _butt, tip = b2.spear_points(ctx)
        co, _ = b1.ac.world_mesh(ctx.props[b2.SHIELD])
        tips[k], rims[k] = round(tip.z, 2), round(float(co[:, 2].max()), 2)
    steps = {f"{a}-{b}": round(float(np.linalg.norm(b1.joints(ctx, phases[a - 1]) - b1.joints(ctx, phases[b - 1]),
                                                     axis=1).max()) * ppm, 1)
             for a, b in ((1, 2), (2, 3), (3, 4), (5, 6), (6, 7), (7, 8), (8, 5))}
    grip = b2.grip_checks(ctx, phases)
    checks = {"grip": grip, "stance_match_mm": max(b1.stance_match(ctx, p, canon) for p in phases),
              "spear_arm": spear_rep, "shield_arm": shield_rep, "spear_tip_m": tips, "shield_top_m": rims,
              "overlap_pairs": overlaps, "largest_joint_move_px": steps,
              "lowest_point_mm": [b1.lowest_mm(ctx, p) for p in phases], "game_px_per_m": round(ppm, 2)}
    meta = {"base": b2.BASE.name, "method": "pose targets on the B3 alert idle's phase 1",
            "spear": {str(k): v for k, v in SPEAR.items()}, "shrug_deg": SHRUG,
            "shield": {str(k): v for k, v in SHIELD.items()}, "look_deg": LOOK, "chest_pitch_deg": LEAN,
            "pelvis_bob_m": BOB, "checks": checks,
            "carrier": "slots 128-191, 8 phases x 8 facings, delay 4; 1,2,3,4,3,2,... or 5,5,6,6,7,7,8,8,..."}
    b2.save_state(STATE, {"Hoplite_B3_Celebrate_Phases": (list(range(1, 9)), phases)}, meta)
    print("## grip", {k: v for k, v in grip.items() if k != "knuckle_deg"})
    print("## overlaps", overlaps)
    print("## steps", steps, "tips", tips, "rims", rims)
    print("## fist out", {k: (v["fist_out_m"], v["fist_above_helmet_m"], v["wrist_bend_deg"], v["axis_off_deg"])
                          for k, v in spear_rep.items()})
    print("## shield", {k: (v["shield_miss_mm"], v["pushed_forward_m"]) for k, v in shield_rep.items()})
    if "quick" in sys.argv:
        return
    block = b1.render_views(ctx, STATE, phases, [f"{k}  {NAMES[k]}" for k in range(1, 9)], ppm={"g1": ppm, "g3": ppm})
    b1.PPM["mp4"] = 200.0
    movie = b1.render_mp4(ctx, STATE, phases, [(k - 1, 5) for t in c2.TABLES for k in t], loops=2, name="b3_celebrate")
    b1.write_render_manifest(STATE, [block], {
        "title": "Hoplite B3 cheer: spear and shield raised together, the spear arm wider (carrier 128-191)",
        "notes": [f"1-4 (played 1-4-1): both rise together, the spear's fist moving out from "
                  f"{spear_rep[1]['fist_out_m']:.2f} to {spear_rep[4]['fist_out_m']:.2f} m right of the chest, "
                  f"{spear_rep[4]['fist_above_helmet_m'] * 100:.0f} cm above the helmet at the top; the shield's top "
                  f"{rims[1]}-{rims[4]} m. 5-8 (looping): both pumped together, high / middle / low / middle.",
                  f"Power grip: wrist {min(grip['wrist_bend_deg']):.1f}-{grip['wrist_bend_deg_max']:.1f} deg, knuckle "
                  f"row {grip['knuckle_deg_max']:.1f} deg.",
                  "Movie: both tables in turn at 5 updates per entry, 40 per second."],
        "movie": movie, "per_row": 8})


if __name__ == "__main__":
    main()
