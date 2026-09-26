"""Stage B3 deaths (item 8): all three kept; the forward fall collapses naturally with the arms in, the arrow
reads at sprite size, the backward fall is unchanged.

The author (2026-09-26): "The falling forward one has the arms outstretched too much. For him to make a
more natural fall, we might need to simulate some basic ragdoll physics. The arrow death is the best. The
arrow will have to be fairly thick and large to be seen in-game." Keep all three deaths.

Carrier (../CARRIER_PIKEMAN.md, "Deaths"): 24 phases x 8 facings, delay 2, phases 1-23 once, then phase
24 (the corpse) held for 60 entries.
  back        602-793   b2_death's backward fall, unchanged (B3's grip), no blood;
  back_arrow  794-985   the same fall with a bigger arrow (ARROW: 44 mm thick, 1.0 m long, broad
                        fletching; B2's was 14 mm and 0.7 m, about 1 px wide at the game scale) and
                        blood in 24;
  forward     986-1177  down onto the knee (UAL1 Fixing_Kneeling, as B2), then a physical topple: the
                        torso falls as a rod pivoting on the knees under gravity (theta'' =
                        3 g sin(theta) / 2 L), so it starts slowly and hits the ground fast; the
                        arms trail the torso, then land in against the body instead of stretched
                        ahead (B2 took the whole prone pose, arms and all, from a swimming stroke);
                        the chest bounces once on impact and settles; blood in 24.
The props leave the hands and fall as in B2 (b2_death's release schedule and drops).

Run from the repository root, once per kind (back, back_arrow, forward):
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b3_death.py -- forward
then:  py -3 art/hoplite/actions/b1_sheet.py death_forward b3
"""

import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b3_common as b3  # noqa: E402,F401  (B3 grip, b3/ and _work/b3/)
import b2_death as d2  # noqa: E402

KIND_NAME, KIND, STATE = d2.KIND_NAME, d2.KIND, d2.STATE
PHASES = d2.PHASES
ARROW = {"ray_from_chest": (0.08, 0.07), "out_dir": (1.0, 0.25, 0.35), "length": 1.00, "embed": 0.12,
         "radius": 0.022, "vane": (0.22, 0.07)}
# the forward topple: torso length (m) of the rod pivoting on the knees, start and end angles from upright
TOPPLE = {"length_m": 0.95, "from_deg": 12.0, "to_deg": 84.0, "arm_lag": 1.8, "bounce_m": 0.03, "settle_frames": 4}
# the arms on the ground: each hand's place from its shoulder (forward, right, up; m, the unit's axes):
# the left beside the chest, the right bent up near the head, both elbows out
PRONE_HANDS = {"l": (-0.10, -0.30, -0.10), "r": (0.22, 0.26, -0.10)}


def make_arrow(ctx, pose):
    """b2_death.make_arrow at ARROW's size (thicker and longer, broader fletching), named B3_Arrow."""
    b1.apply_pose(ctx, pose)
    mw = ctx.rig.matrix_world
    chest = mw @ ctx.rig.pose.bones["spine_03"].head
    right, up = ARROW["ray_from_chest"]
    cuirass = next(o for o in ctx.skinned if o.name == "Byzantine_Quilted_Cuirass")
    co, tris = b1.ac.world_mesh(cuirass)
    tree = BVHTree.FromPolygons(co.tolist(), tris.tolist(), all_triangles=True)
    hit, _normal, _index, _dist = tree.ray_cast(chest + Vector((-right, 0.0, up)), Vector((0.0, -1.0, 0.0)))
    assert hit is not None, "no cuirass surface in front of the chest"
    out = Vector((-ARROW["out_dir"][1], -ARROW["out_dir"][0], ARROW["out_dir"][2])).normalized()
    tip = hit - out * ARROW["embed"]
    bm = bmesh.new()
    r, length, ring = ARROW["radius"], ARROW["length"], 8
    bottom = [bm.verts.new((r * math.cos(2 * math.pi * j / ring), r * math.sin(2 * math.pi * j / ring), 0.0))
              for j in range(ring)]
    top = [bm.verts.new((v.co.x, v.co.y, length)) for v in bottom]
    for j in range(ring):
        bm.faces.new((bottom[j], bottom[(j + 1) % ring], top[(j + 1) % ring], top[j]))
    bm.faces.new(list(reversed(bottom)))
    bm.faces.new(top)
    shaft_faces = len(bm.faces)
    vane_len, vane_h = ARROW["vane"]
    for j in range(3):
        a = 2 * math.pi * j / 3
        d = Vector((math.cos(a), math.sin(a), 0.0))
        z0, z1 = length - 0.03 - vane_len, length - 0.03
        quad = [bm.verts.new(d * r + Vector((0, 0, z0))), bm.verts.new(d * r + Vector((0, 0, z1))),
                bm.verts.new(d * (r + vane_h) + Vector((0, 0, z1 - 0.03))),
                bm.verts.new(d * (r + vane_h) + Vector((0, 0, z0 + 0.05)))]
        bm.faces.new(quad)
    mesh = bpy.data.meshes.new("B3_Arrow")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(d2.material("B3_Arrow_Shaft", (0.45, 0.30, 0.15, 1.0)))
    mesh.materials.append(d2.material("B3_Arrow_Fletching", (0.92, 0.90, 0.84, 1.0)))
    for f in mesh.polygons:
        f.material_index = 0 if f.index < shaft_faces else 1
    obj = bpy.data.objects.new("B3_Arrow", mesh)
    ctx.scene.collection.objects.link(obj)
    obj.parent = ctx.rig
    obj.parent_type = "BONE"
    obj.parent_bone = "spine_03"
    bpy.context.view_layer.update()
    obj.matrix_world = Matrix.Translation(tip) @ Vector((0.0, 0.0, 1.0)).rotation_difference(out).to_matrix().to_4x4()
    bpy.context.view_layer.update()
    ctx.meshes.append(obj)
    return obj, {"entry_point_m": [round(v, 3) for v in hit], "out_dir": [round(v, 3) for v in out],
                 "visible_length_m": round(length - ARROW["embed"], 3), "thickness_m": 2 * r}


def topple_curve(n):
    """Fraction of the torso's fall (0 upright to 1 on the ground) at n evenly spaced times: a rod of
    TOPPLE's length pivoting on its base under gravity from its start angle to its end angle."""
    g, L = 9.81, TOPPLE["length_m"]
    th, w, dt, t = math.radians(TOPPLE["from_deg"]), 0.0, 0.0005, 0.0
    samples = [(0.0, th)]
    end = math.radians(TOPPLE["to_deg"])
    while th < end:
        w += 1.5 * g / L * math.sin(th) * dt
        th += w * dt
        t += dt
        samples.append((t, th))
    ts, ths = np.array([s[0] for s in samples]), np.array([s[1] for s in samples])
    grid = np.linspace(0.0, ts[-1], n)
    ang = np.interp(grid, ts, ths)
    return list(np.clip((ang - ang[0]) / (end - ang[0]), 0.0, 1.0)), float(ts[-1])


def prone_arms(ctx, pose):
    """The prone pose with its arms brought in: each hand on the ground at PRONE_HANDS from its shoulder,
    the elbow bent out to the side and down (b1.solve_limb would keep the swimming stroke's bend plane)."""
    b1.apply_pose(ctx, pose)
    rig = ctx.rig
    inv = rig.matrix_world.inverted()
    for side, (fwd, right, up) in PRONE_HANDS.items():
        up_b, lo_b, hand_b = (rig.pose.bones[n] for n in b1.ARMS[side])
        shoulder = rig.matrix_world @ up_b.head
        target = shoulder + b2.FRONT * fwd + b2.RIGHT * right + b2.UP * up
        target.z = b1.GROUND_Z + 0.05                   # the hand on the ground
        hint = inv.to_3x3() @ (b2.RIGHT * (1.0 if side == "r" else -1.0) - b2.UP * 0.4).normalized()
        root, t = up_b.head.copy(), inv @ target
        a, b = (lo_b.head - up_b.head).length, (hand_b.head - lo_b.head).length
        d = min(max((t - root).length, abs(a - b) + 1e-4), a + b - 0.002)
        u = (t - root).normalized()
        bend = (hint - u * hint.dot(u)).normalized()
        along = (a * a + d * d - b * b) / (2.0 * d)
        elbow = root + u * along + bend * math.sqrt(max(0.0, a * a - along * along))
        b1.aim(rig, up_b.name, lo_b.head.copy(), elbow)
        b1.aim(rig, lo_b.name, hand_b.head.copy(), root + u * d)
    return b1.capture(rig)


def body_forward(ctx, refs):
    """B2's forward fall with a physical topple, trailing arms, the arms in on the ground and one bounce."""
    F = d2.FORWARD
    kneel_action, _f, _l = ctx.retarget(F["kneel"][0], F["kneel"][1])
    donor = b1.sample(ctx, kneel_action, range(0, F["kneel"][2] + 1))
    prone_action, _f, _l = ctx.retarget(F["prone"][0], F["prone"][1])
    prone = b1.sample(ctx, prone_action, [F["prone"][2]])[0]
    ref = donor[0]
    pres, upright = b1.upright_full(ctx, ref, refs["chain_rot"])
    posture = b1.posture_from(ref, pres, refs["arms"])
    kneel = d2.layer_fading(donor, ref, posture, F["fade"], d2.RELEASE["forward"]["arm_l_fade"])
    kneel = b1.calibrate(ctx, kneel, refs["calibration_dz"])
    kneel, lock = b1.lock_feet(ctx, kneel, pins=refs["canonical_ankles"])
    last = kneel[-1]
    shift = d2.knees_xy(ctx, last) - d2.knees_xy(ctx, prone)
    prone = d2.move_pelvis_world(ctx, prone, (shift.x, shift.y, 0.0))
    prone = prone_arms(ctx, prone)
    lift = b1.CONTACT_Z - (b1.lowest_mm(ctx, prone) / 1000.0 + b1.GROUND_Z)
    prone = d2.move_pelvis_world(ctx, prone, (0.0, 0.0, lift))
    feet = {}
    for key, pose in (("kneel", last), ("prone", prone)):
        b1.apply_pose(ctx, pose)
        mw = ctx.rig.matrix_world
        feet[key] = {s: (mw @ ctx.rig.pose.bones[f"foot_{s}"].head, ctx.rig.pose.bones[f"foot_{s}"].matrix.to_quaternion())
                     for s in "lr"}
    seq = list(kneel)
    t0, t1 = F["topple"]
    fall, seconds = topple_curve(t1 - t0 + 1)
    arms = {n for n in last if b1.REGION[n] in ("arm_l", "arm_r")}
    bounce = TOPPLE["bounce_m"]
    for t in range(t0 + 1, F["last"] + 1):
        i = t - t0
        s = float(fall[i]) if i < len(fall) else 1.0
        s_arm = s ** TOPPLE["arm_lag"] if i < len(fall) else 1.0     # the arms trail the torso down
        pose = {n: (last[n][0].slerp(prone[n][0], s_arm if n in arms else s),
                    last[n][1].lerp(prone[n][1], s)) for n in last}
        after = i - (len(fall) - 1)                    # frames since the impact
        if 1 <= after <= TOPPLE["settle_frames"]:      # one bounce, settling
            up = bounce * math.sin(math.pi * after / TOPPLE["settle_frames"]) * (1.0 - after / (TOPPLE["settle_frames"] + 1))
            pose = d2.move_pelvis_world(ctx, pose, (0.0, 0.0, up))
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
    info = {"upright": upright, "feet": lock, "floor": floor, "prone_lift_m": round(lift, 3),
            "topple_seconds": round(seconds, 3),
            "source": f"UAL1 Fixing_Kneeling f0-f{F['kneel'][2]}, a gravity topple on the knees f{t0}-f{t1} "
                      f"({seconds:.2f} s) to UAL1 Swim_Fwd_Loop f{F['prone'][2]} face down with the arms brought in, "
                      f"one bounce"}
    return grounded, F["last"], info


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    moved = b2.attach_spear_to_palm(ctx)
    refs = b1.references(ctx)
    carry, carry_rep = d2.carry_arm(ctx, refs)
    refs = dict(refs, arms={**refs["arms"], **carry})
    grounded, last, body = (d2.body_back if KIND["motion"] == "back" else body_forward)(ctx, refs)
    picks, travel = b1.pick_by_motion(ctx, grounded, PHASES, start=0, end=last, time_weight=d2.TIME_WEIGHT)
    phases = [b1.interp(grounded, t) for t in picks]
    for i in range(d2.RELEASE[KIND["motion"]]["spear"][0]):
        phases[i] = dict(phases[i], hand_r=(carry["hand_r"].copy(), phases[i]["hand_r"][1].copy()))
    verts = {"spear": d2.local_verts(ctx.props[b2.SPEAR]), "shield": d2.local_verts(ctx.props[b2.SHIELD])}
    held = d2.held_frames(ctx, phases, verts)
    rel = dict(d2.RELEASE[KIND["motion"]])
    for name in ("spear", "shield"):
        at, n, ease = rel[name]
        touch = next((i + 1 for i, h in enumerate(held) if h[f"{name}_low"] < b1.CONTACT_Z + 0.004), None)
        if touch is not None and touch <= at:
            rel[name] = (max(2, touch - 1), n, ease)
    schedule = d2.prop_schedule(ctx, phases, held, rel, verts)
    grip = b2.grip_checks(ctx, phases, holding=set(range(rel["spear"][0])))

    visible, extras_info, arrow = {}, {}, None
    if KIND["arrow"]:
        arrow, extras_info["arrow"] = make_arrow(ctx, phases[0])
    if KIND["blood"]:
        blood, extras_info["blood"] = d2.make_blood(ctx, phases[-1], "spine_02")
        visible[blood] = [i == PHASES - 1 for i in range(PHASES)]
    extras = d2.Extras(ctx, schedule, visible)

    ppm = b2.game_ppm(ctx, refs["guard_pose"])
    masks = b2.arm_masks(ctx)
    overlaps, lows, arms_out = {}, {}, []
    for i, pose in enumerate(phases):
        b1.apply_pose(ctx, pose)
        extras(i)
        o = d2.prop_overlaps_now(ctx, masks)
        if arrow is not None:
            o["arrow_props"] = b2.overlap_count(arrow, ctx.props[b2.SPEAR]) + b2.overlap_count(arrow, ctx.props[b2.SHIELD])
        overlaps[i + 1] = {k: v for k, v in o.items() if v}
        lows[i + 1] = {n: round((d2.lowest(verts[n], schedule[i][n]) - b1.GROUND_Z) * 1000, 1) for n in ("spear", "shield")}
        mw = ctx.rig.matrix_world
        pelvis = mw @ ctx.rig.pose.bones["pelvis"].head
        arms_out.append(round(max((mw @ ctx.rig.pose.bones[f"hand_{s}"].head - pelvis).length for s in "lr"), 2))
    extras.restore()
    checks = {"spear_moved_to_palm_mm": moved, "grip": grip, "carry": carry_rep,
              **{k: v for k, v in body.items() if k != "source"},
              "release_phase": {"spear": rel["spear"][0], "shield": rel["shield"][0]},
              "land_phase": {"spear": rel["spear"][0] + rel["spear"][1], "shield": rel["shield"][0] + rel["shield"][1]},
              "hands_reach_from_pelvis_m": arms_out, "prop_lowest_mm": lows, "overlap_pairs": overlaps,
              "lowest_point_mm_per_phase": [b1.lowest_mm(ctx, p) for p in phases],
              "max_step_deg": b1.max_step_deg(phases), "motion_m": round(travel, 3), "game_px_per_m": round(ppm, 2),
              **extras_info}
    props_saved = {n: [[round(v, 6) for row in schedule[i][n] for v in row] for i in range(PHASES)]
                   for n in ("spear", "shield")}
    meta = {"base": b2.BASE.name, "kind": KIND_NAME, "source": body["source"], "keep": d2.KEEP,
            "phase_source_frames": [round(t, 2) for t in picks], "time_weight": d2.TIME_WEIGHT,
            "release": {k: list(v) if isinstance(v, tuple) else v for k, v in rel.items()},
            "arrow": ARROW if KIND["arrow"] else None, "blood": d2.BLOOD if KIND["blood"] else None,
            "topple": TOPPLE if KIND["motion"] == "forward" else None,
            "prone_hands": PRONE_HANDS if KIND["motion"] == "forward" else None, "checks": checks,
            "props_armature_space_4x4_row_major": props_saved,
            "carrier": f"slots {KIND['slots']}, 24 phases x 8 facings, delay 2, 1-23 once, 24 held 60 entries"}
    name = "".join(p.capitalize() for p in KIND_NAME.split("_"))
    b2.save_state(STATE, {f"Hoplite_B3_Death_{name}_Phases": (list(range(1, PHASES + 1)), phases)}, meta)
    print("## checks", {k: v for k, v in checks.items() if k not in ("overlap_pairs", "prop_lowest_mm", "feet", "floor",
                                                                      "grip", "carry")})
    print("## overlaps", {k: v for k, v in overlaps.items() if v})
    if "quick" in sys.argv:
        return
    labels = [f"{i + 1}" for i in range(PHASES)]
    block = b1.render_views(ctx, STATE, phases, labels, ppm={"g1": ppm, "g3": ppm}, hook=extras)
    extras.restore()
    b1.PPM["mp4"] = 200.0
    movie = b1.render_mp4(ctx, STATE, phases, [(i, 3) for i in range(PHASES - 1)] + [(PHASES - 1, 180)], loops=2,
                          name=f"b3_{STATE}", hook=extras)
    extras.restore()
    title = {"back": "backward fall (unchanged), no blood",
             "back_arrow": "backward fall with a bigger arrow, blood pool in 24",
             "forward": "forward fall: physical topple, arms in, blood pool in 24"}[KIND_NAME]
    notes = [f"Body: {body['source']}; phases by motion with {d2.TIME_WEIGHT:.0%} time; phase 24 is the corpse, "
             f"held 60 entries. Props let go and fall as in B2 (spear at {rel['spear'][0]}, shield at "
             f"{rel['shield'][0]}).",
             f"Power grip while the spear is held: wrist {min(grip['wrist_bend_deg']):.1f}-"
             f"{grip['wrist_bend_deg_max']:.1f} deg, knuckle row {grip['knuckle_deg_max']:.1f} deg."]
    if KIND["arrow"]:
        notes.append(f"Arrow: {ARROW['radius'] * 2000:.0f} mm thick, {extras_info['arrow']['visible_length_m']} m "
                     f"showing, fletching {ARROW['vane'][0]:.2f} x {ARROW['vane'][1]:.2f} m (B2: 14 mm, 0.58 m).")
    if KIND["motion"] == "forward":
        notes.append(f"Topple {body['topple_seconds']} s under gravity; hands at most {max(arms_out[-3:]):.2f} m from "
                     f"the pelvis on the ground.")
    notes.append("Movie: phases 1-23 at 3 updates each, the corpse for 180 updates, twice, 40 per second.")
    b1.write_render_manifest(STATE, [block], {"title": f"Hoplite B3 death, {title}: 24 phases (carrier {KIND['slots']})",
                                              "notes": notes, "movie": movie, "per_row": 12})


if __name__ == "__main__":
    main()
