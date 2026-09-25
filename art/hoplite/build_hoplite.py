"""Build the Byzantine Hoplite model from nothing and save art/hoplite/hoplite.blend.

Every vertex is generated here. Run headless:
  blender --background -t 2 --factory-startup --python art/hoplite/build_hoplite.py

Conventions: metres, Z up, feet on the ground at the origin, character faces -Y.
The character's LEFT is +X (shield side), RIGHT is -X (spear side).
"""
import bpy
import bmesh
import json
import math
import os
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_BLEND = os.path.join(HERE, "hoplite.blend")
OUT_STATS = os.path.join(HERE, "stats.json")

V = Vector
TAU = 2.0 * math.pi
# Heads read small at sprite size; enlarge head + helmet slightly about the chin (native units are
# similarly a little head-heavy).
HEAD_SCALE = 1.07
HEAD_PIVOT = V((0.0, -0.01, 1.53))


# --------------------------------------------------------------------------- materials

PALETTE = {
    # name: (base colour sRGB-ish, roughness, metallic)
    "skin": ((0.72, 0.52, 0.40), 0.7, 0.0),
    "hair": ((0.13, 0.09, 0.06), 0.8, 0.0),
    "eye_dark": ((0.17, 0.12, 0.09), 0.85, 0.0),
    "undershirt": ((0.55, 0.50, 0.42), 0.9, 0.0),
    "trousers": ((0.36, 0.30, 0.22), 0.9, 0.0),
    "coat_padded": ((0.39, 0.23, 0.13), 0.88, 0.0),
    "coat_trim": ((0.25, 0.14, 0.08), 0.82, 0.0),
    "armor_leather": ((0.43, 0.27, 0.17), 0.76, 0.0),
    "armor_edge": ((0.27, 0.15, 0.09), 0.77, 0.0),
    "belt_leather": ((0.28, 0.17, 0.09), 0.6, 0.0),
    "brass": ((0.70, 0.55, 0.25), 0.4, 0.6),
    "helmet_iron": ((0.40, 0.42, 0.44), 0.48, 0.7),
    "mail": ((0.39, 0.40, 0.42), 0.7, 0.45),
    "boots_leather": ((0.22, 0.14, 0.08), 0.6, 0.0),
    "team_colour": ((0.60, 0.10, 0.10), 0.7, 0.0),
    "shield_rim": ((0.30, 0.20, 0.12), 0.6, 0.0),
    "shield_back_wood": ((0.45, 0.32, 0.18), 0.8, 0.0),
    "shield_boss_iron": ((0.48, 0.49, 0.51), 0.35, 0.8),
    "spear_wood": ((0.50, 0.36, 0.20), 0.7, 0.0),
    "spear_iron": ((0.62, 0.63, 0.66), 0.3, 0.85),
}

# Every image is generated locally from code. The painted shield is a provisional red
# sample; its separate material is retained for later team-colour remapping.
TEXTURES = {
    "coat_padded": "quilted_leather_brown.png",
    "armor_leather": "quilted_leather_brown.png",
    "coat_trim": "strap_leather_dark.png",
    "armor_edge": "strap_leather_dark.png",
    "belt_leather": "strap_leather_dark.png",
    "mail": "chainmail_dark.png",
    "helmet_iron": "iron_dark.png",
    "shield_boss_iron": "iron_dark.png",
    "shield_back_wood": "shield_back_wood.png",
    "spear_wood": "spear_wood.png",
    "team_colour": "shield_paint.png",
}
IMAGE_CACHE = {}


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def get_mat(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    col, rough, metal = PALETTE[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    lin = [srgb_to_linear(c) for c in col]
    bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if name in TEXTURES:
        filename = TEXTURES[name]
        path = os.path.join(HERE, "textures", filename)
        if not os.path.isfile(path):
            raise FileNotFoundError(f"Missing generated texture: {path}")
        img = IMAGE_CACHE.get(filename)
        if img is None:
            img = bpy.data.images.load(path, check_existing=True)
            img.pack()
            img.filepath = "//textures/" + filename
            IMAGE_CACHE[filename] = img
        tex = m.node_tree.nodes.new("ShaderNodeTexImage")
        tex.name = name + "_texture"
        tex.image = img
        m.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    m.diffuse_color = (*lin, 1.0)
    return m


# --------------------------------------------------------------------------- mesh builder

class MeshBuilder:
    """Accumulates verts, faces, per-face UVs and material names, then makes one object."""

    def __init__(self):
        self.verts = []
        self.faces = []
        self.uvs = []      # per face: list of (u, v) aligned with its vertex list
        self.mats = []     # per face: material name
        self.smooth = []   # per face: bool

    def add_vert(self, co):
        self.verts.append(V(co))
        return len(self.verts) - 1

    def add_face(self, idx, uv, mat, smooth=True):
        self.faces.append(list(idx))
        self.uvs.append(list(uv))
        self.mats.append(mat)
        self.smooth.append(smooth)

    def loft(self, rings, mat, closed=True, u_range=(0.0, 1.0), v_range=(0.0, 1.0),
             smooth=True, skip=None, cap_start=False, cap_end=False, mat_fn=None,
             flip=False, uv_fn=None):
        """Connect rings (lists of equal length) with quads.

        UV: u across the ring (seam duplicated in UV only), v along the rings by arc length.
        skip(i, j) -> True leaves that quad out (slits). mat_fn(i, j) overrides material.
        Returns the index rings.
        """
        n = len(rings[0])
        idx = [[self.add_vert(p) for p in ring] for ring in rings]
        # arc length along the loft (average ring-centre spacing)
        cen = [sum((V(p) for p in r), V()) / len(r) for r in rings]
        acc = [0.0]
        for a, b in zip(cen, cen[1:]):
            acc.append(acc[-1] + max((b - a).length, 1e-6))
        tot = acc[-1] or 1.0
        vs = [v_range[0] + (v_range[1] - v_range[0]) * a / tot for a in acc]
        cols = n if closed else n - 1
        du = u_range[1] - u_range[0]
        for i in range(len(rings) - 1):
            for j in range(cols):
                if skip and skip(i, j):
                    continue
                j2 = (j + 1) % n
                u0 = u_range[0] + du * j / cols
                u1 = u_range[0] + du * (j + 1) / cols
                f = [idx[i][j], idx[i][j2], idx[i + 1][j2], idx[i + 1][j]]
                uv = [(u0, vs[i]), (u1, vs[i]), (u1, vs[i + 1]), (u0, vs[i + 1])]
                if flip:
                    f.reverse()
                    uv.reverse()
                m = mat_fn(i, j) if mat_fn else mat
                self.add_face(f, uv_fn(i, j, m, uv) if uv_fn else uv, m, smooth)
        if cap_start:
            self._cap(idx[0], rings[0], mat, reverse=not flip, smooth=smooth)
        if cap_end:
            self._cap(idx[-1], rings[-1], mat, reverse=flip, smooth=smooth)
        return idx

    def _cap(self, ring_idx, ring_pts, mat, reverse, smooth):
        c = sum((V(p) for p in ring_pts), V()) / len(ring_pts)
        ci = self.add_vert(c)
        n = len(ring_idx)
        for j in range(n):
            a, b = ring_idx[j], ring_idx[(j + 1) % n]
            t0, t1 = TAU * j / n, TAU * (j + 1) / n
            uv = [(0.5 + 0.02 * math.cos(t0), 0.5 + 0.02 * math.sin(t0)),
                  (0.5 + 0.02 * math.cos(t1), 0.5 + 0.02 * math.sin(t1)), (0.5, 0.5)]
            f = [a, b, ci]
            if reverse:
                f.reverse()
                uv.reverse()
            self.add_face(f, uv, mat, smooth)

    def scale_about(self, pivot, k, start=0):
        for i in range(start, len(self.verts)):
            self.verts[i] = pivot + (self.verts[i] - pivot) * k

    def build(self, name, collection):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in self.verts], [], self.faces)
        me.validate(clean_customdata=False)
        mat_names = []
        for m in self.mats:
            if m not in mat_names:
                mat_names.append(m)
        for m in mat_names:
            me.materials.append(get_mat(m))
        uvl = me.uv_layers.new(name="UVMap")
        for p, uv, m, sm in zip(me.polygons, self.uvs, self.mats, self.smooth):
            p.material_index = mat_names.index(m)
            p.use_smooth = sm
            for k, li in enumerate(p.loop_indices):
                uvl.data[li].uv = uv[k]
        me.update()
        ob = bpy.data.objects.new(name, me)
        collection.objects.link(ob)
        return ob


def frame_rings(path, radii, n, profile=None, up=V((0, 0, 1)), phase=0.0):
    """Rings of n points around a polyline using parallel-transported frames.

    radii[i] = (rx, ry). profile(i, j, theta) -> radial scale multiplier.
    """
    rings = []
    tangents = []
    for i in range(len(path)):
        a = path[max(i - 1, 0)]
        b = path[min(i + 1, len(path) - 1)]
        tangents.append((V(b) - V(a)).normalized())
    t0 = tangents[0]
    ref = up if abs(t0.dot(up)) < 0.95 else V((1, 0, 0))
    nrm = (ref - t0 * ref.dot(t0)).normalized()
    for i, p in enumerate(path):
        t = tangents[i]
        if i > 0:
            nrm = (nrm - t * nrm.dot(t)).normalized()
        bin_ = t.cross(nrm)
        rx, ry = radii[i]
        ring = []
        for j in range(n):
            th = phase + TAU * j / n
            s = profile(i, j, th) if profile else 1.0
            ring.append(V(p) + (nrm * math.cos(th) * rx + bin_ * math.sin(th) * ry) * s)
        rings.append(ring)
    return rings


def catmull(points, per_seg):
    """Smooth a polyline with a Catmull-Rom spline."""
    pts = [V(p) for p in points]
    out = []
    for i in range(len(pts) - 1):
        p0 = pts[max(i - 1, 0)]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        for k in range(per_seg):
            t = k / per_seg
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1])
    return out


def lerp(a, b, t):
    return a + (b - a) * t


def superellipse(a, b, th, p, yoff=0.0, xoff=0.0):
    c, s = math.cos(th), math.sin(th)
    x = a * math.copysign(abs(c) ** (2.0 / p), c)
    y = b * math.copysign(abs(s) ** (2.0 / p), s)
    return V((x + xoff, y + yoff, 0.0))


# --------------------------------------------------------------------------- skeleton / poses

def skeleton(pose):
    """Joint positions in metres. pose: 'rest' (relaxed A-pose) or 'hold' (spear + shield)."""
    J = {
        "pelvis": V((0, 0.0, 0.97)),
        "spine": V((0, 0.005, 1.12)),
        "chest": V((0, 0.0, 1.29)),
        "upperchest": V((0, 0.005, 1.40)),
        "neck": V((0, 0.005, 1.47)),
        "neck_top": V((0, -0.005, 1.55)),
    }
    for s, sx in (("L", 1), ("R", -1)):
        J["hip." + s] = V((0.095 * sx, 0.0, 0.93))
        J["knee." + s] = V((0.105 * sx, -0.015, 0.52))
        J["calf." + s] = V((0.11 * sx, 0.020, 0.33))
        J["ankle." + s] = V((0.115 * sx, 0.02, 0.085))
        J["heel." + s] = V((0.115 * sx, 0.065, 0.035))
        J["ball." + s] = V((0.12 * sx, -0.11, 0.03))
        J["toe." + s] = V((0.125 * sx, -0.185, 0.025))
        J["shoulder." + s] = V((0.185 * sx, 0.01, 1.425))

    if pose == "rest":
        for s, sx in (("L", 1), ("R", -1)):
            sh = J["shoulder." + s]
            up_dir = V((math.sin(math.radians(38)) * sx, 0.02, -math.cos(math.radians(38)))).normalized()
            el = sh + up_dir * 0.29
            fo_dir = V((math.sin(math.radians(30)) * sx, -0.18, -math.cos(math.radians(30)))).normalized()
            wr = el + fo_dir * 0.25
            J["elbow." + s], J["wrist." + s] = el, wr
            inward = V((-sx, 0, 0))
            inward = (inward - fo_dir * inward.dot(fo_dir)).normalized()
            fwd = V((0, -1, 0))
            J["knuckle." + s] = wr + fo_dir * 0.085
            J["finger_mid." + s] = J["knuckle." + s] + fo_dir * 0.035 + inward * 0.012
            J["finger_tip." + s] = J["finger_mid." + s] + fo_dir * 0.02 + inward * 0.02
            J["thumb_base." + s] = wr + fo_dir * 0.03 + fwd * 0.022 + inward * 0.01
            J["thumb_tip." + s] = J["thumb_base." + s] + fo_dir * 0.035 + fwd * 0.008 + inward * 0.012
    else:
        # right hand: grips an almost upright spear at its right side
        grip = V((-0.305, -0.245, 1.10))
        J["shoulder.R"] = V((-0.185, 0.01, 1.425))
        J["elbow.R"] = V((-0.30, 0.075, 1.155))
        J["wrist.R"] = V((-0.335, -0.155, 1.09))
        # The fist is broad enough to read at sprite size, but its inner edge
        # must still meet rather than swallow the spear shaft.
        J["knuckle.R"] = V((-0.350, -0.245, 1.10))
        J["finger_mid.R"] = V((-0.322, -0.282, 1.10))
        J["finger_tip.R"] = V((-0.281, -0.238, 1.10))
        J["thumb_base.R"] = V((-0.318, -0.19, 1.115))
        J["thumb_tip.R"] = V((-0.29, -0.262, 1.13))
        # left arm: forearm across the body behind the shield
        J["shoulder.L"] = V((0.185, 0.01, 1.425))
        J["elbow.L"] = V((0.255, -0.115, 1.19))
        J["wrist.L"] = V((0.035, -0.295, 1.17))
        # Keep the enlarged grip behind the shield face rather than letting
        # its knuckles break through the painted front.
        J["knuckle.L"] = V((-0.045, -0.241, 1.17))
        J["finger_mid.L"] = V((-0.075, -0.240, 1.165))
        J["finger_tip.L"] = V((-0.078, -0.215, 1.14))
        J["thumb_base.L"] = V((0.005, -0.230, 1.19))
        J["thumb_tip.L"] = V((-0.035, -0.245, 1.19))
        J["spear_grip"] = grip
        # slightly wider, weight-bearing stance for the guard pose
        for s, sx in (("L", 1), ("R", -1)):
            for k in ("knee", "calf", "ankle", "heel", "ball", "toe"):
                J[k + "." + s] = J[k + "." + s] + V((0.015 * sx, 0, 0))
        for k in ("knee.L", "calf.L", "ankle.L", "heel.L", "ball.L", "toe.L"):
            J[k] = J[k] + V((0, -0.06, 0))
        J["knee.L"] = J["knee.L"] + V((0, -0.01, 0))
    # Extra silhouette stations are generated from the pose's actual joint
    # landmarks. They create deformable cross-sections near bends, rather than
    # asking one long Skin-modifier tube to span each limb.
    for s in ("L", "R"):
        sh, el, wr = (J[k + "." + s] for k in ("shoulder", "elbow", "wrist"))
        hip, knee, ankle = (J[k + "." + s] for k in ("hip", "knee", "ankle"))
        J["bicep." + s] = sh.lerp(el, 0.26)
        J["upper_arm_mid." + s] = sh.lerp(el, 0.57)
        J["elbow_pre." + s] = sh.lerp(el, 0.84)
        J["elbow_post." + s] = el.lerp(wr, 0.16)
        J["forearm_mid." + s] = el.lerp(wr, 0.48)
        J["forearm_end." + s] = el.lerp(wr, 0.82)
        J["thigh_upper." + s] = hip.lerp(knee, 0.28)
        J["thigh_mid." + s] = hip.lerp(knee, 0.60)
        J["knee_pre." + s] = hip.lerp(knee, 0.85) + V((0, -0.005, 0))
        J["knee_post." + s] = knee.lerp(ankle, 0.15) + V((0, -0.006, 0))
        J["shin_lower." + s] = knee.lerp(ankle, 0.78)
    return J


# Skin-modifier body graph: (joint, parent, radius x, radius y). radius in metres.
BODY_NODES = [
    ("pelvis", None, 0.135, 0.095),
    ("spine", "pelvis", 0.12, 0.085),
    ("chest", "spine", 0.135, 0.092),
    ("upperchest", "chest", 0.12, 0.08),
    ("neck", "upperchest", 0.052, 0.052),
    ("neck_top", "neck", 0.048, 0.048),
]
for _s in ("L", "R"):
    BODY_NODES += [
        ("hip." + _s, "pelvis", 0.095, 0.090),
        ("thigh_upper." + _s, "hip." + _s, 0.100, 0.095),
        ("thigh_mid." + _s, "thigh_upper." + _s, 0.090, 0.086),
        # These lower-leg stations are an internal deforming core. The tall
        # boot provides the visible kneecap, calf and ankle silhouette.
        ("knee_pre." + _s, "thigh_mid." + _s, 0.055, 0.055),
        ("knee." + _s, "knee_pre." + _s, 0.054, 0.054),
        ("knee_post." + _s, "knee." + _s, 0.050, 0.051),
        ("calf." + _s, "knee_post." + _s, 0.049, 0.050),
        # The boot is the visible lower leg and foot. The trouser mesh ends
        # inside its upper section instead of competing with its leather skin.
        # The visible padded/mail sleeve is the arm surface. Omit the hidden
        # body tubes so there is no competing layer to poke through at bends.
    ]

# Hands are built separately at a higher density than the core body (the core sits under the coat).
HAND_NODES = {}
for _s in ("L", "R"):
    HAND_NODES[_s] = [
        ("hand_root." + _s, None, 0.033, 0.028),
        ("wrist." + _s, "hand_root." + _s, 0.035, 0.027),
        ("knuckle." + _s, "wrist." + _s, 0.054, 0.025),
        ("finger_mid." + _s, "knuckle." + _s, 0.048, 0.022),
        ("finger_tip." + _s, "finger_mid." + _s, 0.041, 0.019),
        ("thumb_base." + _s, "wrist." + _s, 0.020, 0.019),
        ("thumb_tip." + _s, "thumb_base." + _s, 0.015, 0.015),
    ]

# Deform regions (future bones) as joint segments, used for starter vertex groups.
REGIONS = {
    "pelvis": ("pelvis", "spine"),
    "spine": ("spine", "chest"),
    "chest": ("chest", "upperchest"),
    "neck": ("neck", "neck_top"),
    "head": ("neck_top", "head_top"),
}
for _s in ("L", "R"):
    REGIONS.update({
        "shoulder." + _s: ("upperchest", "shoulder." + _s),
        "upper_arm." + _s: ("shoulder." + _s, "elbow." + _s),
        "forearm." + _s: ("elbow." + _s, "wrist." + _s),
        "hand." + _s: ("wrist." + _s, "finger_tip." + _s),
        "thumb." + _s: ("thumb_base." + _s, "thumb_tip." + _s),
        "thigh." + _s: ("hip." + _s, "knee." + _s),
        "shin." + _s: ("knee." + _s, "ankle." + _s),
        "foot." + _s: ("ankle." + _s, "toe." + _s),
    })


def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (p - (a + ab * t)).length


def assign_region_groups(ob, J, allowed=None):
    """Hard-assign each vertex to a nearby semantic region for later rigging.

    An optional callable chooses candidates by vertex index. This keeps the
    coat torso and skirt on the trunk, while the continuous sleeves retain
    arm labels without splitting the garment into intersecting meshes.
    """
    J = dict(J)
    J["head_top"] = V((0, 0, 1.80))
    names = list(REGIONS) if callable(allowed) else [r for r in REGIONS if allowed is None or r in allowed]
    groups = {r: ob.vertex_groups.new(name=r) for r in names}
    buckets = {r: [] for r in names}
    for v in ob.data.vertices:
        p = ob.matrix_world @ v.co
        candidates = allowed(v.index) if callable(allowed) else names
        best = min(candidates, key=lambda r: seg_dist(p, J[REGIONS[r][0]], J[REGIONS[r][1]]))
        buckets[best].append(v.index)
    for r, ids in buckets.items():
        if ids:
            groups[r].add(ids, 1.0, "REPLACE")
        else:
            ob.vertex_groups.remove(groups[r])


# --------------------------------------------------------------------------- parts

def smart_uv(ob, margin=0.02):
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=margin)
    bpy.ops.object.mode_set(mode="OBJECT")
    ob.select_set(False)


def skin_object(name, nodes, J, collection, subdiv=2):
    """Build a skin-modifier mesh from a joint tree and bake it to plain geometry."""
    order = [n[0] for n in nodes]
    me = bpy.data.meshes.new(name + "_skel")
    verts = [tuple(J[n[0]]) for n in nodes]
    edges = [(order.index(n[1]), i) for i, n in enumerate(nodes) if n[1] is not None]
    me.from_pydata(verts, edges, [])
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    mod = ob.modifiers.new("Skin", "SKIN")
    mod.branch_smoothing = 0.6
    for i, n in enumerate(nodes):
        sv = me.skin_vertices[0].data[i]
        sv.radius = (n[2], n[3])
        sv.use_root = i == 0
    sub = ob.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = subdiv
    sub.render_levels = subdiv
    dg = bpy.context.evaluated_depsgraph_get()
    baked = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    baked.name = name
    ob.modifiers.clear()
    ob.data = baked
    bpy.data.meshes.remove(me)
    for p in baked.polygons:
        p.use_smooth = True
    return ob


def head_parts(J, mb):
    """Head (skull, face, ears) and beard, added to the given builder."""
    zc, hz = 1.645, 0.118
    yc = -0.012
    a0, b0 = 0.074, 0.094
    n, m = 24, 16
    rings = []
    for i in range(1, m):
        phi = math.pi * i / m                      # 0 at chin pole, pi at crown pole
        z = zc - math.cos(phi) * hz
        s = math.sin(phi)
        ring = []
        for j in range(n):
            th = -math.pi / 2 + TAU * j / n        # j=0 faces front (-Y)
            c, sn = math.cos(th), math.sin(th)
            a, b = a0 * s, b0 * s
            low = max(0.0, -math.cos(phi))         # 0 above the centre, ->1 at the chin
            a *= 1.0 - 0.28 * low                  # narrower jaw
            x, y = a * c, b * sn
            front = max(0.0, -sn)                  # 1 at the face centre line
            back = max(0.0, sn)
            y -= 0.012 * low * front               # chin/jaw forward
            y += 0.012 * back * max(0.0, math.cos(phi)) * 1.0  # occiput
            # nose
            dz = z - 1.632
            nose = math.exp(-(dz / 0.022) ** 2) * math.exp(-(x / 0.012) ** 2)
            y -= 0.022 * nose * front
            # brow ridge and eye sockets
            brow = math.exp(-((z - 1.678) / 0.008) ** 2) * front
            y -= 0.006 * brow
            eye = math.exp(-((z - 1.662) / 0.010) ** 2) * math.exp(-((abs(x) - 0.030) / 0.012) ** 2)
            y += 0.007 * eye * front
            # ears
            ear = math.exp(-((z - 1.648) / 0.022) ** 2) * math.exp(-(th - 0.0) ** 2 / 0.05) \
                + math.exp(-((z - 1.648) / 0.022) ** 2) * math.exp(-(th - math.pi) ** 2 / 0.05)
            x += math.copysign(0.012 * ear, x)
            ring.append(V((x, y + yc, z)))
        rings.append(ring)
    mat_fn = lambda i, j: "skin"
    idx = mb.loft(rings, "skin", closed=True, u_range=(0.0, 0.5), v_range=(0.5, 1.0), mat_fn=mat_fn)
    # poles
    bottom = mb.add_vert(V((0, yc - 0.012, zc - hz)))
    top = mb.add_vert(V((0, yc + 0.004, zc + hz)))
    for j in range(n):
        j2 = (j + 1) % n
        mb.add_face([idx[0][j2], idx[0][j], bottom], [(0.5 * (j + 1) / n, 0.5), (0.5 * j / n, 0.5), (0.25, 0.48)], "skin")
        mb.add_face([idx[-1][j], idx[-1][j2], top], [(0.5 * j / n, 1.0), (0.5 * (j + 1) / n, 1.0), (0.25, 1.0)], "hair")

    # beard: a shell around the jaw, open at the back
    bn, bm = 13, 6
    brings = []
    for i in range(bm):
        t = i / (bm - 1)                                # 0 at beard tip, 1 at cheekbone
        z = lerp(1.515, 1.635, t)
        ring = []
        for j in range(bn):
            th = lerp(-math.radians(95), math.radians(95), j / (bn - 1))  # around the front
            x = math.sin(th) * lerp(0.035, 0.074, min(1, t * 1.6)) * (1.0 + 0.06)
            y = -math.cos(th) * lerp(0.05, 0.088, min(1, t * 1.3)) + yc + 0.004
            if t > 0.75:   # leave the mouth/cheeks clear: thin out towards the top front
                y += 0.01 * (t - 0.75) * 4 * math.cos(th) ** 4
            ring.append(V((x, y - 0.012 * (1 - t), z)))
        brings.append(ring)
    mb.loft(brings, "hair", closed=False, u_range=(0.5, 0.75), v_range=(0.5, 0.75))

    # A pair of low-contrast eyes and short brows gives the shared base head
    # expression at close range without demanding facial pixels in game sprites.
    for sx in (-1, 1):
        cx, cy, cz = sx * 0.031, -0.101, 1.663
        ctr = mb.add_vert(V((cx, cy - 0.002, cz)))
        outline = [mb.add_vert(V((cx + 0.009 * math.cos(TAU * j / 12),
                                  cy, cz + 0.004 * math.sin(TAU * j / 12))))
                   for j in range(12)]
        for j in range(12):
            mb.add_face([ctr, outline[j], outline[(j + 1) % 12]],
                        [(0.78, 0.78), (0.79, 0.78), (0.79, 0.79)],
                        "eye_dark", smooth=False)
        brow = [V((sx * u, -0.105, z)) for u, z in
                ((0.020, 1.681), (0.043, 1.683), (0.045, 1.686), (0.020, 1.684))]
        ids = [mb.add_vert(p) for p in brow]
        mb.add_face(ids, [(0.80, 0.80), (0.84, 0.80), (0.84, 0.81), (0.80, 0.81)],
                    "hair", smooth=False)


def build_body(J, col, suffix):
    ob = skin_object("Body" + suffix, BODY_NODES, J, col, subdiv=1)
    J = dict(J)
    hands = []
    for s in ("L", "R"):
        J["hand_root." + s] = J["wrist." + s] + (J["elbow." + s] - J["wrist." + s]).normalized() * 0.035
        nodes = HAND_NODES[s]
        if s == "R" and suffix == "_hold":
            # Keep the palm and thumb, then add one compact curled finger mass.
            # Separate finger tubes looked uncanny at the intended sprite scale.
            nodes = [nd for nd in nodes if not nd[0].startswith(("finger_mid", "finger_tip"))]
        hands.append(skin_object("Hand." + s + suffix, nodes, J, col, subdiv=2))
    bpy.ops.object.select_all(action="DESELECT")
    for h in hands:
        h.select_set(True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.join()
    ob.select_set(False)
    # material regions on the skin body
    for m in ("skin", "undershirt", "trousers"):
        ob.data.materials.append(get_mat(m))
    hand_keys = [k for k in J if k.split(".")[0] in ("wrist", "knuckle", "finger_mid", "finger_tip", "thumb_base", "thumb_tip")]
    for p in ob.data.polygons:
        c = p.center
        if c.z > 1.47:
            p.material_index = 0
        elif c.z < 0.99 and abs(c.x) < 0.25:
            p.material_index = 2
        elif any((c - J[k]).length < 0.05 for k in hand_keys):
            p.material_index = 0
        else:
            p.material_index = 1
    smart_uv(ob)
    for d in ob.data.uv_layers.active.data:
        d.uv = (d.uv.x, d.uv.y * 0.5)
    # head + beard as a separate island set, joined into the body
    mb = MeshBuilder()
    head_parts(J, mb)
    mb.scale_about(HEAD_PIVOT, HEAD_SCALE)
    head = mb.build("Head" + suffix, col)
    bpy.ops.object.select_all(action="DESELECT")
    head.select_set(True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.join()
    ob.select_set(False)
    if suffix == "_hold":
        fingers = build_grip_mitten(J, col, suffix)
        bpy.ops.object.select_all(action="DESELECT")
        fingers.select_set(True)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.join()
        ob.select_set(False)
    return ob


def build_grip_mitten(J, col, suffix):
    """One fist-shaped finger mass curls around the spear; the thumb stays distinct."""
    mb = MeshBuilder()
    g = J["spear_grip"]
    # Start inside the Skin-modifier palm at the knuckles, cup the front of the
    # 33 mm shaft, and stop at its far side. A broad, tapered cross-section
    # reads as a closed fist without four independently moving sausages.
    stations = [(-0.037, 0.010), (-0.037, -0.007), (-0.026, -0.024),
                (-0.007, -0.030), (0.012, -0.023), (0.025, -0.007)]
    path = [g + V((x, y, 0.0)) for x, y in stations]
    radii = [(0.027, 0.017), (0.032, 0.019), (0.033, 0.019),
             (0.032, 0.017), (0.028, 0.015), (0.018, 0.011)]
    mb.loft(frame_rings(path, radii, 12), "skin", closed=True,
            u_range=(0.0, 0.25), v_range=(0.0, 0.25), cap_start=True, cap_end=True)
    return mb.build("GripMitten" + suffix, col)


def coat_ring_table():
    # z, half width, half depth, y offset, superellipse power
    return [
        (0.50, 0.255, 0.195, 0.000, 2.2),
        (0.54, 0.250, 0.190, 0.000, 2.2),
        (0.62, 0.240, 0.180, 0.000, 2.2),
        (0.70, 0.228, 0.170, 0.000, 2.2),
        (0.78, 0.216, 0.160, 0.000, 2.3),
        (0.86, 0.203, 0.150, 0.002, 2.4),
        (0.93, 0.190, 0.140, 0.004, 2.5),
        (0.98, 0.176, 0.130, 0.004, 2.5),
        (1.03, 0.165, 0.123, 0.004, 2.5),
        (1.07, 0.170, 0.126, 0.002, 2.5),
        (1.14, 0.182, 0.130, 0.000, 2.6),
        (1.22, 0.193, 0.134, -0.004, 2.6),
        (1.30, 0.198, 0.136, -0.006, 2.7),
        (1.36, 0.200, 0.132, -0.004, 2.8),
        (1.40, 0.198, 0.122, 0.000, 2.8),
        (1.435, 0.180, 0.106, 0.004, 2.6),
        # The high back stays under the sleeve roots; otherwise their open
        # bases reveal daylight beside the mail aventail from behind.
        (1.46, 0.160, 0.100, 0.006, 2.4),
        (1.48, 0.130, 0.090, 0.006, 2.2),
        (1.49, 0.082, 0.072, 0.006, 2.0),
    ]


def coat_rings_bulked():
    """The padded coat adds bulk to chest and shoulders (reads broader at sprite size)."""
    out = []
    for z, a, b, yo, p in coat_ring_table():
        w = max(0.0, min(1.0, (z - 1.05) / 0.12)) * (1.0 if z < 1.455 else 0.4)
        out.append((z, a + 0.016 * w, b + 0.008 * w, yo, p))
    return out


def build_mail(J, col, suffix):
    """Visible hauberk skirt; sleeve mail is part of the continuous Coat arm."""
    mb = MeshBuilder()
    n = 48
    skirt = []
    skirt_z = []
    # The upper rings sit inside the coat. The lower half remains visible around
    # the thighs, so this reads as mail rather than a brown robe at sprite size.
    for z, a, b in ((0.51, 0.228, 0.178), (0.56, 0.231, 0.179),
                    (0.64, 0.221, 0.168), (0.72, 0.208, 0.158),
                    (0.80, 0.196, 0.148), (0.88, 0.185, 0.138)):
        skirt_z.append(z)
        skirt.append([V((*(superellipse(a, b, -math.pi / 2 + TAU * j / n, 2.3).to_2d()), z))
                      for j in range(n)])
    # Independent left/right panels share their rest silhouette but can open
    # at the front and back as a thigh swings forward. Merely omitting seam
    # faces left shared vertices that still tether the panels together.
    looped = [ring + [ring[0]] for ring in skirt]
    for side, first, last, u_range in (("L", 0, n // 2, (0.0, 0.5)),
                                       ("R", n // 2, n, (0.5, 1.0))):
        panel = []
        for z, ring in zip(skirt_z, looped):
            edge_gap = 0.012 * max(0.0, min(1.0, (0.88 - z) / 0.37))
            points = [V(p) for p in ring[first:last + 1]]
            direction = 1 if side == "L" else -1
            points[0].x += direction * edge_gap
            points[-1].x += direction * edge_gap
            panel.append(points)
        mb.loft(panel, "mail", closed=False, u_range=u_range, v_range=(0.0, 0.65))
        if side == "L":
            left_panel_end = len(mb.verts)
    ob = mb.build("Mail" + suffix, col)
    ob["left_panel_end"] = left_panel_end
    return ob


def build_coat(J, col, suffix):
    mb = MeshBuilder()
    n = 48
    table = [row for row in coat_rings_bulked() if row[0] >= 0.78]
    # Short brown padded coat: the mail hauberk extends visibly below it.
    rings = []
    zs = []
    SLIT_TOP = 0.93
    for (z, a, b, yo, p) in table:
        ring = []
        for j in range(n):
            th = -math.pi / 2 + TAU * j / n      # j=0 is the front centre (-Y)
            pt = superellipse(a, b, th, p, yoff=yo)
            # vertical quilting channels: every 4th vertex is a stitched seam, pulled in
            if z < 1.45 and not (0.99 < z < 1.07):
                k = 0.95 if j % 3 == 0 else 1.012
                pt = V((pt.x * k, (pt.y - yo) * k + yo, 0))
            # front slit opening towards the hem
            if z < SLIT_TOP and j in (0, 1):
                open_ = (SLIT_TOP - z) / (SLIT_TOP - 0.78)
                sgn = 1 if j == 1 else -1
                pt = V((pt.x + sgn * 0.012 * open_, pt.y + 0.004 * open_, 0))
            ring.append(V((pt.x, pt.y, z)))
        rings.append(ring)
        zs.append(z)

    def skip(i, j):
        # remove the two quads at the front centre below the slit top
        return zs[i + 1] <= SLIT_TOP + 1e-6 and j == 0

    def mat_fn(i, j):
        return "coat_padded"
    mb.loft(rings, "coat_padded", closed=True, u_range=(0.0, 1.0), v_range=(0.0, 0.62),
            skip=skip, mat_fn=mat_fn)

    # hem trim band: a rolled edge at the bottom (keeps the open slit)
    hem = []
    for dz, grow in ((0.0, 0.004), (-0.012, 0.012), (0.0, 0.016), (0.035, 0.012), (0.045, 0.002)):
        z = 0.78 + dz
        a, b = 0.216 + grow, 0.160 + grow
        ring = []
        for j in range(n):
            th = -math.pi / 2 + TAU * j / n
            pt = superellipse(a, b, th, 2.2)
            if j in (0, 1):
                pt = V((pt.x + (0.012 if j == 1 else -0.012), pt.y + 0.004, 0))
            ring.append(V((pt.x, pt.y, z)))
        hem.append(ring)
    mb.loft(hem, "coat_trim", closed=True, u_range=(0.0, 1.0), v_range=(0.63, 0.70),
            skip=lambda i, j: j == 0)

    # high collar with a thick rolled top
    cn = 24
    crings = []
    for z, r, yo in ((1.475, 0.084, 0.006), (1.50, 0.080, 0.004), (1.535, 0.077, 0.0),
                     (1.565, 0.078, -0.002), (1.575, 0.072, -0.002), (1.565, 0.064, -0.001),
                     (1.53, 0.062, 0.0)):
        ring = [V((math.cos(t) * r, math.sin(t) * r * 0.93 + yo, z))
                for t in (-math.pi / 2 + TAU * j / cn for j in range(cn))]
        crings.append(ring)
    mb.loft(crings, "coat_padded", closed=True, u_range=(0.0, 0.5), v_range=(0.71, 0.80),
            mat_fn=lambda i, j: "coat_trim" if i >= 3 else "coat_padded")

    # One deforming surface per arm: padded upper sleeve, cuff, then mail
    # forearm. A single loft prevents the old body/mail/padding tubes from
    # intersecting during elbow rotation. Material changes carry the seam.
    torso_end = len(mb.verts)
    left_sleeve_end = None
    for s, sx in (("L", 1), ("R", -1)):
        sh, el, wr = J["shoulder." + s], J["elbow." + s], J["wrist." + s]
        start = sh + (sh - el).normalized() * 0.03 + V((-0.03 * sx, 0, 0.0))
        controls = [start, sh, sh.lerp(el, 0.22), sh.lerp(el, 0.55),
                    sh.lerp(el, 0.84), el, el.lerp(wr, 0.12),
                    el.lerp(wr, 0.35), el.lerp(wr, 0.62),
                    el.lerp(wr, 0.88), wr - (wr - el).normalized() * 0.02]
        path = catmull(controls, 3)
        L = len(path)
        knots = (0.074, 0.078, 0.082, 0.072, 0.063, 0.059,
                 0.057, 0.055, 0.052, 0.048, 0.045)
        radii = []
        for i in range(L):
            t = i / (L - 1)
            q = min(len(knots) - 2, int(t * (len(knots) - 1)))
            r = lerp(knots[q], knots[q + 1], t * (len(knots) - 1) - q)
            radii.append((r, r * 0.95))
        # Broad quilting reads at native size; tiny finger-like geometry does not.
        prof = lambda i, j, th: 1.0 + (0.035 if (i % 2 == 0 and 0 < i < 15) else 0.0)
        rings = frame_rings(path, radii, 16, profile=prof)
        u0 = 0.5 if s == "L" else 0.75
        mail_start = 19

        def arm_uv(i, j, material, uv):
            if material != "mail":
                return uv
            # Chain links need the same UV density as the skirt and the old
            # forearm mesh, even though this is now one continuous arm loft.
            q0 = (i - mail_start) / (L - 1 - mail_start)
            q1 = (i + 1 - mail_start) / (L - 1 - mail_start)
            a, b = 0.5 * j / 16, 0.5 * (j + 1) / 16
            v0, v1 = 0.65 + 0.35 * q0, 0.65 + 0.35 * q1
            return [(a, v0), (b, v0), (b, v1), (a, v1)]

        mb.loft(rings, "coat_padded", closed=True, u_range=(u0, u0 + 0.25), v_range=(0.80, 0.95),
                mat_fn=lambda i, j: "coat_padded" if i < 16 else
                ("coat_trim" if i < mail_start else "mail"), uv_fn=arm_uv)
        if s == "L":
            left_sleeve_end = len(mb.verts)
    ob = mb.build("Coat" + suffix, col)
    ob["torso_end"] = torso_end
    ob["left_sleeve_end"] = left_sleeve_end
    return ob


def build_armor(col, suffix):
    """Removable brown quilted torso cuirass with shallow overlapping leather bands."""
    mb = MeshBuilder()
    table = {round(z, 3): (a, b, yo, p) for z, a, b, yo, p in coat_rings_bulked()}
    levels = (1.07, 1.14, 1.22, 1.30, 1.36, 1.40, 1.435)
    n = 48

    def ring(z, offset):
        a, b, yo, p = table[z]
        return [V((*(superellipse(a + offset, b + offset, -math.pi / 2 + TAU * j / n,
                                 p, yoff=yo).to_2d()), z)) for j in range(n)]

    mb.loft([ring(z, 0.015) for z in levels], "armor_leather", closed=True,
            u_range=(0.0, 1.0), v_range=(0.0, 0.75))
    # Straps/lame seams sit slightly proud of the quilt and remain visible after
    # projection to a small sprite. Each is part of this removable gear mesh.
    for z in (1.07, 1.22, 1.36, 1.40):
        if z == 1.07:
            za, zb = 1.07, 1.14
        elif z == 1.22:
            za, zb = 1.22, 1.30
        elif z == 1.36:
            za, zb = 1.36, 1.40
        else:
            za, zb = 1.40, 1.435
        band = [ring(za, 0.018), ring(za, 0.022), ring(zb, 0.020)]
        mb.loft(band, "armor_edge", closed=True, u_range=(0.0, 1.0),
                v_range=(0.77, 0.84))
    return mb.build("Armor" + suffix, col)


def build_belt(col, suffix):
    mb = MeshBuilder()
    n = 48
    rings = []
    for z, grow in ((1.008, 0.006), (1.012, 0.011), (1.052, 0.011), (1.056, 0.006)):
        # follow the coat waist, slightly proud of it
        a, b, yo = 0.165 + grow, 0.123 + grow, 0.004
        rings.append([V((superellipse(a, b, -math.pi / 2 + TAU * j / n, 2.5, yoff=yo).to_2d()).to_3d() + V((0, 0, z)))
                      for j in range(n)])
    mb.loft(rings, "belt_leather", closed=True, v_range=(0.0, 0.5))
    # buckle plate at the front
    y = -0.123 - 0.011 + 0.004 - 0.004
    bx, bz, bw, bh, bd = 0.0, 1.032, 0.024, 0.032, 0.006
    corners = [V((bx + dx * bw, y - (bd if f else 0), bz + dz * bh))
               for f in (0, 1) for dz in (-1, 1) for dx in (-1, 1)]
    ids = [mb.add_vert(c) for c in corners]
    quads = [(4, 5, 7, 6), (0, 4, 6, 2), (1, 3, 7, 5), (2, 6, 7, 3), (0, 1, 5, 4)]
    for q in quads:
        mb.add_face([ids[k] for k in q], [(0.6, 0.6), (0.7, 0.6), (0.7, 0.7), (0.6, 0.7)], "brass", smooth=False)
    # hanging strap end
    return mb.build("Belt" + suffix, col)


def build_helmet(col, suffix):
    mb = MeshBuilder()
    n = 32
    yc = -0.004
    z0 = 1.700

    def ring(a, b, z, yo=yc):
        return [V((math.cos(t) * a, math.sin(t) * b + yo, z))
                for t in (-math.pi / 2 + TAU * j / n for j in range(n))]
    # brow band (rolled)
    band = [ring(0.091, 0.106, z0 - 0.018), ring(0.097, 0.112, z0 - 0.012), ring(0.098, 0.113, z0 + 0.012),
            ring(0.092, 0.107, z0 + 0.020)]
    mb.loft(band, "helmet_iron", closed=True, u_range=(0.0, 1.0), v_range=(0.0, 0.12))
    # The bowl first swells above the brow, then its silhouette changes
    # curvature as it narrows into a point. The old ellipse-like ogive kept
    # stretching the round dome upward, giving it a cucumber shape.
    dome = []
    profile = (1.00, 1.06, 1.11, 1.12, 1.10, 1.00,
               0.80, 0.56, 0.36, 0.18, 0.015)
    steps = len(profile) - 1
    H = 0.135
    for k, f in enumerate(profile):
        t = k / steps
        z = z0 + 0.020 + H * t
        r = []
        for j in range(n):
            th = -math.pi / 2 + TAU * j / n
            ridge = 1.0 + (0.035 if j % 8 == 0 and k < steps else 0.0)
            r.append(V((math.cos(th) * 0.091 * f * ridge, math.sin(th) * 0.106 * f * ridge + yc - 0.004 * t, z)))
        dome.append(r)
    mb.loft(dome, "helmet_iron", closed=True, u_range=(0.0, 1.0), v_range=(0.12, 0.6), cap_end=True)
    # mail aventail: hangs from under the band round the sides and back, face left open
    an = 25
    arings = []
    prof = [(z0 - 0.014, 0.093, 0.108), (1.64, 0.100, 0.114), (1.58, 0.110, 0.120),
            (1.53, 0.128, 0.130), (1.49, 0.150, 0.138)]
    dense = []
    for k in range(len(prof) - 1):
        for q in range(3):
            t = q / 3
            dense.append(tuple(lerp(prof[k][c], prof[k + 1][c], t) for c in range(3)))
    dense.append(prof[-1])
    for r_i, (z, a, b) in enumerate(dense):
        bump = 1.0 + (0.03 if r_i % 2 else 0.0)
        a, b = a * bump, b * bump
        rr = []
        for j in range(an):
            th = lerp(-math.pi / 2 + math.radians(52), -math.pi / 2 + TAU - math.radians(52), j / (an - 1))
            x, y = math.cos(th) * a, math.sin(th) * b + yc
            # cheek flaps come forward a little lower down
            rr.append(V((x, y, z)))
        arings.append(rr)
    mb.loft(arings, "mail", closed=False, u_range=(0.0, 1.0), v_range=(0.66, 1.0))
    mb.scale_about(HEAD_PIVOT, HEAD_SCALE)
    return mb.build("Helmet" + suffix, col)


BOOT_NODES = []
for _s in ("L", "R"):
    BOOT_NODES += [
        # The root is hidden under the mail skirt instead of ending in an
        # exposed flat calf cap. A narrower below-knee station, full calf,
        # and distinct ankle describe a bent human leg through the leather.
        ("boot_knee." + _s, None, 0.075, 0.077),
        ("boot_below_knee." + _s, "boot_knee." + _s, 0.067, 0.069),
        ("calf." + _s, "boot_below_knee." + _s, 0.080, 0.081),
        ("boot_mid." + _s, "calf." + _s, 0.067, 0.069),
        ("boot_lower." + _s, "boot_mid." + _s, 0.055, 0.058),
        ("ankle." + _s, "boot_lower." + _s, 0.050, 0.053),
        ("heel." + _s, "ankle." + _s, 0.046, 0.041),
        ("instep." + _s, "ankle." + _s, 0.059, 0.039),
        ("ball." + _s, "instep." + _s, 0.060, 0.033),
        ("toe." + _s, "ball." + _s, 0.043, 0.027),
    ]


def build_boots(J, col, suffix):
    obs = []
    for s in ("L", "R"):
        nodes = [nd for nd in BOOT_NODES if nd[0].endswith("." + s)]
        Jb = dict(J)
        knee, ankle = J["knee." + s], J["ankle." + s]
        Jb["boot_knee." + s] = knee + V((0, -0.008, 0.015))
        Jb["boot_below_knee." + s] = knee.lerp(ankle, 0.20) + V((0, 0.006, 0))
        Jb["calf." + s] = J["calf." + s] + V((0, 0.012, 0.025))
        calf = Jb["calf." + s]
        Jb["boot_mid." + s] = calf.lerp(ankle, 0.43) + V((0, 0.008, 0))
        Jb["boot_lower." + s] = calf.lerp(ankle, 0.72)
        Jb["heel." + s] = J["heel." + s] + V((0, 0.01, -0.005))
        Jb["instep." + s] = ankle.lerp(J["ball." + s], 0.55) + V((0, -0.012, 0.005))
        Jb["ball." + s] = J["ball." + s] + V((0, -0.005, 0.0))
        Jb["toe." + s] = J["toe." + s] + V((0, -0.004, 0.0))
        obs.append(skin_object("Boot." + s + suffix, nodes, Jb, col, subdiv=2))
    # flatten soles to the ground, add material, join
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        for v in o.data.vertices:
            if v.co.z < 0.0:
                v.co.z = 0.0
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    ob = obs[0]
    ob.name = "Boots" + suffix
    ob.data.name = "Boots" + suffix
    ob.data.materials.append(get_mat("boots_leather"))
    ob.select_set(False)
    smart_uv(ob)
    return ob


def build_shield(col, name="Shield"):
    """Tall oval skoutarion, curved, with rim, boss and wooden back. Local origin = centre."""
    mb = MeshBuilder()
    A, C = 0.30, 0.54          # half width, half height
    D = 0.055                  # convex depth at the centre
    CURVE = 0.10               # extra horizontal wrap (cylindrical)
    T = 0.016                  # board thickness
    n, K = 48, 9

    def surf(f, th, back=False):
        x, z = A * f * math.cos(th), C * f * math.sin(th)
        y = -D * (1.0 - f * f) + CURVE * (x / A) ** 2
        if back:
            y += T
        return V((x, y, z))

    def puv(p, back=False):
        u = 0.5 + p.x / (2.05 * A)
        v = 0.5 + p.z / (2.05 * C)
        return (u * 0.5 + (0.5 if back else 0.0), v)

    RIM = 0.93
    fs = [0.12 + (RIM - 0.12) * k / (K - 1) for k in range(K)] + [0.965, 1.0]
    rings = [[surf(f, TAU * j / n) for j in range(n)] for f in fs]
    idx = [[mb.add_vert(p) for p in r] for r in rings]
    for i in range(len(fs) - 1):
        for j in range(n):
            j2 = (j + 1) % n
            f = [idx[i][j], idx[i + 1][j], idx[i + 1][j2], idx[i][j2]]
            uv = [puv(rings[i][j]), puv(rings[i + 1][j]), puv(rings[i + 1][j2]), puv(rings[i][j2])]
            mb.add_face(f, uv, "team_colour" if fs[i + 1] <= RIM + 1e-6 else "shield_rim")
    # boss (iron dome) filling the centre hole
    bn = n
    boss_r = [(0.12, 0.0), (0.105, 0.012), (0.075, 0.03), (0.035, 0.04)]
    brings = []
    for f, h in boss_r:
        brings.append([surf(f, TAU * j / bn) + V((0, -h, 0)) for j in range(bn)])
    bidx = [[mb.add_vert(p) for p in r] for r in brings[1:]]
    bidx = [idx[0]] + bidx
    for i in range(len(bidx) - 1):
        for j in range(bn):
            j2 = (j + 1) % bn
            pts = [brings[i][j], brings[i + 1][j], brings[i + 1][j2], brings[i][j2]]
            mb.add_face([bidx[i][j], bidx[i + 1][j], bidx[i + 1][j2], bidx[i][j2]],
                        [(0.9 + 0.08 * p.x / 0.04, 0.9 + 0.08 * p.z / 0.07) for p in pts], "shield_boss_iron")
    tip = mb.add_vert(surf(0, 0) + V((0, -0.046, 0)))
    for j in range(bn):
        j2 = (j + 1) % bn
        mb.add_face([bidx[-1][j], tip, bidx[-1][j2]], [(0.9, 0.9)] * 3, "shield_boss_iron")
    # rim roll: a proud edge wrapping round from the front to the back
    outer = rings[-1]
    rr = [outer,
          [surf(1.0, TAU * j / n) + V((0, 0.0, 0)) * 0 + (surf(1.0, TAU * j / n) - V((0, surf(1.0, TAU * j / n).y, 0))).normalized() * 0.006 + V((0, T * 0.5, 0)) for j in range(n)],
          [surf(1.0, TAU * j / n, back=True) for j in range(n)]]
    ridx = [idx[-1]] + [[mb.add_vert(p) for p in r] for r in rr[1:]]
    for i in range(2):
        for j in range(n):
            j2 = (j + 1) % n
            mb.add_face([ridx[i][j], ridx[i + 1][j], ridx[i + 1][j2], ridx[i][j2]],
                        [(0.02 + 0.96 * j / n, 0.0 + 0.01 * i), (0.02 + 0.96 * j / n, 0.01 + 0.01 * i),
                         (0.02 + 0.96 * (j + 1) / n, 0.01 + 0.01 * i), (0.02 + 0.96 * (j + 1) / n, 0.01 * i)],
                        "shield_rim")
    # wooden back (reversed winding), closed with a centre fan
    bfs = [0.0] + fs
    brings2 = [[surf(max(f, 1e-4), TAU * j / n, back=True) for j in range(n)] for f in bfs[1:]]
    bidx2 = [[mb.add_vert(p) for p in r] for r in brings2[:-1]] + [ridx[-1]]
    for i in range(len(bidx2) - 1):
        for j in range(n):
            j2 = (j + 1) % n
            pts = [brings2[i][j], brings2[i][j2], brings2[i + 1][j2], brings2[i + 1][j]]
            mb.add_face([bidx2[i][j], bidx2[i][j2], bidx2[i + 1][j2], bidx2[i + 1][j]],
                        [puv(p, True) for p in pts], "shield_back_wood")
    c = mb.add_vert(surf(0, 0, back=True))
    for j in range(n):
        j2 = (j + 1) % n
        mb.add_face([bidx2[0][j2], bidx2[0][j], c], [puv(brings2[0][j2], True), puv(brings2[0][j], True), (0.75, 0.5)],
                    "shield_back_wood")
    # forearm strap and hand grip on the back
    def bar(x0, x1, z, h, d, mat):
        y = surf(0, 0, back=True).y + CURVE * 0.0
        pts = []
        for x in (x0, x1):
            yb = surf(abs(x) / A, 0, back=True).y
            for dz in (-h, h):
                pts += [V((x, yb, z + dz)), V((x, yb + d, z + dz))]
        ids = [mb.add_vert(p) for p in pts]
        # 0: x0 -h back, 1: x0 -h out, 2: x0 +h back, 3: x0 +h out, 4..7 same for x1
        for q in ((1, 5, 7, 3), (0, 1, 3, 2), (4, 6, 7, 5), (2, 3, 7, 6), (0, 4, 5, 1)):
            mb.add_face([ids[k] for k in q], [(0.95, 0.95), (0.97, 0.95), (0.97, 0.97), (0.95, 0.97)], mat, smooth=False)
    bar(-0.12, 0.16, 0.12, 0.018, 0.035, "belt_leather")    # forearm strap
    bar(-0.16, -0.07, 0.10, 0.014, 0.03, "belt_leather")    # hand grip
    return mb.build(name, col)


def build_spear(col, name="Spear"):
    """Kontarion: ~2.75 m. Local origin = butt, spear along +Z."""
    mb = MeshBuilder()
    LEN_SHAFT = 2.44
    n = 8
    # butt ferrule
    fer = [(0.004, 0.0), (0.012, 0.02), (0.018, 0.07), (0.019, 0.08)]
    rings = [[V((math.cos(TAU * j / n) * r, math.sin(TAU * j / n) * r, z)) for j in range(n)] for r, z in fer]
    mb.loft(rings, "spear_iron", closed=True, u_range=(0.0, 0.25), v_range=(0.0, 0.05), cap_start=True)
    # shaft (slight taper)
    shaft = [(0.0165, 0.08), (0.0165, 0.8), (0.0158, 1.6), (0.0150, LEN_SHAFT)]
    rings = [[V((math.cos(TAU * j / n) * r, math.sin(TAU * j / n) * r, z)) for j in range(n)] for r, z in shaft]
    mb.loft(rings, "spear_wood", closed=True, u_range=(0.25, 0.5), v_range=(0.0, 1.0))
    # socket
    sock = [(0.017, LEN_SHAFT - 0.005), (0.018, LEN_SHAFT + 0.02), (0.0145, LEN_SHAFT + 0.09),
            (0.011, LEN_SHAFT + 0.12)]
    rings = [[V((math.cos(TAU * j / n) * r, math.sin(TAU * j / n) * r, z)) for j in range(n)] for r, z in sock]
    mb.loft(rings, "spear_iron", closed=True, u_range=(0.5, 0.75), v_range=(0.0, 0.1))
    # leaf-shaped blade with a diamond section (ridge along the middle)
    BL = 0.30
    z0 = LEN_SHAFT + 0.12
    rings = []
    steps = 10
    for k in range(steps + 1):
        t = k / steps
        w = 0.043 * math.sin(math.pi * min(1.0, t ** 0.75)) ** 0.85 + 0.009 * (1 - t)
        th_ = 0.009 * (1 - t) + 0.003 * math.sin(math.pi * t)
        z = z0 + BL * t
        rings.append([V((w, 0, z)), V((w * 0.45, th_ * 0.8, z)), V((0, th_, z)), V((-w * 0.45, th_ * 0.8, z)),
                      V((-w, 0, z)), V((-w * 0.45, -th_ * 0.8, z)), V((0, -th_, z)), V((w * 0.45, -th_ * 0.8, z))])
    rings.pop()
    ridx = mb.loft(rings, "spear_iron", closed=True, u_range=(0.75, 1.0), v_range=(0.0, 1.0), smooth=False,
                   cap_start=True)
    tip = mb.add_vert(V((0, 0, z0 + BL)))
    last = ridx[-1]
    for j in range(8):
        mb.add_face([last[j], last[(j + 1) % 8], tip], [(0.9, 0.99), (0.95, 0.99), (0.92, 1.0)], "spear_iron", smooth=False)
    return mb.build(name, col)


# --------------------------------------------------------------------------- assembly

def new_collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def build_figure(J, col, suffix):
    parts = {}
    parts["Body"] = build_body(J, col, suffix)
    parts["Mail"] = build_mail(J, col, suffix)
    parts["Coat"] = build_coat(J, col, suffix)
    parts["Armor"] = build_armor(col, suffix)
    parts["Belt"] = build_belt(col, suffix)
    parts["Helmet"] = build_helmet(col, suffix)
    parts["Boots"] = build_boots(J, col, suffix)
    torso_end = parts["Coat"]["torso_end"]
    left_sleeve_end = parts["Coat"]["left_sleeve_end"]

    def coat_regions(vertex_index):
        if vertex_index < torso_end:
            return ("pelvis", "spine", "chest", "neck")
        side = "L" if vertex_index < left_sleeve_end else "R"
        return ("chest", "shoulder." + side, "upper_arm." + side,
                "forearm." + side, "hand." + side)

    allowed = {
        "Body": None,
        "Mail": {"pelvis", "spine", "chest"},
        "Coat": coat_regions,
        "Armor": {"pelvis", "spine", "chest"},
        "Belt": {"pelvis", "spine"},
        "Helmet": {"head"},
        "Boots": {"shin.L", "shin.R", "foot.L", "foot.R"},
    }
    for k, ob in parts.items():
        assign_region_groups(ob, J, allowed[k])
    return parts


def tri_count(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    IMAGE_CACHE.clear()
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    rest = skeleton("rest")
    hold = skeleton("hold")

    col_main = new_collection("Hoplite")
    col_props = new_collection("Hoplite_Props")
    col_hold = new_collection("Hoplite_HoldPose_Preview")

    main_parts = build_figure(rest, col_main, "")
    hold_parts = build_figure(hold, col_hold, "_hold")

    spear = build_spear(col_props)
    shield = build_shield(col_props)

    # place props for the hold pose
    grip = hold["spear_grip"]
    d = V((0.0, -0.10, 1.0)).normalized()
    butt = grip - d * (grip.z / d.z)
    spear.location = butt
    spear.rotation_mode = "QUATERNION"
    spear.rotation_quaternion = V((0, 0, 1)).rotation_difference(d)
    shield.location = V((0.105, -0.275, 1.06))
    shield.rotation_euler = (math.radians(-6), 0.0, math.radians(20))

    # rigging hints on the props
    spear["grip_offset_from_butt_m"] = round((grip - butt).length, 4)
    shield["note"] = "Face material slot 'team_colour' is a PROVISIONAL team-colour region."

    # Save a clean reusable A-pose. The review script enables the guard figure
    # and its separate equipment together when rendering the hold pose.
    lc = bpy.context.view_layer.layer_collection.children
    lc["Hoplite_HoldPose_Preview"].exclude = True
    lc["Hoplite_Props"].exclude = True

    stats = {"rest_pose": {}, "hold_preview": {}, "props": {}}
    for k, ob in main_parts.items():
        stats["rest_pose"][ob.name] = tri_count(ob)
    for k, ob in hold_parts.items():
        stats["hold_preview"][ob.name] = tri_count(ob)
    for ob in (spear, shield):
        stats["props"][ob.name] = tri_count(ob)
    stats["total_rest_plus_props"] = sum(stats["rest_pose"].values()) + sum(stats["props"].values())
    stats["materials"] = {ob.name: [m.name for m in ob.data.materials] for ob in list(main_parts.values()) + [spear, shield]}
    stats["dimensions_m"] = {ob.name: [round(x, 3) for x in ob.dimensions] for ob in list(main_parts.values()) + [spear, shield]}
    stats["blender"] = bpy.app.version_string
    with open(OUT_STATS, "w") as f:
        json.dump(stats, f, indent=2)
    print(json.dumps(stats, indent=2))

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, compress=True)
    print("saved", OUT_BLEND)


if __name__ == "__main__":
    main()
