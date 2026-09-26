"""Stage B2 deaths, equipped: the spear and shield leave the hands and fall to the ground.

Carrier (../CARRIER_PIKEMAN.md, "Deaths"): 24 phases x 8 facings, delay 2, phases 1-23 once, then
phase 24 (the corpse) held for 60 entries.
  back        602-793   Death01 backward fall (the author likes it; kept), no blood;
  back_arrow  794-985   the same fall with an arrow in the chest from phase 1 and a blood pool in 24;
  forward     986-1177  down onto the right knee, then face down (as build_death_forward.py), blood in 24.

Body motion: the B1 builders' method (build_death_back.py, build_death_forward.py) on the uniform base,
with the full upright layer (b1.upright_full) fading out as the body folds.
Props: held until their release phase (the native Pikeman drops its pike around phases 6-10). While
held, the spear slides through the fist so its butt stays off the ground as the body sinks. After the
release each prop falls to the ground over a few phases, accelerating (ease-in): the spear tips over
its butt until it lies flat; the shield turns over and lands flat, face up. Every frame is kept above
the ground and clear of the body (prop_overlaps). The props' per-phase transforms (armature space) are
saved with the state, for the assembly.

Run from the repository root, once per kind (back, back_arrow, forward):
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b2_death.py -- back
then:  py -3 art/hoplite/actions/b1_sheet.py death_back b2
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

KINDS = {
    "back": {"slots": "602-793", "motion": "back", "arrow": False, "blood": False},
    "back_arrow": {"slots": "794-985", "motion": "back", "arrow": True, "blood": True},
    "forward": {"slots": "986-1177", "motion": "forward", "arrow": False, "blood": True},
}
KIND_NAME = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "back"
KIND = KINDS[KIND_NAME]
STATE = f"death_{KIND_NAME}"
PHASES, TIME_WEIGHT = 24, 0.3
KEEP = {"core": 1.0, "legs": 1.0, "spine": 0.7, "neck": 0.5, "arm_r": 0.3, "arm_l": 0.3}
BACK = {"donor": ("UAL1", "Death01"), "last": 45, "fade": (14, 28)}
FORWARD = {"kneel": ("UAL1", "Fixing_Kneeling", 21), "prone": ("UAL1", "Swim_Fwd_Loop", 16), "fade": (6, 18),
           "topple": (21, 33), "last": 40}
BUTT_CLEAR = 0.005
# Release: (phase the hand lets go, phases to land, ease exponent: 2 = from rest, lower = thrown). Fall: the
# spear tips toward `spear_dir` (forward, right); the shield lands face up with its top toward `shield_top`
# and its centre moved `shield_move` (forward, right) from where it was let go. Both land clear of where
# the body falls: the shield arm drops as the knees give (the knees would rise into a held shield) and
# the shield slides off to the front-left; the spear falls to the right, away from the backward fall.
RELEASE = {
    "back": {"spear": (6, 5, 2.0), "shield": (2, 5, 1.6), "spear_dir": (0.45, 1.0), "shield_top": (1.0, -0.3),
             "shield_move": (0.05, -0.80), "arm_l_fade": (2, 12)},
    "forward": {"spear": (6, 5, 2.0), "shield": (2, 5, 1.6), "spear_dir": (0.3, 1.0), "shield_top": (1.0, -0.3),
                "shield_move": (0.10, -0.80), "arm_l_fade": (2, 12)},
}
SLIDE_OFF = 0.45          # m: how far out along its face the shield's path first heads, away from the body
# Arrow: the entry point is where a ray from the chest bone, moved (right, up), meets the cuirass going forward;
# the shaft leaves along out_dir (forward, right, up). It is in the right breast, which the shield (on the
# left) does not cover, and clears the spear held at the right side.
ARROW = {"ray_from_chest": (0.08, 0.07), "out_dir": (1.0, 0.25, 0.35), "length": 0.70, "embed": 0.12,
         "radius": 0.007, "vane": (0.13, 0.03)}
BLOOD = {"radius": (0.30, 0.46), "colour": (0.30, 0.015, 0.015, 1.0), "seed": 7}


# --------------------------------------------------------------------------- body motion (B1 method)

def layer_fading(donor, ref, posture, fade, arm_l_fade):
    """The upright layer and carry arms fade out over `fade` (donor frames); the shield arm lets go of the
    carry pose sooner, over `arm_l_fade`, so it drops out of the shield's straps once the shield is let go."""
    out = []
    for t, pose in enumerate(donor):
        post, keep = b1.fade(posture, KEEP, ref, 1.0 - b1.smoothstep(fade[0], fade[1], t))
        post_a, keep_a = b1.fade(posture, KEEP, ref, 1.0 - b1.smoothstep(arm_l_fade[0], arm_l_fade[1], t))
        for n in post:
            if b1.REGION[n] == "arm_l":
                post[n] = post_a[n]
        keep["arm_l"] = keep_a["arm_l"]
        out.append(b1.layer(pose, ref, post, keep))
    return out


def body_back(ctx, refs):
    action, first, _last = ctx.retarget(*BACK["donor"])
    donor = b1.sample(ctx, action, range(first, BACK["last"] + 1))
    ref = donor[0]
    pres, upright = b1.upright_full(ctx, ref, refs["chain_rot"])
    posture = b1.posture_from(ref, pres, refs["arms"])
    layered = layer_fading(donor, ref, posture, BACK["fade"], RELEASE["back"]["arm_l_fade"])
    layered = b1.calibrate(ctx, layered, refs["calibration_dz"])
    locked, lock = b1.lock_feet(ctx, layered, pins=refs["canonical_ankles"])
    grounded, floor = b1.body_floor(ctx, locked)
    info = {"upright": upright, "feet": lock, "floor": floor,
            "source": f"UAL1 Death01 f{first}-f{BACK['last']}, upright layer fading f{BACK['fade'][0]}-f{BACK['fade'][1]}"}
    return grounded, BACK["last"], info


def move_pelvis_world(ctx, pose, delta):
    b1.apply_pose(ctx, pose)
    arm = ctx.rig.matrix_world.inverted().to_3x3() @ Vector(delta)
    local = b1.parent_frame(ctx.rig, "pelvis").to_3x3().inverted() @ arm
    out = dict(pose)
    out["pelvis"] = (pose["pelvis"][0], pose["pelvis"][1] + local)
    return out


def knees_xy(ctx, pose):
    b1.apply_pose(ctx, pose)
    mw = ctx.rig.matrix_world
    return sum(((mw @ ctx.rig.pose.bones[n].head).xy for n in ("calf_l", "calf_r")), Vector((0.0, 0.0))) / 2


def body_forward(ctx, refs):
    kneel_action, _f, _l = ctx.retarget(FORWARD["kneel"][0], FORWARD["kneel"][1])
    donor = b1.sample(ctx, kneel_action, range(0, FORWARD["kneel"][2] + 1))
    prone_action, _f, _l = ctx.retarget(FORWARD["prone"][0], FORWARD["prone"][1])
    prone = b1.sample(ctx, prone_action, [FORWARD["prone"][2]])[0]
    ref = donor[0]
    pres, upright = b1.upright_full(ctx, ref, refs["chain_rot"])
    posture = b1.posture_from(ref, pres, refs["arms"])
    kneel = layer_fading(donor, ref, posture, FORWARD["fade"], RELEASE["forward"]["arm_l_fade"])
    kneel = b1.calibrate(ctx, kneel, refs["calibration_dz"])
    kneel, lock = b1.lock_feet(ctx, kneel, pins=refs["canonical_ankles"])
    last = kneel[-1]
    shift = knees_xy(ctx, last) - knees_xy(ctx, prone)
    prone = move_pelvis_world(ctx, prone, (shift.x, shift.y, 0.0))
    lift = b1.CONTACT_Z - (b1.lowest_mm(ctx, prone) / 1000.0 + b1.GROUND_Z)
    prone = move_pelvis_world(ctx, prone, (0.0, 0.0, lift))
    feet = {}
    for key, pose in (("kneel", last), ("prone", prone)):
        b1.apply_pose(ctx, pose)
        mw = ctx.rig.matrix_world
        feet[key] = {s: (mw @ ctx.rig.pose.bones[f"foot_{s}"].head, ctx.rig.pose.bones[f"foot_{s}"].matrix.to_quaternion())
                     for s in "lr"}
    seq = list(kneel)
    topple = FORWARD["topple"]
    for t in range(topple[0] + 1, FORWARD["last"] + 1):
        s = min(1.0, (t - topple[0]) / (topple[1] - topple[0])) ** 2
        pose = {n: (last[n][0].slerp(prone[n][0], s), last[n][1].lerp(prone[n][1], s)) for n in last}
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
            "source": f"UAL1 Fixing_Kneeling f0-f{FORWARD['kneel'][2]}, ease-in topple f{topple[0]}-f{topple[1]} to "
                      f"UAL1 Swim_Fwd_Loop f{FORWARD['prone'][2]} face down"}
    return grounded, FORWARD["last"], info


# --------------------------------------------------------------------------- props

def unit_xy(fwd, right):
    return Vector((-right, -fwd, 0.0)).normalized()


def local_verts(obj):
    co = np.empty(len(obj.data.vertices) * 3)
    obj.data.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def lowest(verts, m):
    r = np.array(m.to_3x3())
    return float((verts @ r.T)[:, 2].min() + m.translation.z)


def settle(verts, m, exact=False):
    """Lift `m` (armature space) so the mesh stays on or above the ground; `exact` also lowers it onto it."""
    gap = b1.CONTACT_Z - lowest(verts, m)
    if gap > 0.0 or exact:
        m = Matrix.Translation((0.0, 0.0, gap)) @ m
    return m


def held_frames(ctx, phases, verts):
    """Armature-space spear and shield matrices while held; the spear slides through the fist (along its
    own axis) so its butt stays BUTT_CLEAR above the ground."""
    inv = ctx.rig.matrix_world.inverted()
    spear, shield = ctx.props[b2.SPEAR], ctx.props[b2.SHIELD]
    out = []
    for pose in phases:
        b1.apply_pose(ctx, pose)
        m_sp = inv @ spear.matrix_world
        axis = m_sp.to_3x3() @ Vector((0.0, 0.0, 1.0))
        short = b1.CONTACT_Z + BUTT_CLEAR - m_sp.translation.z
        slide = short / axis.z if short > 0.0 and axis.z > 0.2 else 0.0
        m_sp = m_sp @ Matrix.Translation((0.0, 0.0, slide))
        m_sh = inv @ shield.matrix_world
        out.append({"spear": m_sp, "shield": m_sh, "slide": slide,
                    "spear_low": lowest(verts["spear"], m_sp), "shield_low": lowest(verts["shield"], m_sh)})
    return out


def spear_drop(m_release, direction, n, ease, verts):
    """The spear tips over its butt from m_release until it lies along `direction`, over n phases (ease-in)."""
    rot_r = m_release.to_quaternion()
    axis = rot_r @ Vector((0.0, 0.0, 1.0))
    rot_l = axis.rotation_difference(direction) @ rot_r
    butt_r = m_release.translation.copy()
    butt_l = Vector((butt_r.x, butt_r.y, b1.GROUND_Z))
    frames = []
    for k in range(1, n + 1):
        s = (k / n) ** ease
        m = Matrix.Translation(butt_r.lerp(butt_l, s)) @ rot_r.slerp(rot_l, s).to_matrix().to_4x4()
        frames.append(settle(verts, m, exact=(k == n)))
    return frames


def shield_drop(m_release, top_dir, move, n, ease, verts):
    """The shield leaves the arm and lands flat, face up, its top toward top_dir, its centre moved by `move`
    on the ground, over n phases. It first moves away from the body (out along its face, the way it slides
    off the forearm), falls with gravity (height eases in) and turns over late, once it is clear."""
    strap_r = m_release @ b2.L(b2.STRAP_PROP)
    centre = strap_r.translation + move
    landing_strap = b2.strap_frame(centre, Vector((0.0, 0.0, 1.0)), top_dir)
    m_land = settle(verts, landing_strap @ b2.L(b2.STRAP_PROP).inverted(), exact=True)
    rot_r, rot_l = m_release.to_quaternion(), m_land.to_quaternion()
    face = strap_r.to_3x3().col[1]
    away = Vector((face.x, face.y, 0.0)).normalized()
    p0, p2 = m_release.translation, m_land.translation
    p1 = p0 + away * SLIDE_OFF
    frames = []
    for k in range(1, n + 1):
        u = k / n
        s_xy = 1.0 - (1.0 - u) ** 2                       # moving away from the body at once
        xy = p0 * (1 - s_xy) ** 2 + p1 * (2 * (1 - s_xy) * s_xy) + p2 * s_xy * s_xy
        z = p0.z + (p2.z - p0.z) * u ** ease               # falling
        m = Matrix.Translation((xy.x, xy.y, z)) @ rot_r.slerp(rot_l, u ** 2.5).to_matrix().to_4x4()
        frames.append(settle(verts, m, exact=(k == n)))
    return frames


def prop_schedule(ctx, phases, held, rel, verts):
    """Per phase {prop: armature-space matrix}: held before the release phase, then falling, then lying."""
    spear_at, spear_n, spear_ease = rel["spear"]
    shield_at, shield_n, shield_ease = rel["shield"]
    spear_fall = spear_drop(held[spear_at - 1]["spear"], unit_xy(*rel["spear_dir"]), spear_n, spear_ease,
                            verts["spear"])
    fwd, right = rel["shield_move"]
    shield_fall = shield_drop(held[shield_at - 1]["shield"], unit_xy(*rel["shield_top"]), Vector((-right, -fwd, 0.0)),
                              shield_n, shield_ease, verts["shield"])
    out = []
    for i in range(len(phases)):
        entry = {}
        for name, at, fall in (("spear", spear_at, spear_fall), ("shield", shield_at, shield_fall)):
            k = i + 1 - at
            entry[name] = held[i][name] if k <= 0 else fall[min(k, len(fall)) - 1]
        out.append(entry)
    return out


class Extras:
    """Per-phase prop transforms and visibility for the renders (b1.render_views hook)."""

    def __init__(self, ctx, schedule, visible):
        self.ctx, self.schedule, self.visible = ctx, schedule, visible
        self.objs = {"spear": ctx.props[b2.SPEAR], "shield": ctx.props[b2.SHIELD]}
        self.basis = {n: o.matrix_basis.copy() for n, o in self.objs.items()}

    def __call__(self, i):
        mw = self.ctx.rig.matrix_world
        for name, m in self.schedule[i].items():
            self.objs[name].matrix_world = mw @ m
        for obj, flags in self.visible.items():
            obj.hide_render = not flags[i]
        bpy.context.view_layer.update()

    def restore(self):
        """Props back in the hands; per-phase extras (the blood pool) hidden."""
        for name, obj in self.objs.items():
            obj.matrix_basis = self.basis[name]
        for obj in self.visible:
            obj.hide_render = True
        bpy.context.view_layer.update()


# --------------------------------------------------------------------------- arrow and blood

def material(name, colour):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = colour               # Workbench TEXTURE mode shows this for untextured materials
    return mat


def make_arrow(ctx, pose):
    """An arrow stuck in the chest, bone-parented to spine_03: the tip `embed` m inside the cuirass, the
    shaft coming out forward, up and to the left (it came from the front-left, from above)."""
    b1.apply_pose(ctx, pose)
    mw = ctx.rig.matrix_world
    chest = mw @ ctx.rig.pose.bones["spine_03"].head
    right, up = ARROW["ray_from_chest"]
    inside = chest + Vector((-right, 0.0, up))
    cuirass = next(o for o in ctx.skinned if o.name == "Byzantine_Quilted_Cuirass")
    co, tris = b1.ac.world_mesh(cuirass)
    tree = BVHTree.FromPolygons(co.tolist(), tris.tolist(), all_triangles=True)
    hit, _normal, _index, _dist = tree.ray_cast(inside, Vector((0.0, -1.0, 0.0)))
    assert hit is not None, "no cuirass surface in front of the chest"
    out = Vector((-ARROW["out_dir"][1], -ARROW["out_dir"][0], ARROW["out_dir"][2])).normalized()
    tip = hit - out * ARROW["embed"]
    bm = bmesh.new()
    r, length = ARROW["radius"], ARROW["length"]
    ring = 6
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
        z0, z1 = length - 0.02 - vane_len, length - 0.02
        quad = [bm.verts.new(d * r + Vector((0, 0, z0))), bm.verts.new(d * r + Vector((0, 0, z1))),
                bm.verts.new(d * (r + vane_h) + Vector((0, 0, z1 - 0.02))),
                bm.verts.new(d * (r + vane_h) + Vector((0, 0, z0 + 0.03)))]
        bm.faces.new(quad)
    mesh = bpy.data.meshes.new("B2_Arrow")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material("B2_Arrow_Shaft", (0.52, 0.38, 0.22, 1.0)))
    mesh.materials.append(material("B2_Arrow_Fletching", (0.86, 0.85, 0.80, 1.0)))
    for f in mesh.polygons:
        f.material_index = 0 if f.index < shaft_faces else 1
    obj = bpy.data.objects.new("B2_Arrow", mesh)
    ctx.scene.collection.objects.link(obj)
    obj.parent = ctx.rig
    obj.parent_type = "BONE"
    obj.parent_bone = "spine_03"
    bpy.context.view_layer.update()
    obj.matrix_world = Matrix.Translation(tip) @ Vector((0.0, 0.0, 1.0)).rotation_difference(out).to_matrix().to_4x4()
    bpy.context.view_layer.update()
    ctx.meshes.append(obj)
    return obj, {"entry_point_m": [round(v, 3) for v in hit], "out_dir": [round(v, 3) for v in out],
                 "visible_length_m": round(length - ARROW["embed"], 3)}


def make_blood(ctx, pose, centre_bone):
    """A flat, irregular blood pool on the ground under `centre_bone` of the corpse pose (rig child)."""
    b1.apply_pose(ctx, pose)
    inv = ctx.rig.matrix_world.inverted()
    c = inv @ (ctx.rig.matrix_world @ ctx.rig.pose.bones[centre_bone].head)
    rng = np.random.default_rng(BLOOD["seed"])
    n = 28
    lo, hi = BLOOD["radius"]
    radii = lo + (hi - lo) * (0.5 + 0.5 * np.sin(np.linspace(0, 2 * np.pi, n, endpoint=False) * 3 + 0.7))
    radii = radii * (0.85 + 0.3 * rng.random(n))
    radii = np.convolve(np.concatenate([radii[-2:], radii, radii[:2]]), np.ones(5) / 5, mode="valid")
    bm = bmesh.new()
    ring = [bm.verts.new((c.x + radii[j] * math.cos(2 * math.pi * j / n), c.y + radii[j] * math.sin(2 * math.pi * j / n),
                          b1.GROUND_Z + 0.0015)) for j in range(n)]
    bm.faces.new(ring)
    mesh = bpy.data.meshes.new("B2_Blood")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material("B2_Blood", BLOOD["colour"]))
    obj = bpy.data.objects.new("B2_Blood", mesh)
    ctx.scene.collection.objects.link(obj)
    obj.parent = ctx.rig                      # turns with the turntable like the body
    obj.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    ctx.meshes.append(obj)
    return obj, {"centre_m": [round(c.x, 3), round(c.y, 3)], "radius_m": [round(float(radii.min()), 3),
                                                                            round(float(radii.max()), 3)]}


# --------------------------------------------------------------------------- main

def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    moved = b2.attach_spear_to_palm(ctx)
    refs = b1.references(ctx)
    grounded, last, body = (body_back if KIND["motion"] == "back" else body_forward)(ctx, refs)
    picks, travel = b1.pick_by_motion(ctx, grounded, PHASES, start=0, end=last, time_weight=TIME_WEIGHT)
    phases = [b1.interp(grounded, t) for t in picks]

    verts = {"spear": local_verts(ctx.props[b2.SPEAR]), "shield": local_verts(ctx.props[b2.SHIELD])}
    held = held_frames(ctx, phases, verts)
    rel = dict(RELEASE[KIND["motion"]])
    # a prop that would touch the ground while held is let go one phase earlier
    for name in ("spear", "shield"):
        at, n, ease = rel[name]
        touch = next((i + 1 for i, h in enumerate(held) if h[f"{name}_low"] < b1.CONTACT_Z + 0.004), None)
        if touch is not None and touch <= at:
            rel[name] = (max(2, touch - 1), n, ease)
    schedule = prop_schedule(ctx, phases, held, rel, verts)

    visible, extras_info = {}, {}
    if KIND["arrow"]:
        arrow, extras_info["arrow"] = make_arrow(ctx, phases[0])
    if KIND["blood"]:
        blood, extras_info["blood"] = make_blood(ctx, phases[-1], "spine_02")
        visible[blood] = [i == PHASES - 1 for i in range(PHASES)]
    extras = Extras(ctx, schedule, visible)

    ppm = b2.game_ppm(ctx, refs["guard_pose"])
    masks = b2.arm_masks(ctx)
    overlaps, lows = {}, {}
    for i, pose in enumerate(phases):
        b1.apply_pose(ctx, pose)
        extras(i)
        overlaps[i + 1] = prop_overlaps_now(ctx, masks)
        lows[i + 1] = {n: round((lowest(verts[n], schedule[i][n]) - b1.GROUND_Z) * 1000, 1) for n in ("spear", "shield")}
    extras.restore()
    checks = {"spear_moved_to_palm_mm": moved, **{k: v for k, v in body.items() if k != "source"},
              "stance_match_mm_phase1": b1.stance_match(ctx, phases[0], refs["canonical_ankles"]),
              "release_phase": {"spear": rel["spear"][0], "shield": rel["shield"][0]},
              "land_phase": {"spear": rel["spear"][0] + rel["spear"][1], "shield": rel["shield"][0] + rel["shield"][1]},
              "spear_slide_in_fist_mm": [round(h["slide"] * 1000, 1) for h in held[:rel["spear"][0]]],
              "prop_lowest_mm": lows, "overlap_pairs": overlaps,
              "lowest_point_mm_per_phase": [b1.lowest_mm(ctx, p) for p in phases],
              "max_step_deg": b1.max_step_deg(phases), "motion_m": round(travel, 3), "game_px_per_m": round(ppm, 2),
              **extras_info}
    props_saved = {n: [[round(v, 6) for row in schedule[i][n] for v in row] for i in range(PHASES)]
                   for n in ("spear", "shield")}
    meta = {"base": b2.BASE.name, "kind": KIND_NAME, "source": body["source"], "keep": KEEP,
            "phase_source_frames": [round(t, 2) for t in picks], "time_weight": TIME_WEIGHT,
            "release": {k: list(v) if isinstance(v, tuple) else v for k, v in rel.items()}, "arrow": ARROW if KIND["arrow"] else None,
            "blood": BLOOD if KIND["blood"] else None, "checks": checks,
            "props_armature_space_4x4_row_major": props_saved,
            "carrier": f"slots {KIND['slots']}, 24 phases x 8 facings, delay 2, 1-23 once, 24 held 60 entries"}
    name = "".join(p.capitalize() for p in KIND_NAME.split("_"))
    b2.save_state(STATE, {f"Hoplite_B2_Death_{name}_Phases": (list(range(1, PHASES + 1)), phases)}, meta)

    labels = [f"{i + 1}  f{t:.1f}" for i, t in enumerate(picks)]
    block = b1.render_views(ctx, STATE, phases, labels, ppm={"g1": ppm, "g3": ppm}, hook=extras)
    extras.restore()
    approved = b2.approved_poses(ctx, b1.GUARD_IDLE, [16])

    def compare_hook(i):                      # the arrow belongs to the B2 pose only
        if KIND["arrow"]:
            arrow.hide_render = i == 0
            bpy.context.view_layer.update()

    compare = b2.render_compare(ctx, STATE, approved, ["guard f16"], [phases[0]], ["B2 phase 1"], ppm,
                                "approved guard idle vs B2 death phase 1 (start of the fall)", hook=compare_hook)
    if KIND["arrow"]:
        arrow.hide_render = False
    b1.PPM["mp4"] = 200.0
    movie = b1.render_mp4(ctx, STATE, phases, [(i, 3) for i in range(PHASES - 1)] + [(PHASES - 1, 180)], loops=2,
                          name=f"b2_{STATE}", hook=extras)
    extras.restore()
    title = {"back": "backward fall, no blood", "back_arrow": "backward fall with an arrow, blood pool in 24",
             "forward": "forward fall, blood pool in 24"}[KIND_NAME]
    b1.write_render_manifest(STATE, [block, compare], {
        "title": f"Hoplite B2 death, {title}: 24 phases (carrier {KIND['slots']})",
        "notes": [f"Body: {body['source']}; phases by motion with {TIME_WEIGHT:.0%} time; phase 24 is the corpse, held "
                  f"60 entries.",
                  f"Spear let go at phase {rel['spear'][0]}, tips over its butt and lies flat by phase "
                  f"{rel['spear'][0] + rel['spear'][1]}; shield let go at phase {rel['shield'][0]}, lands flat face up by "
                  f"phase {rel['shield'][0] + rel['shield'][1]}. While held, the spear slides through the fist up to "
                  f"{max(checks['spear_slide_in_fist_mm'])} mm so its butt stays off the ground.",
                  (f"Arrow in the chest from phase 1 ({extras_info['arrow']['visible_length_m']} m showing). "
                   if KIND["arrow"] else "") + ("Blood pool in phase 24 only. " if KIND["blood"] else "No blood. ")
                  + f"Game views at {ppm:.1f} px/m. Movie: phases 1-23 at 3 updates each, the corpse for 180 updates, "
                    f"twice, 40 fps."],
        "movie": movie, "per_row": 12})
    print("## checks", {k: v for k, v in checks.items() if k not in ("overlap_pairs", "prop_lowest_mm", "feet", "floor")})
    print("## floor", body["floor"])
    for i in range(1, PHASES + 1):
        print(f"## phase {i}: lowest {lows[i]}; overlaps {overlaps[i]}")


def prop_overlaps_now(ctx, masks):
    """b2.prop_overlaps without re-posing (the props are already where this phase puts them)."""
    spear, shield = ctx.props[b2.SPEAR], ctx.props[b2.SHIELD]
    arms = next(o for o in ctx.skinned if o.name == b2.ARMS_MESH)
    body = [o for o in ctx.skinned if o.name not in (b2.ARMS_MESH, b2.SLEEVE["l"], b2.SLEEVE["r"]) + b2.INSIDE_HEAD]
    body.append(ctx.props[b1.HELMET])
    sleeves = {s: next(o for o in ctx.skinned if o.name == b2.SLEEVE[s]) for s in "lr"}
    out, parts = {}, {}
    for prop, tag in ((spear, "spear"), (shield, "shield")):
        n = 0
        for o in body:
            c = b2.overlap_count(prop, o)
            if c:
                parts[f"{tag}|{o.name}"] = c
            n += c
        for s in "lr":
            out[f"{tag}_arm_{s}"] = b2.overlap_count(prop, arms, masks[s]) + b2.overlap_count(prop, sleeves[s])
        out[f"{tag}_body"] = n
    out["spear_shield"] = b2.overlap_count(spear, shield)
    arrow = bpy.data.objects.get("B2_Arrow")
    if arrow is not None:
        out["arrow_props"] = b2.overlap_count(arrow, spear) + b2.overlap_count(arrow, shield)
    out["parts"] = parts
    return out


if __name__ == "__main__":
    main()
