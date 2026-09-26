"""Tunic-skirt helper bones for the uniform-scale shared humanoid (Blender 4.4), version 2.

The Peasant tunic skirt is part of Male_Peasant_Body: a front panel whose two halves are separated by
the front slit (up to the belt), and a back panel; side slits run up to the armpits, so front and back
are separate cloth. The lower rows were lengthened by art/shared_humanoid/tunic_extension.py. The base
skins the skirt to the pelvis, the spine and the thighs.

install() first cuts a centre-back slit from the hem up to the belt, so the skirt is four panels and no
panel spans both thighs: front-left, front-right, back-left, back-right. The cut keeps the rest shape,
the UVs and the shading (custom normals taken from the uncut mesh). It then adds fourteen sections
around the waist, seven per side, each two deforming bones parented to the pelvis (front half: slit
edge, front, front-side, side; back half: side, back, slit edge), stores the base weights of the skirt
and of the mail slit liner (for the fit below) and moves them onto the skirt bones, and adds three
Shrinkwrap safety nets after the Armature modifier (keep off the trousers along the cloth normal; at the
hip crease, to the nearest trousers surface; stay above the ground). The 65 source bones and every
other vertex weight stay as they were.

solve() poses the skirt bones for the rig's current body pose, upper bones then lower bones:
  1. fit: each bone runs through its section's belt, joint and hem points where the base's own skinning
     puts them, twisted like the cloth it carries (weighted least squares), gathered or stretched like
     the base. Near standing (idle, walk) this is the result: the approved wrap.
  2. drape: as the pelvis drops or tilts away from standing (DROP_RANGE, TILT_RANGE), a bone's cloth
     instead rests on its own thigh where that side of the thigh faces up (the tip pulled onto the thigh
     surface) and hangs straight down where it does not (beside a flexed thigh, behind it, off a lying
     body);
  3. push: in the drape, a bone turns away from its thigh (and the rear ones from the buttocks) until
     the cloth it carries clears both thighs and both calves;
  4. relax: in the drape, neighbouring sections of the same panel are pulled together where their tips
     would be more than STRETCH_TOL further apart than at rest; then push and relax once more;
  5. ground: a bone that would reach below the ground turns up (a little), then shortens: the cloth
     piles up where it touches the ground.
Every step is a continuous function of the pose (no history, no search that can jump), so loops close
and repeated runs give identical results. bake() solves every frame of an action, filters the result
over time with a short binomial filter (not for phase lists: filtered=False) and keys the skirt bones.
verify() checks an integration: solves of the reference poses (reference_solves.json, made on this
folder's candidate) and, given an action, its skirt keys against fresh solves.
"""

import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

BODY = "Male_Peasant_Body"
LINER = "Byzantine_Mail_Front_Slit_Liner"
LEGS = "Male_Peasant_Legs"
PREFIX = "skirt_"
VERSION = 2
SKIRT_TOP_Z = 0.935        # rest (armature) z of the belt's lower edge; the skirt hangs below it
SPLIT_TOP = 0.94           # the centre-back cut runs from the hem up to the belt
SPLIT_X = 0.002            # ... along the vertices within 2 mm of x = 0 (the extension rows are 0.6 mm off)
Z_ANCHOR, Z_JOINT, Z_HEM = 0.925, 0.765, 0.598
BLEND_TOP, BLEND_FULL = 0.925, 0.835   # source weights above BLEND_TOP, skirt bones only below BLEND_FULL
JOINT_BLEND = 0.025                    # upper/lower bone blend: +-25 mm around Z_JOINT
GAP_KEEP = 0.008                       # a pushed vertex may come to 8 mm of the thigh (or as close as at rest)
THIGH_SHARE = 0.3                      # trousers vertices with this much thigh weight describe the thigh
CARRY_SHARE = 0.35                     # a segment's collision and ground checks use vertices it carries this much
FIT_SHARE = 0.05                       # ... and its fit every vertex it carries at least this much
PUSH_FROM, FLOOR_FROM = 0.15, 0.30     # ... lying this far along it (fraction of its length)
PUSH_MAX_DEG = 50.0                    # the limbs turn a segment at most this far
PUSH_STEPS, PUSH_GAIN, PUSH_ARM = 8, 1.3, 0.6   # push iterations (see _push)
LIFT_MAX_DEG = 35.0                    # the ground turns a segment at most this far (and never more than
LIFT_OVER_DEG = 12.0                   # this past horizontal), then shortens it: cloth piles up on the
SHRINK_MIN = 0.25                      # ground instead of spreading out; down to this fraction of its length
THIGH_FROM = 0.06                      # the thigh surface is modelled from 60 mm below the hip joint down
LIMBS = ("thigh_l", "thigh_r", "calf_l", "calf_r")   # the push keeps the cloth off all four
SHELL_ORIGIN, SHELL_HEIGHT = (0.0, 0.04, 0.72), 0.26   # buttocks shell: from z 0.72 up to 0.98, rear half
SHELL_SECTIONS = ("sidef", "sideb", "back", "bslit")
GROUND_Z = -0.004
FLOOR_CLEAR = 0.0015                   # cloth rests 1.5 mm above the review ground
# Drape: the fit rules near standing and gives way to the drape as the pelvis drops or tilts.
DROP_RANGE = (0.10, 0.25)              # pelvis drop below its rest height (m)
TILT_RANGE = (20.0, 45.0)              # pelvis tilt from its rest tilt (deg)
SUPPORT_COS = (-0.25, 0.35)            # cloth on the upper side of its thigh rests on it ...
SUPPORT_LEAN = (0.35, 0.75)            # ... once the thigh leans this far from vertical (sine of the angle)
CONFORM_GAP = 0.02                     # resting cloth lies this far off the thigh surface
STRETCH_FIT = (0.3, 1.5)               # the fit may gather a bone's cloth to 30 % or stretch it by 50 %
# Sections: name, centre angle (deg from the front, + toward the unit's left, +X), own thigh, panel.
# Front half: slit edge, front, front-side, side of the front panel (it ends at 101 deg); back half:
# side of the back panel (from 117 deg), back, slit edge (the centre-back cut at 180 deg).
_HALF = (("slit", 7.0, "front"), ("front", 30.0, "front"), ("fside", 60.0, "front"), ("sidef", 94.0, "front"),
         ("sideb", 124.0, "back"), ("back", 150.0, "back"), ("bslit", 173.0, "back"))
SECTIONS = tuple((f"{n}_{s}", a if s == "l" else -a, f"thigh_{s}", f"{p}_{s}") for s in "lr" for n, a, p in _HALF)
STOPS = {"front": tuple((a, n) for n, a, p in _HALF if p == "front"),
         "back": tuple((a, n) for n, a, p in _HALF if p == "back")}
# Neighbouring sections of the same panel: their tips may be at most STRETCH_TOL further apart than at
# rest (see _relax). The slits separate the panels.
NEIGHBOURS = tuple((f"{a}_{s}", f"{b}_{s}") for s in "lr"
                   for a, b in (("slit", "front"), ("front", "fside"), ("fside", "sidef"), ("sideb", "back"),
                                ("back", "bslit")))
STRETCH_TOL = 0.25
RELAX_ITERS = 12
PUSHED_GIVE = 0.15
RELAX_FIT = 10.0                       # where the fit (the base's own shape) rules, the limit is off
SMOOTH_TAPS = (1.0, 2.0, 1.0)          # bake(): binomial filter over frames
SHRINK_OFFSET = 0.003                  # vertex-level safety nets keep the cloth 3 mm off the trousers
PROJECT_LIMIT = 0.04                   # ... correcting at most 40 mm along the cloth normal
COLLIDER = "Skirt_Ground_Collider"
COLLIDE_GROUP, GROUND_GROUP = "skirt_collide", "skirt_ground"
COLLIDE_TOP, COLLIDE_FULL = 0.945, 0.925  # the trousers safety net is at full strength below the belt
CREASE_GROUP, CREASE_LOW, CREASE_FULL = "skirt_crease", 0.72, 0.80   # the hip-crease net: upper skirt
BASE_WEIGHTS = "skirt_base_weights"    # rig property: the base's weights of the skirt and liner (JSON)
BAKE_RECORD = "skirt_bake"             # action property: how bake() keyed it (frames, filter)
TOLERANCE = 1e-4                       # verify(): skirt bone location (m), quaternion component, scale
REFERENCE = Path(__file__).resolve().parent / "reference_solves.json"


def seg_name(section, k):
    return f"{PREFIX}{section}_{k}"


def all_seg_names():
    return [seg_name(s, k) for s, _a, _t, _p in SECTIONS for k in (1, 2)]


# --------------------------------------------------------------------------- mesh selection


def cloth_islands(body):
    """Vertex index lists of the two tunic cloth panels (the two largest islands of the body mesh)."""
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.verts.ensure_lookup_table()
    seen, islands = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, isl = [v], []
        seen.add(v.index)
        while stack:
            a = stack.pop()
            isl.append(a.index)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index)
                    stack.append(b)
        islands.append(isl)
    bm.free()
    islands.sort(key=len, reverse=True)
    front, back = islands[0], islands[1]
    co = np.array([v.co[:] for v in body.data.vertices])
    if co[front, 1].mean() > co[back, 1].mean():      # the unit faces -Y: the front panel has lower y
        front, back = back, front
    return front, back


def skirt_vertices(body, top=SKIRT_TOP_Z):
    """Indices of the skirt: tunic-panel vertices below the belt in the rest pose."""
    front, back = cloth_islands(body)
    co = np.array([v.co[:] for v in body.data.vertices])
    return np.array(sorted(i for i in front + back if co[i, 2] < top), dtype=np.int64)


def vertex_sides(body, idx):
    """'l' or 'r' for each vertex: the side of the faces it belongs to (the two copies of a vertex on a
    cut have the same position but faces on one side each)."""
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.verts.ensure_lookup_table()
    out = []
    for i in idx:
        v = bm.verts[int(i)]
        x = v.co.x
        if abs(x) < SPLIT_X and v.link_faces:
            x = sum(f.calc_center_median().x for f in v.link_faces) / len(v.link_faces)
        out.append("l" if x >= 0.0 else "r")
    bm.free()
    return out


def angle_deg(x, y):
    """Angle around the body from the front (-Y), positive toward the unit's left (+X)."""
    return math.degrees(math.atan2(x, -y))


def smoothstep(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


# --------------------------------------------------------------------------- rest geometry


def _ring(co, z, band=0.03):
    """Centre (x, y) and a radius-by-angle table of the skirt surface near height z."""
    pts = co[np.abs(co[:, 2] - z) < band]
    cx, cy = 0.5 * (pts[:, 0].min() + pts[:, 0].max()), 0.5 * (pts[:, 1].min() + pts[:, 1].max())
    ang = np.degrees(np.arctan2(pts[:, 0] - cx, -(pts[:, 1] - cy)))
    rad = np.hypot(pts[:, 0] - cx, pts[:, 1] - cy)
    return cx, cy, ang, rad


def surface_point(co, theta, z):
    """Rest point on the skirt surface at angle theta (degrees) and height z."""
    cx, cy, ang, rad = _ring(co, z)
    d = np.abs((ang - theta + 180.0) % 360.0 - 180.0)
    near = np.argsort(d)[:4]
    w = 1.0 / (d[near] + 1.0)
    r = float((rad[near] * w).sum() / w.sum())
    t = math.radians(theta)
    return Vector((cx + r * math.sin(t), cy - r * math.cos(t), z))


def _between(a, stops):
    """Weights of the two sections either side of angle a, linear across the whole gap (the lower rows
    have a vertex only every 12-15 deg, so a narrower blend would put a whole fold on one edge)."""
    if a <= stops[0][0]:
        return {stops[0][1]: 1.0}
    if a >= stops[-1][0]:
        return {stops[-1][1]: 1.0}
    for (a0, s0), (a1, s1) in zip(stops, stops[1:]):
        if a0 <= a <= a1:
            t = (a - a0) / (a1 - a0)
            return {s0: 1.0 - t, s1: t}
    raise ValueError(a)


def section_weights(theta, panel, side):
    """{section: weight} for a vertex at angle theta (degrees) on panel 'front' or 'back', side 'l'/'r'.
    A panel's sections never reach across a slit."""
    return {f"{s}_{side}": w for s, w in _between(abs(theta), STOPS[panel]).items()}


def skirt_weights(z, sections):
    """Skirt-bone weights of a vertex at rest height z (fraction of the full skirt share)."""
    low = smoothstep(Z_JOINT + JOINT_BLEND, Z_JOINT - JOINT_BLEND, z)
    out = {}
    for s, w in sections.items():
        if w > 1e-6:
            out[seg_name(s, 1)] = out.get(seg_name(s, 1), 0.0) + w * (1.0 - low)
            out[seg_name(s, 2)] = out.get(seg_name(s, 2), 0.0) + w * low
    return out


def _mix(orig, skirt, f, limit=6):
    w = {k: v * (1.0 - f) for k, v in orig.items()}
    for k, v in skirt.items():
        w[k] = w.get(k, 0.0) + v * f
    w = {k: v for k, v in w.items() if v > 1e-4}
    top = sorted(w.items(), key=lambda kv: -kv[1])[:limit]
    total = sum(v for _k, v in top)
    return {k: v / total for k, v in top}


def _set_weights(obj, idx, weights_by_vertex):
    groups = {g.name: g for g in obj.vertex_groups}
    for name in {n for w in weights_by_vertex for n in w}:
        if name not in groups:
            groups[name] = obj.vertex_groups.new(name=name)
    for i, w in zip(idx, weights_by_vertex):
        for g in obj.data.vertices[int(i)].groups:
            obj.vertex_groups[g.group].remove([int(i)])
        for name, value in w.items():
            groups[name].add([int(i)], value, "REPLACE")


def _orig_weights(obj, i):
    names = {g.index: g.name for g in obj.vertex_groups}
    return {names[g.group]: g.weight for g in obj.data.vertices[i].groups if g.weight > 0.0}


def _world_bvh(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        mw = ev.matrix_world
        verts = [mw @ v.co for v in me.vertices]
        me.calc_loop_triangles()
        tris = [tuple(t.vertices) for t in me.loop_triangles]
    finally:
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, tris, all_triangles=True)


# --------------------------------------------------------------------------- install


def split_back(body, top=SPLIT_TOP):
    """Cut the back panel's centre seam (the vertices on x = 0) from the hem up to rest height `top`.
    Faces and corners keep their order, so the corner normals of the uncut mesh are set back as custom
    normals: the rest shading does not change. Returns a report dict."""
    me = body.data
    _front, back = cloth_islands(body)
    back_set = set(back)
    corner_normals = [tuple(n.vector) for n in me.corner_normals]
    n_faces, n_verts = len(me.polygons), len(me.vertices)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    column = {v.index for v in bm.verts if v.index in back_set and abs(v.co.x) < SPLIT_X and v.co.z < top}
    edges = [e for e in bm.edges if e.verts[0].index in column and e.verts[1].index in column]
    heights = sorted(round(v.co.z, 3) for v in bm.verts if v.index in column)
    bmesh.ops.split_edges(bm, edges=edges)
    bm.to_mesh(me)
    bm.free()
    assert len(me.polygons) == n_faces and len(me.loops) == len(corner_normals)
    me.normals_split_custom_set(corner_normals)
    me.update()
    return {"cut_edges": len(edges), "column_heights": heights, "new_vertices": len(me.vertices) - n_verts}


def install(rig, body=None, liner=None, legs=None, split=True):
    """Cut the centre-back slit (unless split=False), then add the skirt bones and weights to `rig`.
    Everything is built from rest data (mesh coordinates, bone rest matrices), so the rig's pose and
    action are left as they are. Returns a report dict."""
    O = bpy.data.objects
    body = body or O[BODY]
    liner = liner if liner is not None else O.get(LINER)
    legs = legs or O[LEGS]
    if any(b.name.startswith(PREFIX) for b in rig.data.bones):
        raise ValueError("skirt bones are already installed")
    _CACHE.clear()                           # the solver's rest data is read again after an install
    report = {"split": split_back(body) if split else None}
    co = np.array([v.co[:] for v in body.data.vertices])
    front, _back = cloth_islands(body)
    front_set = set(front)
    skirt = skirt_vertices(body)
    sides = vertex_sides(body, skirt)
    liner_idx = np.arange(len(liner.data.vertices)) if liner is not None else np.zeros(0, dtype=np.int64)

    # 1. the base weights, for the fit (solve step 1): of every skirt and liner vertex, and of each
    #    section's belt, joint and hem points (interpolated from the nearest vertices of its own panel)
    rest_pts = {s: [surface_point(co[skirt], theta, z) for z in (Z_ANCHOR, Z_JOINT, Z_HEM)]
                for s, theta, _t, _p in SECTIONS}
    base = {BODY: {str(int(i)): _orig_weights(body, int(i)) for i in skirt}}
    if liner is not None:
        base[LINER] = {str(int(i)): _orig_weights(liner, int(i)) for i in liner_idx}
    panel_of = {int(i): ("front" if int(i) in front_set else "back") + "_" + side for i, side in zip(skirt, sides)}
    chain = {}
    for s, _theta, _thigh, panel in SECTIONS:
        own = np.array([i for i in skirt if panel_of[int(i)] == panel])
        pts = []
        for p in rest_pts[s]:
            d = np.linalg.norm(co[own] - np.array(p), axis=1)
            near = np.argsort(d)[:4]
            w = 1.0 / (d[near] + 0.005)
            w = w / w.sum()
            acc = {}
            for i, wi in zip(own[near], w):
                for b, v in base[BODY][str(int(i))].items():
                    acc[b] = acc.get(b, 0.0) + wi * v
            pts.append(acc)
        chain[s] = pts
    base["_chain"] = chain
    rig[BASE_WEIGHTS] = json.dumps(base, separators=(",", ":"))

    # 2. bones: two per section, on the skirt surface, Z axis outward, X around the waist
    bpy.context.view_layer.objects.active = rig
    mirror = rig.data.use_mirror_x
    rig.data.use_mirror_x = False
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        eb = rig.data.edit_bones
        for s, theta, _thigh, _panel in SECTIONS:
            a, j, h = rest_pts[s]
            t = math.radians(theta)
            outward = Vector((math.sin(t), -math.cos(t), 0.0))
            b1 = eb.new(seg_name(s, 1))
            b1.head, b1.tail = a, j
            b1.align_roll(outward)
            b1.parent = eb["pelvis"]
            # The lower bone is also the pelvis's child (not the upper bone's): solve() places its head at
            # the upper bone's tip, and either bone may shorten on the ground without scaling the other.
            b2 = eb.new(seg_name(s, 2))
            b2.head, b2.tail = j, h
            b2.align_roll(outward)
            b2.parent = eb["pelvis"]
            for b in (b1, b2):
                b.use_deform = True
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")
        rig.data.use_mirror_x = mirror
    for n in all_seg_names():
        pb = rig.pose.bones[n]
        pb.rotation_mode = "QUATERNION"
        pb.bone.use_inherit_rotation = True

    # 3. weights: skirt below the belt and the mail liner move onto the skirt bones
    body_w = []
    for i, side in zip(skirt, sides):
        x, y, z = co[i]
        f = smoothstep(BLEND_TOP, BLEND_FULL, z)
        panel = "front" if int(i) in front_set else "back"
        sk = skirt_weights(z, section_weights(angle_deg(x, y), panel, side))
        body_w.append(_mix(_orig_weights(body, int(i)), sk, f))
    _set_weights(body, skirt, body_w)
    if liner is not None:
        lco = np.array([v.co[:] for v in liner.data.vertices])
        liner_w = []
        for i in liner_idx:
            z = lco[i, 2]
            f = smoothstep(BLEND_TOP, BLEND_FULL, z)
            sk = skirt_weights(z, {"slit_l": 0.5, "slit_r": 0.5})
            liner_w.append(_mix(_orig_weights(liner, int(i)), sk, f))
        _set_weights(liner, liner_idx, liner_w)

    # 4. per segment: its own thigh and the push direction (thigh frame, from the thigh axis to the
    #    segment's rest tip); the thigh surface itself is read from the trousers in _Setup
    bpy.context.view_layer.update()
    report.update({"bones": {}, "skirt_vertices": int(len(skirt)), "liner_vertices": int(len(liner_idx))})
    for s, _theta, thigh, _panel in SECTIONS:
        tb = rig.data.bones[thigh]
        hip, axis = tb.head_local.copy(), (tb.tail_local - tb.head_local).normalized()
        for k in (1, 2):
            bone = rig.data.bones[seg_name(s, k)]
            off = bone.tail_local - hip
            n = (off - axis * off.dot(axis)).normalized()
            bone["skirt_thigh"] = thigh
            bone["skirt_normal_thigh_local"] = list(tb.matrix_local.to_3x3().inverted() @ n)
            report["bones"][bone.name] = {"length_m": round(bone.length, 4), "thigh": thigh}

    # 5. vertex-level safety nets after the Armature modifier: nothing of the skirt stays inside the
    #    trousers or below the ground. Both move only vertices that are inside (or within the offset).
    collider = O.get(COLLIDER)
    if collider is None:
        me = bpy.data.meshes.new(COLLIDER)
        me.from_pydata([(-100, -100, 0), (100, -100, 0), (100, 100, 0), (-100, 100, 0)], [], [(0, 1, 2, 3)])
        collider = O.new(COLLIDER, me)
        bpy.context.scene.collection.objects.link(collider)
        collider.location = (0.0, 0.0, GROUND_Z)
        collider.hide_render = True
        collider.display_type = "WIRE"
        collider["purpose"] = "ground plane for the tunic skirt's Shrinkwrap safety net (skirt_rig.py)"
    for obj, idx in ((body, skirt), (liner, liner_idx)):
        if obj is None or len(idx) == 0:
            continue
        g = obj.vertex_groups.new(name=COLLIDE_GROUP)
        ground = obj.vertex_groups.new(name=GROUND_GROUP)       # nothing is below the ground at rest
        for i in idx:
            w = smoothstep(COLLIDE_TOP, COLLIDE_FULL, obj.data.vertices[int(i)].co.z)
            if w > 0.0:
                g.add([int(i)], w, "REPLACE")
            ground.add([int(i)], 1.0, "REPLACE")
        # trousers: project along the cloth's own normal, both ways, at most PROJECT_LIMIT; a vertex
        # deeper than that is left alone rather than thrown to the far side of a thigh
        m = obj.modifiers.new("Skirt keeps off the legs", "SHRINKWRAP")
        m.target, m.wrap_method, m.wrap_mode = legs, "PROJECT", "OUTSIDE"
        m.use_negative_direction = m.use_positive_direction = True
        m.project_limit, m.cull_face = PROJECT_LIMIT, "OFF"
        m.offset, m.vertex_group = SHRINK_OFFSET, COLLIDE_GROUP
        # at the hip crease a flexed thigh rises into the top of the skirt at a grazing angle, where a
        # projection along the cloth normal misses: there the nearest surface point is right
        crease = obj.vertex_groups.new(name=CREASE_GROUP)
        for i in idx:
            w = smoothstep(CREASE_LOW, CREASE_FULL, obj.data.vertices[int(i)].co.z)
            if w > 0.0:
                crease.add([int(i)], w, "REPLACE")
        m = obj.modifiers.new("Skirt clears the hip crease", "SHRINKWRAP")
        m.target, m.wrap_method, m.wrap_mode = legs, "NEAREST_SURFACEPOINT", "OUTSIDE"
        m.offset, m.vertex_group = SHRINK_OFFSET, CREASE_GROUP
        m = obj.modifiers.new("Skirt rests on the ground", "SHRINKWRAP")
        m.target, m.wrap_method, m.wrap_mode = collider, "NEAREST_SURFACEPOINT", "OUTSIDE"
        m.offset, m.vertex_group = FLOOR_CLEAR, GROUND_GROUP
    rig["skirt_fix_version"] = VERSION
    return report


# --------------------------------------------------------------------------- limb surfaces


class LimbModel:
    """A limb's surface as a radius table around its bone, from the rest trousers mesh.

    Points are expressed in the bone frame: t along the bone (Y), phi around it, rho from the axis.
    R[t, phi] is where a ray cast from outside toward the axis first meets this limb's part of the
    trousers (the outermost surface), so a point is inside the limb where rho < R(t, phi). Rays that
    miss (the open top of the thigh) take the radius of the nearest hit in the same ring."""

    T_BINS, PHI_BINS = 24, 36

    def __init__(self, rest_matrix, length, verts, tris, t_from=THIGH_FROM, back_only=False):
        # Near the hip joint the trousers follow the pelvis as much as the thigh, so the rigid model
        # starts below it; the Shrinkwrap safety net covers the hip.
        self.t0, self.t1 = t_from, length + 0.02
        self.back_only = back_only          # the frame's +Z is the unit's front; only the rear half counts
        tree = BVHTree.FromPolygons([tuple(v) for v in verts], [tuple(t) for t in tris], all_triangles=True)
        rot = rest_matrix.to_3x3()
        R = np.full((self.T_BINS, self.PHI_BINS), np.nan)
        for a in range(self.T_BINS):
            t = self.t0 + (a + 0.5) / self.T_BINS * (self.t1 - self.t0)
            centre = rest_matrix @ Vector((0.0, t, 0.0))
            for b in range(self.PHI_BINS):
                phi = -math.pi + (b + 0.5) / self.PHI_BINS * 2 * math.pi
                out = rot @ Vector((math.cos(phi), 0.0, math.sin(phi)))
                hit = tree.ray_cast(centre + out * 0.4, -out, 0.4)
                if hit[0] is not None:
                    R[a, b] = 0.4 - hit[3]
        for a in range(self.T_BINS):            # fill misses around each ring from the nearest hits
            row = R[a]
            ok = ~np.isnan(row)
            if ok.all() or not ok.any():
                continue
            idx = np.arange(self.PHI_BINS)
            good = idx[ok]
            for b in idx[~ok]:
                d = np.abs((good - b + self.PHI_BINS / 2) % self.PHI_BINS - self.PHI_BINS / 2)
                row[b] = row[good[np.argmin(d)]]
        rows_ok = ~np.isnan(R).all(axis=1)
        for a in range(self.T_BINS):            # whole rings without hits copy the nearest ring
            if not rows_ok[a]:
                near = np.where(rows_ok)[0]
                R[a] = R[near[np.argmin(np.abs(near - a))]]
        self.R = R

    def radius(self, t, phi):
        """R(t, phi) for arrays of t (clamped to the modelled length) and phi."""
        u = (np.clip(t, self.t0, self.t1) - self.t0) / (self.t1 - self.t0) * self.T_BINS - 0.5
        v = (phi + math.pi) / (2 * math.pi) * self.PHI_BINS - 0.5
        a0 = np.clip(np.floor(u).astype(int), 0, self.T_BINS - 1)
        a1 = np.clip(a0 + 1, 0, self.T_BINS - 1)
        fu = np.clip(u - np.floor(u), 0.0, 1.0)
        b0 = np.floor(v).astype(int) % self.PHI_BINS
        b1 = (b0 + 1) % self.PHI_BINS
        fv = v - np.floor(v)
        return ((self.R[a0, b0] * (1 - fv) + self.R[a0, b1] * fv) * (1 - fu)
                + (self.R[a1, b0] * (1 - fv) + self.R[a1, b1] * fv) * fu)

    def clearance(self, pose_matrix, pts):
        """Signed distance outside the limb surface (m) of armature-space points; +inf beyond its ends."""
        m = np.array(pose_matrix.inverted())
        q = pts @ m[:3, :3].T + m[:3, 3]
        t, phi, rho = q[:, 1], np.arctan2(q[:, 2], q[:, 0]), np.hypot(q[:, 0], q[:, 2])
        out = rho - self.radius(t, phi)
        out[(t < self.t0) | (t > self.t1)] = np.inf
        if self.back_only:
            out[q[:, 2] > 0.0] = np.inf
        return out

    def onto(self, pose_matrix, p, gap):
        """Armature-space point p moved along its radius onto the limb surface plus `gap`; and how far
        inside the modelled length p lies (0 outside, 1 more than 40 mm inside)."""
        m = pose_matrix.inverted() @ p
        t, phi = m.y, math.atan2(m.z, m.x)
        r = float(self.radius(np.array([t]), np.array([phi]))[0]) + gap
        inside = smoothstep(self.t0, self.t0 + 0.04, t) * (1.0 - smoothstep(self.t1 - 0.04, self.t1, t))
        return pose_matrix @ Vector((r * math.cos(phi), t, r * math.sin(phi))), inside


# --------------------------------------------------------------------------- solve


class _Setup:
    """Rest data the solver needs, read once per rig."""

    def __init__(self, rig):
        O = bpy.data.objects
        bones = rig.data.bones
        self.pelvis_rest = bones["pelvis"].matrix_local.copy()
        self.pelvis_rest_z = (rig.matrix_world @ bones["pelvis"].head_local).z
        legs = O[LEGS]
        lco = np.array([v.co[:] for v in legs.data.vertices])
        lnames = {g.index: g.name for g in legs.vertex_groups}
        legs.data.calc_loop_triangles()
        ltris = np.array([tuple(t.vertices) for t in legs.data.loop_triangles])
        self.limbs = {}
        for t in LIMBS:
            share = np.array([sum(g.weight for g in v.groups if lnames[g.group] == t) for v in legs.data.vertices])
            own = (share[ltris] >= THIGH_SHARE).sum(axis=1) >= 2
            self.limbs[t] = LimbModel(bones[t].matrix_local, bones[t].length, lco, ltris[own],
                                      t_from=THIGH_FROM if t.startswith("thigh") else 0.0)
        # buttocks shell: the rear of the trousers around the hips, riding with the pelvis (frame: X to
        # the unit's left, Y up, Z to its front; origin below the crotch)
        self.shell_rest = Matrix(((1.0, 0.0, 0.0, 0.0), (0.0, 0.0, -1.0, SHELL_ORIGIN[1]),
                                  (0.0, 1.0, 0.0, SHELL_ORIGIN[2]), (0.0, 0.0, 0.0, 1.0)))
        hip = (lco[ltris][:, :, 2] >= SHELL_ORIGIN[2]).all(axis=1)
        self.shell = LimbModel(self.shell_rest, SHELL_HEIGHT, lco, ltris[hip], t_from=0.0, back_only=True)
        self.rest_gap = {(a, b, k): (bones[seg_name(a, k)].tail_local - bones[seg_name(b, k)].tail_local).length
                         for a, b in NEIGHBOURS for k in (1, 2)}
        # the fit: every vertex a bone carries, its share, and the base's weights of it
        base = json.loads(rig[BASE_WEIGHTS])
        meshes = [m for m in (O[BODY], O.get(LINER)) if m is not None]
        self.fit_bones = sorted({b for m in meshes for w in base.get(m.name, {}).values() for b in w
                                 if b in bones and not b.startswith(PREFIX)})
        self.fit_rest_inv = [np.array(bones[b].matrix_local.inverted()) for b in self.fit_bones]

        def as_row(w):
            row = np.array([w.get(n, 0.0) for n in self.fit_bones])
            return row / row.sum()

        self.segs = []
        for s, _theta, thigh, _panel in SECTIONS:
            chain = []
            points = [as_row(w) for w in base["_chain"][s]]      # belt, joint and hem points
            for k in (1, 2):
                b = bones[seg_name(s, k)]
                d_rest = (b.tail_local - b.head_local).normalized()
                pts, fit_v, fit_c, fit_w = [], [], [], []
                for m in meshes:
                    gi = m.vertex_groups.get(b.name)
                    if gi is None:
                        continue
                    gi = gi.index
                    bw = base.get(m.name, {})
                    for v in m.data.vertices:
                        c = next((g.weight for g in v.groups if g.group == gi), 0.0)
                        if c >= FIT_SHARE and str(v.index) in bw:
                            w = bw[str(v.index)]
                            row = np.array([w.get(n, 0.0) for n in self.fit_bones])
                            if row.sum() > 1e-6:
                                fit_v.append(v.co[:])
                                fit_c.append(c)
                                fit_w.append(row / row.sum())
                        # the vertices this bone carries: mostly its weight, and below its head
                        if c >= CARRY_SHARE and (v.co - b.head_local).dot(d_rest) >= -0.01:
                            pts.append(v.co[:])
                pts = np.array(pts, dtype=np.float64).reshape(-1, 3)
                # turning a segment cannot move the vertices at its head; its parent (or the pelvis)
                # and the Shrinkwrap safety nets place those, so the checks use the outer part only
                along = (pts - np.array(b.head_local)) @ np.array(d_rest) / b.length
                push_pts = pts[along >= PUSH_FROM]
                floor_pts = pts[along >= FLOOR_FROM]
                # a vertex may come as close to a limb as GAP_KEEP, or as it is at rest
                keeps = {t: np.minimum(GAP_KEEP, self.limbs[t].clearance(bones[t].matrix_local, push_pts)) for t in LIMBS}
                shell_keep = None
                if s.rsplit("_", 1)[0] in SHELL_SECTIONS:
                    shell_keep = np.minimum(GAP_KEEP, self.shell.clearance(self.shell_rest, push_pts))
                rest_rot = np.array(b.matrix_local.to_3x3())
                chain.append({
                    "name": b.name, "rest": b.matrix_local.copy(), "head": b.head_local.copy(),
                    "tail": b.tail_local.copy(), "dir": d_rest, "len": b.length,
                    "thigh": b["skirt_thigh"], "n_local": Vector(b["skirt_normal_thigh_local"]),
                    "push_pts": push_pts, "floor_pts": floor_pts,
                    "floor_local": (floor_pts - np.array(b.head_local)) @ rest_rot,   # bone-frame offsets
                    "keeps": keeps, "shell_keep": shell_keep,
                    "fit_v": np.array(fit_v, dtype=np.float64).reshape(-1, 3), "fit_c": np.array(fit_c),
                    "fit_w": np.array(fit_w).reshape(-1, len(self.fit_bones)),
                    "head_w": points[k - 1], "tail_w": points[k]})
            self.segs.append(chain)


_CACHE = {}


def _setup(rig):
    key = (bpy.data.filepath, rig.name, rig.data.name, len(rig.data.bones))
    if key not in _CACHE:
        _CACHE[key] = _Setup(rig)
    return _CACHE[key]


def _swings(a, D):
    """(M, 3, 3) shortest rotations taking the unit vector a onto each unit row of D."""
    a = np.asarray(a, dtype=np.float64)
    v = np.cross(a, D)
    c = D @ a
    vx = np.zeros((len(D), 3, 3))
    vx[:, 0, 1], vx[:, 0, 2], vx[:, 1, 2] = -v[:, 2], v[:, 1], -v[:, 0]
    vx[:, 1, 0], vx[:, 2, 0], vx[:, 2, 1] = v[:, 2], -v[:, 1], v[:, 0]
    return np.eye(3)[None] + vx + (vx @ vx) / np.maximum(1.0 + c, 1e-9)[:, None, None]


def _moved_many(R_follow, d_rig, D, pts, seg, head, stretch=1.0):
    """(M, P, 3): `pts` carried by the segment (lengthened by `stretch` along it) for each candidate
    direction (row of D)."""
    off = pts - np.array(seg["head"])
    if stretch != 1.0:
        axis = np.array(seg["dir"])
        off = off + np.outer(off @ axis, axis) * (stretch - 1.0)
    R = _swings(d_rig, D) @ np.array(R_follow)
    return np.einsum("pj,mij->mpi", off, R) + np.array(head)


class _Pose:
    """What the solver reads from the current body pose (armature space)."""

    def __init__(self, rig, su, ground_z):
        pbs = rig.pose.bones
        W = rig.matrix_world
        W3 = W.to_3x3()
        self.W3z = np.array(W3[2])               # world z of an armature point: p . W3z + Wz
        self.Wz = W[2][3]
        self.floor = ground_z + FLOOR_CLEAR
        self.up = (W3.inverted() @ Vector((0.0, 0.0, 1.0))).normalized()
        self.Mp = pbs["pelvis"].matrix.copy()
        self.pelvis_rest_inv = su.pelvis_rest.inverted()
        self.R_rel = self.Mp.to_3x3() @ su.pelvis_rest.to_3x3().inverted()
        self.shell_M = self.Mp @ su.pelvis_rest.inverted() @ su.shell_rest
        # hanging: the pelvis turned back to its rest tilt (keeps its heading)
        pelvis_up_now = (self.R_rel @ self.up).normalized()
        self.R_tilt = pelvis_up_now.rotation_difference(self.up).to_matrix()
        self.tilt = math.degrees(pelvis_up_now.angle(self.up))
        self.drop = su.pelvis_rest_z - (W @ self.Mp.translation).z
        # how much the fit rules: 1 near standing, 0 once the pelvis has dropped or tilted far
        self.fit = (1.0 - smoothstep(*DROP_RANGE, self.drop)) * (1.0 - smoothstep(*TILT_RANGE, self.tilt))
        self.thighs = {t: pbs[t].matrix.copy() for t in LIMBS}
        # the base's skinning matrices of the bones the skirt was weighted to
        self.skin = [np.array(pbs[b].matrix) @ inv for b, inv in zip(su.fit_bones, su.fit_rest_inv)]


def _skinned(P, w, p):
    """Where the base's skinning (weights w over su.fit_bones) puts the rest point p."""
    out = np.zeros(3)
    for wk, S in zip(w, P.skin):
        if wk > 0.0:
            out += wk * (S[:3, :3] @ p + S[:3, 3])
    return out


def _fit(P, seg):
    """Step 1: where the base's skinning puts the bone: its head and tip are the section's belt, joint
    or hem points as the base moves them; the twist is the rigid motion that best matches the base's
    skinning of the cloth the bone carries (weighted Kabsch). Returns (rotation, head, tip)."""
    head = _skinned(P, seg["head_w"], np.array(seg["head"]))
    tip = _skinned(P, seg["tail_w"], np.array(seg["tail"]))
    V, C, Wt = seg["fit_v"], seg["fit_c"], seg["fit_w"]
    if len(V) >= 3:
        Q = np.zeros_like(V)
        for k, S in enumerate(P.skin):
            Q += Wt[:, k:k + 1] * (V @ S[:3, :3].T + S[:3, 3])
        c = C / C.sum()
        cv, cq = c @ V, c @ Q
        H = ((V - cv) * c[:, None]).T @ (Q - cq)
        u, _s, vt = np.linalg.svd(H)
        R = vt.T @ np.diag([1.0, 1.0, np.sign(np.linalg.det(vt.T @ u.T))]) @ u.T
    else:                                        # nothing to fit: turn with the pelvis
        R = (np.array(P.Mp) @ np.array(P.pelvis_rest_inv))[:3, :3]
    R = Matrix(R.tolist())
    d = Vector(tip - head).normalized()
    R = (R @ seg["dir"]).rotation_difference(d).to_matrix() @ R
    return R, Vector(head), Vector(tip)


def _support(su, P, seg, tip):
    """How much the thigh holds up the cloth whose fitted tip is `tip` (0..1: the tip is on the upper
    side of its thigh, the thigh leans far enough from vertical, the tip is along the modelled thigh),
    and where that cloth would rest on the thigh."""
    Mt = P.thighs[seg["thigh"]]
    a = Mt.col[1].to_3d().normalized()
    # which side of the thigh the section is on: its rest direction from the thigh axis, turned with the
    # thigh (depends on the thigh alone, so it cannot flip with small changes of the fitted cloth)
    r = Mt.to_3x3() @ seg["n_local"]
    r = r - a * a.dot(r)
    u = P.up - a * a.dot(P.up)
    lean = u.length                              # sine of the thigh's angle from vertical
    s = 0.0
    if r.length > 1e-6 and lean > 1e-6:
        s = smoothstep(*SUPPORT_COS, r.normalized().dot(u / lean)) * smoothstep(*SUPPORT_LEAN, lean)
    rest_on, inside = su.limbs[seg["thigh"]].onto(Mt, tip, CONFORM_GAP)
    return s * inside, rest_on


def _drape(P, seg, head, d_fit, s, rest_on):
    """Step 2: away from standing, the cloth rests on its thigh as far as the thigh holds it up (s) and
    hangs straight down otherwise."""
    if P.fit >= 0.999:
        return d_fit
    hang = (P.R_tilt @ P.R_rel @ seg["dir"]).normalized()
    target = rest_on * s + (head + hang * seg["len"]) * (1.0 - s)
    d_phys = (target - head).normalized()
    d = d_fit * P.fit + d_phys * (1.0 - P.fit)
    return d.normalized() if d.length > 1e-6 else d_phys


def _push(su, P, seg, d, d_rig, R_follow, head, stretch=1.0):
    """Step 3: turn the segment toward its thigh's outward normal (from the thigh axis to the segment's
    rest tip, turning with the thigh) until the cloth it carries clears its thigh (and, as the drape
    takes over, the other thigh and both calves; for the rear sections the buttocks) by the allowed gap."""
    Mt = P.thighs[seg["thigh"]]
    pts, shell_keep = seg["push_pts"], seg["shell_keep"]

    def pens(D):
        Q = _moved_many(R_follow, d_rig, D, pts, seg, head, stretch).reshape(-1, 3)
        pen = np.full(len(D), -np.inf)
        for t, keep in seg["keeps"].items():      # its own thigh; the other thigh and the calves once draped
            p = np.maximum((keep[None] - su.limbs[t].clearance(P.thighs[t], Q).reshape(len(D), -1)).max(axis=1), -1.0)
            pen = np.maximum(pen, p if t == seg["thigh"] else p * (1.0 - P.fit))
        if shell_keep is not None:
            shell = (shell_keep[None] - su.shell.clearance(P.shell_M, Q).reshape(len(D), -1)).max(axis=1)
            pen = np.maximum(pen, shell)
        return pen

    if not len(pts):
        return d, 0.0
    n = (Mt.to_3x3() @ seg["n_local"]).normalized()
    side = n - d * n.dot(d)
    side = (side if side.length > 1e-6 else d.orthogonal()).normalized()
    dv, sv = np.array(d), np.array(side)
    # PUSH_STEPS turns, each by the angle that would lift a point PUSH_ARM along the segment by the
    # current depth. Every step is a continuous function of the pose (no search, no thresholds), so
    # the skirt cannot jump between frames; a few mm left over are the safety net's.
    angle, arm = 0.0, PUSH_ARM * seg["len"]
    # the fit is the base's own shape, which keeps off the legs: the push is for the drape
    gain = PUSH_GAIN * (1.0 - P.fit)
    for _ in range(PUSH_STEPS):
        cur = math.cos(angle) * dv + math.sin(angle) * sv
        depth = max(0.0, float(pens(cur[None])[0]))
        angle = min(math.radians(PUSH_MAX_DEG), angle + gain * math.atan2(depth, arm))
    return Vector(math.cos(angle) * dv + math.sin(angle) * sv).normalized(), math.degrees(angle)


def _lift(P, seg, d, d_rig, R_follow, head, stretch=1.0):
    """Step 5a: turn up about the head, keeping the length, until the carried vertices rest on the ground,
    at most LIFT_MAX_DEG, and LIFT_OVER_DEG past horizontal."""
    pts = seg["floor_pts"]

    def lows(D):
        Q = _moved_many(R_follow, d_rig, D, pts, seg, head, stretch)
        return (Q @ P.W3z).min(axis=1) + P.Wz

    if not len(pts) or lows(np.array([tuple(d)]))[0] >= P.floor:
        return d, 0.0
    up = P.up
    h = d - up * d.dot(up)
    h = h + (d_rig - up * d_rig.dot(up)) * 0.1
    h = np.array((h if h.length > 1e-6 else up.orthogonal()).normalized())
    e0 = math.asin(max(-1.0, min(1.0, d.dot(up))))
    e_top = min(e0 + math.radians(LIFT_MAX_DEG), max(e0, 0.0) + math.radians(LIFT_OVER_DEG))
    es = np.linspace(e0, e_top, 40)
    z = lows(np.cos(es)[:, None] * h + np.sin(es)[:, None] * np.array(up))
    ok = np.where(z >= P.floor)[0]
    if len(ok):
        i = ok[0]
        lo, hi = (es[i - 1] if i else e0), es[i]
        for _ in range(12):
            mid = 0.5 * (lo + hi)
            if lows((math.cos(mid) * h + math.sin(mid) * np.array(up))[None])[0] >= P.floor:
                hi = mid
            else:
                lo = mid
        e = hi
    else:
        e = es[int(np.argmax(z))]
    return Vector(math.cos(e) * h + math.sin(e) * np.array(up)).normalized(), math.degrees(e - e0)


def _shrink(P, seg, R_bone, head, start=1.0):
    """Step 5b: shorten a segment (from its length `start`) that still reaches below the ground (the
    cloth piles up)."""
    if not len(seg["floor_pts"]):
        return start
    Rb, off = np.array(R_bone), seg["floor_local"]

    def low_at(s):
        Q = (off * np.array((1.0, s, 1.0))) @ Rb.T + np.array(head)
        return float((Q @ P.W3z).min() + P.Wz)

    if low_at(start) >= P.floor:
        return start
    if low_at(SHRINK_MIN) < P.floor:
        return SHRINK_MIN
    ok_s, bad_s = SHRINK_MIN, start
    for _ in range(14):
        mid = 0.5 * (ok_s + bad_s)
        if low_at(mid) >= P.floor:
            ok_s = mid
        else:
            bad_s = mid
    return ok_s


def _relax(state, level, su, fit=0.0):
    """Keep neighbouring sections together: where two neighbours' tips are further apart than their rest
    spacing (+ STRETCH_TOL), turn them toward each other about their heads (the cloth between them
    cannot stretch). A section its thigh pushed is held (it moves PUSHED_GIVE of its share), so the free
    one is dragged along instead of the pushed one being pulled back into the thigh. Sections of
    different panels are not neighbours. Where the fit rules (`fit` near 1) the limit is lifted: that
    shape is the base's own."""
    for _ in range(RELAX_ITERS):
        moved = False
        for a, b in NEIGHBOURS:
            A, B = state[(a, level)], state[(b, level)]
            ta, tb = A["head"] + A["d"] * A["len"], B["head"] + B["d"] * B["len"]
            gap = (tb - ta).length
            limit = su.rest_gap[(a, b, level)] * (1.0 + STRETCH_TOL + RELAX_FIT * fit)
            if gap <= limit:
                continue
            ga = 1.0 - (1.0 - PUSHED_GIVE) * smoothstep(0.0, 5.0, A["push"])   # smooth in the push angle
            gb = 1.0 - (1.0 - PUSHED_GIVE) * smoothstep(0.0, 5.0, B["push"])
            step = (tb - ta) * ((gap - limit) / gap / (ga + gb))
            A["d"] = (ta + step * ga - A["head"]).normalized()
            B["d"] = (tb - step * gb - B["head"]).normalized()
            moved = True
        if not moved:
            break


def solve(rig, ground_z=GROUND_Z):
    """Pose the skirt bones for the rig's current body pose. Returns per-segment diagnostics."""
    bpy.context.view_layer.update()          # pose matrices of the pose as last set
    su = _setup(rig)
    P = _Pose(rig, su, ground_z)
    diag = {"pelvis_tilt_deg": P.tilt, "pelvis_drop_m": P.drop, "fit_weight": P.fit}
    fits = {seg["name"]: _fit(P, seg) for chain in su.segs for seg in chain}
    state = {}
    for level in (1, 2):
        for (section, _theta, _thigh, _panel), chain in zip(SECTIONS, su.segs):
            seg = chain[level - 1]
            Rf, head_fit, tip_fit = fits[seg["name"]]
            if level == 1:
                head, C = head_fit, Matrix.Identity(3)
            else:
                # the fitted lower bone, turned with the upper bone's correction; it starts at the upper
                # bone's final tip (plus the small fitted gap between the two)
                up_seg = state[(section, 1)]
                C = up_seg["C"]
                head = up_seg["tip"] + C @ (head_fit - up_seg["tip_fit"])
                tip_fit = head + C @ (tip_fit - head_fit)
            R_follow = C @ Rf
            d_rig = (R_follow @ seg["dir"]).normalized()
            # the base gathers the cloth at the hip crease or stretches it a little; the fit keeps that
            # length, the drape the rest length
            stretch = min(max((tip_fit - head).length / seg["len"], STRETCH_FIT[0]), STRETCH_FIT[1])
            stretch = 1.0 + (stretch - 1.0) * P.fit
            s, rest_on = _support(su, P, seg, tip_fit)
            state[(section, level)] = {"seg": seg, "head": head, "d_rig": d_rig, "R_follow": R_follow,
                                       "len": seg["len"] * stretch, "tip_fit": tip_fit, "stretch": stretch,
                                       "support": s, "rest_on": rest_on}
        for section, _theta, _thigh, _panel in SECTIONS:
            S = state[(section, level)]
            S["d"] = _drape(P, S["seg"], S["head"], S["d_rig"], S["support"], S["rest_on"])
            S["d"], S["push"] = _push(su, P, S["seg"], S["d"], S["d_rig"], S["R_follow"], S["head"], S["stretch"])
        _relax(state, level, su, P.fit)
        for section, _theta, _thigh, _panel in SECTIONS:    # a dragged section may have been pulled into a thigh
            S = state[(section, level)]
            S["d"], again = _push(su, P, S["seg"], S["d"], S["d_rig"], S["R_follow"], S["head"], S["stretch"])
            S["push"] = max(S["push"], again)
        _relax(state, level, su, P.fit)                 # the cloth wins over a few mm of thigh (the safety net's job)
        for section, _theta, _thigh, _panel in SECTIONS:
            S = state[(section, level)]
            seg = S["seg"]
            S["d"], S["lift"] = _lift(P, seg, S["d"], S["d_rig"], S["R_follow"], S["head"], S["stretch"])
            swing = S["d_rig"].rotation_difference(S["d"]).to_matrix()
            S["C"] = swing
            S["rot"] = swing @ S["R_follow"]
            S["R_bone"] = S["rot"] @ seg["rest"].to_3x3()
            S["scale"] = _shrink(P, seg, S["R_bone"], S["head"], S["stretch"])
            S["tip"] = S["head"] + S["d"] * (seg["len"] * S["scale"])
    pbs = rig.pose.bones
    for (section, level), S in state.items():
        seg = S["seg"]
        M = Matrix.Translation(S["head"]) @ S["R_bone"].to_4x4() @ Matrix.Diagonal((1.0, S["scale"], 1.0, 1.0))
        loc, quat, sc = ((P.Mp @ (su.pelvis_rest.inverted() @ seg["rest"])).inverted() @ M).decompose()
        pb = pbs[seg["name"]]
        pb.location, pb.rotation_quaternion, pb.scale = loc, quat, sc
        diag[seg["name"]] = {"pushed": S["push"], "lifted": S["lift"], "scale": S["scale"]}
    bpy.context.view_layer.update()
    return diag


def reset(rig):
    """Skirt bones back to rest (the solver never reads them, so this is only for clean evaluation)."""
    for n in all_seg_names():
        pb = rig.pose.bones[n]
        pb.rotation_quaternion, pb.location, pb.scale = (1, 0, 0, 0), (0, 0, 0), (1, 1, 1)


def capture(rig):
    """(n_bones, 10) array of the skirt bones' pose: location, rotation (wxyz), scale."""
    out = np.zeros((len(all_seg_names()), 10))
    for i, n in enumerate(all_seg_names()):
        pb = rig.pose.bones[n]
        out[i] = list(pb.location) + list(pb.rotation_quaternion) + list(pb.scale)
    return out


def apply(rig, arr):
    for i, n in enumerate(all_seg_names()):
        pb = rig.pose.bones[n]
        pb.location, pb.rotation_quaternion, pb.scale = arr[i, :3], arr[i, 3:7], arr[i, 7:]
    bpy.context.view_layer.update()


def smooth(frames, cyclic=False):
    """Filter solved skirt poses over time with SMOOTH_TAPS (a list of capture() arrays, one per frame;
    for a loop the last frame repeats the first and the filter wraps round). Returns a new list."""
    arr = np.array(frames, dtype=np.float64)
    n = len(arr)
    if n < 3 or len(SMOOTH_TAPS) < 2:
        return [a.copy() for a in arr]
    period = n - 1 if cyclic else n
    taps = np.array(SMOOTH_TAPS) / sum(SMOOTH_TAPS)
    half = len(taps) // 2
    out = arr.copy()
    for f in range(n):
        acc = np.zeros_like(arr[0])
        wsum = 0.0
        for k, w in zip(range(-half, half + 1), taps):
            g = f + k
            if cyclic:
                g %= period
            elif not 0 <= g < n:
                continue
            src = arr[g].copy()
            flip = np.sum(src[:, 3:7] * arr[f][:, 3:7], axis=1) < 0.0     # same quaternion hemisphere
            src[flip, 3:7] *= -1.0
            acc += w * src
            wsum += w
        acc /= wsum
        acc[:, 3:7] /= np.linalg.norm(acc[:, 3:7], axis=1, keepdims=True)
        out[f] = acc
    if cyclic:
        out[-1] = out[0]
    for f in range(1, n):                        # keys interpolate the short way between frames
        flip = np.sum(out[f][:, 3:7] * out[f - 1][:, 3:7], axis=1) < 0.0
        out[f][flip, 3:7] *= -1.0
    return list(out)


def is_loop(first, last):
    """A run whose last body pose repeats its first (bone matrices within 1e-2) is filtered as a loop."""
    return float(np.abs(np.asarray(first) - np.asarray(last)).max()) < 1e-2


def bake(rig, action, frames=None, cyclic=None, filtered=True):
    """Key the solved skirt bones (location, rotation, scale) into `action` at every integer frame of
    its range, or at `frames`. A full-frame run is filtered over time with smooth(), a loop (see
    is_loop) with wrap-round unless `cyclic` says otherwise; filtered=False keys each frame's own solve
    (phase lists, whose frames are separate poses). The body keys are left alone; re-running replaces
    the skirt keys. The settings are stored on the action (BAKE_RECORD) for verify(). The action is
    left assigned to the rig."""
    import anim_cookbook as ac  # art/tools must be on sys.path
    scene = bpy.context.scene
    ac.play(rig, action)
    first, last = (int(round(v)) for v in action.frame_range)
    frames = [int(f) for f in (frames if frames is not None else range(first, last + 1))]
    body = [b.name for b in rig.data.bones if not b.name.startswith(PREFIX)]
    solved, bodies = [], []
    for f in frames:
        scene.frame_set(f)
        bodies.append(np.array([list(rig.pose.bones[n].matrix) for n in body]))
        solved.append((solve(rig), capture(rig))[1])
    if cyclic is None:
        cyclic = len(frames) > 2 and is_loop(bodies[0], bodies[-1])
    if filtered:
        solved = smooth(solved, cyclic)
    else:
        for f in range(1, len(solved)):          # keys interpolate the short way between frames
            flip = np.sum(solved[f][:, 3:7] * solved[f - 1][:, 3:7], axis=1) < 0.0
            solved[f][flip, 3:7] *= -1.0
    keys = {}
    for f, arr in zip(frames, solved):
        for i, n in enumerate(all_seg_names()):
            base = f'pose.bones["{n}"]'
            for k in range(3):
                keys.setdefault((base + ".location", k), []).extend((f, arr[i, k]))
                keys.setdefault((base + ".scale", k), []).extend((f, arr[i, 7 + k]))
            for k in range(4):
                keys.setdefault((base + ".rotation_quaternion", k), []).extend((f, arr[i, 3 + k]))
    ac.replace_keys(action, keys, rig.animation_data.action_slot)
    action[BAKE_RECORD] = {"version": VERSION, "frames": frames, "filtered": int(filtered), "cyclic": int(cyclic)}
    return len(frames)


# --------------------------------------------------------------------------- verify


def pose_error(a, b):
    """Largest difference between two capture() arrays: location (m), quaternion component, scale; a
    quaternion and its negative are the same rotation."""
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    dq = np.minimum(np.abs(a[:, 3:7] - b[:, 3:7]).max(axis=1), np.abs(a[:, 3:7] + b[:, 3:7]).max(axis=1))
    return float(max(np.abs(a[:, :3] - b[:, :3]).max(), dq.max(), np.abs(a[:, 7:] - b[:, 7:]).max()))


def _hold(rig):
    """The rig's action, the frame and every pose channel, for verify() to put back."""
    ad = rig.animation_data
    pose = {pb.name: (pb.location.copy(), pb.rotation_quaternion.copy(), pb.rotation_euler.copy(),
                      tuple(pb.rotation_axis_angle), pb.scale.copy()) for pb in rig.pose.bones}
    return (ad.action if ad else None, ad.action_slot if ad else None, bpy.context.scene.frame_current, pose)


def _put_back(rig, held):
    action, slot, frame, pose = held
    ad = rig.animation_data
    if ad is not None:
        ad.action = action
        if action is not None and slot is not None:
            ad.action_slot = slot
    bpy.context.scene.frame_set(frame)
    for name, (loc, quat, euler, axis_angle, scale) in pose.items():
        pb = rig.pose.bones[name]
        pb.location, pb.rotation_quaternion, pb.rotation_euler = loc, quat, euler
        pb.rotation_axis_angle, pb.scale = axis_angle, scale
    bpy.context.view_layer.update()


def _set_rotation(pb, q):
    if pb.rotation_mode == "QUATERNION":
        pb.rotation_quaternion = q
    elif pb.rotation_mode == "AXIS_ANGLE":
        axis, angle = q.to_axis_angle()
        pb.rotation_axis_angle = (angle, *axis)
    else:
        pb.rotation_euler = q.to_euler(pb.rotation_mode)


def verify(rig, action=None, tol=TOLERANCE):
    """Check an integration against this module's solve in one call. Returns a report dict; "ok" is
    True when every error is within `tol`.

    Always: each reference pose (REFERENCE: B2 body poses with the skirt as solved on this folder's
    candidate) is put on `rig` and solved, and the skirt bones must come out the same. That covers the
    install (base, cut, bones, weights), this module's version and the rig's height above the ground.
    With `action`: at every frame bake() keyed, the keys must hold a fresh solve of that frame's body
    pose, filtered as the bake recorded (an action without a record is checked as bake's defaults).
    Errors are pose_error()s. The rig's action, the frame and the pose are put back afterwards."""
    held = _hold(rig)
    out = {"tolerance": tol, "version": VERSION}
    try:
        ref = json.loads(REFERENCE.read_text(encoding="utf-8"))
        if rig.animation_data is not None:
            rig.animation_data.action = None
        worst, where = -1.0, None
        for pose in ref["poses"]:
            for n, row in zip(ref["bones"], pose["body"]):
                pb = rig.pose.bones[n]
                _set_rotation(pb, Quaternion(row[:4]))
                pb.location, pb.scale = row[4:7], (1.0, 1.0, 1.0)
            solve(rig)
            e = pose_error(capture(rig), pose["skirt"])
            if e > worst:
                worst, where = e, pose["name"]
        out.update({"reference_poses": len(ref["poses"]), "reference_max_error": worst, "reference_worst": where})
        ok = worst <= tol
        if action is not None:
            import anim_cookbook as ac  # art/tools must be on sys.path
            scene = bpy.context.scene
            rec = action.get(BAKE_RECORD)
            first, last = (int(round(v)) for v in action.frame_range)
            frames = [int(f) for f in rec["frames"]] if rec is not None else list(range(first, last + 1))
            ac.play(rig, action)
            curves = sum(1 for fc in ac.channelbag(action, rig.animation_data.action_slot).fcurves
                         if fc.data_path.startswith(f'pose.bones["{PREFIX}'))
            body = [b.name for b in rig.data.bones if not b.name.startswith(PREFIX)]
            keyed, fresh, bodies = [], [], []
            for f in frames:
                scene.frame_set(f)
                keyed.append(capture(rig))
                bodies.append(np.array([list(rig.pose.bones[n].matrix) for n in body]))
                solve(rig)
                fresh.append(capture(rig))
            filtered = bool(rec["filtered"]) if rec is not None else True
            cyclic = (bool(rec["cyclic"]) if rec is not None
                      else len(frames) > 2 and is_loop(bodies[0], bodies[-1]))
            if filtered:
                fresh = smooth(fresh, cyclic)
            errors = [pose_error(k, w) for k, w in zip(keyed, fresh)]
            i = int(np.argmax(errors))
            out.update({"action": action.name, "frames": len(frames), "recorded": rec is not None,
                        "filtered": filtered, "cyclic": cyclic, "skirt_curves": curves,
                        "action_max_error": errors[i], "action_worst_frame": frames[i]})
            ok = ok and curves == 10 * len(all_seg_names()) and errors[i] <= tol
        out["ok"] = bool(ok)
    finally:
        _put_back(rig, held)
    return out
