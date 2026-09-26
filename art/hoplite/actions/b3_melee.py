"""Stage B3 melee (item 3): all three heights, less robotic, with in-betweens, the up and down heights
closer to level, and the shield held forward clear of the face.

The author (2026-09-26): "they look very robotic, but it's not bad at all ... make the aimed up and down
a little closer to the center ... The biggest problem with the attack animations is they seem to cut
instantly during the thrust, there's no in-between. The overall direction you're going with the attack
animations is correct, that over and under thrust." Keep all three heights. "On the attacks, his shield
arm and shield must come forward a little or maybe he needs to keep his face somehow from smashing into
the shield."

What changes from b2_melee (whose donors, spear solve and shield solve this reuses):
  - Phases. B2's 2 and 3 were two nearly identical draw poses, so the whole thrust (tip, hips, chest
    and lead leg) happened between 3 and 4, in one table entry. Now 1 guard; 2 wind-up: weight back
    on the rear foot, hips and chest turned back, spear drawn back, the lead foot lifting; 3 the
    drive's in-between: lead foot down, hips and chest halfway round, spear halfway forward; 4 full
    extension. Overhead: 6 raise, halfway between the guard and the cock; 7 cocked; 8 strike, its fist
    lower than B2's so variant 3's jump from 8 to 3 is no bigger than the other steps. The lead foot
    stands in the same place in 3, 4, 7 and 8.
  - Weight. The pelvis carries the weight back in the wind-ups and forward into both strikes (WEIGHT,
    on top of the donors' own travel), and the knees take it.
  - Table orders. Every step in the four variants in turn (CARRIER_PIKEMAN.md: 2,3,4,4,3,2,1 /
    1,2,3,4,4,4,4,3,3,2,2,1,1,1,1 / 2,3,4,4,3,2,1 / 5,6,6,7,7,8,8,8,8,8,8,3,2,1,1) is measured: the
    largest body-joint move and the spear-tip move, in game pixels.
  - Heights. The spear lines, chest and gaze turn 14, 10 and 8-10 deg for up and down (B2: 20, 15,
    12-15).
  - Shield. B2's guard already holds it as far forward as the upper arm reaches, so it comes forward
    in the attacks instead: less chest and hip turn keeps the left shoulder forward, and the board
    holds its guard place plus the head's forward travel (never backing off) rather than riding the
    left shoulder back as the chest turns; it moves out to his left in the drive and the strike. The
    checks give the face's and the helmet's clearance from the shield per phase (and B2's).

Run from the repository root (one Blender process builds all three heights; add "quick" for the
checks only):
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b3_melee.py
then:  py -3 art/hoplite/actions/b1_sheet.py melee b3
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b3_common as b3  # noqa: E402
import b2_melee as m2  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUICK = "quick" in ARGS
PITCHES = {"level": {"slots": "354-417", "spear_deg": 0.0, "chest_deg": 0.0, "gaze_deg": 0.0},
           "up": {"slots": "290-353", "spear_deg": 14.0, "chest_deg": -10.0, "gaze_deg": 8.0},
           "down": {"slots": "418-481", "spear_deg": -14.0, "chest_deg": 10.0, "gaze_deg": -10.0}}
STATES = {"level": "melee", "up": "melee_up", "down": "melee_down"}
# chest pitch per phase, degrees from the approved guard idle's chest (+ forward)
CHEST_PITCH = {1: 0.0, 2: -5.0, 3: 2.0, 4: 4.0, 6: -4.0, 7: -7.0, 8: 6.0}
# the weight: extra pelvis travel (forward, up; m) on top of the donors' own, the feet kept planted
WEIGHT = {1: (0.0, 0.0), 2: (-0.06, 0.0), 3: (0.0, -0.01), 4: (0.02, -0.02), 6: (-0.03, 0.0), 7: (-0.01, 0.0),
          8: (0.0, -0.02)}
# less of the donors' chest and hip turn than B2 (0.5 / 0.6 / 0.45): the left shoulder, and with it the
# shield, stays forward while the spear drives
KEEP_THRUST = dict(m2.KEEP, spine=0.35, neck=0.3)
THRUST_PELVIS_TURN = 0.45
KEEP_OVERHEAD = dict(m2.KEEP, spine=0.35, neck=0.35)
# spear lines: the grip's offset from the right shoulder joint (forward, right, up; m, the unit's own
# axes) and the shaft's pitch (deg, + tip up), as in b2_melee
UNDERARM = {1: ((0.0, 0.09, -0.45), 10.0), 2: ((-0.05, 0.13, -0.43), 10.0), 3: ((0.14, 0.12, -0.42), 11.0),
            4: ((0.33, 0.11, -0.43), 11.0)}
OVERHAND = {6: ((0.06, 0.17, -0.10), 2.0), 7: ((0.0, 0.15, 0.33), -8.0), 8: ((0.20, 0.08, 0.36), -16.0)}
KIND = {1: "underarm", 2: "underarm", 3: "underarm", 4: "underarm", 6: "raise", 7: "overhand", 8: "overhand"}
WINDOW = {"underarm": {"pitch": (-6.0, 8.0), "yaw": (-8.0, 8.0)}, "raise": {"pitch": (-10.0, 10.0), "yaw": (-10.0, 10.0)},
          "overhand": {"pitch": (-8.0, 8.0), "yaw": (-8.0, 8.0)}}
POLE = {"underarm": (-0.8, 0.4, 0.0), "raise": (-0.3, 0.9, -0.5), "overhand": (0.0, 1.0, -0.5)}
# shield: strap centre from the left shoulder joint at the guard (B2's, already as far forward as the upper
# arm reaches), board facing forward turned left, face tilt up; later phases keep the guard's place plus
# the head's forward travel (as far as the arm reaches), lifted where the lead knee comes up and turned
# with the chest in the overhead blow (share of the chest's turn about the vertical)
SHIELD = {"strap_from_shoulder": (0.24, -0.02, -0.11), "turn_left_deg": 38.0, "face_up_deg": 3.0}
# per-phase shift of the strap target (forward, right, up; m): up where the lead knee comes forward (as
# B2), and out to his left in the drive, thrust and strike (down in the strike) so the face, coming
# forward, passes inside the rim instead of behind it
SHIELD_SHIFT = {3: (0.0, -0.03, 0.03), 4: (0.0, -0.03, 0.11), 6: (0.0, 0.0, 0.03), 7: (0.0, 0.0, 0.09),
                8: (0.0, -0.05, -0.04)}
SHIELD_TURN = {6: 0.4, 7: 0.3, 8: 1.0}
NAMES = {1: "guard", 2: "wind-up", 3: "drive", 4: "thrust", 5: "guard", 6: "raise", 7: "cocked", 8: "strike"}
VARIANTS = m2.VARIANTS
FACE = "CC0_Head_Only"


# --------------------------------------------------------------------------- body

def blend(a, b, t):
    return {n: (a[n][0].slerp(b[n][0], t), a[n][1].lerp(b[n][1], t)) for n in a}


def body_poses(ctx, refs, pitch):
    """Legs, pelvis and torso per phase from b2_melee's donors (UAL1 Punch_Cross, UAL2 OverhandThrow)."""
    pc_action, _f, _l = ctx.retarget("UAL1", "Punch_Cross")
    ot_action, _f, _l = ctx.retarget("UAL2", "OverhandThrow")
    pc0, pc8 = b1.sample(ctx, pc_action, [0, m2.PC_STRIKE])
    ot = b1.sample(ctx, ot_action, range(0, m2.OT_STRIKE + 1))
    ot0 = ot[0]
    pres, upright = b1.upright_full(ctx, pc0, refs["chain_rot"])
    carry = {n: q for n, q in refs["arms"].items() if b1.REGION[n] == "arm_l" or n == "clavicle_r"}
    posture = b1.posture_from(pc0, pres, carry)
    posture["pelvis"] = pc0["pelvis"][0].copy()
    loc = {n: pc0[n][1].copy() for n in b1.MOVE}
    guard = b1.layer(pc0, pc0, posture, m2.KEEP, loc)
    thrust = b1.layer(pc8, pc0, posture, KEEP_THRUST, loc)
    thrust["pelvis"] = (pc0["pelvis"][0].slerp(pc8["pelvis"][0], THRUST_PELVIS_TURN), thrust["pelvis"][1])
    ot_proc = [b1.layer(p, ot0, posture, KEEP_OVERHEAD, loc) for p in ot]
    step_mid = m2.half_step(ctx, ot, m2.OT_LANDED)
    raise_mid = m2.midpoint(ctx, ot_proc, 0, m2.OT_COCKED)
    draw = b1.layer(ot[m2.OT_LANDED], ot0, posture, m2.KEEP_DRAW, loc)

    def pelvis(pose, donor, phase):
        turn, travel = m2.PELVIS_KEEP[phase]
        out = dict(pose)
        out["pelvis"] = (b1.ac.layered_rotation(pc0["pelvis"][0], ot0["pelvis"][0], donor["pelvis"][0], turn),
                         Vector(b1.ac.layered_location(pc0["pelvis"][1], ot0["pelvis"][1], donor["pelvis"][1], travel)))
        return out

    landed = ot_proc[m2.OT_LANDED]
    thrust_low = dict(landed)
    thrust_low["pelvis"] = (thrust["pelvis"][0],
                            thrust["pelvis"][1] + (ot[m2.OT_LANDED]["pelvis"][1] - ot0["pelvis"][1]) * m2.STEP_TRAVEL)
    upper = ("spine", "neck", "arm_r", "arm_l")
    windup = pelvis(b1.mix({"spine": draw, "neck": draw, "arm_r": guard, "arm_l": guard, "rest": landed}),
                    ot[m2.OT_LANDED], 3)                         # B2's phase 3: the wind-up, lead foot down
    full = b1.mix({**{r: thrust for r in upper}, **{b: thrust for b in m2.RIGHT_LEG}, "rest": thrust_low})
    stepping = b1.interp(ot_proc, step_mid)
    p = {1: guard,
         2: b1.mix({"spine": windup, "neck": windup, "arm_r": guard, "arm_l": guard, "rest": stepping}),
         3: blend(windup, full, 0.5),
         4: full,
         6: pelvis(b1.interp(ot_proc, raise_mid), b1.interp(ot, raise_mid), 6),
         7: pelvis(ot_proc[m2.OT_COCKED], ot[m2.OT_COCKED], 7),
         8: pelvis(ot_proc[m2.OT_STRIKE], ot[m2.OT_STRIKE], 8)}
    p[2]["pelvis"] = (windup["pelvis"][0].copy(), stepping["pelvis"][1].copy())
    to_rig = ctx.rig.matrix_world.inverted().to_3x3()
    for k in p:
        p[k] = b1.calibrate(ctx, [p[k]], refs["calibration_dz"])[0]
        f, u = WEIGHT[k]                         # the weight: the pelvis moved in the world (place_feet re-solves the legs)
        b1.apply_pose(ctx, p[k])
        pb = ctx.rig.pose.bones["pelvis"]
        pb.matrix = Matrix.Translation(to_rig @ (b2.FRONT * f + b2.UP * u)) @ pb.matrix
        bpy.context.view_layer.update()
        p[k] = b2.set_chest_pitch(ctx, b1.capture(ctx.rig),
                                  refs["tilt_targets"]["spine_03"] + CHEST_PITCH[k] + pitch["chest_deg"],
                                  refs["gaze_target"] + pitch["gaze_deg"])

    canon = {s: Vector(v) for s, v in refs["canonical_ankles"].items()}
    raw = {k: b1.calibrate(ctx, [v], refs["calibration_dz"])[0] for k, v in
           {"ot0": ot0, "pc0": pc0, "pc8": pc8, "mid": b1.interp(ot, step_mid), "mid6": b1.interp(ot, raise_mid),
            "land": ot[m2.OT_LANDED]}.items()}
    base_l = m2.world_head(ctx, raw["ot0"], "foot_l")
    step = {k: canon["l"] + (m2.world_head(ctx, raw[k], "foot_l") - base_l) for k in ("mid", "mid6", "land")}
    heel = canon["r"] + (m2.world_head(ctx, raw["pc8"], "foot_r") - m2.world_head(ctx, raw["pc0"], "foot_r"))
    feet = {1: ({"l": canon["l"], "r": canon["r"]}, ("l", "r")), 2: ({"l": step["mid"], "r": canon["r"]}, ("r",)),
            3: ({"l": step["land"], "r": canon["r"]}, ("l", "r")), 4: ({"l": step["land"], "r": heel}, ("l", "r")),
            6: ({"l": step["mid6"], "r": canon["r"]}, ("r",)), 7: ({"l": step["land"], "r": canon["r"]}, ("l", "r")),
            8: ({"l": step["land"], "r": canon["r"]}, ("l", "r"))}
    for k, (targets, planted) in feet.items():
        p[k] = b1.place_feet(ctx, p[k], targets, planted)
    info = {"upright": upright, "draw_mid_frame": round(step_mid, 2), "raise_mid_frame": round(raise_mid, 2),
            "lead_step_m": round((step["land"] - canon["l"]).length, 3)}
    return p, info


# --------------------------------------------------------------------------- arms

def arm_poses(ctx, body, pitch):
    """Right arm to the spear lines, left arm to the shield. Returns poses, reports and targets."""
    turn = math.radians(SHIELD["turn_left_deg"])
    tilt = math.radians(SHIELD["face_up_deg"] + 0.5 * max(pitch["spear_deg"], 0.0))
    front1 = m2.unit_vec(fwd=math.cos(turn) * math.cos(tilt), right=-math.sin(turn) * math.cos(tilt),
                         up=math.sin(tilt))
    up1 = (b2.UP - front1 * b2.UP.dot(front1)).normalized()
    offset1 = m2.unit_vec(*SHIELD["strap_from_shoulder"])
    chest1 = m2.chest_rot(ctx, body[1])
    shoulder1 = m2.world_head(ctx, body[1], "upperarm_l")
    head1 = m2.world_head(ctx, body[1], "Head")
    turn_line = Quaternion(b1.LAT, -math.radians(pitch["spear_deg"]))     # + tips the lines up
    out, spear_rep, shield_rep, targets = {}, {}, {}, {}
    for k in (1, 2, 3, 4, 6, 7, 8):
        pose = body[k]
        kind = KIND[k]
        offset, line_pitch = (UNDERARM if k <= 4 else OVERHAND)[k]
        grip = m2.world_head(ctx, pose, "upperarm_r") + turn_line @ m2.unit_vec(*offset)
        axis, pole = turn_line @ m2.shaft_axis(line_pitch), turn_line @ m2.unit_vec(*POLE[kind])
        if k <= 4:
            q = Quaternion()                               # the board keeps its world facing through the thrust
        else:
            delta = m2.chest_rot(ctx, pose) @ chest1.inverted()
            turn_z = Quaternion((delta.w, 0.0, 0.0, delta.z)).normalized()   # the chest's turn about the vertical
            q = Quaternion().slerp(turn_z, SHIELD_TURN[k])
        travel = m2.world_head(ctx, pose, "Head") - head1         # forward only: the board never backs off
        travel = b2.FRONT * max(0.0, travel.dot(b2.FRONT))
        pose, rep_s = b2.place_spear_line(ctx, pose, grip, axis, pole, window=WINDOW[kind])
        center = shoulder1 + travel + q @ offset1 + m2.unit_vec(*SHIELD_SHIFT.get(k, (0.0, 0.0, 0.0)))
        pose, rep_h = b2.place_shield(ctx, pose, center, q @ front1, q @ up1)
        out[k], shield_rep[k] = pose, rep_h
        spear_rep[k] = {n: v for n, v in rep_s.items() if n != "spear"}
        targets[k] = {"grip": [round(v, 3) for v in grip], "axis": [round(v, 3) for v in axis],
                      "shield_centre": [round(v, 3) for v in center]}
    return out, spear_rep, shield_rep, targets


# --------------------------------------------------------------------------- checks

def face_clearance(ctx, pose):
    """Closest distance (mm) from the face (the head mesh's vertices on the Head bone) and from the helmet
    to the shield board, and how many of their triangles cut it."""
    b1.apply_pose(ctx, pose)
    shield = ctx.props[b2.SHIELD]
    co, tris = b1.ac.world_mesh(shield)
    tree = BVHTree.FromPolygons(co.tolist(), tris.tolist(), all_triangles=True)
    head = next(o for o in ctx.skinned if o.name == FACE)
    names = {g.index: g.name for g in head.vertex_groups}
    mask = np.array([bool(len(v.groups)) and names.get(max(v.groups, key=lambda e: e.weight).group) == "Head"
                     for v in head.data.vertices])
    hco, _ = b1.ac.world_mesh(head)
    mco, _ = b1.ac.world_mesh(ctx.props[b1.HELMET])

    def nearest(points):
        return min(tree.find_nearest(Vector(pt))[3] for pt in points)

    return {"face_mm": round(nearest(hco[mask]) * 1000, 1), "helmet_mm": round(nearest(mco) * 1000, 1),
            "face_cuts": b2.overlap_count(head, shield), "helmet_cuts": b2.overlap_count(ctx.props[b1.HELMET], shield)}


def table_steps(ctx, phases, ppm):
    """Every step of the four variants played in turn (and the wrap from the last back to the first):
    the largest body-joint move and the spear-tip move between the two poses, in game pixels."""
    joints, tips = {}, {}
    for k in range(1, 9):
        joints[k] = b1.joints(ctx, phases[k - 1])
        tips[k] = b2.spear_points(ctx)[1]
    seq = [k for v in VARIANTS for k in v]
    out = {}
    for a, b in zip(seq, seq[1:] + seq[:1]):
        if a == b:
            continue
        out[f"{a}-{b}"] = (round(float(np.linalg.norm(joints[a] - joints[b], axis=1).max()) * ppm, 1),
                           round((tips[a] - tips[b]).length * ppm, 1))
    return out


def load_b2(state):
    data = json.loads((b1.ACTIONS / "b2" / f"{state}.json").read_text(encoding="utf-8"))
    act = next(iter(data["actions"].values()))
    return [{n: (Quaternion(act["rotation_quaternion"][n][i]),
                 Vector(act["location"][n][i]) if n in act["location"] else Vector()) for n in b1.BODY}
            for i in range(len(act["frames"]))]


# --------------------------------------------------------------------------- build

def build_pitch(ctx, refs, name, ppm, masks):
    pitch = PITCHES[name]
    body, body_info = body_poses(ctx, refs, pitch)
    p, spear_rep, shield_rep, targets = arm_poses(ctx, body, pitch)
    p[5] = {n: (q.copy(), l.copy()) for n, (q, l) in p[1].items()}
    phases = [p[k] for k in range(1, 9)]
    grip = b2.grip_checks(ctx, phases)
    faces, overlaps, tips = {}, {}, {}
    for k in range(1, 9):
        faces[k] = face_clearance(ctx, p[k])
        overlaps[k] = b2.prop_overlaps(ctx, p[k], masks)
        tips[k] = round(b2.spear_points(ctx)[1].z, 2)
    before = load_b2(STATES[name])
    lean, yaw, pelvis_fwd = {}, {}, {}
    b1.apply_pose(ctx, p[1])
    pelvis1 = ctx.rig.matrix_world @ ctx.rig.pose.bones["pelvis"].head
    for k in range(1, 9):
        b1.apply_pose(ctx, p[k])
        lean[k] = round(b1.lean_deg(ctx.rig), 1)
        line = ctx.rig.pose.bones["upperarm_l"].head - ctx.rig.pose.bones["upperarm_r"].head
        yaw[k] = round(math.degrees(math.atan2(line.y, line.x)), 1)
        pelvis_fwd[k] = round(-((ctx.rig.matrix_world @ ctx.rig.pose.bones["pelvis"].head) - pelvis1).y * 1000, 1)
    checks = {**body_info, "grip": grip, "phase5_equals_1_deg": b1.pose_angle(p[5], p[1]),
              "face_to_shield": faces,
              "face_to_shield_b2": {k: face_clearance(ctx, before[k - 1]) for k in range(1, 9)},
              "table_steps_px": table_steps(ctx, phases, ppm),
              "table_steps_px_b2": table_steps(ctx, before, ppm),
              "spear_arm": spear_rep, "shield_arm": shield_rep, "overlap_pairs": overlaps, "tip_height_m": tips,
              "lean_deg": lean, "chest_yaw_deg": yaw, "pelvis_forward_mm": pelvis_fwd,
              "props": b2.prop_report(ctx, phases), "lowest_point_mm": [b1.lowest_mm(ctx, q) for q in phases]}
    meta = {"base": b2.BASE.name, "grip_file": b2.GRIP_FILE.name,
            "donors": {"body": "UAL1 Punch_Cross f0/f8, UAL2 OverhandThrow f0-f10"},
            "chest_pitch_from_approved_deg": CHEST_PITCH, "weight_m": {str(k): v for k, v in WEIGHT.items()},
            "underarm": UNDERARM, "overhand": {str(k): v for k, v in OVERHAND.items()}, "elbow_pole": POLE,
            "window": WINDOW, "shield": SHIELD, "shield_shift_m": {str(k): v for k, v in SHIELD_SHIFT.items()},
            "shield_turn_overhead": {str(k): v for k, v in SHIELD_TURN.items()},
            "pitch": dict(pitch, name=name), "targets": targets, "checks": checks,
            "hit_beats": "phase 4 (variants 0-2), phase 7 (variant 3)",
            "carrier": f"{name} pitch block, slots {pitch['slots']}, 8 phases x 8 facings, delay 2"}
    b2.save_state(STATES[name], {f"Hoplite_B3_Melee_{name.capitalize()}_Phases": (list(range(1, 9)), phases)}, meta)
    return phases, checks


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    b2.attach_spear_to_palm(ctx)
    refs = b1.references(ctx)
    ppm = b2.game_ppm(ctx, refs["guard_pose"])
    masks = b2.arm_masks(ctx)
    built = {}
    for name in ("level", "up", "down"):
        built[name] = build_pitch(ctx, refs, name, ppm, masks)
        phases, checks = built[name]
        print(f"## {name} grip", checks["grip"]["wrist_bend_deg"], "max", checks["grip"]["wrist_bend_deg_max"],
              "knuckle", checks["grip"]["knuckle_deg_max"])
        print(f"## {name} steps", checks["table_steps_px"])
        print(f"## {name} steps b2", checks["table_steps_px_b2"])
        print(f"## {name} face", {k: (v["face_mm"], v["helmet_mm"], v["face_cuts"], v["helmet_cuts"])
                                  for k, v in checks["face_to_shield"].items()})
        print(f"## {name} face b2", {k: (v["face_mm"], v["helmet_mm"], v["face_cuts"], v["helmet_cuts"])
                                     for k, v in checks["face_to_shield_b2"].items()})
        print(f"## {name} overlaps", {k: {kk: vv for kk, vv in v.items() if vv}
                                      for k, v in checks["overlap_pairs"].items()})
        print(f"## {name} shield", {k: (v["elbow_off_mm"], v["shield_miss_mm"], v["elbow_bend_deg"])
                                    for k, v in checks["shield_arm"].items()})
        print(f"## {name} spear", {k: (v["wrist_bend_deg"], v["axis_off_deg"], v["shaft_elevation_deg"], v["body_pen"],
                                       v["grip_miss_mm"]) for k, v in checks["spear_arm"].items()})
        print(f"## {name} lean", checks["lean_deg"], "yaw", checks["chest_yaw_deg"], "pelvis", checks["pelvis_forward_mm"],
              "tips", checks["tip_height_m"], "lowest", checks["lowest_point_mm"], "props", checks["props"])
    if QUICK:
        return
    blocks = []
    for name in ("level", "up", "down"):
        phases, _checks = built[name]
        block = b1.render_views(ctx, STATES[name], phases, [f"{k}  {NAMES[k]}" for k in range(1, 9)],
                                ppm={"g1": ppm, "g3": ppm})
        block["heading"] = f"{name} ({PITCHES[name]['slots']})"
        blocks.append(block)
    b1.PPM["mp4"] = 200.0
    poses = [q for name in ("level", "up", "down") for q in built[name][0]]
    seq = [(8 * i + k - 1, 3) for i in range(3) for v in VARIANTS for k in v]
    movie = b1.render_mp4(ctx, "melee", poses, seq, loops=2, name="b3_melee")
    lv = built["level"][1]
    worst = {n: max(max(s) for s in built[n][1]["table_steps_px"].values()) for n in built}
    worst_b2 = {n: max(max(s) for s in built[n][1]["table_steps_px_b2"].values()) for n in built}
    face = {n: min(v["face_mm"] for v in built[n][1]["face_to_shield"].values()) for n in built}
    face_b2 = {n: min(v["face_mm"] for v in built[n][1]["face_to_shield_b2"].values()) for n in built}
    notes = [f"Phases: 1 guard, 2 wind-up, 3 drive (the thrust's in-between), 4 thrust; 5 = 1; 6 raise, 7 cocked, "
             f"8 strike. Largest move in any table step (joints / spear tip, game px): " + ", ".join(
                 f"{n} {worst[n]} (B2 {worst_b2[n]})" for n in built) + ".",
             f"Face to shield, closest per height: " + ", ".join(f"{n} {face[n]} mm (B2 {face_b2[n]})" for n in built)
             + ". Heights: spear lines, chest and gaze turned 14, 10 and 8-10 deg (B2: 20, 15, 12-15).",
             f"Power grip: wrist at most " + ", ".join(f"{n} {built[n][1]['grip']['wrist_bend_deg_max']:.1f}"
                                                       for n in built) + " deg (limit 8), knuckle row 0.0.",
             "Movie: level, up, down in turn, each playing the four variants at 3 updates per entry, 40 fps."]
    b1.write_render_manifest("melee", blocks, {"title": "Hoplite B3 melee, all three heights: underarm thrust 1-4, "
                                                        "overhead stab 5-8", "notes": notes, "movie": movie,
                                               "per_row": 8})
    print("## movie", movie, "level face", {k: v["face_mm"] for k, v in lv["face_to_shield"].items()})


if __name__ == "__main__":
    main()
