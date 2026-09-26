"""Stage B2 sit down and rest, equipped: 32 front-facing phases; the spear stays planted in the right hand,
the shield is set down at the left.

Carrier (../CARRIER_PIKEMAN.md, "Sit down and rest"): slots 222-253, one facing (front), delay 2.
Phases 1-12 go from standing to seated and are played 12 to 1 to stand up; the rest tables loop 12-32,
32 flowing back into 12. Phase 1 must match the idle pose. Spear and shield set down or held: the
author's call; here the spear is held, the shield set down.

Body: build_sit.py's method (UAL2 LayToIdle backwards f46-f20 blended in from the idle's phase 1, then
one breath of Idle_Shield_Loop on the seated pose) on the uniform base, with the full upright layer;
the start is the B2 idle's phase 1 (b2/idle.json: run b2_idle.py first).
Spear (tool-led): the right hand, in grip-wrap's power grip (wrist within 8 deg of straight, knuckle
row along the shaft), keeps the idle's carry grip on the chest (b2_common.carry_target) as he lowers
himself, moved out where the shaft would touch a leg; the shaft stands upright, leaning up to CONE deg
where an upright one needs a bent wrist (b2_common.place_spear_line), and slides through the fist so
its butt rests on the ground. (The donor's right hand goes to the ground; with the power grip an
upright shaft needs the forearm near level, so the fist stays at chest height.) Phase 1 is the idle
exactly.
Shield: the left hand is needed on the ground, so the shield leaves the forearm early and is set down
face up at his left (b2_common.shield_drop); standing up (12 to 1) picks it up again.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b2_sit.py
then:  py -3 art/hoplite/actions/b1_sheet.py sit b2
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

STATE = "sit"
SIT = ("UAL2", "LayToIdle", 46, 20)
BREATH = ("UAL2", "Idle_Shield_Loop", 7, 44)
KEEP = {"core": 1.0, "legs": 1.0, "spine": 0.7, "neck": 0.5, "arm_r": 0.3, "arm_l": 0.3}
KEEP_SEATED = {"core": 0.0, "legs": 0.0, "spine": 0.7, "neck": 0.5, "arm_r": 0.3, "arm_l": 0.3}
FADE = (4, 16)
BLEND_IN = 6
SIT_PHASES, LOOP_PHASES = 12, 21
TIME_WEIGHT = 0.3
UNTURN = 0.85
UNTURN_RAMP = (2, 22)
# m (forward, right, up): moves of the fist from the carry's offset, smallest first, tried in turn until the
# shaft clears the body with a straight wrist
SPEAR_OUT = sorted(((f, r, u) for f in (-0.10, -0.05, 0.0, 0.05, 0.10) for r in (0.0, 0.05, 0.10)
                    for u in (-0.05, 0.0)), key=lambda s: (round(math.hypot(*s), 4), s))
# what the shaft must not touch as he sits (the right hand grips it by design)
SOLID = ("Male_Peasant_Legs", "Male_Peasant_Feet", "Male_Peasant_Body", "Byzantine_Quilted_Cuirass",
         "Byzantine_Mail_Front_Slit_Liner")
CONE = 8.0                  # deg the planted shaft may lean for a straight wrist
BUTT_CLEAR = 0.005
# the knees rise into a held shield from phase 3, so it leaves the forearm at 2
SHIELD_DOWN = {"release": 2, "phases": 4, "ease": 1.6, "top": (1.0, -0.2), "move": (0.10, -0.55), "slide": 0.30}


def hip_yaw(ctx, pose):
    b1.apply_pose(ctx, pose)
    d = ctx.rig.pose.bones["thigh_l"].head - ctx.rig.pose.bones["thigh_r"].head
    return math.degrees(math.atan2(d.y, d.x))


def unturn(ctx, seq):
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
    data = json.loads((b2.DATA / "idle.json").read_text(encoding="utf-8"))["actions"]["Hoplite_B2_Idle_Phases"]
    return {n: (Quaternion(data["rotation_quaternion"][n][0]),
                Vector(data["location"][n][0]) if n in b1.MOVE else Vector((0.0, 0.0, 0.0))) for n in b1.BODY}


def body(ctx, refs, start):
    lay_action, _f, _l = ctx.retarget(SIT[0], SIT[1])
    frames = list(range(SIT[2], SIT[3] - 1, -1))
    donor = b1.sample(ctx, lay_action, frames)
    ref = donor[0]
    pres, upright = b1.upright_full(ctx, ref, refs["chain_rot"])
    posture = b1.posture_from(ref, pres, refs["arms"])
    seq = []
    for i, pose in enumerate(donor):
        post, keep = b1.fade(posture, KEEP, ref, 1.0 - b1.smoothstep(FADE[0], FADE[1], i))
        seq.append(b1.layer(pose, ref, post, keep))
    seq = b1.calibrate(ctx, seq, refs["calibration_dz"])
    seq, turned = unturn(ctx, seq)
    seq, lock = b1.lock_feet(ctx, seq, pins=refs["canonical_ankles"])
    for i in range(BLEND_IN):
        s = b1.smoothstep(0, BLEND_IN, i)
        seq[i] = {n: (start[n][0].slerp(seq[i][n][0], s), start[n][1].lerp(seq[i][n][1], s)) for n in seq[i]}
    seq, floor = b1.body_floor(ctx, seq)
    picks, _travel = b1.pick_by_motion(ctx, seq, SIT_PHASES, time_weight=TIME_WEIGHT)
    sit = [b1.interp(seq, t) for t in picks]
    seated = sit[-1]
    breath_action, _f, _l = ctx.retarget(BREATH[0], BREATH[1])
    b_frames = [BREATH[2] + (BREATH[3] - BREATH[2]) * k / LOOP_PHASES for k in range(LOOP_PHASES)]
    breath = b1.sample(ctx, breath_action, b_frames)
    post_seated = {n: q for n, (q, _l) in seated.items()}
    loc_seated = {n: seated[n][1] for n in b1.MOVE}
    loop = [b1.layer(p, breath[0], post_seated, KEEP_SEATED, loc_seated) for p in breath]
    phases = sit + loop[1:]
    info = {"upright": upright, "feet": lock, "floor": floor, "donor_turn_deg": turned,
            "sit_source_frames": [round(frames[0] - t, 2) for t in picks], "loop_source_frames": [round(f, 2) for f in b_frames]}
    return phases, info


def unit(fwd, right, up):
    return Vector((-right, -fwd, up))


def grounded(m_sp):
    """The held spear (armature space) slid along its shaft so the butt rests BUTT_CLEAR above the ground."""
    short = b1.CONTACT_Z + BUTT_CLEAR - m_sp.translation.z
    slide = short / (m_sp.to_3x3() @ Vector((0.0, 0.0, 1.0))).z
    return m_sp @ Matrix.Translation((0.0, 0.0, slide)), slide


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    b2.attach_spear_to_palm(ctx)
    refs = b1.references(ctx)
    start = idle_phase1()
    phases, body_info = body(ctx, refs, start)
    phases[0] = {n: (q.copy(), l.copy()) for n, (q, l) in start.items()}

    inv = ctx.rig.matrix_world.inverted()
    spear_obj, shield_obj = ctx.props[b2.SPEAR], ctx.props[b2.SHIELD]
    verts = {"spear": b2.local_verts(spear_obj), "shield": b2.local_verts(shield_obj)}
    ref_carry = b2.carry_reference(ctx, refs["guard_pose"])
    solid = [o for o in ctx.skinned if o.name in SOLID] + [ctx.props[b1.HELMET]]

    def hold(pose, grip, pole):
        """Spear arm on one phase for a fist position; returns (pose, report, wrist bent, body hits)."""
        cand, rep = b2.place_spear_line(ctx, pose, grip, b2.UP, pole, cone_deg=CONE, axis_weight=1.0)
        rep = {n: v for n, v in rep.items() if n != "spear"}
        b1.apply_pose(ctx, cand)
        basis = spear_obj.matrix_basis.copy()
        spear_obj.matrix_world = ctx.rig.matrix_world @ grounded(inv @ b2.spear_world(ctx))[0]
        bpy.context.view_layer.update()
        hits = sum(b2.overlap_count(spear_obj, o) for o in solid)
        spear_obj.matrix_basis = basis
        bpy.context.view_layer.update()
        return cand, rep, rep["wrist_bend_deg"] > b2.WRIST_LIMIT - 0.5, hits

    # the fist keeps the idle's carry offset from the right shoulder (world axes) as he lowers himself,
    # moved by the smallest step of SPEAR_OUT that holds a straight wrist clear of the body in every phase
    b1.apply_pose(ctx, phases[0])
    pb = ctx.rig.pose.bones
    mw = ctx.rig.matrix_world
    nominal = (mw @ pb["hand_r"].matrix @ b2.L(b2.PALM)).translation - mw @ pb["upperarm_r"].head
    targets = []
    for pose in phases[1:]:
        _carry, pole = b2.carry_target(ctx, pose, ref_carry)
        b1.apply_pose(ctx, pose)
        targets.append((ctx.rig.matrix_world @ ctx.rig.pose.bones["upperarm_r"].head + nominal, pole))
    def pick(group):
        """One step for a group of phases (indices into targets): the first that holds every phase with a
        straight wrist clear of the body, else the one with the fewest body hits, then the least bent wrist."""
        tried = []
        for step in SPEAR_OUT:
            results = []
            for i in group:
                base, pole = targets[i]
                grip = base + unit(*step)
                grip.z = max(grip.z, b1.GROUND_Z + 0.25)
                results.append(hold(phases[i + 1], grip, pole))
                if results[-1][2] or results[-1][3]:
                    break
            if len(results) == len(group) and not any(r[2] or r[3] for r in results):
                return step, results
            tried.append((step, results))
        full = []
        for step, results in tried:
            for i in group[len(results):]:
                base, pole = targets[i]
                grip = base + unit(*step)
                grip.z = max(grip.z, b1.GROUND_Z + 0.25)
                results.append(hold(phases[i + 1], grip, pole))
            full.append((sum(r[3] for r in results), max(r[1]["wrist_bend_deg"] for r in results), step, results))
        _hits, _wrist, step, results = min(full, key=lambda t: t[:2])
        return step, results

    # the seated loop (12-32) keeps one fist offset, so it has no jump; sitting down (2-11) eases the offset
    # in from the idle's (phase 1), each phase taking the nearest step that holds if the eased one does not
    spear_mats, shield_held, spear_rep, slides = [], [], {}, []
    loop = list(range(SIT_PHASES - 2, len(targets)))
    step_b, results = pick(loop)
    for i, (cand, rep, _bent, hits) in zip(loop, results):
        phases[i + 1] = cand
        spear_rep[i + 2] = dict(rep, out_step_m=list(step_b), body_hits=hits)
    down = list(range(0, SIT_PHASES - 2))
    for n, i in enumerate(down):
        w = b1.smoothstep(0, len(down) + 1, n + 1)
        eased = tuple(v * w for v in step_b)
        tries = [eased] + sorted(SPEAR_OUT, key=lambda s: sum((a - b) ** 2 for a, b in zip(s, eased)))
        best = None
        for step in tries:
            base, pole = targets[i]
            grip = base + unit(*step)
            grip.z = max(grip.z, b1.GROUND_Z + 0.25)
            res = hold(phases[i + 1], grip, pole)
            if best is None or (res[3], res[2]) < (best[0][3], best[0][2]):
                best = (res, step)
            if not res[2] and not res[3]:
                break
        (cand, rep, _bent, hits), step = best
        phases[i + 1] = cand
        spear_rep[i + 2] = dict(rep, out_step_m=[round(v, 3) for v in step], body_hits=hits)
    for i in range(len(phases)):
        b1.apply_pose(ctx, phases[i])
        m_sp, slide = grounded(inv @ b2.spear_world(ctx))
        spear_mats.append(m_sp)
        slides.append(round(slide * 1000, 1))
        shield_held.append(inv @ shield_obj.matrix_world)
    sd = SHIELD_DOWN
    fwd, right = sd["move"]
    fall = b2.shield_drop(shield_held[sd["release"] - 1], unit(sd["top"][0], sd["top"][1], 0.0).normalized(),
                          Vector((-right, -fwd, 0.0)), sd["phases"], sd["ease"], verts["shield"], sd["slide"])
    shield_mats = [shield_held[i] if i + 1 <= sd["release"] else fall[min(i + 1 - sd["release"], len(fall)) - 1]
                   for i in range(len(phases))]
    extras = b2.PhaseObjects(ctx, {spear_obj: spear_mats, shield_obj: shield_mats})

    ppm = b2.game_ppm(ctx, refs["guard_pose"])
    masks = b2.arm_masks(ctx)
    overlaps, lows = {}, {}
    for i, pose in enumerate(phases):
        b1.apply_pose(ctx, pose)
        extras(i)
        overlaps[i + 1] = overlaps_now(ctx, masks)
        lows[i + 1] = {n: round((b2.lowest(verts[n], m[i]) - b1.GROUND_Z) * 1000, 1)
                       for n, m in (("spear", spear_mats), ("shield", shield_mats))}
    extras.restore()
    loop_steps = [b1.pose_angle(a, b) for a, b in zip(phases[11:], phases[12:] + phases[11:12])]
    grip = b2.grip_checks(ctx, phases)
    checks = {**body_info, "grip": grip, "phase1_vs_idle_deg": round(b1.pose_angle(phases[0], start), 3),
              "stance_match_mm_phase1": b1.stance_match(ctx, phases[0], refs["canonical_ankles"]),
              "spear_arm": spear_rep, "spear_slide_mm": slides, "prop_lowest_mm": lows, "overlap_pairs": overlaps,
              "shield_set_down": {"released_at": sd["release"], "down_by": sd["release"] + sd["phases"]},
              "loop_step_32_to_12_deg": round(loop_steps[-1], 3), "loop_step_median_deg": round(float(np.median(loop_steps)), 3),
              "lowest_point_mm": [b1.lowest_mm(ctx, p) for p in (phases[0], phases[5], phases[11], phases[20], phases[31])],
              "game_px_per_m": round(ppm, 2)}
    meta = {"base": b2.BASE.name, "sources": {"sit_down": f"{SIT[0]} {SIT[1]} f{SIT[2]} back to f{SIT[3]}",
                                              "seated_loop": f"{BREATH[0]} {BREATH[1]} f{BREATH[2]}-f{BREATH[3]}"},
            "keep_sit_down": KEEP, "keep_seated": KEEP_SEATED, "spear_out_m": SPEAR_OUT, "shield_set_down": SHIELD_DOWN,
            "checks": checks,
            "props_armature_space_4x4_row_major": {"spear": [[round(v, 6) for row in m for v in row] for m in spear_mats],
                                                   "shield": [[round(v, 6) for row in m for v in row] for m in shield_mats]},
            "carrier": "slots 222-253, 1 facing (front), delay 2; 1-12 sit (12-1 stand), 12-32 seated loop"}
    b2.save_state(STATE, {"Hoplite_B2_Sit_Phases": (list(range(1, len(phases) + 1)), phases)}, meta)
    labels = [f"{i + 1}  sit" for i in range(SIT_PHASES)] + [f"{12 + k}  breath {k}/{LOOP_PHASES}" for k in range(1, LOOP_PHASES)]
    block = b1.render_views(ctx, STATE, phases, labels, ppm={"g1": ppm, "g3": ppm}, hook=extras)
    extras.restore()
    approved = b2.approved_poses(ctx, b1.GUARD_IDLE, [16])
    compare = b2.render_compare(ctx, STATE, approved, ["guard f16"], [phases[0]], ["B2 phase 1"], ppm,
                                "approved guard idle vs B2 sit phase 1 (the idle pose)")
    b1.PPM["mp4"] = 200.0
    sequence = ([(k, 3) for k in range(SIT_PHASES)] + [(k, 3) for k in range(12, 32)] * 2 + [(11, 3)]
                + [(k, 3) for k in range(SIT_PHASES - 1, -1, -1)])
    movie = b1.render_mp4(ctx, STATE, phases, sequence, loops=1, name="b2_sit", hook=extras)
    extras.restore()
    b1.write_render_manifest(STATE, [block, compare], {
        "title": "Hoplite B2 sit down and rest, equipped: 32 front-facing phases (carrier 222-253)",
        "notes": [f"Power grip: wrist {min(grip['wrist_bend_deg']):.1f}-{grip['wrist_bend_deg_max']:.1f} deg from "
                  f"straight (limit 8), knuckle row {grip['knuckle_deg_max']:.1f} deg off the shaft at most (limit 5); "
                  f"the planted shaft leans {max(r['axis_off_deg'] for r in spear_rep.values()):.0f} deg at most.",
                  f"1-12: UAL2 LayToIdle backwards f{SIT[2]}-f{SIT[3]} from the B2 idle's phase 1 "
                  f"({checks['phase1_vs_idle_deg']} deg off); played 12-1 to stand up. 12-32: one breath of "
                  f"Idle_Shield_Loop on the seated pose; 32 to 12 turns {checks['loop_step_32_to_12_deg']} deg.",
                  "Spear held in the right fist, sliding through it so the butt rests on the ground "
                  f"(up to {max(slides)} mm). Shield set down face up at his left, off the forearm from phase "
                  f"{sd['release']}, on the ground by phase {sd['release'] + sd['phases']}.",
                  f"Game views at {ppm:.1f} px/m. Movie: sit down, the seated loop twice, stand up; 3 updates per "
                  "entry, 40 fps."],
        "movie": movie, "per_row": 16})
    print("## checks", {k: v for k, v in checks.items() if k not in ("overlap_pairs", "spear_arm", "prop_lowest_mm",
                                                                      "feet", "floor", "upright", "grip")})
    print("## grip", grip)
    for i in range(1, len(phases) + 1):
        print(f"## phase {i}: spear {spear_rep.get(i)}; low {lows[i]}; overlaps {overlaps[i]}")


def overlaps_now(ctx, masks):
    """Prop overlaps with the props where this phase puts them (no re-posing)."""
    spear, shield = ctx.props[b2.SPEAR], ctx.props[b2.SHIELD]
    arms = next(o for o in ctx.skinned if o.name == b2.ARMS_MESH)
    body = [o for o in ctx.skinned if o.name not in (b2.ARMS_MESH, b2.SLEEVE["l"], b2.SLEEVE["r"]) + b2.INSIDE_HEAD]
    body.append(ctx.props[b1.HELMET])
    parts = {}
    for prop, tag in ((spear, "spear"), (shield, "shield")):
        for o in body:
            if n := b2.overlap_count(prop, o):
                parts[f"{tag}|{o.name}"] = n
        s = "l" if tag == "spear" else "r"
        if n := b2.overlap_count(prop, arms, masks[s]):
            parts[f"{tag}|arm_{s}"] = n
    return {"spear_shield": b2.overlap_count(spear, shield), "parts": parts}


if __name__ == "__main__":
    main()
