"""Tunic-skirt helper bones for the uniform-scale shared humanoid (Blender 4.4).

The Peasant tunic skirt is part of Male_Peasant_Body: two cloth panels, the front one split by the front
slit and the back one, separated at the sides by slits up to the belt; their lower rows were lengthened
by art/shared_humanoid/tunic_extension.py. It was skinned to the pelvis and both thighs, so a pose that
spreads the thighs stretches it into a sheet between the knees, and it goes through the ground when the
body lies down.

install() adds ten skirt sections around the waist, five per side (front, front-side and side of the
front panel; side and back of the back panel), each two deforming bones parented to the pelvis, and
moves the weights of the skirt below the belt and of the mail slit liner onto them. It also adds two
Shrinkwrap safety nets after the Armature modifier (keep off the trousers; stay above the ground). The
65 source bones and every other vertex weight stay as they were.

solve() poses the skirt bones for the rig's current body pose, upper bones then lower bones:
  1. follow: a section turns with its own thigh's swing only as far as the thigh swings into it;
  2. hang: as the pelvis tilts from standing, the bones turn toward hanging straight down;
  3. push: a bone turns away from its thigh (and the rear ones from the buttocks) until the cloth it
     carries is clear;
  4. relax: neighbouring sections of the same panel are pulled together where the cloth between them
     would stretch more than STRETCH_TOL; then push and relax once more;
  5. ground: a bone that would reach below the ground turns up (a little), then shortens: the cloth
     piles up where it touches the ground.
Every step is a continuous function of the pose (no history, no searches that can jump), so loops close
and repeated runs give identical results. bake() solves every frame of an action, filters the result
over time with a short binomial filter (removes the few remaining fast swings) and keys the skirt bones.
"""

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

BODY = "Male_Peasant_Body"
LINER = "Byzantine_Mail_Front_Slit_Liner"
LEGS = "Male_Peasant_Legs"
PREFIX = "skirt_"
VERSION = 1
SKIRT_TOP_Z = 0.935        # rest (armature) z of the belt's lower edge; the skirt hangs below it
Z_ANCHOR, Z_JOINT, Z_HEM = 0.925, 0.765, 0.598
BLEND_TOP, BLEND_FULL = 0.925, 0.835   # source weights above BLEND_TOP, skirt bones only below BLEND_FULL
JOINT_BLEND = 0.025                    # upper/lower bone blend: +-25 mm around Z_JOINT
GAP_KEEP = 0.008                       # a pushed vertex may come to 8 mm of the thigh (or as close as at rest)
THIGH_SHARE = 0.3                      # trousers vertices with this much thigh weight describe the thigh
CARRY_SHARE = 0.35                     # a segment's collision and ground checks use vertices it carries this much
PUSH_FROM, FLOOR_FROM = 0.15, 0.30     # ... and lying this far along it (fraction of its length)
PUSH_MAX_DEG = 90.0                    # the thigh turns a segment at most this far
PUSH_STEPS, PUSH_GAIN, PUSH_ARM = 8, 1.3, 0.6   # push iterations (see _push)
LIFT_MAX_DEG = 35.0                    # the ground turns a segment at most this far (and never more than
LIFT_OVER_DEG = 12.0                   # this past horizontal), then shortens it: cloth piles up on the
SHRINK_MIN = 0.25                      # ground instead of spreading out; down to this fraction of its length
THIGH_FROM = 0.06                      # the thigh surface is modelled from 60 mm below the hip joint down
SHELL_ORIGIN, SHELL_HEIGHT = (0.0, 0.04, 0.72), 0.26   # buttocks shell: from z 0.72 up to 0.98, rear half
SHELL_SECTIONS = ("back", "sideb", "sidef")
GROUND_Z = -0.004
FLOOR_CLEAR = 0.0015                   # cloth rests 1.5 mm above the review ground
# name, centre angle (degrees from the front, + toward the unit's left, +X), own thigh
SECTIONS = (("front_l", 22.0, "thigh_l"), ("fside_l", 60.0, "thigh_l"), ("sidef_l", 100.0, "thigh_l"),
            ("sideb_l", 125.0, "thigh_l"), ("back_l", 158.0, "thigh_l"),
            ("front_r", -22.0, "thigh_r"), ("fside_r", -60.0, "thigh_r"), ("sidef_r", -100.0, "thigh_r"),
            ("sideb_r", -125.0, "thigh_r"), ("back_r", -158.0, "thigh_r"))
# The tunic is two panels: the front one (split by the front slit) ends at 101 deg, the back one starts at
# 117 deg; the side slits between them run up to the belt, so the panels are separate cloth. sidef ends
# the front panel and sideb starts the back panel.
# Neighbouring sections whose cloth is continuous (the front slit separates front_l and front_r): their
# tips may be at most STRETCH_TOL further apart than at rest (see _relax).
NEIGHBOURS = (("front_l", "fside_l"), ("fside_l", "sidef_l"), ("front_r", "fside_r"), ("fside_r", "sidef_r"),
              ("sideb_l", "back_l"), ("back_l", "back_r"), ("back_r", "sideb_r"))
STRETCH_TOL = 0.25
RELAX_ITERS = 12
PUSHED_GIVE = 0.15
# Directional thigh follow: a section turns with its thigh's swing (relative to the pelvis) by
# w = max(0, cos a) ** FOLLOW_POW, a = angle between the way the thigh swings and the way the section
# faces: the cloth the thigh swings into goes with it (w = 1); cloth it swings past or away from stays
# (w = 0). Walking, the front follows the leading thigh and the back the trailing one; crouching, the
# front lies on the thighs while the sides and back hang (no sheet between the knees).
FOLLOW_POW = 2.0
FRONT_STOPS = ((22.0, "front"), (60.0, "fside"), (100.0, "sidef"))               # front panel, per side
BACK_STOPS = ((125.0, "sideb_l"), (158.0, "back_l"), (202.0, "back_r"), (235.0, "sideb_r"))  # back panel
# Hang weight of the upper and lower bone (1 = hangs straight down whatever the pelvis does). It grows
# with the pelvis tilt from its rest (standing) tilt, so standing states keep the approved shape. The
# upper rear bones stay draped over the buttocks (a low weight), the lower ones hang from there.
GRAVITY = {"front": (0.6, 1.0), "fside": (0.6, 1.0), "sidef": (0.3, 1.0), "sideb": (0.15, 1.0),
           "back": (0.15, 1.0)}
GRAVITY_RAMP_DEG = (6.0, 30.0)
SMOOTH_TAPS = (1.0, 6.0, 15.0, 20.0, 15.0, 6.0, 1.0)  # bake(): binomial filter over frames (residual pops)
SHRINK_OFFSET = 0.003                  # vertex-level safety nets keep the cloth 3 mm off the trousers
PROJECT_LIMIT = 0.04                   # ... correcting at most 40 mm along the cloth normal
COLLIDER = "Skirt_Ground_Collider"
COLLIDE_GROUP, GROUND_GROUP = "skirt_collide", "skirt_ground"
COLLIDE_TOP, COLLIDE_FULL = 0.935, 0.90   # the trousers safety net fades in below the belt


def seg_name(section, k):
    return f"{PREFIX}{section}_{k}"


def all_seg_names():
    return [seg_name(s, k) for s, _a, _t in SECTIONS for k in (1, 2)]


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


def section_weights(theta, front_panel, x):
    """{section: weight} around the waist for a vertex at angle theta (degrees). The front panel's
    two flaps (either side of the front slit) never share a section; the back panel is one piece."""
    if front_panel:
        side = "l" if x >= 0.0 else "r"
        return {f"{s}_{side}": w for s, w in _between(abs(theta), [(a, s) for a, s in FRONT_STOPS]).items()}
    return _between(theta % 360.0, BACK_STOPS)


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


def install(rig, body=None, liner=None, legs=None):
    """Add the skirt bones and weights to `rig` in its rest pose. Returns a report dict."""
    O = bpy.data.objects
    body = body or O[BODY]
    liner = liner if liner is not None else O.get(LINER)
    legs = legs or O[LEGS]
    if any(b.name.startswith(PREFIX) for b in rig.data.bones):
        raise ValueError("skirt bones are already installed")
    if rig.animation_data and rig.animation_data.action:
        rig.animation_data.action = None
    for pb in rig.pose.bones:                # the rest pose is the approved standing pose
        pb.location, pb.rotation_quaternion, pb.scale = (0, 0, 0), (1, 0, 0, 0), (1, 1, 1)
    bpy.context.view_layer.update()
    co = np.array([v.co[:] for v in body.data.vertices])
    front, back = cloth_islands(body)
    front_set = set(front)
    skirt = skirt_vertices(body)

    # 1. bones: two per section, on the skirt surface, Z axis outward, X around the waist
    rest_pts = {}
    for s, theta, _thigh in SECTIONS:
        rest_pts[s] = [surface_point(co[skirt], theta, z) for z in (Z_ANCHOR, Z_JOINT, Z_HEM)]
    bpy.context.view_layer.objects.active = rig
    mirror = rig.data.use_mirror_x
    rig.data.use_mirror_x = False
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        eb = rig.data.edit_bones
        for s, theta, _thigh in SECTIONS:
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

    # 2. weights: skirt below the belt and the mail liner move onto the skirt bones
    body_w = []
    for i in skirt:
        x, y, z = co[i]
        f = smoothstep(BLEND_TOP, BLEND_FULL, z)
        sk = skirt_weights(z, section_weights(angle_deg(x, y), int(i) in front_set, x))
        body_w.append(_mix(_orig_weights(body, int(i)), sk, f))
    _set_weights(body, skirt, body_w)
    liner_idx = []
    if liner is not None:
        lco = np.array([v.co[:] for v in liner.data.vertices])
        liner_idx = np.arange(len(lco))
        liner_w = []
        for i in liner_idx:
            z = lco[i, 2]
            f = smoothstep(BLEND_TOP, BLEND_FULL, z)
            sk = skirt_weights(z, {"front_l": 0.5, "front_r": 0.5})
            liner_w.append(_mix(_orig_weights(liner, int(i)), sk, f))
        _set_weights(liner, liner_idx, liner_w)

    # 3. per segment: its own thigh and the push direction (thigh frame, from the thigh axis to the
    #    segment's rest tip); the thigh surface itself is read from the trousers in _Setup
    bpy.context.view_layer.update()
    report = {"bones": {}, "skirt_vertices": int(len(skirt)), "liner_vertices": int(len(liner_idx))}
    for s, _theta, thigh in SECTIONS:
        tb = rig.data.bones[thigh]
        hip, axis = tb.head_local.copy(), (tb.tail_local - tb.head_local).normalized()
        for k in (1, 2):
            bone = rig.data.bones[seg_name(s, k)]
            off = bone.tail_local - hip
            n = (off - axis * off.dot(axis)).normalized()
            bone["skirt_thigh"] = thigh
            bone["skirt_normal_thigh_local"] = list(tb.matrix_local.to_3x3().inverted() @ n)
            bone["skirt_gravity"] = GRAVITY[s.split("_")[0]][k - 1]
            report["bones"][bone.name] = {"length_m": round(bone.length, 4), "thigh": thigh}

    # 4. vertex-level safety nets after the Armature modifier: nothing of the skirt stays inside the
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

    def clearance(self, pose_matrix, pts):
        """Signed distance outside the limb surface (m) of armature-space points; +inf beyond its ends."""
        m = np.array(pose_matrix.inverted())
        q = pts @ m[:3, :3].T + m[:3, 3]
        t, phi, rho = q[:, 1], np.arctan2(q[:, 2], q[:, 0]), np.hypot(q[:, 0], q[:, 2])
        u = (t - self.t0) / (self.t1 - self.t0) * self.T_BINS - 0.5
        v = (phi + math.pi) / (2 * math.pi) * self.PHI_BINS - 0.5
        a0 = np.clip(np.floor(u).astype(int), 0, self.T_BINS - 1)
        a1 = np.clip(a0 + 1, 0, self.T_BINS - 1)
        fu = np.clip(u - np.floor(u), 0.0, 1.0)
        b0 = np.floor(v).astype(int) % self.PHI_BINS
        b1 = (b0 + 1) % self.PHI_BINS
        fv = v - np.floor(v)
        R = ((self.R[a0, b0] * (1 - fv) + self.R[a0, b1] * fv) * (1 - fu)
             + (self.R[a1, b0] * (1 - fv) + self.R[a1, b1] * fv) * fu)
        out = rho - R
        out[(t < self.t0) | (t > self.t1)] = np.inf
        if self.back_only:
            out[q[:, 2] > 0.0] = np.inf
        return out


# --------------------------------------------------------------------------- solve


class _Setup:
    """Rest data the solver needs, read once per rig."""

    def __init__(self, rig):
        O = bpy.data.objects
        bones = rig.data.bones
        self.pelvis_rest = bones["pelvis"].matrix_local.copy()
        legs = O[LEGS]
        lco = np.array([v.co[:] for v in legs.data.vertices])
        lnames = {g.index: g.name for g in legs.vertex_groups}
        legs.data.calc_loop_triangles()
        ltris = np.array([tuple(t.vertices) for t in legs.data.loop_triangles])
        self.limbs = {}
        for t in ("thigh_l", "thigh_r"):
            share = np.array([sum(g.weight for g in v.groups if lnames[g.group] == t) for v in legs.data.vertices])
            own = (share[ltris] >= THIGH_SHARE).sum(axis=1) >= 2
            self.limbs[t] = LimbModel(bones[t].matrix_local, bones[t].length, lco, ltris[own])
        # buttocks shell: the rear of the trousers around the hips, riding with the pelvis (frame: X to
        # the unit's left, Y up, Z to its front; origin below the crotch)
        self.shell_rest = Matrix(((1.0, 0.0, 0.0, 0.0), (0.0, 0.0, -1.0, SHELL_ORIGIN[1]),
                                  (0.0, 1.0, 0.0, SHELL_ORIGIN[2]), (0.0, 0.0, 0.0, 1.0)))
        hip = (lco[ltris][:, :, 2] >= SHELL_ORIGIN[2]).all(axis=1)
        self.shell = LimbModel(self.shell_rest, SHELL_HEIGHT, lco, ltris[hip], t_from=0.0, back_only=True)
        self.thigh_dir = {t: (bones[t].tail_local - bones[t].head_local).normalized() for t in ("thigh_l", "thigh_r")}
        self.rest_gap = {(a, b, k): (bones[seg_name(a, k)].tail_local - bones[seg_name(b, k)].tail_local).length
                         for a, b in NEIGHBOURS for k in (1, 2)}
        self.segs = []
        meshes = [O[BODY]] + ([O[LINER]] if LINER in O else [])
        for s, _theta, thigh in SECTIONS:
            chain = []
            for k in (1, 2):
                b = bones[seg_name(s, k)]
                d_rest = (b.tail_local - b.head_local).normalized()
                pts = []
                for m in meshes:
                    gi = m.vertex_groups.get(b.name)
                    if gi is None:
                        continue
                    gi = gi.index
                    # the vertices this bone carries: mostly its weight, and below its head
                    pts += [v.co[:] for v in m.data.vertices
                            if any(g.group == gi and g.weight >= CARRY_SHARE for g in v.groups)
                            and (v.co - b.head_local).dot(d_rest) >= -0.01]
                pts = np.array(pts, dtype=np.float64).reshape(-1, 3)
                # turning a segment cannot move the vertices at its head; its parent (or the pelvis)
                # and the Shrinkwrap safety nets place those, so the checks use the outer part only
                along = (pts - np.array(b.head_local)) @ np.array(d_rest) / b.length
                push_pts = pts[along >= PUSH_FROM]
                floor_pts = pts[along >= FLOOR_FROM]
                rest_clear = self.limbs[thigh].clearance(bones[thigh].matrix_local, push_pts)
                shell_keep = None
                if s.split("_")[0] in SHELL_SECTIONS:
                    shell_keep = np.minimum(GAP_KEEP, self.shell.clearance(self.shell_rest, push_pts))
                rest_rot = np.array(b.matrix_local.to_3x3())
                chain.append({
                    "name": b.name, "rest": b.matrix_local.copy(), "head": b.head_local.copy(),
                    "dir": d_rest, "len": b.length,
                    "thigh": b["skirt_thigh"], "n_local": Vector(b["skirt_normal_thigh_local"]),
                    "gravity": float(b["skirt_gravity"]), "push_pts": push_pts, "floor_pts": floor_pts,
                    "floor_local": (floor_pts - np.array(b.head_local)) @ rest_rot,   # bone-frame offsets
                    # a vertex may come as close to its thigh as GAP_KEEP, or as it is at rest
                    "keep": np.minimum(GAP_KEEP, rest_clear), "shell_keep": shell_keep})
            self.segs.append(chain)


_CACHE = {}


def _setup(rig):
    key = (rig.name, rig.data.name, len(rig.data.bones))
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


def _moved_many(R_follow, d_rig, D, pts, head_rest, head):
    """(M, P, 3): `pts` carried by the segment for each candidate direction (row of D)."""
    R = _swings(d_rig, D) @ np.array(R_follow)
    return np.einsum("pj,mij->mpi", pts - np.array(head_rest), R) + np.array(head)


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
        self.R_rel = self.Mp.to_3x3() @ su.pelvis_rest.to_3x3().inverted()
        self.shell_M = self.Mp @ su.pelvis_rest.inverted() @ su.shell_rest
        # gravity: the pelvis turned back to its rest tilt (keeps its heading)
        pelvis_up_now = (self.R_rel @ self.up).normalized()
        self.R_tilt = pelvis_up_now.rotation_difference(self.up).to_matrix()
        self.tilt = math.degrees(pelvis_up_now.angle(self.up))
        self.ramp = smoothstep(GRAVITY_RAMP_DEG[0], GRAVITY_RAMP_DEG[1], self.tilt)
        self.thighs = {t: pbs[t].matrix.copy() for t in ("thigh_l", "thigh_r")}
        # each thigh's swing relative to the pelvis, and the way its axis moved
        self.swing = {}
        for t in ("thigh_l", "thigh_r"):
            a0 = (self.R_rel @ su.thigh_dir[t]).normalized()
            a1 = (self.thighs[t].to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()
            m = a1 - a0
            self.swing[t] = (a0.rotation_difference(a1), m.normalized() if m.length > 1e-6 else None)


def _hang(P, seg, d_rig):
    """Step 2: the followed direction, blended toward hanging as the pelvis tilts."""
    g = (P.R_tilt @ P.R_rel @ seg["dir"]).normalized()
    k_g = seg["gravity"] * P.ramp
    d = d_rig.slerp(g, k_g) if d_rig.dot(g) > -0.999 else g
    return d.normalized()


def _push(su, P, seg, d, d_rig, R_follow, head):
    """Step 3: turn the segment toward its thigh's outward normal (from the thigh axis to the segment's
    rest tip, turning with the thigh) until the cloth it carries clears the thigh (and, for the rear
    sections, the buttocks) by the allowed gap."""
    limb, Mt = su.limbs[seg["thigh"]], P.thighs[seg["thigh"]]
    keep, pts, shell_keep = seg["keep"], seg["push_pts"], seg["shell_keep"]

    def pens(D):
        Q = _moved_many(R_follow, d_rig, D, pts, seg["head"], head).reshape(-1, 3)
        pen = (keep[None] - limb.clearance(Mt, Q).reshape(len(D), -1)).max(axis=1)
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
    for _ in range(PUSH_STEPS):
        cur = math.cos(angle) * dv + math.sin(angle) * sv
        depth = max(0.0, float(pens(cur[None])[0]))
        angle = min(math.radians(PUSH_MAX_DEG), angle + PUSH_GAIN * math.atan2(depth, arm))
    return Vector(math.cos(angle) * dv + math.sin(angle) * sv).normalized(), math.degrees(angle)


def _lift(P, seg, d, d_rig, R_follow, head):
    """Step 5a: turn up about the head, keeping the length, until the carried vertices rest on the ground,
    at most LIFT_MAX_DEG, and LIFT_OVER_DEG past horizontal."""
    pts = seg["floor_pts"]

    def lows(D):
        Q = _moved_many(R_follow, d_rig, D, pts, seg["head"], head)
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


def _shrink(P, seg, R_bone, head):
    """Step 5b: shorten a segment that still reaches below the ground (the cloth piles up)."""
    if not len(seg["floor_pts"]):
        return 1.0
    Rb, off = np.array(R_bone), seg["floor_local"]

    def low_at(s):
        Q = (off * np.array((1.0, s, 1.0))) @ Rb.T + np.array(head)
        return float((Q @ P.W3z).min() + P.Wz)

    if low_at(1.0) >= P.floor:
        return 1.0
    if low_at(SHRINK_MIN) < P.floor:
        return SHRINK_MIN
    ok_s, bad_s = SHRINK_MIN, 1.0
    for _ in range(14):
        mid = 0.5 * (ok_s + bad_s)
        if low_at(mid) >= P.floor:
            ok_s = mid
        else:
            bad_s = mid
    return ok_s


def _relax(state, level, su):
    """Keep neighbouring sections together: where two neighbours' tips are further apart than their rest
    spacing (+ STRETCH_TOL), turn them toward each other about their heads (the cloth between them
    cannot stretch). A section its thigh pushed is held (it moves PUSHED_GIVE of its share), so the free
    one is dragged along instead of the pushed one being pulled back into the thigh. The front slit's two
    flaps are not neighbours."""
    for _ in range(RELAX_ITERS):
        moved = False
        for a, b in NEIGHBOURS:
            A, B = state[(a, level)], state[(b, level)]
            ta, tb = A["head"] + A["d"] * A["len"], B["head"] + B["d"] * B["len"]
            gap = (tb - ta).length
            limit = su.rest_gap[(a, b, level)] * (1.0 + STRETCH_TOL)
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
    su = _setup(rig)
    P = _Pose(rig, su, ground_z)
    diag = {"pelvis_tilt_deg": P.tilt}
    state = {}
    # step 1: directional follow of each section's own thigh
    follow = {}
    for section, theta, thigh in SECTIONS:
        q_sw, m = P.swing[thigh]
        w = 0.0
        if m is not None:
            t = math.radians(theta)
            facing = (P.R_rel @ Vector((math.sin(t), -math.cos(t), 0.0))).normalized()
            w = max(0.0, min(1.0, m.dot(facing))) ** FOLLOW_POW
        follow[section] = Quaternion().slerp(q_sw, w).to_matrix() @ P.R_rel
    for level in (1, 2):
        for (section, _theta, _thigh), chain in zip(SECTIONS, su.segs):
            seg = chain[level - 1]
            if level == 1:
                R_follow = follow[section]
                head = P.Mp @ (su.pelvis_rest.inverted() @ seg["head"])
            else:
                up_seg = state[(section, 1)]
                R_follow, head = up_seg["rot"], up_seg["tip"]
            d_rig = (R_follow @ seg["dir"]).normalized()
            d, push = _push(su, P, seg, _hang(P, seg, d_rig), d_rig, R_follow, head)
            state[(section, level)] = {"seg": seg, "head": head, "d": d, "d_rig": d_rig, "R_follow": R_follow,
                                       "len": seg["len"], "push": push}
        _relax(state, level, su)
        for section, _theta, _thigh in SECTIONS:    # a dragged section may have been pulled into a thigh
            S = state[(section, level)]
            S["d"], again = _push(su, P, S["seg"], S["d"], S["d_rig"], S["R_follow"], S["head"])
            S["push"] = max(S["push"], again)
        _relax(state, level, su)                 # the cloth wins over a few mm of thigh (the safety net's job)
        for section, _theta, _thigh in SECTIONS:
            S = state[(section, level)]
            seg = S["seg"]
            S["d"], S["lift"] = _lift(P, seg, S["d"], S["d_rig"], S["R_follow"], S["head"])
            S["rot"] = S["d_rig"].rotation_difference(S["d"]).to_matrix() @ S["R_follow"]
            S["R_bone"] = S["rot"] @ seg["rest"].to_3x3()
            S["scale"] = _shrink(P, seg, S["R_bone"], S["head"])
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
    if n < 3:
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


def bake(rig, action, frames=None, cyclic=None):
    """Key the solved skirt bones (location, rotation, scale) into `action` at every integer frame of
    its range, or at `frames`, filtered over time with smooth(). A loop (last body pose equal to the
    first) is filtered with wrap-round unless `cyclic` says otherwise. The body keys are left alone;
    re-running replaces the skirt keys."""
    import anim_cookbook as ac  # art/tools must be on sys.path
    scene = bpy.context.scene
    ac.play(rig, action)
    first, last = (int(round(v)) for v in action.frame_range)
    frames = list(frames if frames is not None else range(first, last + 1))
    body = [b.name for b in rig.data.bones if not b.name.startswith(PREFIX)]
    solved, bodies = [], []
    for f in frames:
        scene.frame_set(f)
        bodies.append(np.array([list(rig.pose.bones[n].matrix) for n in body]))
        solved.append((solve(rig), capture(rig))[1])
    if cyclic is None:
        cyclic = len(frames) > 2 and float(np.abs(bodies[0] - bodies[-1]).max()) < 1e-5
    solved = smooth(solved, cyclic)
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
    return len(frames)
