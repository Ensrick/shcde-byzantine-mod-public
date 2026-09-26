"""Stage B3 rest (item 6): standing at rest in the old sit slots 222-253, spear butt planted, shield grounded.

The author (2026-09-26): "No sitting animation, they don't have to be sitting to be at rest ... Don't
throw that away though, we may use a sitting animation for a different unit ... Have him standing
slightly relaxed in the shoulders with the butt of his spear planted firmly while he holds it. Have his
shield-arm resting his hand on top of his shield, with the bottom of the shield on the ground."

Carrier (../CARRIER_PIKEMAN.md, "Sit down and rest"): 32 front-facing phases, 3 updates per entry. Sit
down plays 1-15 then 14, 13, 12; rest A and rest B loop 12-32 (holding 17, 22, 27 and 32 now and then);
stand up plays 12 down to 1. So 1-12 go from the idle into the rest, 12-15 must sit close to 12, and 32
flows back into 12. B2's sit is kept for another unit as b3/sit_spare.json (its actions renamed
Hoplite_B3_Sit_Spare*).

  - Phase 1 is the alert idle's phase 1 (b3/alert.json), the pose the idle hands over.
  - 1-12: the shoulders relax (the collarbones drop, the chest settles a little forward, the head dips);
    the spear moves from the carry to planted: its butt on the ground a little out to his right and
    forward, the shaft leaning a little out, the right hand where the power grip holds it; the shield
    leaves the forearm and is lowered onto its bottom edge in front of his left leg, the left hand moving
    from the strap to the top of its rim. All eased (smoothstep).
  - 12-32: a slow, subtle loop: b2_idle's half-breath at REST_BREATH of its size, out and back (12 and
    32 the same breath), the hand staying on the rim, the spear planted.
  - Spear arm: b2.place_spear_line at every phase to 12, the hand's turn on the shaft and the elbow
    swivel then smoothed along the way (b3_common.place_spear_fixed) and held through the loop, so the
    arm cannot hop between solutions.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b3_rest.py
then:  py -3 art/hoplite/actions/b1_sheet.py rest b3
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b3_common as b3  # noqa: E402
import b2_idle  # noqa: E402

STATE = "rest"
PHASES, SETTLE = 32, 12
REST_BREATH = 0.40                   # share of b2_idle's breathing in the rest loop
RELAX = {"collarbone_deg": 6.0, "chest_deg": 3.0, "gaze_deg": -6.0}
# the planted spear: butt from the right ankle (forward, right; m), shaft leaning out and forward (deg)
SPEAR_REST = {"butt_from_ankle": (0.14, 0.24), "lean_out_deg": 4.0, "lean_fwd_deg": 3.0}
# the grounded shield: strap centre over the ground (forward, right of the stance centre; m), face turned
# to his left (deg), top tilted back (deg); it stands on its lowest point
SHIELD_REST = {"centre": (0.34, -0.28), "turn_left_deg": 30.0, "tilt_back_deg": 8.0}
HAND_ON_RIM = (6, 10)                # phases over which the left hand moves from the strap to the rim
TABLES = {"sit down": list(range(3, 16)) + [14, 13, 12],
          "rest A": list(range(12, 18)) + [17, 17] + list(range(18, 28)) + [27] * 3 + list(range(28, 33)) + [32] * 34,
          "stand up": list(range(12, 0, -1))}


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def load_phase(state, action, index):
    data = json.loads((b3.DATA / f"{state}.json").read_text(encoding="utf-8"))["actions"][action]
    return {n: (Quaternion(data["rotation_quaternion"][n][index]),
                Vector(data["location"][n][index]) if n in data["location"] else Vector()) for n in b1.BODY}


def relax(ctx, pose, s):
    """The shoulders let down by share s: collarbones drop, chest settles forward, head dips."""
    b1.apply_pose(ctx, pose)
    rig = ctx.rig
    for side, sign in (("l", -1.0), ("r", 1.0)):
        b1.rotate_local(rig, f"clavicle_{side}", b2.FRONT, sign * math.radians(RELAX["collarbone_deg"] * s))
    for bone, share in (("spine_02", 0.4), ("spine_03", 0.6)):
        b1.rotate_local(rig, bone, b1.LAT, math.radians(RELAX["chest_deg"] * s) * share)
    b1.rotate_local(rig, "Head", b1.LAT, math.radians(-RELAX["gaze_deg"] * s))
    return b1.capture(rig)


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    b2.attach_spear_to_palm(ctx)
    refs = b1.references(ctx)
    ankles = {s: Vector(v) for s, v in refs["canonical_ankles"].items()}
    centre = (ankles["l"] + ankles["r"]) / 2.0
    centre.z = b1.GROUND_Z
    start = load_phase("alert", "Hoplite_B3_Alert_Phases", 0)
    spear, shield = ctx.props[b2.SPEAR], ctx.props[b2.SHIELD]
    inv = ctx.rig.matrix_world.inverted()

    # the breath for the loop (b2_idle's half-breath), blended toward its first pose
    action, first, last = ctx.retarget(*b2_idle.DONOR)
    donor = b1.sample(ctx, action, range(first, last + 1))
    ref = donor[b1.closest_to_mean(donor[:-1])]
    pres, _upright = b1.upright_full(ctx, ref, refs["chain_rot"])
    posture = b1.posture_from(ref, pres, refs["arms"])
    layered = b1.calibrate(ctx, [b1.layer(p, ref, posture, b2_idle.KEEP) for p in donor], refs["calibration_dz"])
    locked, _lock = b1.lock_feet(ctx, layered, pins=refs["canonical_ankles"])
    leans = []
    for pose in locked[:-1]:
        b1.apply_pose(ctx, pose)
        leans.append(b1.lean_deg(ctx.rig))
    lo = min(range(len(leans)), key=lambda i: leans[i])
    hi = max(range(lo, len(leans)), key=lambda i: leans[i])
    loop_n = PHASES - SETTLE                       # 20 steps: 12 back to 32 (= 12)
    half = b1.pick_by_motion(ctx, locked, loop_n // 2 + 1, start=lo, end=hi)[0]
    breath_t = half + half[-2:0:-1]                # out and back: 12 ... 22 ... 31, then 32 = 12
    b1.apply_pose(ctx, start)
    carry_breath = b1.interp(locked, half[0])

    # bodies: 1-12 relax progressively from the alert pose; 12-32 breathe (a share of the breath's
    # motion around its first pose), relaxed
    bodies = []
    for k in range(1, PHASES + 1):
        if k <= SETTLE:
            pose = relax(ctx, start, ease((k - 1) / (SETTLE - 1)))
        else:
            j = k - SETTLE
            b = b1.interp(locked, breath_t[j % loop_n] if j < loop_n else breath_t[0])
            moved = {n: (start[n][0] @ carry_breath[n][0].inverted() @ b[n][0], start[n][1]) for n in start}
            moved = {n: (start[n][0].slerp(moved[n][0], REST_BREATH), start[n][1]) for n in start}
            pose = relax(ctx, moved, 1.0)
        bodies.append(b1.place_feet(ctx, pose, ankles))

    # the spear: from the carry at 1 to planted at 12
    b1.apply_pose(ctx, start)
    m_carry = b2.spear_world(ctx)
    butt0, _tip0 = b2.spear_points(ctx, m_carry)
    axis0 = m_carry.to_3x3().col[2].normalized()
    fwd, right = SPEAR_REST["butt_from_ankle"]
    butt1 = ankles["r"] + b2.FRONT * fwd + b2.RIGHT * right
    butt1.z = b1.GROUND_Z
    axis1 = (Quaternion(b2.FRONT, math.radians(SPEAR_REST["lean_out_deg"]))             # tip out to his right
             @ Quaternion(b1.LAT, math.radians(SPEAR_REST["lean_fwd_deg"])) @ b2.UP).normalized()   # and forward
    grip_h = ctx.grip_height

    def spear_line(k):
        s = ease((min(k, SETTLE) - 1) / (SETTLE - 1))
        butt = butt0.lerp(butt1, s)
        axis = axis0.slerp(axis1, s).normalized()
        return butt + axis * grip_h, axis

    b1.apply_pose(ctx, bodies[0])
    pole = b2.carry_target(ctx, bodies[0], b2.carry_reference(ctx, refs["guard_pose"]))[1]
    # each phase to 12 solved for the straightest wrist, the hand's turn and the elbow swivel then smoothed
    # along the way (the ends kept) and held through the loop
    first = [b2.place_spear_line(ctx, bodies[k - 1], *spear_line(k), pole)[1] for k in range(1, SETTLE + 1)]
    turns = {key: np.degrees(np.unwrap(np.radians([r[key] for r in first]))) for key in ("roll_deg", "swivel_deg")}
    for key, v in turns.items():
        for _ in range(3):
            v[1:-1] = (v[:-2] + v[1:-1] + v[2:]) / 3.0
        turns[key] = list(v) + [v[-1]] * (PHASES - SETTLE)

    # the shield: carried at 1; its grounded frame at 12
    b1.apply_pose(ctx, start)
    m_shield0 = shield.matrix_world.copy()
    verts = b2.local_verts(shield)
    turn = math.radians(SHIELD_REST["turn_left_deg"])
    tilt = math.radians(SHIELD_REST["tilt_back_deg"])
    front = (b2.FRONT * math.cos(turn) - b2.RIGHT * math.sin(turn)).normalized()
    front = (front * math.cos(tilt) + b2.UP * math.sin(tilt)).normalized()          # top leaning back
    up = (b2.UP - front * b2.UP.dot(front)).normalized()
    c = centre + b2.FRONT * SHIELD_REST["centre"][0] + b2.RIGHT * SHIELD_REST["centre"][1]
    strap = b2.strap_frame(Vector((c.x, c.y, 0.5)), front, up)
    m_shield1 = strap @ b2.L(b2.STRAP_PROP).inverted()
    low = float((verts @ np.array(m_shield1.to_3x3()).T)[:, 2].min() + m_shield1.translation.z)
    m_shield1 = Matrix.Translation((0.0, 0.0, b1.CONTACT_Z - low)) @ m_shield1
    # the rim's top point and its direction, in the shield's own frame
    world = verts @ np.array(m_shield1.to_3x3()).T + np.array(m_shield1.translation)
    top_i = int(world[:, 2].argmax())
    rim_local = Vector(verts[top_i])
    rim_axis_local = (b2.L(b2.STRAP_PROP).to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()   # across the board

    shield_mats, phases, spear_reps, hand_reps = [], [], [], []
    b1.apply_pose(ctx, start)
    hand_socket0 = m_shield0.inverted() @ (ctx.rig.matrix_world @ ctx.rig.pose.bones["hand_l"].matrix
                                           @ b2.palm_socket("l"))
    for k in range(1, PHASES + 1):
        pose = bodies[k - 1]
        s = ease((min(k, SETTLE) - 1) / (SETTLE - 1))
        grip, axis = spear_line(k)
        pose, rep = b3.place_spear_fixed(ctx, pose, grip, axis, pole, turns["roll_deg"][k - 1],
                                         turns["swivel_deg"][k - 1])
        spear_reps.append(rep)
        if k == 1:
            pose = dict(start)                     # the alert pose itself, shield on the forearm
            shield_mats.append(inv @ m_shield0)
            phases.append(pose)
            continue
        # shield frame: eased from carried to grounded (rotation slerped, position lerped)
        q = m_shield0.to_quaternion().slerp(m_shield1.to_quaternion(), s)
        t = m_shield0.translation.lerp(m_shield1.translation, s)
        m_sh = Matrix.Translation(t) @ q.to_matrix().to_4x4()
        shield_mats.append(inv @ m_sh)
        # the left hand: from its place on the shield at 1 to the rim's top, on the shield
        h = ease((k - HAND_ON_RIM[0]) / (HAND_ON_RIM[1] - HAND_ON_RIM[0]))
        p_local = hand_socket0.translation.lerp(rim_local, h)
        z_local = (hand_socket0.to_3x3().col[2].normalized()).slerp(rim_axis_local, h).normalized()
        base = Vector((0.0, 0.0, 1.0)).rotation_difference(z_local)
        grip_frame = m_sh @ Matrix.Translation(p_local) @ base.to_matrix().to_4x4()
        pose, rep_h = b2.place_hand_on_shaft(ctx, pose, "l", grip_frame,
                                             (b2.RIGHT * -1.0 + b2.UP * -0.5).normalized(), pole_weight=0.3)
        hand_reps.append(rep_h)
        phases.append(pose)
    extras = b2.PhaseObjects(ctx, {shield: shield_mats})

    # checks
    ppm = b2.game_ppm(ctx, refs["guard_pose"])
    grip = b2.grip_checks(ctx, phases)
    butts, shield_low, overlaps = [], [], {}
    body_objs = [o for o in ctx.skinned if o.name not in (b2.ARMS_MESH, b2.SLEEVE["l"], b2.SLEEVE["r"]) + b2.INSIDE_HEAD]
    for i, pose in enumerate(phases):
        b1.apply_pose(ctx, pose)
        extras(i)
        butt, _tip = b2.spear_points(ctx)
        butts.append(round((butt.z - b1.GROUND_Z) * 1000, 1))
        co, _ = b1.ac.world_mesh(shield)
        shield_low.append(round((float(co[:, 2].min()) - b1.GROUND_Z) * 1000, 1))
        parts = {f"{p.name[-6:]}|{x.name}": n for p in (spear, shield) for x in body_objs + [ctx.props[b1.HELMET]]
                 if (n := b2.overlap_count(p, x))}
        if parts:
            overlaps[i + 1] = parts
    extras.restore()
    loop_gap = b1.pose_angle(phases[SETTLE - 1], phases[PHASES - 1])
    checks = {"grip": grip, "spear_butt_mm": butts, "shield_low_mm": shield_low, "overlaps": overlaps,
              "phase32_vs_12_deg": loop_gap, "hand_on_rim": [{k: v for k, v in r.items()} for r in hand_reps],
              "elbow_path": {s: {k: v for k, v in b3.elbow_path(ctx, phases, s, cyclic=False).items() if k != "step_mm"}
                             for s in "rl"},
              "max_step_deg": b1.max_step_deg(phases), "game_px_per_m": round(ppm, 2)}
    print("## grip", {k: v for k, v in grip.items() if k != "knuckle_deg"})
    print("## butts", butts)
    print("## shield low", shield_low)
    print("## overlaps", overlaps)
    print("## hand", [(r["wrist_bend_deg"], r["grip_miss_mm"]) for r in hand_reps])
    print("## elbows", checks["elbow_path"], "loop gap", loop_gap, "max step", checks["max_step_deg"])
    meta = {"base": b2.BASE.name, "grip_file": b2.GRIP_FILE.name, "relax": RELAX, "rest_breath": REST_BREATH,
            "spear_rest": SPEAR_REST, "shield_rest": SHIELD_REST, "checks": checks,
            "objects_armature_space_4x4_row_major": {shield.name: [[round(v, 6) for row in m for v in row]
                                                                   for m in shield_mats]},
            "carrier": "slots 222-253, 1 facing (front), delay 2; sit down 1-15 then 14-12, rest loops 12-32, "
                       "stand up 12-1"}
    b2.save_state(STATE, {"Hoplite_B3_Rest_Phases": (list(range(1, PHASES + 1)), phases)}, meta)
    if "quick" in sys.argv:
        return
    labels = [f"{k}" for k in range(1, PHASES + 1)]
    block = b1.render_views(ctx, STATE, phases, labels, ppm={"g1": ppm, "g3": ppm}, hook=extras)
    b1.PPM["mp4"] = 200.0
    seq = [(p - 1, 3) for name in ("sit down", "rest A", "stand up") for p in TABLES[name]]
    movie = b1.render_mp4(ctx, STATE, phases, seq, loops=1, name="b3_rest", hook=extras)
    extras.restore()
    b1.write_render_manifest(STATE, [block], {
        "title": "Hoplite B3 rest: standing at ease, spear planted, shield grounded (32 phases, carrier 222-253)",
        "notes": [f"1-12 from the alert idle into the rest: shoulders relax, spear butt planted (butt "
                  f"{min(butts[SETTLE - 1:]):.0f}-{max(butts[SETTLE - 1:]):.0f} mm from the ground from 12 on), shield "
                  f"lowered onto its bottom edge (lowest point {min(shield_low[SETTLE - 1:]):.0f}-"
                  f"{max(shield_low[SETTLE - 1:]):.0f} mm), left hand from the strap to the top of the rim. 12-32 a slow "
                  f"breath at {REST_BREATH:.0%} of B2's; 32 is 12 ({loop_gap} deg apart).",
                  f"Power grip: wrist {min(grip['wrist_bend_deg']):.1f}-{grip['wrist_bend_deg_max']:.1f} deg, knuckle row "
                  f"{grip['knuckle_deg_max']:.1f} deg.",
                  "Movie: sit down (3-15, 14-12), rest A, stand up (12-1), 3 updates per entry at 40 per second."],
        "movie": movie, "per_row": 16})


if __name__ == "__main__":
    main()
