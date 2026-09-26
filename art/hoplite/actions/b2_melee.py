"""Stage B2 melee, one pitch block: weapon-led spear thrust (1-4) and overhead stab (5-8) behind a shield guard.

Carrier (../CARRIER_PIKEMAN.md, "Melee"): 8 phases x 8 facings per pitch block, delay 2, variants
2,3,4,4,3,2,1 / 1,2,3,4,4,4,4,3,3,2,2,1,1,1,1 / 2,3,4,4,3,2,1 / 5,6,6,7,7,8,8,8,8,8,8,3,2,1,1.
Hit beats: phase 4, and phase 7 in variant 3. Phase 5 is phase 1. The blocks are up (290-353, the
target stands higher), level (354-417, also the attack on buildings) and down (418-481); PITCHES turns
the spear lines, chest and gaze for each.

Author direction (2026-09-25): spear and shield only; no fist or punch may read in any frame. The
donors (UAL1 Punch_Cross, UAL2 OverhandThrow) give only the legs, pelvis and torso drive, as in
build_melee.py, now with the full upright layer. The arms are weapon-led (playbook 5.4):
  - right arm: grip-wrap's power grip (fingers static, knuckle row along the shaft), solved to an
    authored SPEAR line (b2_common.place_spear_line) with the wrist within 8 deg of straight. That grip
    holds the shaft about 69 deg off the forearm, so the forearm hangs down under an underarm spear
    and stands up under an overhand one; where the authored line needs a bent wrist, the solver tips
    the shaft within a small pitch and yaw window (WINDOW) instead. Thrust: an underarm line at hip
    height, tip up, beside the shield's right edge, drawn back along the shaft and then driven
    forward along it. Overhead: the grip raised over the right shoulder with the point forward, then
    driven forward and down at chest-to-head height;
  - left arm: solved to the SHIELD (b2_common.place_shield). Guard: the board faces forward and a
    little left, its rim at helmet-brim height, as far forward as the upper arm reaches. Through the
    thrust it keeps that world facing and rides with the left shoulder; in the overhead blow it also
    turns with the chest (SHIELD_TURN share).

Run from the repository root, once per pitch (up, level or down; level when omitted; add "quick" to
skip the comparison, close-ups and movie):
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b2_melee.py -- up
then:  py -3 art/hoplite/actions/b1_sheet.py melee_up b2      (melee for level, melee_down for down)
       py -3 art/hoplite/actions/b1_sheet.py melee b2 hands   (the fist close-ups, every pitch)
"""

import math
import sys
from pathlib import Path

import numpy as np
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402

# Pitch blocks: each turns both spear lines (about the right shoulder, with their grips) and the gaze by
# the given degrees (+ up) and bends the chest (+ forward). Up also tilts the shield face up by half the
# spear turn (tilting it down swings its lower edge into the legs).
PITCHES = {"up": {"slots": "290-353", "spear_deg": 20.0, "chest_deg": -15.0, "gaze_deg": 12.0},
           "level": {"slots": "354-417", "spear_deg": 0.0, "chest_deg": 0.0, "gaze_deg": 0.0},
           "down": {"slots": "418-481", "spear_deg": -20.0, "chest_deg": 15.0, "gaze_deg": -15.0}}
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PITCH_NAME = next((a for a in ARGS if a in PITCHES), "level")
QUICK = "quick" in ARGS
PITCH = PITCHES[PITCH_NAME]
STATE = "melee" if PITCH_NAME == "level" else f"melee_{PITCH_NAME}"
# arm_r and arm_l are re-solved to the spear and shield; only the right clavicle keeps some donor motion,
# on top of the approved guard's clavicle (the boxing guard's raised shoulder read as a hunched back).
KEEP = {"core": 1.0, "legs": 1.0, "spine": 0.65, "neck": 0.5, "arm_r": 1.0, "arm_l": 0.0, "clavicle_r": 0.3}
KEEP_DRAW = dict(KEEP, spine=0.4, neck=0.3)       # share of OverhandThrow's wind-up turn in the draw back
KEEP_THRUST = dict(KEEP, spine=0.5, neck=0.3)     # share of Punch_Cross's chest drive in the thrust
KEEP_OVERHEAD = dict(KEEP, spine=0.45, neck=0.35)  # share of OverhandThrow's chest turn in the overhead blow
THRUST_PELVIS_TURN = 0.6                          # share of Punch_Cross's hip turn in the thrust
PELVIS_KEEP = {3: (0.6, 0.5), 6: (0.6, 0.5), 7: (0.6, 0.5), 8: (0.8, 0.5)}  # (turn, travel)
STEP_TRAVEL = 0.5
# chest pitch per phase, degrees from the approved guard idle's chest (+ forward); 0 = the approved chest
CHEST_PITCH = {1: 0.0, 2: -2.0, 3: -6.0, 4: 10.0, 6: -3.0, 7: -9.0, 8: 12.0}
PC_STRIKE, OT_COCKED, OT_STRIKE, OT_LANDED = 8, 8, 10, 6
RIGHT_LEG = ("thigh_r", "calf_r", "foot_r", "ball_r", "ball_leaf_r")

# Spear lines per phase: the grip's offset from the right shoulder joint (forward, right, up; metres along
# the unit's own axes, it faces -Y) and the shaft's pitch (deg, + tip up), straight ahead. A pitch block
# turns each line, its grip offset and the elbow's preferred direction together about the shoulder, so
# the arm keeps its shape. Underarm: the fist hangs at the hip (the chest's turn draws it back) and is
# driven forward to the arm's reach. Overhand: the fist rises over the shoulder, cocks back and drives
# forward and down, the tip ending at chest height.
UNDERARM = {1: ((0.0, 0.09, -0.45), 10.0), 2: ((-0.01, 0.11, -0.44), 10.0), 3: ((-0.02, 0.15, -0.41), 10.0),
            4: ((0.345, 0.11, -0.42), 12.0)}
OVERHAND = {6: ((0.02, 0.14, 0.30), -5.0), 7: ((-0.04, 0.14, 0.40), -8.0), 8: ((0.16, 0.08, 0.48), -12.0)}
# How far (deg) the solver may tip each line for a straight wrist: pitch (+ tip up) and yaw (+ left).
WINDOW = {"underarm": {"pitch": (-6.0, 8.0), "yaw": (-8.0, 8.0)},
          "overhand": {"pitch": (-8.0, 8.0), "yaw": (-8.0, 8.0)}}
# Preferred elbow direction (fwd, right, up) of the spear arm: back behind the hanging forearm for the
# underarm line, out to the side and down for the overhand one.
POLE = {"underarm": (-0.8, 0.4, 0.0), "overhand": (0.0, 1.0, -0.5)}
CLOSEUPS = [1, 3, 4, 7, 8]
# Shield guard: strap centre from the left shoulder joint, board facing forward turned left, face tilt up.
SHIELD = {"strap_from_shoulder": (0.24, -0.02, -0.11), "turn_left_deg": 38.0, "face_up_deg": 3.0}
# Share of the chest's turn (about the vertical) the shield follows in the overhead blow: little in the
# wind-up, where the shield arm stays toward the enemy and clear of the raised spear, all of it in the strike.
SHIELD_TURN = {6: 0.4, 7: 0.3, 8: 1.0}
# m: the shield rides a little higher where the lead knee comes forward (thrust, wind-up)
SHIELD_LIFT = {4: 0.09, 6: 0.03, 7: 0.09, 8: 0.0}

VARIANTS = [[2, 3, 4, 4, 3, 2, 1], [1, 2, 3, 4, 4, 4, 4, 3, 3, 2, 2, 1, 1, 1, 1], [2, 3, 4, 4, 3, 2, 1],
            [5, 6, 6, 7, 7, 8, 8, 8, 8, 8, 8, 3, 2, 1, 1]]
TRANSITIONS = [(1, 2), (2, 3), (3, 4), (5, 6), (6, 7), (7, 8), (8, 3)]
APPROVED = ("Byzantine_Spear_Underarm_Thrust", [0, 9, 12, 18])
NAMES = {1: "guard", 2: "draw", 3: "draw", 4: "thrust", 5: "guard", 6: "raise", 7: "cocked", 8: "strike"}


def world_head(ctx, pose, bone):
    b1.apply_pose(ctx, pose)
    return ctx.rig.matrix_world @ ctx.rig.pose.bones[bone].head


def unit_vec(fwd=0.0, right=0.0, up=0.0):
    return Vector((-right, -fwd, up))


def shaft_axis(pitch_up_deg, yaw_in_deg=0.0):
    """Shaft direction (butt to tip): forward, pitched up, turned in toward the unit's left."""
    p, y = math.radians(pitch_up_deg), math.radians(yaw_in_deg)
    return unit_vec(fwd=math.cos(p) * math.cos(y), right=-math.cos(p) * math.sin(y), up=math.sin(p)).normalized()


def midpoint(ctx, seq, first, last):
    picks, _travel = b1.pick_by_motion(ctx, seq[first:last + 1], 3)
    return first + picks[1]


def half_step(ctx, seq, last):
    """Fractional frame where the lead (left) ankle has covered half of its forward travel."""
    travel = [-(world_head(ctx, seq[k], "foot_l").y - world_head(ctx, seq[0], "foot_l").y) for k in range(last + 1)]
    goal = 0.5 * travel[last]
    for k in range(last):
        if travel[k] <= goal <= travel[k + 1]:
            return k + (goal - travel[k]) / max(travel[k + 1] - travel[k], 1e-9)
    return last / 2.0


def body_poses(ctx, refs):
    """Legs, pelvis and torso for phases 1-4 and 6-8: build_melee.py's method with the full upright layer."""
    pc_action, _f, _l = ctx.retarget("UAL1", "Punch_Cross")
    ot_action, _f, _l = ctx.retarget("UAL2", "OverhandThrow")
    pc0, pc8 = b1.sample(ctx, pc_action, [0, PC_STRIKE])
    ot = b1.sample(ctx, ot_action, range(0, OT_STRIKE + 1))
    ot0 = ot[0]
    pres, upright = b1.upright_full(ctx, pc0, refs["chain_rot"])
    carry = {n: q for n, q in refs["arms"].items() if b1.REGION[n] == "arm_l" or n == "clavicle_r"}
    posture = b1.posture_from(pc0, pres, carry)
    posture["pelvis"] = pc0["pelvis"][0].copy()
    loc = {n: pc0[n][1].copy() for n in b1.MOVE}
    guard = b1.layer(pc0, pc0, posture, KEEP, loc)
    thrust = b1.layer(pc8, pc0, posture, KEEP_THRUST, loc)
    thrust["pelvis"] = (pc0["pelvis"][0].slerp(pc8["pelvis"][0], THRUST_PELVIS_TURN), thrust["pelvis"][1])
    ot_proc = [b1.layer(p, ot0, posture, KEEP_OVERHEAD, loc) for p in ot]
    step_mid = half_step(ctx, ot, OT_LANDED)
    raise_mid = midpoint(ctx, ot_proc, 0, OT_COCKED)
    draw3 = b1.layer(ot[OT_LANDED], ot0, posture, KEEP_DRAW, loc)

    def pelvis(pose, donor, phase):
        turn, travel = PELVIS_KEEP[phase]
        out = dict(pose)
        out["pelvis"] = (b1.ac.layered_rotation(pc0["pelvis"][0], ot0["pelvis"][0], donor["pelvis"][0], turn),
                         Vector(b1.ac.layered_location(pc0["pelvis"][1], ot0["pelvis"][1], donor["pelvis"][1], travel)))
        return out

    landed = ot_proc[OT_LANDED]
    thrust_low = dict(landed)
    thrust_low["pelvis"] = (thrust["pelvis"][0],
                            thrust["pelvis"][1] + (ot[OT_LANDED]["pelvis"][1] - ot0["pelvis"][1]) * STEP_TRAVEL)
    upper = ("spine", "neck", "arm_r", "arm_l")
    p3 = pelvis(b1.mix({"spine": draw3, "neck": draw3, "arm_r": guard, "arm_l": guard, "rest": landed}),
                ot[OT_LANDED], 3)
    between = {n: (guard[n][0].slerp(p3[n][0], 0.5), guard[n][1].lerp(p3[n][1], 0.5)) for n in guard}
    p = {
        1: guard,
        2: b1.mix({"spine": between, "neck": between, "arm_r": between, "arm_l": between, "pelvis": between,
                   "rest": b1.interp(ot_proc, step_mid)}),
        3: p3,
        4: b1.mix({**{r: thrust for r in upper}, **{b: thrust for b in RIGHT_LEG}, "rest": thrust_low}),
        6: pelvis(b1.interp(ot_proc, raise_mid), b1.interp(ot, raise_mid), 6),
        7: pelvis(ot_proc[OT_COCKED], ot[OT_COCKED], 7),
        8: pelvis(ot_proc[OT_STRIKE], ot[OT_STRIKE], 8),
    }
    for k in p:
        p[k] = b1.calibrate(ctx, [p[k]], refs["calibration_dz"])[0]
        p[k] = b2.set_chest_pitch(ctx, p[k], refs["tilt_targets"]["spine_03"] + CHEST_PITCH[k] + PITCH["chest_deg"],
                                  refs["gaze_target"] + PITCH["gaze_deg"])

    canon = {s: Vector(v) for s, v in refs["canonical_ankles"].items()}
    raw = {k: b1.calibrate(ctx, [v], refs["calibration_dz"])[0] for k, v in
           {"ot0": ot0, "pc0": pc0, "pc8": pc8, "mid": b1.interp(ot, step_mid), "mid6": b1.interp(ot, raise_mid),
            "land": ot[OT_LANDED], "cock": ot[OT_COCKED], "strike": ot[OT_STRIKE]}.items()}
    base_l = world_head(ctx, raw["ot0"], "foot_l")
    step = {k: canon["l"] + (world_head(ctx, raw[k], "foot_l") - base_l)
            for k in ("mid", "mid6", "land", "cock", "strike")}
    heel = canon["r"] + (world_head(ctx, raw["pc8"], "foot_r") - world_head(ctx, raw["pc0"], "foot_r"))
    feet = {1: ({"l": canon["l"], "r": canon["r"]}, ("l", "r")), 2: ({"l": step["mid"], "r": canon["r"]}, ("r",)),
            3: ({"l": step["land"], "r": canon["r"]}, ("l", "r")), 4: ({"l": step["land"], "r": heel}, ("l", "r")),
            6: ({"l": step["mid6"], "r": canon["r"]}, ("r",)), 7: ({"l": step["cock"], "r": canon["r"]}, ("l", "r")),
            8: ({"l": step["strike"], "r": canon["r"]}, ("l", "r"))}
    for k, (targets, planted) in feet.items():
        p[k] = b1.place_feet(ctx, p[k], targets, planted)
    info = {"upright": upright, "draw_mid_frame": round(step_mid, 2), "raise_mid_frame": round(raise_mid, 2),
            "lead_step_m": round((step["land"] - canon["l"]).length, 3)}
    return p, info


def chest_rot(ctx, pose):
    b1.apply_pose(ctx, pose)
    return (ctx.rig.matrix_world @ ctx.rig.pose.bones["spine_03"].matrix).to_quaternion()


def arm_poses(ctx, refs, body):
    """Right arm to the spear lines, left arm to the shield guard. Returns poses, reports and targets."""
    turn = math.radians(SHIELD["turn_left_deg"])
    tilt = math.radians(SHIELD["face_up_deg"] + 0.5 * max(PITCH["spear_deg"], 0.0))
    front1 = unit_vec(fwd=math.cos(turn) * math.cos(tilt), right=-math.sin(turn) * math.cos(tilt), up=math.sin(tilt))
    up1 = (b2.UP - front1 * b2.UP.dot(front1)).normalized()
    offset1 = unit_vec(*SHIELD["strap_from_shoulder"])
    chest1 = chest_rot(ctx, body[1])
    turn_line = Quaternion(b1.LAT, -math.radians(PITCH["spear_deg"]))     # + tips the lines up
    out, spear_rep, shield_rep, targets = {}, {}, {}, {}
    for k in (1, 2, 3, 4, 6, 7, 8):
        pose = body[k]
        kind = "underarm" if k <= 4 else "overhand"
        offset, pitch = (UNDERARM if k <= 4 else OVERHAND)[k]
        grip = world_head(ctx, pose, "upperarm_r") + turn_line @ unit_vec(*offset)
        axis, pole, window = turn_line @ shaft_axis(pitch), turn_line @ unit_vec(*POLE[kind]), WINDOW[kind]
        if k <= 4:
            q = Quaternion()                           # shield keeps its world facing through the thrust
        else:
            delta = chest_rot(ctx, pose) @ chest1.inverted()
            turn_z = Quaternion((delta.w, 0.0, 0.0, delta.z)).normalized()   # the chest's turn about the vertical
            q = Quaternion().slerp(turn_z, SHIELD_TURN[k])
        pose, rep_s = b2.place_spear_line(ctx, pose, grip, axis, pole, window=window)
        center = world_head(ctx, pose, "upperarm_l") + q @ offset1 + b2.UP * SHIELD_LIFT.get(k, 0.0)
        pose, rep_h = b2.place_shield(ctx, pose, center, q @ front1, q @ up1)
        out[k], shield_rep[k] = pose, rep_h
        spear_rep[k] = {n: v for n, v in rep_s.items() if n != "spear"}
        targets[k] = {"grip": [round(v, 3) for v in grip], "axis": [round(v, 3) for v in axis],
                      "shield_centre": [round(v, 3) for v in center]}
    return out, spear_rep, shield_rep, targets


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    moved = b2.attach_spear_to_palm(ctx)
    refs = b1.references(ctx)
    body, body_info = body_poses(ctx, refs)
    p, spear_rep, shield_rep, targets = arm_poses(ctx, refs, body)
    p[5] = {n: (q.copy(), l.copy()) for n, (q, l) in p[1].items()}
    phases = [p[k] for k in range(1, 9)]

    ppm = b2.game_ppm(ctx, refs["guard_pose"])
    masks = b2.arm_masks(ctx)
    tips, rims, overlaps = {}, {}, {}
    for k in range(1, 9):
        overlaps[k] = b2.prop_overlaps(ctx, p[k], masks)
        _butt, tips[k] = b2.spear_points(ctx)
        co, _ = b1.ac.world_mesh(ctx.props[b2.SHIELD])
        rims[k] = round(float(co[:, 2].max()), 3)
    grip = b2.grip_checks(ctx, phases)
    moves = {}
    for a, b in TRANSITIONS:
        ja, jb = b1.joints(ctx, p[a]), b1.joints(ctx, p[b])
        moves[f"{a}-{b}"] = round(float(np.linalg.norm(ja - jb, axis=1).max()) * ppm, 1)
    b1.apply_pose(ctx, refs["guard_pose"])
    ref_rot = {b: ctx.rig.pose.bones[b].matrix.to_quaternion() for b in ("spine_03", "neck_01", "Head", "clavicle_r")}
    b1.apply_pose(ctx, p[1])
    guard_vs_approved = {b: round(math.degrees(q.rotation_difference(
        ctx.rig.pose.bones[b].matrix.to_quaternion()).angle), 1) for b, q in ref_rot.items()}
    lean, yaw, pitch = {}, {}, {}
    for k in range(1, 9):
        b1.apply_pose(ctx, p[k])
        lean[k] = round(b1.lean_deg(ctx.rig), 1)
        pitch[k] = round(b1.sagittal_deg(ctx.rig, "spine_03") - refs["tilt_targets"]["spine_03"], 1)
        line = ctx.rig.pose.bones["upperarm_l"].head - ctx.rig.pose.bones["upperarm_r"].head
        yaw[k] = round(math.degrees(math.atan2(line.y, line.x)), 1)     # + = right shoulder forward
    checks = {"spear_moved_to_palm_mm": moved, **body_info, "grip": grip, "grip_height_m": round(ctx.grip_height, 4),
              "phase5_equals_1_deg": b1.pose_angle(p[5], p[1]),
              "stance_match_mm_phase1": b1.stance_match(ctx, p[1], refs["canonical_ankles"]),
              "phase1_vs_approved_guard_deg": guard_vs_approved,
              "spear_arm": spear_rep, "shield_arm": shield_rep,
              "tip_travel_m": {"thrust_1_4": round((tips[4] - tips[1]).length, 3),
                               "thrust_3_4": round((tips[4] - tips[3]).length, 3),
                               "overhead_7_8": round((tips[8] - tips[7]).length, 3)},
              "tip_travel_px": {"thrust_1_4": round((tips[4] - tips[1]).length * ppm, 1),
                                "overhead_7_8": round((tips[8] - tips[7]).length * ppm, 1)},
              "tip_height_m": {k: round(tips[k].z, 2) for k in tips}, "shield_top_m": rims,
              "overlap_pairs": overlaps, "largest_joint_move_px": moves, "lean_deg": lean,
              "chest_pitch_vs_approved_deg": pitch, "chest_yaw_deg": yaw,
              "props": b2.prop_report(ctx, phases), "lowest_point_mm": [b1.lowest_mm(ctx, q) for q in phases],
              "game_px_per_m": round(ppm, 2)}
    meta = {"base": b2.BASE.name, "grip_file": b2.GRIP_FILE.name,
            "donors": {"body": "UAL1 Punch_Cross f0/f8, UAL2 OverhandThrow f0-f10"},
            "keep": KEEP, "keep_draw": KEEP_DRAW, "keep_thrust": KEEP_THRUST, "keep_overhead": KEEP_OVERHEAD,
            "thrust_pelvis_turn": THRUST_PELVIS_TURN, "chest_pitch_from_approved_deg": CHEST_PITCH,
            "underarm": UNDERARM, "elbow_pole": POLE, "window": WINDOW,
            "overhand": {str(k): v for k, v in OVERHAND.items()}, "shield": SHIELD,
            "shield_turn_overhead": {str(k): v for k, v in SHIELD_TURN.items()},
            "shield_lift_m": {str(k): v for k, v in SHIELD_LIFT.items()},
            "pitch": dict(PITCH, name=PITCH_NAME), "targets": targets, "checks": checks,
            "hit_beats": "phase 4 (variants 0-2), phase 7 (variant 3)",
            "carrier": f"{PITCH_NAME} pitch block, slots {PITCH['slots']}, 8 phases x 8 facings, delay 2"}
    b2.save_state(STATE, {f"Hoplite_B2_Melee_{PITCH_NAME.capitalize()}_Phases": (list(range(1, 9)), phases)}, meta)
    labels = [f"{k}  {NAMES[k]}" for k in range(1, 9)]
    print("## checks", {k: v for k, v in checks.items() if k not in ("overlap_pairs", "spear_arm", "shield_arm", "grip")})
    print("## grip", grip)
    for k in range(1, 9):
        if k in spear_rep:
            print(f"## phase {k}: spear {spear_rep[k]}; shield {shield_rep[k]}; overlaps {overlaps[k]}")
    block = b1.render_views(ctx, STATE, phases, labels, ppm={"g1": ppm, "g3": ppm})
    elevation = {k: spear_rep[k]["shaft_elevation_deg"] for k in spear_rep}
    notes = [f"Power grip: wrist {min(grip['wrist_bend_deg']):.1f}-{grip['wrist_bend_deg_max']:.1f} deg from straight "
             f"(limit 8), knuckle row {grip['knuckle_deg_max']:.1f} deg off the shaft at most (limit 5); spear gripped "
             f"{ctx.grip_height:.3f} m above the butt. Shaft elevation per phase (deg, + tip up): "
             + ", ".join(f"{k}: {v:+.0f}" for k, v in elevation.items()) + ".",
             "Body: UAL1 Punch_Cross and UAL2 OverhandThrow for legs, pelvis and torso only, upright layer from "
             "the approved guard idle. Arms weapon-led: the right arm follows the spear, the left arm the shield. "
             f"Pitch block: spear lines and gaze turned {PITCH['spear_deg']:+.0f} deg, chest {PITCH['chest_deg']:+.0f} "
             "deg from the level block.",
             f"Thrust: the fist hangs at the hip, is drawn back {-UNDERARM[3][0][0]:.2f} m past it and driven to "
             f"the arm's reach; the tip travels {checks['tip_travel_m']['thrust_1_4']:.2f} m from the guard "
             f"({checks['tip_travel_m']['thrust_3_4']:.2f} m from the draw). Overhead: grip over the right shoulder; "
             f"the strike's tip is {checks['tip_height_m'][8]:.2f} m high and travels "
             f"{checks['tip_travel_m']['overhead_7_8']:.2f} m.",
             f"Shield: rim {min(rims.values()):.2f}-{max(rims.values()):.2f} m high, facing forward turned "
             f"{SHIELD['turn_left_deg']:.0f} deg left; held in the world through the thrust; in the overhead it "
             f"turns with the chest ({', '.join(f'{k}: {v:.0%}' for k, v in SHIELD_TURN.items())}). "
             f"Game views at {ppm:.1f} px/m. Phase 5 = phase 1.",
             "Hit beats: phase 4, and phase 7 in variant 3. Movie: the four variants in turn at 3 updates per "
             "entry, 40 fps."]
    title = (f"Hoplite B2 melee, equipped, power grip, {PITCH_NAME} pitch (carrier {PITCH['slots']}): underarm thrust "
             f"1-4, overhead stab 5-8")
    if QUICK:
        b1.write_render_manifest(STATE, [block], {"title": title, "notes": notes, "per_row": 8})
        return
    approved = b2.approved_poses(ctx, *APPROVED)
    compare = b2.render_compare(ctx, STATE, approved, [f"approved f{f}" for f in APPROVED[1]],
                                [p[1], p[3], p[4], p[8]], ["B2 1 guard", "B2 3 draw", "B2 4 thrust", "B2 8 strike"],
                                ppm, f"approved underarm thrust (placeholder grip) vs B2 melee (power grip), "
                                     f"{PITCH_NAME} pitch")
    hands = b2.render_hand_closeups(ctx, STATE, [p[k] for k in CLOSEUPS],
                                    [f"{k} {NAMES[k]}  wrist {grip['wrist_bend_deg'][k - 1]:.1f}" for k in CLOSEUPS],
                                    views=("right", "finger", "front"), tag="hand",
                                    heading=f"melee, {PITCH_NAME} pitch: right fist in the thrust guard, draw and "
                                            f"extension, and the overhead cock and strike")
    b1.PPM["mp4"] = 200.0
    movie = b1.render_mp4(ctx, STATE, phases, [(k - 1, 3) for v in VARIANTS for k in v], loops=3, name=f"b2_{STATE}")
    b1.write_render_manifest(STATE, [block, compare], {"title": title, "notes": notes, "movie": movie, "per_row": 8})
    b2.write_hands_manifest(STATE, [hands], f"Hoplite B2 melee, {PITCH_NAME} pitch: the right fist on the spear "
                                            f"(power grip)",
                            [notes[0], "Tiles centred on the grip socket; the finger-side camera is clipped 5 mm short "
                                       "of the hand so the body, left arm and shield do not hide it."], per_row=5)


if __name__ == "__main__":
    main()
