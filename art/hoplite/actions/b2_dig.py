"""Stage B2 dig moat, equipped: a shovel in both hands, the spear planted beside him, the shield set down against it.

Carrier (../CARRIER_PIKEMAN.md, "Dig moat"): slots 482-601, 15 phases x 8 facings, delay 3, 1 to 15 in
a loop (fill plays 15 to 1); 1 recover from the throw, 2-10 dig in, 11-13 lift, 14-15 throw with the soil
flying in 15. The dig sound is on phase 6.

Body: build_dig.py's method (UAL2 Farm_Harvest for the dig-in and the lift, authored load, fling and
recover) with the full upright layer (b1.upright_full).
Tool-led arms: each phase authors the SHOVEL's line as an intent (blade tip position, shaft elevation,
heading back toward the shoulders); shaft_line() searches around it for a line both hands reach with
the shaft clear of the torso and of the planted spear. The blade faces the digger while digging and
turns up under the load; it rests in the soil at phases 8-10 and stays above the ground elsewhere. Each
arm is then solved to its grip on the shaft (b2_common.place_hand_on_shaft): the right hand, the top
one, in grip-wrap's power grip (wrist within 8 deg of straight, knuckle row along the shaft), the left
one lower down in the base's fist (the placeholder socket mirrored), each hand free to turn around the
shaft.
Spear: planted in the ground beside him on his right, about 0.5 m out, leaning slightly, point up
(SPEAR_PLANTED); it stands still through the loop.
Shield: set down the way a soldier grounds his arms, leaning against the planted spear's lower shaft,
face out (to his right and back, so it shows beside him from either side), rim on the ground
(SHIELD_GROUNDED); it stands still through the loop, clear of the shovel and the flung soil. (Slung on
his back, it read as a flat disc over his shoulders at the game camera while he bent.)
Soil: a lump on the blade from the dig (10) to the load (14), flung as clods in 15.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b2_dig.py
then:  py -3 art/hoplite/actions/b1_sheet.py dig b2
"""

import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402

STATE = "dig"
DONOR = ("UAL2", "Farm_Harvest")
KEEP = {"core": 0.55, "legs": 1.0, "spine": 0.55, "neck": 0.5, "arm_r": 1.0, "arm_l": 1.0}
DIG_IN, LIFT = (6, 30), (36, 48)
AUTHORED = {   # lower-body donor frame, lean (deg, + forward), chest turn (deg, + right shoulder forward)
    14: {"frame": 48, "lean": 45.0, "twist": -25.0},
    15: {"frame": 58, "lean": 20.0, "twist": 35.0},
    1: {"frame": 64, "lean": 8.0, "twist": 10.0},
}
# Shovel intent per phase: blade tip (forward, right, height above the ground, m, from the stance
# centre) and shaft elevation (deg). The shaft heads back toward the shoulders; shaft_line() searches
# around this intent for a line both hands can hold, clear of the body. Tip height 0 = in the soil.
INTENT = {1: ((0.75, 0.00, 0.30), 55), 2: ((0.78, 0.00, 0.20), 58), 3: ((0.78, 0.00, 0.14), 58),
          4: ((0.78, 0.00, 0.09), 57), 5: ((0.78, 0.00, 0.05), 56), 6: ((0.77, 0.00, 0.03), 55),
          7: ((0.76, 0.00, 0.015), 54), 8: ((0.75, 0.00, 0.0), 54), 9: ((0.75, 0.00, 0.0), 55),
          10: ((0.75, 0.00, 0.0), 57), 11: ((0.74, 0.00, 0.03), 40), 12: ((0.72, 0.00, 0.18), 30),
          13: ((0.78, 0.00, 0.38), 30), 14: ((0.55, 0.40, 0.30), 25), 15: ((0.95, -0.35, 1.00), 5)}
REACH = {"r": 0.47, "l": 0.47}                                # shoulder to grip, with margin (m)
SEARCH = {"tip_m": (-0.24, -0.16, -0.08, 0.0, 0.08, 0.16, 0.24), "elev_deg": (-20, -10, 0, 10, 20),
          "azim_deg": (-30, -15, 0, 15, 30),
          "arm_checks": 12, "arm_weight": 0.1}     # best lines re-scored with both arms solved (wrist deg etc.)
POLE_WEIGHT = 0.4         # cost per degree the elbow swivels off its pole: keeps the elbows by his sides
SHOVEL = {"length": 1.20, "shaft_r": 0.017, "blade": (0.22, 0.28, 0.008), "grip_r": 0.05, "grip_l": 0.33,
          "wood": (0.45, 0.32, 0.18, 1.0), "iron": (0.42, 0.42, 0.45, 1.0)}
POLE = {"r": (-0.3, 1.0, -0.6), "l": (0.2, -1.0, -0.8)}      # preferred elbow directions (fwd, right, up)
# the spear planted beside him: butt `right_m` to his right of the stance centre (and `back_m` behind it),
# pushed `buried_m` into the ground, the shaft leaning out and back a little, point up
SPEAR_PLANTED = {"right_m": 0.50, "back_m": 0.20, "buried_m": 0.06, "lean_out_deg": 5.0, "lean_back_deg": 3.0}
SPEAR_CLEAR = 0.06        # m the shovel's shaft keeps from the planted spear's
# the shield grounded against the spear: face out, turned `face_back_deg` from his right toward his back (so it
# shows beside him, not behind or in front of him, from either side), tipped back `lean_deg` so its upper
# part rests against the shaft `gap_m` off it, centred on the shaft, lower rim on the ground
SHIELD_GROUNDED = {"face_back_deg": 45.0, "lean_deg": 18.0, "gap_m": 0.008}
SOIL = {"colour": (0.33, 0.24, 0.15, 1.0), "lump": (0.09, 0.05, 0.11), "clods": 6}   # lump radii: across, off, along the blade
PHASES = 15
TIME_WEIGHT = 0.3
TRANSITIONS = [(13, 14), (14, 15), (15, 1), (1, 2), (10, 11)]


# --------------------------------------------------------------------------- body (build_dig.py's method)

def authored(ctx, base, spec, gaze):
    pose = b1.set_lean(ctx, base, spec["lean"], gaze)
    return b1.set_twist(ctx, pose, spec["twist"])


def body(ctx, refs):
    action, first, last = ctx.retarget(*DONOR)
    donor = b1.sample(ctx, action, range(first, last + 1))
    ref = donor[0]
    pres, upright = b1.upright_full(ctx, ref, refs["chain_rot"])
    posture = b1.posture_from(ref, pres)
    seq = b1.calibrate(ctx, [b1.layer(p, ref, posture, KEEP) for p in donor], refs["calibration_dz"])
    seq, lock = b1.lock_feet(ctx, seq, pins=refs["canonical_ankles"])
    dig, _t1 = b1.pick_by_motion(ctx, seq, 9, start=DIG_IN[0], end=DIG_IN[1], time_weight=TIME_WEIGHT)
    lift, _t2 = b1.pick_by_motion(ctx, seq, 3, start=LIFT[0], end=LIFT[1], time_weight=TIME_WEIGHT)
    p = {k + 2: b1.interp(seq, t) for k, t in enumerate(dig)}
    p.update({k + 11: b1.interp(seq, t) for k, t in enumerate(lift)})
    for k, spec in AUTHORED.items():
        p[k] = authored(ctx, seq[spec["frame"]], spec, refs["gaze_target"])
    canon = refs["canonical_ankles"]
    for k in p:
        p[k] = b1.place_feet(ctx, p[k], {"l": canon["l"], "r": canon["r"]})
    sources = {1: f"authored recover (lower body f{AUTHORED[1]['frame']})",
               **{k + 2: f"Farm_Harvest f{t:.1f}" for k, t in enumerate(dig)},
               **{k + 11: f"Farm_Harvest f{t:.1f}" for k, t in enumerate(lift)},
               14: f"authored load (lower body f{AUTHORED[14]['frame']})",
               15: f"authored fling (lower body f{AUTHORED[15]['frame']})"}
    return p, {"upright": upright, "feet": lock}, sources


# --------------------------------------------------------------------------- props

def material(name, colour):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = colour
    return mat


def cylinder(bm, z0, z1, r, segs=8):
    lo = [bm.verts.new((r * math.cos(2 * math.pi * j / segs), r * math.sin(2 * math.pi * j / segs), z0)) for j in range(segs)]
    hi = [bm.verts.new((v.co.x, v.co.y, z1)) for v in lo]
    faces = [bm.faces.new((lo[j], lo[(j + 1) % segs], hi[(j + 1) % segs], hi[j])) for j in range(segs)]
    faces += [bm.faces.new(list(reversed(lo))), bm.faces.new(hi)]
    return faces


def make_shovel(ctx):
    """Shovel in its own frame: +Z runs from the top of the shaft (z 0) to the blade tip (z = length), so,
    held like the spear, the blade end leaves each fist on the thumb side; the blade's face is the +Y
    side (the scoop)."""
    s = SHOVEL
    w, h, t = s["blade"]
    bm = bmesh.new()
    shaft = cylinder(bm, 0.0, s["length"] - h + 0.03, s["shaft_r"])
    collar = cylinder(bm, s["length"] - h - 0.04, s["length"] - h + 0.05, s["shaft_r"] * 1.35)
    z0, z1 = s["length"] - h, s["length"]
    corners = [(-w / 2, z0), (w / 2, z0), (w / 2, z1 - 0.05), (w * 0.3, z1), (-w * 0.3, z1), (-w / 2, z1 - 0.05)]
    front = [bm.verts.new((x, t / 2 + 0.012 * (1 - (2 * x / w) ** 2), z)) for x, z in corners]
    back = [bm.verts.new((x, -t / 2 + 0.012 * (1 - (2 * x / w) ** 2), z)) for x, z in corners]
    blade = [bm.faces.new(front), bm.faces.new(list(reversed(back)))]
    n = len(corners)
    blade += [bm.faces.new((front[j], back[j], back[(j + 1) % n], front[(j + 1) % n])) for j in range(n)]
    mesh = bpy.data.meshes.new("B2_Shovel")
    bm.to_mesh(mesh)
    wood_faces = len(shaft)
    bm.free()
    mesh.materials.append(material("B2_Shovel_Wood", s["wood"]))
    mesh.materials.append(material("B2_Shovel_Iron", s["iron"]))
    for f in mesh.polygons:
        f.material_index = 0 if f.index < wood_faces else 1
    obj = bpy.data.objects.new("B2_Shovel", mesh)
    ctx.scene.collection.objects.link(obj)
    obj.parent = ctx.rig
    obj.matrix_parent_inverse = Matrix.Identity(4)
    ctx.meshes.append(obj)
    return obj


def make_blob(ctx, name, size, seed):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    rng = np.random.default_rng(seed)
    for v in bm.verts:
        k = 1.0 + 0.18 * (rng.random() - 0.5)
        v.co = Vector((v.co.x * size[0] * k, v.co.y * size[1] * k, v.co.z * size[2] * k))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material("B2_Soil", SOIL["colour"]))
    obj = bpy.data.objects.new(name, mesh)
    ctx.scene.collection.objects.link(obj)
    obj.parent = ctx.rig
    obj.matrix_parent_inverse = Matrix.Identity(4)
    ctx.meshes.append(obj)
    return obj


local_verts, lowest = b2.local_verts, b2.lowest


def body_tree(ctx):
    """BVH of the posed body without the arms (they are solved to the shaft afterwards) and the helmet."""
    co_all, tri_all, base = [], [], 0
    for obj in ctx.skinned + [ctx.props[b1.HELMET]]:
        if obj.name in (b2.ARMS_MESH, b2.SLEEVE["l"], b2.SLEEVE["r"]) + b2.INSIDE_HEAD:
            continue
        co, tris = b1.ac.world_mesh(obj)
        co_all.append(co)
        tri_all.append(tris + base)
        base += len(co)
    return BVHTree.FromPolygons(np.vstack(co_all).tolist(), np.vstack(tri_all).tolist(), all_triangles=True)


def shaft_intrusion(tree, top, tip, samples=9, margin=0.03):
    """How far the shaft (top to the blade's upper end) comes within `margin` of the body (m, summed over
    samples), plus 1 if the shaft line crosses a body surface (cloth included); 0 when it is clear."""
    end = top.lerp(tip, 0.8)
    seg = end - top
    hit = tree.ray_cast(top, seg.normalized(), seg.length)[0]
    back = tree.ray_cast(end, -seg.normalized(), seg.length)[0]
    total = 1.0 if (hit is not None or back is not None) else 0.0
    for j in range(samples):
        p = top.lerp(end, j / (samples - 1))
        q, _normal, _i, dist = tree.find_nearest(p)
        if q is not None:
            total += max(0.0, margin - dist)
    return total


def point_segment(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-12)))
    return (p - (a + ab * t)).length


def segment_gap(a0, a1, b0, b1, samples=13):
    """Smallest distance between two segments (sampled along the first)."""
    return min(point_segment(a0.lerp(a1, j / (samples - 1)), b0, b1) for j in range(samples))


def shaft_line(ctx, pose, intent, verts, spear_seg):
    """World frame of the shovel for one phase. Around the intent (tip position, shaft elevation, the
    shaft heading back toward the shoulders) it searches tip offsets, elevations and headings for the
    line whose grips both arms reach (REACH) with the shaft clear of the torso and SPEAR_CLEAR off the
    planted spear (spear_seg: its butt and tip, world), nearest the intent.
    The shovel's +Z runs from the top to the blade; the blade face turns to the sky side of the shaft
    (toward the digger while the shaft is steep, up under the load when it is flat). The blade then
    rests exactly on the ground (tip height 0) or stays on or above it. Returns (frame, report)."""
    b1.apply_pose(ctx, pose)
    mw = ctx.rig.matrix_world
    sh = {s: mw @ ctx.rig.pose.bones[f"upperarm_{s}"].head for s in "lr"}
    body = body_tree(ctx)
    (fwd, right, height), elev0 = intent
    tip0 = Vector((-right, -fwd, b1.GROUND_Z + height))
    to_body = (sh["l"] + sh["r"]) / 2 - tip0
    azim0 = math.degrees(math.atan2(to_body.y, to_body.x))
    cands = []
    for dx in SEARCH["tip_m"]:
        for dy in SEARCH["tip_m"]:
            tip = tip0 + Vector((dx, dy, 0.0))
            for de in SEARCH["elev_deg"]:
                for da in SEARCH["azim_deg"]:
                    e, a = math.radians(elev0 + de), math.radians(azim0 + da)
                    back = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
                    top = tip + back * SHOVEL["length"]
                    grip = {"r": top - back * SHOVEL["grip_r"], "l": top - back * SHOVEL["grip_l"]}
                    cost = 0.0
                    for s in "lr":
                        d = (grip[s] - sh[s]).length
                        cost += 100.0 * max(0.0, d - REACH[s]) + 50.0 * max(0.0, 0.22 - d)
                    cost += 3000.0 * shaft_intrusion(body, top, tip)
                    cost += 3000.0 * max(0.0, SPEAR_CLEAR - segment_gap(top, tip, *spear_seg))
                    cost += 10.0 * math.hypot(dx, dy) + abs(de) / 10.0 + abs(da) / 15.0
                    cands.append((cost, tip, back, de, da))
    cands.sort(key=lambda c: c[0])
    best = None
    for cost, tip, back, de, da in cands[:SEARCH["arm_checks"]]:
        m, gap = frame_from(tip, back, verts, height)
        arm = sum(b2.shaft_hand(ctx, s, m @ Matrix.Translation((0, 0, SHOVEL[f"grip_{s}"])), unit(POLE[s]),
                                rolls=range(-180, 180, 30), swivels=range(-180, 180, 20), refine=False,
                                pole_weight=POLE_WEIGHT)["cost"]
                  for s in "rl")
        total = cost + SEARCH["arm_weight"] * arm
        if best is None or total < best[0]:
            best = (total, cost, arm, m, gap, tip, de, da)
    total, cost, arm, m, gap, tip, de, da = best
    return m, {"cost": round(total, 2), "line_cost": round(cost, 2), "arm_cost": round(arm, 1),
               "tip_moved_m": [round(v, 3) for v in (tip - tip0)], "elevation_deg": round(elev0 + de, 1),
               "heading_turn_deg": da, "ground_shift_mm": round(gap * 1000, 1)}


def frame_from(tip, back, verts, height):
    """Shovel frame from its blade tip and the direction back up the shaft; the blade face turned to the
    sky side of the shaft; resting on the ground (height 0) or kept above it."""
    z = -back
    y = b2.UP - z * b2.UP.dot(z)
    y.normalize()
    rot = Matrix((y.cross(z), y, z)).transposed()
    m = Matrix.Translation(tip - z * SHOVEL["length"]) @ rot.to_4x4()
    gap = b1.CONTACT_Z - lowest(verts, m)
    if gap > 0.0 or height == 0.0:
        m = Matrix.Translation((0.0, 0.0, gap)) @ m
    return m, gap


def shield_gap(m_tool, m_shield, tool_verts, shield_verts):
    """Smallest vertex-to-vertex distance between the shovel and the grounded shield (m, armature space)."""
    from mathutils.kdtree import KDTree
    pts = np.array(shield_verts) @ np.array(m_shield.to_3x3()).T + np.array(m_shield.translation)
    tree = KDTree(len(pts))
    for i, v in enumerate(pts):
        tree.insert(v, i)
    tree.balance()
    tool = np.array(tool_verts) @ np.array(m_tool.to_3x3()).T + np.array(m_tool.translation)
    return min(tree.find(v)[2] for v in tool)


def grounded_shield(ctx, spear_seg, verts, shaft_r):
    """Armature-space frame of the shield set down against the planted spear (SHIELD_GROUNDED): face out to
    his right, tipped back so its upper part leans on the shaft `gap_m` off it, centred on the shaft, lower
    rim on the ground. Returns (frame, report)."""
    s = SHIELD_GROUNDED
    lam, turn = math.radians(s["lean_deg"]), math.radians(s["face_back_deg"])
    out = (b2.RIGHT * math.cos(turn) - b2.FRONT * math.sin(turn)).normalized()
    side = b2.UP.cross(out).normalized()
    front = (out * math.cos(lam) + b2.UP * math.sin(lam)).normalized()
    up = (b2.UP * math.cos(lam) - out * math.sin(lam)).normalized()
    butt, tip = spear_seg
    axis = (tip - butt).normalized()
    mw = ctx.rig.matrix_world
    inv = mw.inverted()
    strap_inv = b2.L(b2.STRAP_PROP).inverted()

    def shaft_at(z):
        return butt + axis * ((z - butt.z) / axis.z)

    def place(centre):
        m = inv @ b2.strap_frame(centre, front, up) @ strap_inv
        centre = centre + b2.UP * (b1.CONTACT_Z - lowest(verts, m))          # lower rim on the ground
        m = inv @ b2.strap_frame(centre, front, up) @ strap_inv
        world = np.array(verts) @ np.array((mw @ m).to_3x3()).T + np.array((mw @ m).translation)
        rel = np.array([list(Vector(v) - shaft_at(v[2])) for v in world])
        lateral, outward = rel @ np.array(side), rel @ np.array(out)
        k = int(np.argmin(np.where(np.abs(lateral) < 0.03, outward, np.inf)))   # the back, on the shaft's line
        return centre, m, world, lateral, outward, k

    centre = shaft_at(0.5) + out * 0.3
    for _ in range(4):                          # onto the shaft `gap_m` off it, centred on it
        centre, m, world, lateral, outward, k = place(centre)
        centre = centre + out * (shaft_r + s["gap_m"] - float(outward[k])) - side * float(np.median(lateral))
    centre, m, world, lateral, outward, k = place(centre)
    report = {"lean_deg": s["lean_deg"], "rim_low_mm": round((lowest(verts, m) - b1.GROUND_Z) * 1000, 1),
              "gap_to_shaft_mm": round((float(outward[k]) - shaft_r) * 1000, 1),
              "rests_on_shaft_at_m": round(float(world[k][2]) - b1.GROUND_Z, 3),
              "lower_rim_out_from_shaft_m": round(float(outward.max()), 3)}
    return m, report


def planted_spear(ctx, refs, length):
    """Armature-space frame of the spear planted beside him (SPEAR_PLANTED) and its butt and tip (world)."""
    s = SPEAR_PLANTED
    canon = refs["canonical_ankles"]
    centre = (Vector(canon["l"]) + Vector(canon["r"])) / 2.0
    butt = Vector((centre.x, centre.y, b1.GROUND_Z)) + b2.RIGHT * s["right_m"] - b2.FRONT * s["back_m"]
    butt.z -= s["buried_m"]
    axis = b2.unit_dir(fwd=-math.tan(math.radians(s["lean_back_deg"])),
                       right=math.tan(math.radians(s["lean_out_deg"])), up=1.0)
    m = b2.spear_frame(butt, axis, Quaternion(), 0.0, height=0.0)
    return ctx.rig.matrix_world.inverted() @ m, (butt, butt + axis * length)


# --------------------------------------------------------------------------- main

def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    b2.attach_spear_to_palm(ctx)
    refs = b1.references(ctx)
    p, body_info, sources = body(ctx, refs)

    shovel = make_shovel(ctx)
    lump = make_blob(ctx, "B2_Soil_Lump", SOIL["lump"], 3)
    clods = [make_blob(ctx, f"B2_Soil_Clod_{j}", (0.035 + 0.01 * (j % 3),) * 3, 10 + j) for j in range(SOIL["clods"])]
    verts = local_verts(shovel)
    inv = ctx.rig.matrix_world.inverted()
    spear_obj, shield_obj = ctx.props[b2.SPEAR], ctx.props[b2.SHIELD]
    m_spear, spear_seg = planted_spear(ctx, refs, spear_obj.dimensions.z)
    tools, arms, lifts, shovel_grip = {}, {}, {}, {}
    for k in range(1, PHASES + 1):
        m, lifts[k] = shaft_line(ctx, p[k], INTENT[k], verts, spear_seg)
        lifts[k]["spear_gap_m"] = round(segment_gap(m @ Vector((0, 0, 0)), m @ Vector((0, 0, SHOVEL["length"])),
                                                    *spear_seg), 3)
        pose = p[k]
        pose, rep_r = b2.place_hand_on_shaft(ctx, pose, "r", m @ Matrix.Translation((0, 0, SHOVEL["grip_r"])),
                                             unit(POLE["r"]), pole_weight=POLE_WEIGHT)
        pose, rep_l = b2.place_hand_on_shaft(ctx, pose, "l", m @ Matrix.Translation((0, 0, SHOVEL["grip_l"])),
                                             unit(POLE["l"]), pole_weight=POLE_WEIGHT)
        b1.apply_pose(ctx, pose)
        shovel_grip[k] = {"wrist_bend_deg": round(b2.wrist_bend(ctx, "r"), 2),
                          "knuckle_deg": round(b2.knuckle_angle(ctx, m), 2)}
        p[k], tools[k], arms[k] = pose, inv @ m, {"r": rep_r, "l": rep_l}
    phases = [p[k] for k in range(1, PHASES + 1)]

    # per-phase object frames: shovel, planted spear, grounded shield, soil
    m_shield, grounded = grounded_shield(ctx, spear_seg, local_verts(shield_obj), 0.0165)
    mats = {shovel: [], spear_obj: [], shield_obj: [], lump: []}
    for c in clods:
        mats[c] = []
    visible = {lump: [], **{c: [] for c in clods}}
    for i, pose in enumerate(phases):
        k = i + 1
        mats[shovel].append(tools[k])
        mats[shield_obj].append(m_shield)
        mats[spear_obj].append(m_spear)
        blade = tools[k] @ Matrix.Translation((0.0, SOIL["lump"][1] + 0.01, SHOVEL["length"] - SHOVEL["blade"][1] * 0.45))
        mats[lump].append(blade)
        visible[lump].append(10 <= k <= 14)
        fwd = tools[k].to_3x3().col[2].normalized()
        for j, c in enumerate(clods):
            t = (j + 1) / len(clods)
            spot = blade.translation + fwd * (0.25 + 0.55 * t) + Vector((0.0, 0.0, 0.18 * math.sin(math.pi * t) + 0.05))
            mats[c].append(Matrix.Translation(spot))
            visible[c].append(k == 15)
    extras = b2.PhaseObjects(ctx, mats, visible)

    ppm = b2.game_ppm(ctx, refs["guard_pose"])
    masks = b2.arm_masks(ctx)
    body_objs = [o for o in ctx.skinned if o.name not in (b2.ARMS_MESH, b2.SLEEVE["l"], b2.SLEEVE["r"]) + b2.INSIDE_HEAD]
    arms_obj = next(o for o in ctx.skinned if o.name == b2.ARMS_MESH)
    overlaps, lows = {}, {}
    for i, pose in enumerate(phases):
        b1.apply_pose(ctx, pose)
        extras(i)
        parts = {x.name: n for x in body_objs + [ctx.props[b1.HELMET]] if (n := b2.overlap_count(shovel, x))}
        o = {"shovel_body": sum(parts.values()), "shovel_parts": parts,
             "shovel_hands": sum(b2.overlap_count(shovel, arms_obj, masks[s]) for s in "lr"),
             "props_parts": {f"{prop.name[-6:]}|{x.name}": n for prop in (spear_obj, shield_obj)
                             for x in body_objs + [arms_obj, ctx.props[b1.HELMET]]
                             if (n := b2.overlap_count(prop, x))},
             "props_shovel": b2.overlap_count(spear_obj, shovel) + b2.overlap_count(shield_obj, shovel),
             "spear_shield": b2.overlap_count(spear_obj, shield_obj),
             "soil_shield": sum(b2.overlap_count(x, shield_obj) for x in [lump] + clods if not x.hide_render)}
        overlaps[i + 1] = o
        lows[i + 1] = {"shovel": round((lowest(verts, tools[i + 1]) - b1.GROUND_Z) * 1000, 1)}
    extras.restore()
    spear_low = round((lowest(local_verts(spear_obj), m_spear) - b1.GROUND_Z) * 1000, 1)
    grounded["overlap_pairs_max"] = max(sum(n for key, n in o["props_parts"].items() if key.startswith(shield_obj.name[-6:]))
                                        + o["props_shovel"] + o["spear_shield"] + o["soil_shield"]
                                        for o in overlaps.values())
    grounded["shovel_gap_m_min"] = round(min(shield_gap(tools[k], m_shield, verts, local_verts(shield_obj))
                                             for k in tools), 3)

    moves = {}
    for a, b in TRANSITIONS:
        ja, jb = b1.joints(ctx, p[a]), b1.joints(ctx, p[b])
        moves[f"{a}-{b}"] = round(float(np.linalg.norm(ja - jb, axis=1).max()) * ppm, 1)
    leans = []
    for pose in phases:
        b1.apply_pose(ctx, pose)
        leans.append(round(b1.lean_deg(ctx.rig), 1))
    grip = {"wrist_bend_deg_max": max(g["wrist_bend_deg"] for g in shovel_grip.values()),
            "knuckle_deg_max": max(g["knuckle_deg"] for g in shovel_grip.values()), "per_phase": shovel_grip,
            "held": "the shovel's top grip (right hand)"}
    spear_axis = m_spear.to_3x3().col[2].normalized()
    checks = {**body_info, "grip": grip, "stance_match_mm_phase1": b1.stance_match(ctx, phases[0], refs["canonical_ankles"]),
              "shovel_line": lifts, "arms": arms, "lowest_mm": lows, "overlap_pairs": overlaps,
              "shield_grounded": grounded,
              "spear_planted": {"butt_below_ground_mm": -spear_low,
                                "lean_from_vertical_deg": round(math.degrees(spear_axis.angle(b2.UP)), 1),
                                "butt_m": [round(v, 3) for v in spear_seg[0]], "tip_m": [round(v, 3) for v in spear_seg[1]],
                                "shovel_gap_m_min": min(v["spear_gap_m"] for v in lifts.values())},
              "lean_per_phase": leans, "named_transitions_px": moves,
              "lowest_point_mm": [b1.lowest_mm(ctx, q) for q in phases], "game_px_per_m": round(ppm, 2)}
    meta = {"base": b2.BASE.name, "donor": {"library": DONOR[0], "clip": DONOR[1]}, "keep": KEEP,
            "authored": AUTHORED, "shovel_intent": {str(k): v for k, v in INTENT.items()}, "reach_m": REACH,
            "shovel": SHOVEL,
            "spear_planted": SPEAR_PLANTED, "shield_grounded": SHIELD_GROUNDED, "phase_sources": sources,
            "checks": checks,
            "objects_armature_space_4x4_row_major": {o.name: [[round(v, 6) for row in m for v in row] for m in seq]
                                                     for o, seq in mats.items()},
            "visible": {o.name: flags for o, flags in visible.items()},
            "carrier": "slots 482-601, 15 phases x 8 facings, delay 3, 1-15 loop (fill 15-1), sound at phase 6"}
    b2.save_state(STATE, {"Hoplite_B2_Dig_Phases": (list(range(1, PHASES + 1)), phases)}, meta)
    names = {1: "recover", 11: "lift", 12: "lift", 13: "lift", 14: "load", 15: "fling"}
    labels = [f"{k}  {names.get(k, 'dig in')}" for k in range(1, PHASES + 1)]
    block = b1.render_views(ctx, STATE, phases, labels, views=("3q", "g1", "g3", "g5"),
                            ppm={"g1": ppm, "g3": ppm, "g5": ppm}, hook=extras)
    approved = b2.approved_poses(ctx, b1.GUARD_IDLE, [16])

    def compare_hook(i):                       # the approved pose holds spear and shield, no shovel
        if i == 0:
            extras.restore(hide=[shovel])
        else:
            shovel.hide_render = False
            extras(0)

    compare = b2.render_compare(ctx, STATE, approved, ["guard f16"], [phases[0]], ["B2 1 recover"],
                                ppm, "approved guard idle vs B2 dig phase 1 (upright)", hook=compare_hook)
    extras.restore()
    shovel.hide_render = False
    b1.PPM["mp4"] = 200.0
    movie = b1.render_mp4(ctx, STATE, phases, [(k, 4) for k in range(PHASES)], loops=3, name="b2_dig", hook=extras)
    extras.restore(hide=[shovel])
    left_wrist = max(a["l"]["wrist_bend_deg"] for a in arms.values())
    planted = checks["spear_planted"]
    b1.write_render_manifest(STATE, [block, compare], {
        "title": "Hoplite B2 dig moat, equipped: 15-phase shovel loop (carrier 482-601; fill plays it backwards)",
        "notes": [f"Right hand on the shovel's top grip in the power grip: wrist {grip['wrist_bend_deg_max']:.1f} deg "
                  f"from straight at most (limit 8), knuckle row {grip['knuckle_deg_max']:.1f} deg off the shaft; left "
                  f"hand lower down in the base's fist (wrist {left_wrist:.0f} deg from its rest at most).",
                  "Body: UAL2 Farm_Harvest dig-in and lift, authored load, fling and recover (build_dig.py), upright "
                  "layer from the approved guard idle. Tool-led arms: each phase's shovel line comes from an intent "
                  "(blade tip, shaft elevation) searched for a line both hands reach, clear of the body and the "
                  "planted spear. Blade in the soil at phases 8-10, clear of the ground elsewhere.",
                  f"Spear planted {SPEAR_PLANTED['right_m']:.2f} m to his right, butt {planted['butt_below_ground_mm']:.0f} "
                  f"mm in the ground, leaning {planted['lean_from_vertical_deg']:.0f} deg, point up; the shovel keeps "
                  f"{planted['shovel_gap_m_min'] * 100:.0f} cm off it. Shield set down against it, face out, tipped back "
                  f"{grounded['lean_deg']:.0f} deg, lower rim on the ground, resting on the shaft "
                  f"{grounded['rests_on_shaft_at_m']:.2f} m up ({grounded['gap_to_shaft_mm']:.0f} mm off); the shovel "
                  f"keeps {grounded['shovel_gap_m_min'] * 100:.0f} cm off it; {grounded['overlap_pairs_max']} overlaps. "
                  f"Soil on the blade 10-14, flung in 15.",
                  f"Game views at {ppm:.1f} px/m. Movie: 1-15 at 4 updates each (delay 3), three loops, 40 fps."],
        "movie": movie, "per_row": 15})
    print("## checks", {k: v for k, v in checks.items() if k not in ("arms", "overlap_pairs", "lowest_mm", "feet",
                                                                      "shovel_line", "upright", "grip")})
    print("## grip", grip)
    for k in range(1, PHASES + 1):
        print(f"## phase {k}: line {lifts[k]}; low {lows[k]}; r {arms[k]['r']}; l {arms[k]['l']}; overlaps {overlaps[k]}")


def unit(v):
    fwd, right, up = v
    return Vector((-right, -fwd, up)).normalized()


if __name__ == "__main__":
    main()
