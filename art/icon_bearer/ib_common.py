"""Icon Bearer (hoplite-actions, art/NIGHT_SHIFT.md evening task): shared setup, props and the left arm.

The unit (DESIGN.md): a support unit carrying a holy icon into battle; equipment a Byzantine-style sword
(spathion) and the icon carried as a standard. It runs on the Bedouin healer carrier
(art/hoplite/CARRIER_BEDOUIN_HEALER.md), which has no melee, so the sword stays sheathed at his left hip in
every state. The standard is our own: a pole with a crossbar and a cross finial and, hung from the crossbar, a
cloth banner in the team colour bearing the cross with four golden discs (build_icon; ib_banner.py moves the
cloth), held upright in the left hand in the B3 power grip (mirrored).

Every builder opens the Icon Bearer's outfit, never saved: outfit_icon_bearer_brass.blend here (ib_outfit.py:
the Fire Siphoner's brass lamellar coat and helmet from Sol's recipe, fixed in our copy where the coat met
the body, his own hands; the author, 2026-09-26), which replaced Sol's cloth and cap
(art/outfits/outfit_icon_bearer.blend); coat_checks() counts what still meets the coat. The pose tools are
the Hoplite B3 and Varangian B3 kits (art/hoplite/actions/, art/varangian/b3/), used read only: no bytecode
is written beside them and their outputs point here.

The look (the author, 2026-09-27: every helmet metallic): setup() makes the brass helmet polished metal and the
coat's plates and shoulder guards softer metal (metal_look), and every review renders as the in-game sprites do,
Cycles with the sprite rig (setup_render, in b1's place), since b1's Workbench shows no metal as metal
(review/helmet_look.png).
"""

import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True                 # read-only use of the shared tools: write nothing beside them

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402

HERE = Path(__file__).resolve().parent         # art/icon_bearer
ART = HERE.parent
sys.path.insert(0, str(ART / "varangian" / "b3"))
import var_common as vc  # noqa: E402
from var_common import b1, b2, b3, uvec  # noqa: E402,F401

DATA, WORK, REVIEW = HERE / "data", HERE / "_work", HERE / "review"
b1.DATA, b1.WORK, b1.REVIEW = DATA, WORK, REVIEW
b2.DATA, b2.WORK = DATA, WORK
vc.DATA, vc.WORK, vc.REVIEW = DATA, WORK, REVIEW
OUTFIT = HERE / "outfit_icon_bearer_brass.blend"
PPM_GAME = vc.PPM_GAME

# the standard (the author, 2026-09-27: "for the Icon Bearer, the standard he's carrying should it not be the cross with
# the disks?"): a pole with an iron ferrule, a gold crossbar at the top and a gold cross finial above it, and hung from
# the crossbar a cloth banner, a bandon: a square field in the team colour with three short streamers, bearing the
# cross with four golden discs (art/shared_gear/shield_icons: four_discs_cross) in gold. Object space: origin at the
# left fist's grip, +Z up the pole, X along the crossbar (his left-right when unturned), -Y forward, the way he faces.
# The cloth hangs just in front of the pole (-Y) and faces forward (the author, 2026-09-27: "The icon Bearer holds the
# banner backwards"): from the front the cross and discs are unobstructed and the pole is behind the cloth; the
# crossbar reaches forward to it. When the standard falls it lands with +Y up (every death does), so the cloth lies
# under it on the ground. 1.62 m from butt to finial, gripped 0.30 m above the butt; the banner fills the old painted
# panel's place.
ICON = {"grip_z": 0.30, "pole_r": 0.021, "bar_z": 1.165, "bar_w": 0.44, "banner": [0.40, 0.40, 0.12], "finial": 0.14}
# the cloth: a lattice of nodes `step` apart (cols x rows over the field, three streamers below it, each three nodes
# wide for two rows and a tip), its top row pinned under the crossbar's front edge, `hang` below the bar's middle at
# depth y, so the cloth swings below the bar and never through it; the render mesh is finer (mesh_step) and carries
# the emblem's outline, each of its vertices a fixed blend of the lattice nodes round it
BANNER = {"step": 0.04, "cols": 11, "rows": 11, "tails": [[0, 2], [4, 6], [8, 10]], "tail_rows": 3, "y": -0.042,
          "hang": 0.020, "mesh_step": 0.012}
POLE_L = uvec(fwd=-0.3, right=-0.7, up=-1.0).normalized()      # the left elbow: down, out and back


# --------------------------------------------------------------------------- props

def build_icon(ctx, name="IB_Icon_Standard"):
    """The standard: a wooden pole with an iron ferrule, a gold crossbar at the top and a gold cross finial above it
    (one object, `name`), and the banner hung from the crossbar (its child IB_Banner, build_banner), at rest. Returns
    the standard; pose_banner shapes the cloth for a frame."""
    wood = vc.material("IB_Pole_Wood", (0.36, 0.22, 0.11, 1.0))
    gold = vc.material("IB_Gold", (0.86, 0.64, 0.20, 1.0), metallic=0.8, roughness=0.35)
    iron = vc.material("IB_Iron", (0.45, 0.45, 0.47, 1.0), metallic=0.7)
    mb = vc.MeshBuilder()
    g, r, zb, half = ICON["grip_z"], ICON["pole_r"], ICON["bar_z"], ICON["bar_w"] / 2
    ft = zb + 0.018 + ICON["finial"]
    mb.tube(-g, zb, r * 1.05, r * 0.95, 0, n=10)                                 # the pole up to the crossbar
    mb.tube(-g - 0.005, -g + 0.04, r * 1.25, r * 1.2, 2, n=10)                   # ferrule
    mb.box(-half, half, -0.038, 0.018, zb - 0.018, zb + 0.018, 1)                # the crossbar, the cloth before it
    mb.box(-0.013, 0.013, -0.013, 0.013, zb + 0.018, ft, 1)                      # the cross finial
    mb.box(-0.06, 0.06, -0.013, 0.013, ft - 0.055, ft - 0.03, 1)
    icon = vc.mesh_object(ctx, name, mb.v, mb.f, [wood, gold, iron], mb.m)
    build_banner(ctx, icon)
    return icon


# --------------------------------------------------------------------------- the banner

TEAM_BASE, TEAM_STRENGTH = 0.67, 0.76          # the neutral albedo (linear) and the team mask's strength, as the atlas
PALETTE = {"red": (0.800, 0.109, 0.219), "blue": (0.058, 0.572, 0.831)}   # the game's palettes 1 and 2
_BANNERS = {}                                   # banner object name -> (node index per vertex, weights, rest nodes)


def banner_lattice():
    """The cloth's lattice: rest positions in icon space (N, 3), (u, v) across and down in metres (N, 2), the pinned
    top row (N,), and its faces over node indices (the field's quads, the streamers' quads and tip triangles)."""
    s, cols, rows, tail_rows = BANNER["step"], BANNER["cols"], BANNER["rows"], BANNER["tail_rows"]
    at, uv = {}, []

    def node(r, c):
        at[(r, c)] = len(uv)
        uv.append((s * c, s * r))

    for r in range(rows):
        for c in range(cols):
            node(r, c)
    tips = []
    for c0, c2 in BANNER["tails"]:
        for r in range(rows, rows + tail_rows - 1):
            for c in range(c0, c2 + 1):
                node(r, c)
        node(rows + tail_rows - 1, (c0 + c2) // 2)
        tips.append((c0, c2))
    faces = [(at[(r, c)], at[(r, c + 1)], at[(r + 1, c + 1)], at[(r + 1, c)])
             for r in range(rows - 1) for c in range(cols - 1)]
    for c0, c2 in tips:
        for r in range(rows - 1, rows + tail_rows - 2):
            faces += [(at[(r, c)], at[(r, c + 1)], at[(r + 1, c + 1)], at[(r + 1, c)]) for c in range(c0, c2)]
        r, c1, tip = rows + tail_rows - 2, (c0 + c2) // 2, at[(rows + tail_rows - 1, (c0 + c2) // 2)]
        faces += [(at[(r, c0)], at[(r, c1)], tip), (at[(r, c1)], at[(r, c2)], tip)]
    uv = np.array(uv)
    rest = np.column_stack([uv[:, 0] - s * (cols - 1) / 2, np.full(len(uv), BANNER["y"]),
                            ICON["bar_z"] - BANNER["hang"] - uv[:, 1]])
    return rest, uv, uv[:, 1] == 0.0, faces


def _emblem(width, height):
    """The cross with four golden discs in the field's (u, v), as art/shared_gear/shield_icons draws four_discs_cross:
    arms 150 wide reaching 420 and discs 105 across at (+-245, +-245) on a 1024 canvas, fitted so the discs' outer
    edge is 440 from the centre, the canvas as tall as the field. Returns (the cross's outline, the four discs)."""
    k = 440.0 / (245.0 * math.sqrt(2.0) + 105.0) * height / 1024.0
    cu, cv = width / 2, height / 2
    a, reach = 75.0 * k, 420.0 * k
    cross = [(-a, -reach), (a, -reach), (a, -a), (reach, -a), (reach, a), (a, a), (a, reach), (-a, reach), (-a, a),
             (-reach, a), (-reach, -a), (-a, -a)]
    discs = [[(cu + sx * 245.0 * k + 105.0 * k * math.cos(2 * math.pi * i / 28),
               cv + sy * 245.0 * k + 105.0 * k * math.sin(2 * math.pi * i / 28)) for i in range(28)]
             for sx in (-1, 1) for sy in (-1, 1)]
    return [(cu + x, cv + y) for x, y in cross], discs


def banner_mesh():
    """The render mesh in the lattice's (u, v): the banner's outline and the emblem's outlines, each cut into pieces no
    longer than mesh_step, and points mesh_step apart, triangulated together (mathutils.geometry.delaunay_2d_cdt), so
    no triangle is much longer than mesh_step (a long one could cut the pole where the cloth presses on it); each
    triangle the field's (0) or the emblem's (1); and per vertex the lattice nodes and weights that place it (bilinear
    in a quad, barycentric in a tip)."""
    from mathutils.geometry import delaunay_2d_cdt
    _rest, uv, _pin, faces = banner_lattice()
    s, cols, rows, tail_rows = BANNER["step"], BANNER["cols"], BANNER["rows"], BANNER["tail_rows"]
    step = BANNER["mesh_step"]

    def dense(loop):
        out = []
        for i, p in enumerate(loop):
            q = loop[(i + 1) % len(loop)]
            n = max(1, math.ceil(math.dist(p, q) / step - 1e-9))
            out += [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n)]
        return out
    width, height = s * (cols - 1), s * (rows - 1)
    outline = [(0.0, 0.0), (width, 0.0)]
    for c0, c2 in reversed(BANNER["tails"]):                     # along the bottom, right to left, round each streamer
        u0, u1, u2 = s * c0, s * (c0 + c2) / 2, s * c2
        outline += [(u2, height), (u2, height + s * (tail_rows - 1)), (u1, height + s * tail_rows),
                    (u0, height + s * (tail_rows - 1)), (u0, height)]
    outline = [p for i, p in enumerate(outline) if i == 0 or (abs(p[0] - outline[i - 1][0]) > 1e-9
                                                             or abs(p[1] - outline[i - 1][1]) > 1e-9)]
    if abs(outline[-1][0]) < 1e-9 and abs(outline[-1][1]) < 1e-9:
        outline.pop()
    cross, discs = _emblem(width, height)
    loops = [dense(loop) for loop in [outline, cross] + discs]
    verts, edges, polys = [], [], []
    for loop in loops:
        base = len(verts)
        verts += [Vector(p) for p in loop]
        edges += [(base + i, base + (i + 1) % len(loop)) for i in range(len(loop))]
        polys.append(list(range(base, base + len(loop))))
    edge_pts = np.array([[verts[a].x, verts[a].y, verts[b].x, verts[b].y] for a, b in edges])

    def clear(p):                                                 # a filler point off every outline
        d = edge_pts[:, 2:] - edge_pts[:, :2]
        t = np.clip(((p - edge_pts[:, :2]) * d).sum(1) / np.maximum((d * d).sum(1), 1e-12), 0.0, 1.0)
        return np.min(np.linalg.norm(edge_pts[:, :2] + d * t[:, None] - p, axis=1)) > 0.35 * step

    for vv in np.arange(step / 2, height + s * tail_rows, step):
        for u in np.arange(step / 2, width, step):
            p = np.array([u, vv])
            if _inside(outline, p) and clear(p):
                verts.append(Vector(p))
    co, _e, polys_out, _ov, _oe, orig = delaunay_2d_cdt(verts, edges, polys, 1, 1e-7)
    co = np.array([[v.x, v.y] for v in co])
    tris, mat = [], []
    for f, o in zip(polys_out, orig):                             # a fan where a face is not a triangle
        emblem = 1 if any(k > 0 for k in o) else 0
        for j in range(1, len(f) - 1):
            tris.append((f[0], f[j], f[j + 1]))
            mat.append(emblem)
    idx, wts = np.zeros((len(co), 4), dtype=int), np.zeros((len(co), 4))
    cells = [(f, uv[list(f)]) for f in faces]
    for i, p in enumerate(co):
        for f, corners in cells:
            w = _weights(corners, p)
            if w is not None:
                idx[i, :len(f)], wts[i, :len(f)] = f, w
                break
        else:
            raise RuntimeError(f"banner mesh vertex {p} lies in no lattice face")
    return co, tris, mat, idx, wts


def _inside(poly, p):
    """Even-odd point in polygon."""
    x, y, inside = p[0], p[1], False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            inside = not inside
    return inside


def _weights(corners, p, eps=1e-6):
    """p's weights in a lattice face: bilinear in an axis-aligned quad, barycentric in a triangle; None outside."""
    if len(corners) == 4:
        (u0, v0), (u1, _), (_, v1) = corners[0], corners[1], corners[2]
        if not (min(u0, u1) - eps <= p[0] <= max(u0, u1) + eps and min(v0, v1) - eps <= p[1] <= max(v0, v1) + eps):
            return None
        a, b = (p[0] - u0) / (u1 - u0), (p[1] - v0) / (v1 - v0)
        return [(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b]
    (x0, y0), (x1, y1), (x2, y2) = corners
    det = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    l0 = ((y1 - y2) * (p[0] - x2) + (x2 - x1) * (p[1] - y2)) / det
    l1 = ((y2 - y0) * (p[0] - x2) + (x0 - x2) * (p[1] - y2)) / det
    l2 = 1.0 - l0 - l1
    return [l0, l1, l2] if min(l0, l1, l2) >= -eps else None


def build_banner(ctx, icon, name="IB_Banner"):
    """The banner: the render mesh (banner_mesh) at rest, parented to the standard (it follows the standard's matrix);
    the field in IB_Banner_Team (neutral albedo TEAM_BASE, team_colour = 1 on the material and the object, as the
    atlas's colour and mask passes want it) and the emblem in IB_Banner_Gold, not team colour."""
    rest, _uv, _pin, _faces = banner_lattice()
    co, tris, mat, idx, wts = banner_mesh()
    team = vc.material("IB_Banner_Team", (TEAM_BASE, TEAM_BASE, TEAM_BASE, 1.0), roughness=0.85)
    team["team_colour"] = 1.0
    gold = vc.material("IB_Banner_Gold", (0.86, 0.64, 0.20, 1.0), metallic=0.6, roughness=0.45)
    me = bpy.data.meshes.new(name + "_Mesh")
    verts = (wts[:, :, None] * rest[idx]).sum(1)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(t) for t in tris])
    me.materials.append(team)
    me.materials.append(gold)
    for poly, m in zip(me.polygons, mat):
        poly.material_index = m
        poly.use_smooth = True
    me.update()
    obj = bpy.data.objects.new(name, me)
    ctx.scene.collection.objects.link(obj)
    obj.parent = icon
    obj.matrix_parent_inverse = Matrix()
    obj["team_colour"] = 1.0
    ctx.meshes.append(obj)
    _BANNERS[obj.name] = (idx, wts, rest)
    return obj


def banner_of(icon):
    return next(o for o in icon.children if o.name in _BANNERS)


POLE_CLEAR = ICON["pole_r"] * 1.05 + 0.006     # the render mesh is kept this far off the pole's axis


def pose_banner(icon, nodes=None):
    """Shape the standard's banner from its lattice nodes in icon space (a flat list of x, y, z per node as the state
    data keep them, per frame, under "banner_nodes_icon_space"; None: at rest). The lattice is coarser than the pole:
    where the cloth presses on the pole, a vertex blended between two nodes can fall inside it, and goes out to
    POLE_CLEAR on the cloth's side of the pole (the cloth is never behind it, ib_banner.py), so that no two
    neighbours go round it by different sides."""
    obj = banner_of(icon)
    idx, wts, rest = _BANNERS[obj.name]
    n = rest if nodes is None else np.asarray(nodes, dtype=float).reshape(-1, 3)
    co = (wts[:, :, None] * n[idx]).sum(1)
    rad = np.hypot(co[:, 0], co[:, 1])
    inside = (rad < POLE_CLEAR) & (co[:, 2] > -ICON["grip_z"]) & (co[:, 2] < ICON["bar_z"])
    if inside.any():
        co[inside, 1] = math.copysign(1.0, BANNER["y"]) * np.sqrt(POLE_CLEAR ** 2 - co[inside, 0] ** 2)
    obj.data.vertices.foreach_set("co", co.ravel())
    obj.data.update()


def banner_row(action, i):
    """Frame i's banner nodes from a state's action in the data (None when the data have none: the banner at rest)."""
    rows = action.get("banner_nodes_icon_space")
    return rows[i] if rows else None


def team_tint(team):
    """A team colour on the neutral cloth as the game's shader tints it (linear): base x ((1 - m) + m x team)."""
    def srgb(c):
        return 1.055 * c ** (1 / 2.4) - 0.055 if c > 0.0031308 else 12.92 * c

    def linear(c):
        return ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92
    return tuple(linear(srgb(TEAM_BASE) * ((1 - TEAM_STRENGTH) + TEAM_STRENGTH * t)) for t in PALETTE[team])


def tint_banner(team=None):
    """The banner's field in a team's colour as the game would show it ("red", "blue"), for the reviews; None: the
    neutral albedo the atlas renders."""
    m = bpy.data.materials["IB_Banner_Team"]
    rgb = (TEAM_BASE,) * 3 if team is None else team_tint(team)
    m.diffuse_color = (*rgb, 1.0)
    next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*rgb, 1.0)


class BannerHook:
    """A render hook round another (b2.PhaseObjects or the deaths' Hook): the props placed by it, then the banner shaped
    from `rows` (per frame, as `index` maps the hook's frame to the rows); restore() puts the banner back at rest."""

    def __init__(self, hook, icon, rows, index=None):
        self.hook, self.icon, self.rows, self.index = hook, icon, rows, index

    def __call__(self, i):
        self.hook(i)
        pose_banner(self.icon, self.rows[self.index(i) if self.index else i])
        bpy.context.view_layer.update()

    def restore(self, *args, **kwargs):
        self.hook.restore(*args, **kwargs)
        pose_banner(self.icon, None)
        bpy.context.view_layer.update()


def build_scabbard(ctx, name="IB_Scabbard"):
    """A plain leather scabbard for the spathion (its blade 0.07-0.91 m down the sword's +Z), iron chape."""
    leather = vc.material("IB_Scabbard_Leather", (0.20, 0.12, 0.07, 1.0))
    iron = vc.material("IB_Iron", (0.45, 0.45, 0.47, 1.0), metallic=0.7)
    mb = vc.MeshBuilder()
    L = vc.SWORD["blade"] + vc.SWORD["guard_z"] + 0.022
    mb.slab([(-0.038, 0.067), (0.038, 0.067), (0.029, L - 0.03), (0.0, L + 0.02), (-0.029, L - 0.03)], 0.012, 0)
    mb.box(-0.014, 0.014, -0.032, 0.032, L - 0.05, L + 0.025, 1)
    return vc.mesh_object(ctx, name, mb.v, mb.f, [leather, iron], mb.m)


# the sword's grip and blade direction standing: the hilt low and forward at the left hip, below and in front
# of the left elbow (which hangs at the side while the fist holds the icon), the blade 25 deg back and a
# little out, clear of the calf as the leg swings back in the run
SWORD_AT = {"grip": uvec(fwd=0.08, right=-0.22, up=0.88), "blade": uvec(fwd=-0.42, right=-0.13, up=-0.90)}


def attach_sword(ctx):
    """The spathion sheathed at his left hip, hilt forward of the hip, blade down and back; bone-parented to
    the pelvis on the current (standing) pose. The spathion is var_common's procedural sword, the one every
    state was built with, asked for by its procedural name so that no downloaded model can take its place
    (var_common's shared builders briefly returned the Varangian's downloaded models, ccfa671 to 4f856bd).
    Returns (sword, scabbard)."""
    frame = Matrix.Translation(SWORD_AT["grip"]) @ _frame_rot(SWORD_AT["blade"], uvec(fwd=1.0))
    out = []
    for obj in (vc.build_sword_procedural(ctx, "IB_Spathion"), build_scabbard(ctx)):
        obj.parent, obj.parent_type, obj.parent_bone = ctx.rig, "BONE", "pelvis"
        obj.matrix_parent_inverse = Matrix()
        pb = ctx.rig.pose.bones["pelvis"]
        tail = ctx.rig.matrix_world @ pb.matrix @ Matrix.Translation((0.0, pb.bone.length, 0.0))
        obj.matrix_basis = tail.inverted() @ frame
        out.append(obj)
    bpy.context.view_layer.update()
    return out


def _frame_rot(z, y_hint):
    z = Vector(z).normalized()
    y = (Vector(y_hint) - z * Vector(y_hint).dot(z)).normalized()
    return Matrix((y.cross(z), y, z)).transposed().to_4x4()


# --------------------------------------------------------------------------- look

# the author (DESIGN.md, 2026-09-27): every troop's helmet looks metallic, a brass one keeping its brass colour.
# His coat is the Fire Siphoner's gold/brass lamellar, polished metal too but softer, as Sol's lamellar is on every
# unit (the lead, 2026-09-27): at the helmet's 0.9/0.3 its plates catch the key light in white blocks at the game
# scale (up to 7 px), at 0.6/0.45 in none (review/helmet_look.png).
METAL = {"helmet": (0.9, 0.3), "coat": (0.6, 0.45)}               # (metallic, roughness)
METAL_PARTS = {"Byzantine_Fitted_Helmet": ("helmet", ("IB_Brass_Helmet",)),
               "Sol_Lamellar_Plates": ("coat", ("Sol_Lamellar_Light", "Sol_Lamellar_Dark")),
               "Byzantine_Padded_Sleeve_L": ("coat", ("IB_Brass_Shoulder_L",)),
               "Byzantine_Padded_Sleeve_R": ("coat", ("IB_Brass_Shoulder_R",))}


def metal_look():
    """The brass helmet, plates and shoulder guards as polished metal (METAL per part), their brass colour kept, set at
    render time on the outfit's materials (the .blend is never saved): the Principled BSDF's metallic and
    roughness, which the sprites and the reviews render from (Cycles: setup_render), and the material's own
    display values (for a Workbench render). setup() calls it. Returns {material: (metallic, roughness)
    before}."""
    before = {}
    for obj_name, (part, names) in METAL_PARTS.items():
        metallic, roughness = METAL[part]
        mats = {s.material.name: s.material for s in bpy.data.objects[obj_name].material_slots if s.material}
        for name in names:
            m = mats[name]
            bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            before[name] = (round(bsdf.inputs["Metallic"].default_value, 3),
                            round(bsdf.inputs["Roughness"].default_value, 3))
            bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = metallic, roughness
            m.metallic, m.roughness = metallic, roughness
            m.diffuse_color = bsdf.inputs["Base Color"].default_value
    return before


sys.path.insert(0, str(ART / "hoplite" / "sprites"))
import render_sprites as rs  # noqa: E402

SPRITE_CFG = json.loads((ART / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))
_B1_SETUP_RENDER = b1.setup_render


REVIEW_TEAM = "red"            # the reviews show the banner's field in palette 1; the atlas renders it neutral


def setup_render(ctx, transparent=True):
    """The reviews rendered as the in-game sprites are: Cycles with the sprite rig's key, fill and world
    (art/hoplite/sprites/sprite_config.json: render_sprites.setup_render and setup_lights), in b1's place for
    every Icon Bearer render. b1's Workbench reads no metal: it shows the brass as flat yellow, and with its
    specular lighting on it turns the brass olive and the cloth glossy (review/helmet_look.png). The banner's
    field is shown in REVIEW_TEAM's colour as the game tints it (tint_banner): its neutral albedo alone reads as
    a white flag."""
    rs.setup_render(SPRITE_CFG, SPRITE_CFG["render"]["samples"])
    rs.setup_lights(SPRITE_CFG, SPRITE_CFG["lighting"]["preset"])
    ctx.scene.render.film_transparent = transparent
    if "IB_Banner_Team" in bpy.data.materials:
        tint_banner(REVIEW_TEAM)


b1.setup_render = setup_render


# --------------------------------------------------------------------------- hands

def relaxed_right(ctx, share=0.3):
    """The empty right hand loosely curled: each digit `share` of the way from rest to the power grip."""
    for n, q in b2.DIGITS.items():
        ctx.finger_pose[n] = Quaternion().slerp(q, share)


def hand_rots(frame, rolls):
    base = np.array(b2._np(frame.to_3x3()))
    r = np.radians(np.asarray(rolls, dtype=float))
    rz = np.zeros((len(r), 3, 3))
    rz[:, 0, 0], rz[:, 0, 1], rz[:, 1, 0], rz[:, 1, 1], rz[:, 2, 2] = np.cos(r), -np.sin(r), np.sin(r), np.cos(r), 1.0
    return base @ rz


def left_fixed(ctx, pose, frame, roll, swivel, pole=POLE_L):
    """The left fist on the pole at `frame` (+Z up the pole, origin the grip) at a given turn about the pole
    and elbow swivel; applies the arm. Returns (pose, report)."""
    b1.apply_pose(ctx, pose)
    grip = frame.translation
    _n, val = b2.shaft_search(ctx, "l", grip, hand_rots(frame, [roll]), pole, [swivel])
    b2.apply_arm(ctx, "l", val)
    sock = vc.socket_world(ctx, "l")
    return b1.capture(ctx.rig), {"roll_deg": round(float(roll), 1), "swivel_deg": round(float(swivel), 1),
                                 "wrist_deg": round(b2.wrist_bend(ctx, "l"), 2),
                                 "knuckle_deg": round(vc.knuckle_deg(ctx, "l", frame.to_3x3().col[2]), 2),
                                 "miss_mm": round((sock.translation - grip).length * 1000, 1),
                                 "twist_deg": round(float(val["twist"]), 1), "bend_deg": round(float(val["bend"]), 1)}


def smooth_left(ctx, poses, frames, harmonics=2, pole=POLE_L, pole_weight=0.3):
    """The left arm over a loop without hopping between equally good arms (as b3_common.smooth_spear_arm
    for the spear hand): each sample's best turn on the pole and elbow swivel, fitted by a smooth loop,
    then every sample solved again at exactly those. Returns (poses, reports, first-pass reports)."""
    first = []
    for pose, frame in zip(poses, frames):
        b1.apply_pose(ctx, pose)
        best = b2.shaft_hand(ctx, "l", frame, pole, rolls=range(-180, 180, 10), swivels=range(-180, 180, 6),
                             pole_weight=pole_weight, limit=b2.WRIST_LIMIT - 0.5)
        first.append({"roll_deg": float(best["roll"]), "swivel_deg": float(best["swivel"])})
    rolls = b3.cyclic_smooth([f["roll_deg"] for f in first], harmonics)
    swivels = b3.cyclic_smooth([f["swivel_deg"] for f in first], harmonics)
    out, reps = [], []
    for pose, frame, r, s in zip(poses, frames, rolls, swivels):
        p, rep = left_fixed(ctx, pose, frame, r, s, pole)
        out.append(p)
        reps.append(rep)
    return out, reps, first


def path_left(ctx, poses, frames, pole=(-0.3, -0.7, -1.0), harmonics=6, window=8.0):
    """The left arm over a loop whose hold changes a lot (a raise): the fist's turn on the pole and the elbow
    swivel chosen for the whole loop at once (the Hoplite B3 dig's arm_path: each phase's arm cost plus a
    cost on turning the hand, swinging the elbow or twisting the forearm between phases), smoothed round the
    loop, and every phase solved again near them (the straightest wrist within `window` deg). Returns
    (poses, reports)."""
    import b3_dig as d3                          # read only; its settings are set here for the pole's grip
    d3.GRIP_AT = {"l": 0.0, "r": 0.0}
    d3.POLE = dict(d3.POLE, l=pole)
    d3.PATH_WEIGHTS = dict(d3.PATH_WEIGHTS, side=0.0)
    path = d3.arm_path(ctx, poses, frames, "l", [0.0] * len(poses))
    rolls = d3.loop_smooth([r for r, _w in path], harmonics)
    swivels = d3.loop_smooth([w for _r, w in path], harmonics)
    pole_v = uvec(*pole).normalized()
    out, reps = [], []
    for pose, frame, r, s in zip(poses, frames, rolls, swivels):
        if window:                               # the straightest wrist within `window` deg of the smooth loop
            b1.apply_pose(ctx, pose)
            rs, ss = np.arange(r - window, r + window + 0.1, 2.0), np.arange(s - window, s + window + 0.1, 2.0)
            n, val = b2.shaft_search(ctx, "l", frame.translation, hand_rots(frame, rs), pole_v, ss,
                                     limit=b2.WRIST_LIMIT - 0.5)
            r, s = float(rs[n]), float(val["swivel"])
        p, rep = left_fixed(ctx, pose, frame, r, s, pole_v)
        out.append(p)
        reps.append(rep)
    return out, reps


# --------------------------------------------------------------------------- checks

def visible_body(ctx):
    """The rendered body: skinned meshes and bone props not hidden (the outfit hides the Hoplite's helmet)."""
    return [o for o in ctx.skinned if not o.hide_render] + [o for o in ctx.props.values() if not o.hide_render]


def overlaps(ctx, prop, skip=()):
    return {o.name: n for o in visible_body(ctx) if o.name not in skip and o is not prop
            and (n := b2.overlap_count(prop, o))}


COAT = ("Sol_Lamellar_Coat", "Sol_Lamellar_Plates")


def coat_checks(ctx, hands=None):
    """Triangle pairs where the brass coat (shell or plates) meets any other rendered part, in the current
    pose; the arms mesh split into the left and right arm (`hands`: vc.hand_masks(ctx), when at hand).
    Empty when the coat is clear."""
    arms, masks = hands or vc.hand_masks(ctx)
    coat = [o for o in ctx.skinned if o.name in COAT and not o.hide_render]
    out = {}
    for c in coat:
        for o in visible_body(ctx):
            if o.name in COAT:
                continue
            if o == arms:
                for s in "lr":
                    if n := b2.overlap_count(c, arms, masks[f"arm_{s}"]):
                        out[f"{c.name}|arm_{s}"] = n
            elif n := b2.overlap_count(c, o):
                out[f"{c.name}|{o.name}"] = n
    return out


COAT_PARTS = {"arm_l": "left arm", "arm_r": "right arm", "Male_Peasant_Body": "tunic", "Male_Peasant_Legs": "legs",
              "Byzantine_Mail_Gorget": "mail collar", "Byzantine_Fitted_Helmet": "helmet",
              "Byzantine_Padded_Sleeve_L": "left sleeve", "Byzantine_Padded_Sleeve_R": "right sleeve",
              "CC0_Head_Only": "head"}


def coat_max(ck):
    """Per part the coat meets (shell and plates together), the most triangle pairs in any pose of the
    per-pose checks `ck` (each with a "coat" entry from coat_checks)."""
    out = {}
    for c in ck:
        per = {}
        for key, n in c["coat"].items():
            part = key.split("|", 1)[1]
            part = COAT_PARTS.get(part, part)
            per[part] = per.get(part, 0) + n
        for part, n in per.items():
            out[part] = max(out.get(part, 0), n)
    return out


def coat_note(ck, where):
    """The sheet's outfit note: what the coat meets (coat_max) and where (`where`, from the close renders)."""
    parts = ", ".join(f"{p} ({n})" for p, n in sorted(coat_max(ck).items()))
    return ("Outfit: the Fire Siphoner's brass lamellar coat and helmet (ib_outfit.py), his own hands. The coat "
            f"meets {parts} triangle pairs at most: {where}.")


def joint_steps(ctx, poses, cyclic=True):
    """The largest key-joint move between neighbouring poses, game px."""
    j = [b1.joints(ctx, p) for p in poses]
    n = len(j) if cyclic else len(j) - 1
    return [round(float(np.linalg.norm(j[(i + 1) % len(j)] - j[i], axis=1).max()) * PPM_GAME, 1) for i in range(n)]


# --------------------------------------------------------------------------- output

FINGER_POLICY = "left hand: the B3 power grip mirrored; right hand: 30 % of the way to it (relaxed)"


def save_state(state, actions, meta, finger_policy=FINGER_POLICY):
    """data/<state>.json: per action the frames, the body bones' local rotations (root and pelvis also
    locations) and the props' armature-space matrices per frame, and any extra rows (the banner's lattice per
    frame, "banner_nodes_icon_space"); the digits of both hands (DIGITS_NOW: a builder that changes a hand after
    setup() calls refresh_digits, and says so in `finger_policy`). actions: {name: (frames, poses, props[, extra])}."""
    DATA.mkdir(parents=True, exist_ok=True)
    body = {"schema": "icon_bearer_state/1", "state": state, "rig": b1.RIG, "base": OUTFIT.name,
            "finger_policy": finger_policy,
            "digit_pose_wxyz": {n: [round(v, 9) for v in q] for n, q in sorted(DIGITS_NOW.items())},
            "meta": meta, "actions": {}}
    for name, (frames, poses, props, *extra) in actions.items():
        body["actions"][name] = {"frames": list(frames), **b1.pose_rows(poses),
                                 "props_armature_space": {k: [[[round(v, 6) for v in row] for row in m] for m in seq]
                                                          for k, seq in props.items()}}
        for more in extra:
            body["actions"][name].update(more)
    path = DATA / f"{state}.json"
    path.write_text(json.dumps(body, indent=1), encoding="utf-8")
    print("## saved", path)
    return path


DIGITS_NOW = {}


def refresh_digits(ctx):
    """DIGITS_NOW taken again from the hands as they are now (setup() takes it once)."""
    DIGITS_NOW.clear()
    DIGITS_NOW.update({n: q.copy() for n, q in ctx.finger_pose.items()
                       if n.rsplit("_", 1)[-1] in ("l", "r") and n.split("_")[0] in
                       ("index", "middle", "ring", "pinky", "thumb")})


def setup(ctx):
    """The hands for every state: the left in the mirrored power grip, the right relaxed; the metal look
    (metal_look). Returns checks."""
    metal_look()
    grip = vc.left_power_grip(ctx)
    relaxed_right(ctx)
    DIGITS_NOW.clear()
    DIGITS_NOW.update({n: q.copy() for n, q in ctx.finger_pose.items()
                       if n.rsplit("_", 1)[-1] in ("l", "r") and n.split("_")[0] in
                       ("index", "middle", "ring", "pinky", "thumb")})
    return grip
