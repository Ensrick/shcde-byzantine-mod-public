"""Varangian gear: frame the downloaded models (gear/NOTES.md) as the B3 hand axe and round shield, and save
each as one mesh to art/varangian/gear/_source/prepared/<key>.blend, with its measurements in <key>.json
beside it. Nothing written here is committed: only renders of the models go into git.

Run from the repository root, one model per process (the source .blend is opened read only, never saved):
  pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/gear/_source/cyril43_axe/source/axe.blend \
       -Script art/varangian/gear/prepare_gear.py -Tag prepare_axe -ScriptArgs hand_axe
  pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/gear/_source/Shield.blend \
       -Script art/varangian/gear/prepare_gear.py -Tag prepare_shield -ScriptArgs round_shield
(the axe's FBX goes to that .blend with import_fbx.py first). "-ScriptArgs hand_axe,viking_axe" on
"art/varangian/gear/_source/Viking+Axe.blend" builds the author's first pick instead.

hand_axe: Cyril43's "axe", in prepare_cyril43_axe below. Both axes are framed as var_common.build_hand_axe:
scaled uniformly to 0.78 m overall (the B3 hand axe's length), the origin on the haft's centreline 0.11 m
(along it) above the butt, +Z the haft's direction through the fist (straightened onto it over the fist's
width; the curve above is kept), +Y toward the edge in the blade's plane. The grip is made about 31 mm
across: the round size on which the B3 power grip passes art/tools/grip_enclosure.py's gate (15.25 mm
radius fails the finger wrap, 15.75 mm the overlap).

viking_axe: tim-1982's "Viking Axe". Its head and haft are subdivided once and twice. The haft below the eye
is made round and fades back to the model's oval inside 5 cm under the eye. It gets flat materials in the
model's colours.

round_shield: the board, rim, boss and boss plate; the hand grip bar and its mounts on the back are left
out, since the Varangian carries the shield strapped on his forearm and the bar would pass through it.
Scaled uniformly so the rim's outer edge matches the procedural shield's (0.406 m radius for the 0.40 m
board), framed as var_common.build_round_shield: origin at the board's centre, +Y out of the face (the boss
side), +Z the board's up. It keeps its painted base colour texture (downscaled to 1024 px).
"""

import json
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

GEAR = Path(__file__).resolve().parent
OUT = GEAR / "_source" / "prepared"
KEY = (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [""])[0]

# The procedural props these replace (art/varangian/b3/var_common.py) and the B3 grip.
HAND_AXE = {"length": 0.78, "grip": 0.11, "haft_d": 0.031, "fade": 0.05, "fist_half": 0.045, "straight": 0.03}
SHIELD = {"radius": 0.40, "rim": 0.006, "texture_px": 1024}
DANISH_AXE = {"length": 1.38, "grip_l": 0.50, "grip_r": 0.92, "zone": 0.97, "neck": 0.15, "top_d": 0.036}
SWORD = {"blade": 0.84, "socket_below_guard": 0.045}          # var_common.SWORD: blade 0.84 m, grip socket 4.5 cm below
# The sword's FBX came without its textures: flat colours (sRGB) near the procedural sword's steel, a darker
# iron for the guard and pommel, and a brown leather grip.
SWORD_COLOURS = {"steel": (0.62, 0.63, 0.66), "iron": (0.40, 0.41, 0.43), "grip": (0.30, 0.19, 0.11)}
SOURCES = {
    "viking_sword": {"title": "High Quality Viking Sword", "author": "UNVERIFIED", "file": "Viking-Sword-fbx.fbx",
                     "licence": "UNVERIFIED (treated as the CGTrader Royalty Free License)",
                     "url": "https://www.cgtrader.com/free-3d-models/military/melee/high-quality-viking-sword"},
    "taylor_axe": {"title": "Axe", "author": "Taylor", "file": "axe.zip (source/*.rar.rar: Axe_Mesh.FBX)",
                   "licence": "CC BY 4.0", "url": "https://sketchfab.com/3d-models/axe-ae71823d5dc8451c96c7ca0f56d83a07"},
    "cyril43_axe": {"title": "axe", "author": "Cyril43", "file": "axe(1).zip (source/axe.fbx)", "licence": "CC BY 4.0",
                    "url": "https://sketchfab.com/3d-models/axe-0787310e01c04d91966a11d82d304768"},
    "viking_axe": {"title": "Viking Axe", "author": "tim-1982", "file": "Viking+Axe.blend",
                   "licence": "CGTrader Royalty Free License",
                   "url": "https://www.cgtrader.com/free-3d-models/military/melee/viking-axe-2455e2d0-1990-4638-8be8-be052017aab0"},
    "round_shield": {"title": "Viking Shield", "author": "IChikiBrikiI", "file": "Blend.zip (Shield.blend)",
                     "licence": "CGTrader Royalty Free License",
                     "url": "https://www.cgtrader.com/free-3d-models/military/melee/viking-shield-0c23d849-d0c4-4bc5-b7c9-724ee3ef1c20"},
}
# The axe's apparent colours (sRGB): medians of preview_source.py's Cycles render of the model under its own
# studio light (haft, blade, and the engraved collar round the eye). Workbench shows a flat material's
# colour about as is, so these become its viewport colours.
AXE_COLOURS = {"wood": (0.333, 0.243, 0.200), "steel": (0.616, 0.624, 0.608), "collar": (0.349, 0.349, 0.345)}


def srgb_to_linear(c):
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def baked(name, levels=None):
    """The object's evaluated mesh (subsurf at `levels`) in the source file's world space."""
    obj = bpy.data.objects[name]
    for m in obj.modifiers:
        if m.type == "SUBSURF" and levels is not None:
            m.levels = m.render_levels = levels
    deps = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(deps), depsgraph=deps)
    me.transform(obj.matrix_world)
    if obj.matrix_world.determinant() < 0:
        me.flip_normals()
    return me


def co(me):
    a = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def edges(me):
    a = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get("vertices", a)
    return a.reshape(-1, 2)


def section(pts, edge_ix, axis, value):
    """Where the mesh's edges cross the plane pts[:, axis] == value (the cross-section's outline points)."""
    a, b = pts[edge_ix[:, 0]], pts[edge_ix[:, 1]]
    da, db = a[:, axis] - value, b[:, axis] - value
    cut = da * db < 0
    t = (da[cut] / (da[cut] - db[cut]))[:, None]
    return a[cut] + t * (b[cut] - a[cut])


def set_co(me, pts):
    me.vertices.foreach_set("co", np.asarray(pts, dtype=float).reshape(-1))
    me.update()


def join(meshes, name):
    bm = bmesh.new()
    for me in meshes:
        bm.from_mesh(me)                      # repeated calls append
    out = bpy.data.meshes.new(name)
    bm.to_mesh(out)
    bm.free()
    return out


def flat_material(name, srgb, key):
    mat = bpy.data.materials.new(name)
    lin = srgb_to_linear(srgb)
    mat.diffuse_color = (*lin, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.6
    mat["gear_model"] = key
    return mat


def pca(pts):
    """(centre, eigenvalues ascending, eigenvectors as columns)."""
    c = pts.mean(axis=0)
    w, v = np.linalg.eigh(np.cov((pts - c).T))
    return c, w, v


def ray_extent(tree, origin, direction, reach=0.2):
    hit = tree.ray_cast(Vector(tuple(origin)), Vector(tuple(direction)), reach)
    if hit[0] is None:
        raise ValueError(f"no surface from {tuple(origin)} along {tuple(direction)}: the centreline is off the haft")
    return hit[3]


def across(tree, origin, direction):
    """The mesh's width through `origin` along `direction` (both ways)."""
    d = np.asarray(direction, dtype=float)
    return ray_extent(tree, origin, d) + ray_extent(tree, origin, -d)


def packed_image(img, px, name, key):
    """A copy of `img` downscaled to px square, saved beside the prepared files and packed."""
    img.scale(px, px)
    pixels = np.empty(px * px * 4, dtype=np.float32)
    img.pixels.foreach_get(pixels)                          # a byte sRGB image: the stored (display) values
    small = bpy.data.images.new(name, px, px, alpha=True)
    small.colorspace_settings.name = "sRGB"
    small.pixels.foreach_set(pixels)
    OUT.mkdir(parents=True, exist_ok=True)
    png = OUT / f"{name}.png"
    small.filepath_raw, small.file_format = str(png), "PNG"
    small.save()
    bpy.data.images.remove(small)
    tex = bpy.data.images.load(str(png))
    tex.name = name
    tex.pack()
    tex["gear_model"] = key
    return tex, pixels.reshape(-1, 4)[:, :3].mean(axis=0)


def texture_material(name, img, px, key):
    """A material showing the model's base colour image (downscaled), its node active: Workbench's texture
    colour shows the active image."""
    tex, mean = packed_image(img, px, f"{name}_basecolor_{px}", key)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    node = nodes.new("ShaderNodeTexImage")
    node.image = tex
    mat.node_tree.links.new(node.outputs["Color"], nodes.get("Principled BSDF").inputs["Base Color"])
    nodes.active = node
    mat.diffuse_color = (*srgb_to_linear(mean), 1.0)
    mat["gear_model"] = key
    return mat, tex, mean


def base_colour(mat):
    return next(n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image
                and any(link.to_socket.name == "Base Color" for link in n.outputs["Color"].links))


def outward_normals(me):
    """Turn every face to point out of its loose part (the grip checks read inside and outside from the
    normals). Returns how many faces turned."""
    before = np.empty(len(me.polygons) * 3)
    me.polygons.foreach_get("normal", before)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    after = np.empty(len(me.polygons) * 3)
    me.polygons.foreach_get("normal", after)
    return int(((before.reshape(-1, 3) * after.reshape(-1, 3)).sum(axis=1) < 0).sum())


def loose_parts(me):
    """Vertex indices of each loose part of the mesh."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    seen, parts = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], []
        seen.add(v.index)
        while stack:
            x = stack.pop()
            comp.append(x.index)
            for e in x.link_edges:
                w = e.other_vert(x)
                if w.index not in seen:
                    seen.add(w.index)
                    stack.append(w)
        parts.append(np.array(comp))
    bm.free()
    return parts


def delete_verts(me, idx):
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[int(i)] for i in idx], context="VERTS")
    bm.to_mesh(me)
    bm.free()
    me.update()


def save(key, me, report, src):
    OUT.mkdir(parents=True, exist_ok=True)
    me["gear_model"] = key
    me["gear_source"] = f"{src['title']} by {src['author']}, {src['url']}"
    me["gear_title"], me["gear_author"], me["gear_licence"] = src["title"], src["author"], src["licence"]
    path = OUT / f"{key}.blend"
    if path.exists():
        n = 1
        while path.with_name(f"{path.name}.bak.v{n}").exists():
            n += 1
        path.rename(path.with_name(f"{path.name}.bak.v{n}"))
    bpy.data.libraries.write(str(path), {me}, fake_user=True, compress=True)
    report = {"key": key, "source": src, "mesh": me.name, "vertices": len(me.vertices),
              "faces": len(me.polygons), "materials": [m.name for m in me.materials], **report}
    (OUT / f"{key}.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", path)
    for k, v in report.items():
        print(f"## {k}: {json.dumps(v)}")


# --------------------------------------------------------------------------- the axes

def centreline(H, E, yb, step, end, fit):
    """The haft's centreline (source units; the model lies along +Y, its butt at yb): the middle of its
    cross-section, its edges cut by the plane y = const, every `step`. Within `end` of either end the plane
    cuts the rounded, tilted end face and its middle strays, so there it continues the line fitted between
    `end` and `fit` from that end. Returns (points from the butt up, arc length, unit tangents)."""
    rows = []
    for y in np.arange(yb + 0.4 * step, H[:, 1].max() - 0.4 * step, step):
        ring = section(H, E, 1, y)
        if len(ring) >= 8:
            rows.append(((ring[:, 0].min() + ring[:, 0].max()) / 2, y, (ring[:, 2].min() + ring[:, 2].max()) / 2))
    cl = np.array(rows)
    for lo, hi, ends in ((yb + end, yb + fit, cl[:, 1] < yb + end),
                         (cl[-1, 1] - fit, cl[-1, 1] - end, cl[:, 1] > cl[-1, 1] - end)):
        f_c, _w, f_v = pca(cl[(cl[:, 1] > lo) & (cl[:, 1] < hi)])
        d = f_v[:, 2] / f_v[1, 2]
        cl[ends] = f_c + np.outer(cl[ends][:, 1] - f_c[1], d)
        if ends[0]:
            butt = f_c + (yb - f_c[1]) * d
    cl = np.vstack([butt, cl])
    arc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(cl, axis=0), axis=1))])
    tangents = np.gradient(cl, arc, axis=0)
    return cl, arc, tangents / np.linalg.norm(tangents, axis=1, keepdims=True)


def prepare_viking_axe():
    """tim-1982's Viking Axe, the author's first pick (see the module's docstring)."""
    key, src = "hand_axe", SOURCES["viking_axe"]
    head, haft = baked("axe", 1), baked("handle", 2)
    H, A = co(haft), co(head)
    # The model lies along source +Y (the butt at -Y, the edge toward -X); its upper haft is within a degree of it.
    yb, yt = H[:, 1].min(), max(H[:, 1].max(), A[:, 1].max())
    s = HAND_AXE["length"] / (yt - yb)
    cl, arc, tangents = centreline(H, edges(haft), yb, 0.01, 0.03, 0.10)

    def along(a, rows_=cl):
        return np.array([np.interp(a, arc, rows_[:, k]) for k in range(3)])

    def at_y(y, rows_):
        return np.array([np.interp(y, cl[:, 1], rows_[:, k]) for k in range(3)])

    # The blade's plane (least spread of the head's points well clear of the haft) and its side.
    upper = cl[cl[:, 1] > cl[:, 1].max() - 0.25]
    u_c, _w, u_v = pca(upper)
    u_dir = u_v[:, 2] * np.sign(u_v[1, 2])                       # the upper haft, butt to head
    off = A - u_c
    radial = off - np.outer(off @ u_dir, u_dir)
    blade = A[np.linalg.norm(radial, axis=1) > 0.06]
    b_c, _w, b_v = pca(blade)
    normal = b_v[:, 0]
    # Haft cross-section (mid-haft, where the fist is): extents across the blade's plane and along it.
    tree_h = BVHTree.FromPolygons(H.tolist(), [tuple(p.vertices) for p in haft.polygons])

    def widths(a):
        """The haft's extents at arc length a, square to it: toward the edge, and across the blade's plane."""
        c, t = along(a), along(a, tangents)
        t = t / np.linalg.norm(t)
        e = np.cross(normal, t)
        e /= np.linalg.norm(e)
        return across(tree_h, c, e), across(tree_h, c, np.cross(t, e))

    a_grip = HAND_AXE["grip"] / s
    w_edge, w_side = widths(a_grip)
    profile = [(round(float(a * s), 3), *[round(w * s * 1000, 1) for w in widths(a)])
               for a in np.linspace(0.02 / s, arc[-1] - 0.02 / s, 9)]
    # The eye: head points within 12 mm of the haft's surface round the upper haft.
    near = A[np.linalg.norm(radial, axis=1) < max(w_edge, w_side) / 2 + 0.012]
    eye_bottom = near[:, 1].min()
    # The fist's line: origin on the centreline 0.11 m (scaled) along it from the butt, the centreline's
    # direction over the fist's width.
    grip = along(a_grip)
    fist = cl[np.abs(arc - a_grip) <= HAND_AXE["fist_half"] / s]
    _c, _w, f_v = pca(fist)
    z = f_v[:, 2] * np.sign(f_v[1, 2])
    # Round the haft below the eye to the B3 grip's size, on the fist's line through the fist: each point's
    # distance from the centre scales by (target radius / the surface's radius in its direction), so the
    # wall becomes a circle and the butt's end face keeps its shape; the eye keeps the model's oval.
    r_src = HAND_AXE["haft_d"] / 2 / s
    fade, span, ramp = HAND_AXE["fade"] / s, HAND_AXE["fist_half"] / s + 0.01 / s, HAND_AXE["straight"] / s
    new = H.copy()
    for i, v in enumerate(H):
        wgt = float(np.clip((eye_bottom - v[1]) / fade, 0.0, 1.0))
        if wgt == 0.0:
            continue
        on_line = float(np.clip(1.0 - (abs(v[1] - grip[1]) - span) / ramp, 0.0, 1.0))
        c = at_y(v[1], cl)
        c = c + ((grip + z * (v[1] - grip[1]) / z[1]) - c) * on_line
        t = at_y(v[1], tangents)
        t = t / np.linalg.norm(t)
        t = t + (z - t) * on_line
        t /= np.linalg.norm(t)
        d = v - c
        a = d @ t
        dp = d - t * a
        rho = np.linalg.norm(dp)
        if rho < 1e-7:
            continue
        u = dp / rho
        inside = at_y(max(v[1], yb + 0.01), cl)        # the wall's radius, measured clear of the butt's end face
        rho_new = rho * r_src / ray_extent(tree_h, inside + (c - at_y(v[1], cl)), u)
        new[i] = c + t * a + u * (rho + (rho_new - rho) * wgt)
    shift = np.linalg.norm(new - H, axis=1) * s
    moved = float(shift.max())
    if moved >= 0.008:
        for i in np.argsort(shift)[-6:]:
            print("## rounding outlier", i, "moved mm", round(float(shift[i]) * 1000, 1), "from", H[i].round(4),
                  "to", new[i].round(4), "arc from butt m", round(float((H[i][1] - yb) * s), 3))
    assert moved < 0.008, f"the haft's rounding moved a point {moved * 1000:.1f} mm"
    set_co(haft, new)
    H = new
    # The frame: +Y toward the edge, square to the fist's line.
    y = np.cross(z, normal)
    y /= np.linalg.norm(y)
    y *= np.sign((blade.mean(axis=0) - grip) @ y)
    x = np.cross(y, z)
    R = np.column_stack([x, y, z])
    to_local = Matrix.Scale(s, 4) @ Matrix(R.T.tolist()).to_4x4() @ Matrix.Translation(Vector(-grip))
    # Materials: wood haft; steel head, its collar round the eye darker.
    mats = [flat_material("varangian_axe_wood", AXE_COLOURS["wood"], key),
            flat_material("varangian_axe_steel", AXE_COLOURS["steel"], key),
            flat_material("varangian_axe_collar", AXE_COLOURS["collar"], key)]
    for p in haft.polygons:
        p.material_index = 0
    collar_r = max(w_edge, w_side) / 2 + 0.008
    for p in head.polygons:
        c = np.array(p.center)
        r = (c - u_c) - u_dir * ((c - u_c) @ u_dir)
        p.material_index = 2 if np.linalg.norm(r) < collar_r else 1
    me = join([haft, head], "Varangian_Gear_Hand_Axe_Mesh")
    for m in mats:
        me.materials.append(m)
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    me.transform(to_local)
    # Measurements in the framed mesh (m).
    P = co(me)
    nh = len(H)
    ph, pa = P[:nh], P[nh:]
    t_up = np.array(R.T @ u_dir)
    eye_local = np.array(to_local @ Vector(near.mean(axis=0)))
    blade_l = pa[np.linalg.norm(pa[:, :2] - eye_local[:2], axis=1) > 0.045]
    print("## frame in source units: grip", grip.round(4), "axis", z.round(4), "edge", y.round(4),
          "haft arc", round(float(arc[-1]), 4), "eye bottom y", round(float(eye_bottom), 4))
    grip_d = {}
    for zz in (-0.045, 0.0, 0.045):
        ring = section(ph, edges(me)[np.all(edges(me) < nh, axis=1)], 2, zz)
        centre = (ring.min(axis=0) + ring.max(axis=0)) / 2
        grip_d[f"z={zz:+.3f}"] = {"centre_xy_mm": [round(float(v) * 1000, 1) for v in centre[:2]],
                                  "width_xy_mm": [round(float(v) * 1000, 1) for v in np.ptp(ring[:, :2], axis=0)]}
    report = {
        "scale": round(s, 5),
        "source_size_m": {"overall_along_model_axis": round(yt - yb, 4),
                          "haft_at_grip_toward_edge_and_across": [round(w_edge, 4), round(w_side, 4)]},
        "centreline_slices": len(cl), "haft_arc_length_m": round(float(arc[-1] * s), 4),
        "overall_length_m": round(HAND_AXE["length"], 3),
        "butt_z_m": round(float(ph[:, 2].min()), 4), "top_z_m": round(float(P[:, 2].max()), 4),
        "haft_profile_before_arc_m_edge_mm_across_mm": profile,
        "haft_at_grip_mm_toward_edge_across_before": [round(w_edge * s * 1000, 1), round(w_side * s * 1000, 1)],
        "haft_through_fist_mm_x_y_after": grip_d,
        "haft_rounding_largest_move_mm": round(moved * 1000, 1),
        "eye_bottom_above_butt_m": round((eye_bottom - yb) * s, 4),
        "curve_upper_haft_vs_fist_axis_deg": round(float(np.degrees(np.arccos(np.clip(t_up @ [0, 0, 1], -1, 1)))), 2),
        "eye_centre_xyz_m": [round(float(v), 4) for v in eye_local],
        "head_z_range_m": [round(float(pa[:, 2].min()), 4), round(float(pa[:, 2].max()), 4)],
        "head_height_m": round(float(np.ptp(pa[:, 2])), 4),
        "edge_reach_y_m": round(float(pa[:, 1].max()), 4), "poll_y_m": round(float(pa[:, 1].min()), 4),
        "blade_thickness_x_m": round(float(np.ptp(blade_l[:, 0])), 4),
        "blade_mid_x_m": round(float(blade_l[:, 0].mean()), 4),
        "edge_points": edge_points(pa),
        "colours_srgb": AXE_COLOURS,
    }
    save(key, me, report, src)


def edge_points(pa):
    """Horn and beard tips: the highest and lowest head points on the edge side (y above 70 % of the reach),
    and the edge's length between them."""
    edge = pa[pa[:, 1] > 0.7 * pa[:, 1].max()]
    horn, beard = edge[edge[:, 2].argmax()], edge[edge[:, 2].argmin()]
    return {"horn_xyz_m": [round(float(v), 4) for v in horn], "beard_xyz_m": [round(float(v), 4) for v in beard],
            "horn_to_beard_m": round(float(np.linalg.norm(horn - beard)), 4)}


def prepare_cyril43_axe():
    """Cyril43's Sketchfab "axe", the author's current pick (2026-09-27: "I found a better one-handed axe, try
    the most recent one"): head, handle, and one mesh of leather wraps, bindings and a lanyard.

    - Scaled uniformly to 0.78 m from the butt's end grain to the head's top; the model lies along +Y.
    - The lanyard, a rigid loop hanging past the butt that could never swing, is left out.
    - The fist sits on the leather grip wrap, 46 mm thick, and closes on about 31 mm (HAND_AXE). The wrap's
      strands are pressed into a sleeve 30.6 to 31.4 mm across, over the handle made round, 30.2 mm across,
      beneath it. The strands' inner and side faces, hidden under their tops, are removed: the enclosure
      gate reads inside and outside from the faces' normals. The wood below the wrap is round and 31.4 mm
      across; above it the bare handle eases back to the model's size by the upper wrap.
    - Over the fist's width the haft is straightened onto the fist's line.
    - Its textures are plain base colour images on the UVs, which Workbench shows: kept, downscaled."""
    key, src = "hand_axe", SOURCES["cyril43_axe"]
    images = [base_colour(bpy.data.objects[n].material_slots[0].material) for n in ("axe", "wrap")]
    head, haft, wrap = baked("axe"), baked("handle"), baked("wrap")
    H, A, W = co(haft), co(head), co(wrap)
    yb, yt = H[:, 1].min(), A[:, 1].max()
    s = HAND_AXE["length"] / (yt - yb)
    m = 1.0 / s                                                   # source units per metre
    lanyard = [p for p in loose_parts(wrap) if W[p, 1].min() < yb - 0.01 * m]
    n_lanyard = int(sum(len(p) for p in lanyard))
    delete_verts(wrap, np.concatenate(lanyard))
    W = co(wrap)
    mid = (yb + yt) / 2
    parts = loose_parts(wrap)
    g_idx = np.concatenate([p for p in parts if W[p, 1].max() < mid])         # the grip's leather wrap
    g0, g1 = W[g_idx, 1].min(), W[g_idx, 1].max()
    u0 = min(W[p, 1].min() for p in parts if W[p, 1].min() > mid)            # the upper wrap's lower end
    cl, arc, tangents = centreline(H, edges(haft), yb, 0.01 * m, 0.03 * m, 0.10 * m)

    def along(a, rows=cl):
        return np.array([np.interp(a, arc, rows[:, k]) for k in range(3)])

    def at_y(y, rows=cl):
        return np.array([np.interp(y, cl[:, 1], rows[:, k]) for k in range(3)])

    a_grip = HAND_AXE["grip"] * m
    grip = along(a_grip)
    _c, _w, f_v = pca(cl[np.abs(arc - a_grip) <= HAND_AXE["fist_half"] * m])
    z = f_v[:, 2] * np.sign(f_v[1, 2])
    u_c, _w, u_v = pca(cl[cl[:, 1] > cl[:, 1].max() - 0.18 * m])
    u_dir = u_v[:, 2] * np.sign(u_v[1, 2])                        # the upper haft, butt to head
    off = A - u_c
    radial = np.linalg.norm(off - np.outer(off @ u_dir, u_dir), axis=1)
    blade = A[radial > 0.045 * m]
    _b, _w, b_v = pca(blade)
    normal = b_v[:, 0]
    span, ramp = (HAND_AXE["fist_half"] + 0.01) * m, HAND_AXE["straight"] * m

    def line_at(y):
        """The haft's centre and direction at height y, straightened onto the fist's line over the fist."""
        on_line = float(np.clip(1.0 - (abs(y - grip[1]) - span) / ramp, 0.0, 1.0))
        c = at_y(y)
        c = c + ((grip + z * (y - grip[1]) / z[1]) - c) * on_line
        t = at_y(y, tangents)
        t = t / np.linalg.norm(t)
        t = t + (z - t) * on_line
        return c, t / np.linalg.norm(t)

    def polar(v):
        """(centre, direction, axial offset, radial unit vector, radius) of a point about the line at its height."""
        c, t = line_at(v[1])
        d = v - c
        a = d @ t
        dp = d - t * a
        rho = float(np.linalg.norm(dp))
        return c, t, a, dp / max(rho, 1e-9), rho

    # The grip wrap's outer surface over the fist, before: its farthest point from the line per 10 deg sector.
    e1 = np.cross(normal, z)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(z, e1)
    sectors = {}
    for v in W[g_idx][np.abs(W[g_idx, 1] - grip[1]) <= HAND_AXE["fist_half"] * m]:
        _c, _t, _a, u, rho = polar(v)
        k = int(np.degrees(np.arctan2(u @ e2, u @ e1)) // 10)
        sectors[k] = max(sectors.get(k, 0.0), rho)
    r_env = float(np.mean(list(sectors.values())))
    # The strands' radii go into the sleeve's shell, the handle's surface onto circles (each point's radius
    # scaled by the target over the surface's radius in its direction: the butt's end face keeps its shape).
    r_out, r_in, r_core = (HAND_AXE["haft_d"] / 2 + 0.0002) * m, (HAND_AXE["haft_d"] / 2 - 0.0002) * m, \
        (HAND_AXE["haft_d"] / 2 - 0.0004) * m
    sel_w = np.isin(np.arange(len(W)), g_idx)
    radii = np.array([polar(v)[4] for v in W[sel_w]])
    lo, hi = np.percentile(radii, 1), np.percentile(radii, 99)
    new = W.copy()
    for i in np.flatnonzero(sel_w):
        c, t, a, u, rho = polar(W[i])
        new[i] = c + t * a + u * (r_in + (r_out - r_in) * float(np.clip((rho - lo) / (hi - lo), 0.0, 1.0)))
    set_co(wrap, new)
    tree_h = BVHTree.FromPolygons(H.tolist(), [tuple(p.vertices) for p in haft.polygons])
    new = H.copy()
    for i, v in enumerate(H):
        if v[1] >= u0:
            continue
        c, t, a, u, rho = polar(v)
        inside = at_y(float(np.clip(v[1], yb + 0.01 * m, u0)))       # the wall, clear of the butt's end face
        surface = ray_extent(tree_h, inside + (c - at_y(v[1])), u, reach=1.0 * m)
        target = r_core if g0 <= v[1] <= g1 else r_out
        if v[1] > g1:                                                # ease back to the model's handle
            w = float(np.clip((v[1] - g1) / (u0 - g1), 0.0, 1.0))
            target = r_out + (surface - r_out) * w * w * (3.0 - 2.0 * w)
        new[i] = c + t * a + u * rho * target / surface
    set_co(haft, new)
    H, W = co(haft), co(wrap)
    # The frame: +Y toward the edge, square to the fist's line.
    y = np.cross(z, normal)
    y /= np.linalg.norm(y)
    y *= np.sign((blade.mean(axis=0) - grip) @ y)
    x = np.cross(y, z)
    R = np.column_stack([x, y, z])
    to_local = Matrix.Scale(s, 4) @ Matrix(R.T.tolist()).to_4x4() @ Matrix.Translation(Vector(-grip))
    (mat_axe, tex_axe, mean_axe), (mat_wrap, tex_wrap, mean_wrap) = (
        texture_material(name, img, 1024, key) for name, img in (("varangian_axe", images[0]),
                                                                  ("varangian_axe_wrap", images[1])))
    for mesh, mi in ((haft, 0), (wrap, 1), (head, 0)):
        for p in mesh.polygons:
            p.material_index = mi
    me = join([haft, wrap, head], "Varangian_Gear_Hand_Axe_Mesh")
    me.materials.append(mat_axe)
    me.materials.append(mat_wrap)
    me.transform(to_local)
    flipped = outward_normals(me)
    # The pressed strands' inner and side faces (turned less than 73 deg outward from the haft's line).
    nh = len(H)
    grip_v = np.zeros(len(me.vertices), bool)
    grip_v[nh + g_idx] = True
    bm = bmesh.new()
    bm.from_mesh(me)
    hidden = []
    for fc in bm.faces:
        if all(grip_v[v.index] for v in fc.verts):
            c = fc.calc_center_median()
            away = Vector((c.x, c.y, 0.0))
            if away.length > 1e-6 and fc.normal.dot(away.normalized()) < 0.3:
                hidden.append(fc)
    bmesh.ops.delete(bm, geom=hidden, context="FACES_ONLY")
    bm.to_mesh(me)
    bm.free()
    me.update()
    # Measurements in the framed mesh (m).
    P = co(me)
    nh, nw = len(H), len(W)
    ph, pw, pa = P[:nh], P[nh:nh + nw], P[nh + nw:]
    fist_w = pw[np.isin(np.arange(nw), g_idx) & (np.abs(pw[:, 2]) <= HAND_AXE["fist_half"])]
    r = np.linalg.norm(fist_w[:, :2], axis=1)
    sec = np.degrees(np.arctan2(fist_w[:, 1], fist_w[:, 0])) // 10
    outer = np.array([r[sec == k].max() for k in np.unique(sec)])
    handle_e = edges(me)[np.all(edges(me) < nh, axis=1)]
    handle = {}
    for zz in (0.0, 0.20, 0.30, 0.40, 0.50):
        ring = section(ph, handle_e, 2, zz)
        handle[f"z={zz:.2f}"] = [round(float(v) * 1000, 1) for v in np.ptp(ring[:, :2], axis=0)]
    t_up = np.array(R.T @ u_dir)
    eye = to_local @ Vector(A[radial < 0.03 * m].mean(axis=0))
    report = {
        "scale": round(s, 5),
        "source_size_m": {"overall_butt_to_head_top": round(yt - yb, 4),
                          "grip_wrap_mean_outer_diameter_over_fist": round(2 * r_env, 4)},
        "lanyard_left_out_vertices": n_lanyard,
        "faces_turned_outward": flipped,
        "hidden_strand_faces_removed": len(hidden),
        "overall_length_m": round(HAND_AXE["length"], 3),
        "butt_z_m": round(float(ph[:, 2].min()), 4), "top_z_m": round(float(P[:, 2].max()), 4),
        "grip_wrap_z_m": [round(float(pw[np.isin(np.arange(nw), g_idx), 2].min()), 4),
                          round(float(pw[np.isin(np.arange(nw), g_idx), 2].max()), 4)],
        "grip_wrap_before_mm": round(2 * r_env * s * 1000, 1),
        "grip_sleeve_mm": [round(2 * r_in * s * 1000, 1), round(2 * r_out * s * 1000, 1)],
        "handle_under_grip_mm": round(2 * r_core * s * 1000, 1),
        "grip_outer_diameter_over_fist_mm_mean_min_max": [round(float(2 * outer.mean()) * 1000, 1),
                                                          round(float(2 * outer.min()) * 1000, 1),
                                                          round(float(2 * outer.max()) * 1000, 1)],
        "handle_width_xy_mm_by_height": handle,
        "curve_upper_haft_vs_fist_axis_deg": round(float(np.degrees(np.arccos(np.clip(t_up @ [0, 0, 1], -1, 1)))), 2),
        "eye_centre_xyz_m": [round(float(v), 4) for v in eye],
        "head_z_range_m": [round(float(pa[:, 2].min()), 4), round(float(pa[:, 2].max()), 4)],
        "head_height_m": round(float(np.ptp(pa[:, 2])), 4),
        "edge_reach_y_m": round(float(pa[:, 1].max()), 4), "poll_y_m": round(float(pa[:, 1].min()), 4),
        "blade_mid_x_m": round(float(pa[pa[:, 1] > 0.05, 0].mean()), 4),
        "edge_points": edge_points(pa),
        "textures": {tex_axe.name: [round(float(v), 3) for v in mean_axe],
                     tex_wrap.name: [round(float(v), 3) for v in mean_wrap]},
    }
    print("## frame in source units: grip", grip.round(4), "axis", z.round(4), "edge", y.round(4),
          "grip wrap y", round(float(g0), 3), round(float(g1), 3), "upper wrap from", round(float(u0), 3))
    save(key, me, report, src)


def prepare_taylor_axe():
    """Taylor's Sketchfab "Axe", the author's Danish axe (the two-handed loadout): one FBX mesh of head, haft,
    leather straps and bands, every face loose (welded here).

    - Scaled uniformly to 1.38 m from the butt to the head's top, the procedural Danish axe's length; its edge
      then runs about 0.31 m from horn to beard, the procedural one's 0.30 m.
    - Framed as var_common.build_danish_axe: origin at the butt's centre, +Z up the haft (fitted over the grip
      zone and straightened onto that line there), +Y toward the edge in the blade's plane. In the guard the
      fists hold it 0.50 m (left) and 0.92 m (right) above the butt, in the blows 0.14 and 0.37 m
      (var_common.AXE, var_danish_axe.KEYS).
    - The model's haft is a deep oval plank, 26 x 63 mm at the butt and 81 mm deep under the head; a real Dane
      axe's is about 35 mm round, and the fists close on about 31 mm (HAND_AXE). So the haft is made round:
      - over the grip zone, the butt to 0.97 m, every place the fists hold: bare wood 31 mm across, 30.2 mm under
        the straps and bands there, each ring's vertices spread evenly round it;
      - above, easing to 36 mm across 0.15 m below the head's eye, then back into the model's shape where
        the haft enters the eye.
      Every strap and band is pressed into a thin shell on the new haft (30.6 to 31.4 mm across over the zone),
      their hidden inner and side faces removed. The model as downloaded, framed and scaled the same way, is
      also saved (danish_axe_as_downloaded.blend) for the look check's lineup.
    - Its one colour texture is kept, downscaled."""
    key, src = "danish_axe", SOURCES["taylor_axe"]
    obj = bpy.data.objects["Viking_Axe_Mesh"]
    me = obj.data.copy()
    me.name = "Varangian_Gear_Danish_Axe_Mesh"
    me.transform(Matrix.Rotation(-np.pi / 2, 4, "Z") @ obj.matrix_world)     # the haft along +Y, the edge +Z
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002)              # the FBX has every face loose
    bm.to_mesh(me)
    bm.free()
    me.update()
    as_downloaded = me.copy()
    P = co(me)
    parts = loose_parts(me)
    head_i = max(parts, key=lambda p: P[p, 2].max())
    haft_i = max(parts, key=lambda p: np.ptp(P[p, 1]))
    straps = [p for p in parts if p is not head_i and p is not haft_i]
    remap = -np.ones(len(P), dtype=np.int64)
    remap[haft_i] = np.arange(len(haft_i))
    E = edges(me)
    E_h = remap[E[np.all(remap[E] >= 0, axis=1)]]
    faces_h = [[int(remap[v]) for v in p.vertices] for p in me.polygons if all(remap[v] >= 0 for v in p.vertices)]
    H, A = P[haft_i], P[head_i]
    yb, yt = H[:, 1].min(), A[:, 1].max()
    s = DANISH_AXE["length"] / (yt - yb)
    m = 1.0 / s                                                            # source units per metre
    cl, arc, tangents = centreline(H, E_h, yb, 0.01 * m, 0.03 * m, 0.10 * m)

    def at_y(y, rows=cl):
        return np.array([np.interp(y, cl[:, 1], rows[:, k]) for k in range(3)])

    zone = DANISH_AXE["zone"] * m
    z_c, _w, f_v = pca(cl[arc <= zone])
    z = f_v[:, 2] * np.sign(f_v[1, 2])
    butt = z_c + z * ((cl[0] - z_c) @ z)                                   # the butt's centre, on the grip line
    u_c, _w, u_v = pca(cl[cl[:, 1] > cl[:, 1].max() - 0.3 * m])
    u_dir = u_v[:, 2] * np.sign(u_v[1, 2])
    off = A - u_c
    radial = np.linalg.norm(off - np.outer(off @ u_dir, u_dir), axis=1)
    blade = A[radial > 0.06 * m]
    _b, _w, b_v = pca(blade)
    normal = b_v[:, 0]
    span, ramp = zone + 0.01 * m, 0.03 * m

    def line_at(y):
        """The haft's centre and direction at height y, straightened onto the grip line over the zone."""
        on_line = float(np.clip(1.0 - ((y - yb) - span) / ramp, 0.0, 1.0))
        c = at_y(y)
        c = c + ((butt + z * (y - butt[1]) / z[1]) - c) * on_line
        t = at_y(y, tangents)
        t = t / np.linalg.norm(t)
        t = t + (z - t) * on_line
        return c, t / np.linalg.norm(t)

    def polar(v):
        c, t = line_at(v[1])
        d = v - c
        a = d @ t
        dp = d - t * a
        rho = float(np.linalg.norm(dp))
        return c, t, a, dp / max(rho, 1e-9), rho

    tree_h = BVHTree.FromPolygons(H.tolist(), faces_h)

    def surface(v, c, u):
        """The model's haft surface from the line in direction u at v's height (clear of the butt's end face)."""
        inside = at_y(max(v[1], yb + 0.01 * m)) + (c - at_y(v[1]))
        return ray_extent(tree_h, inside, u, reach=1.0 * m)

    pressed = straps
    spans = [(P[p, 1].min(), P[p, 1].max()) for p in straps if P[p, 1].min() - yb < zone]
    r_bare = HAND_AXE["haft_d"] / 2 * m
    r_out, r_in, r_core = r_bare + 0.0002 * m, r_bare - 0.0002 * m, r_bare - 0.0004 * m
    h_eye = float(A[radial < 0.055 * m][:, 1].min() - yb)                 # where the haft enters the head's eye
    neck, r_top = h_eye - DANISH_AXE["neck"] * m, DANISH_AXE["top_d"] / 2 * m

    def smooth(x):
        x = float(np.clip(x, 0.0, 1.0))
        return x * x * (3.0 - 2.0 * x)

    def target(v, c, u):
        """(the haft's new radius in direction u at v's height, the model's): round, 31 mm over the grip zone,
        easing to 36 mm by the neck, then back into the model's shape at the eye."""
        surf = surface(v, c, u)
        h = v[1] - yb
        if h <= zone:
            return (r_core if any(lo <= v[1] <= hi for lo, hi in spans) else r_bare), surf
        r = r_bare + (r_top - r_bare) * smooth((h - zone) / (neck - zone))
        return r + (surf - r) * smooth((h - neck) / (h_eye - neck)), surf

    new = P.copy()
    ring_v = []
    for i in haft_i:
        if P[i][1] - yb >= h_eye:
            continue
        c, t, a, u, rho = polar(P[i])
        if rho < 1e-9:
            continue
        tgt, surf = target(P[i], c, u)
        new[i] = c + t * a + u * rho * tgt / surf
        if P[i][1] - yb <= zone and rho * tgt / surf > 0.8 * r_core:
            ring_v.append((P[i][1], i, c, t, a, rho * tgt / surf))
    # The oval haft's rings crowd their vertices at the ends of its depth: made round, they would leave 48 deg
    # flats 1.3 mm inside the circle on the thin sides. Over the grip zone each ring's vertices are spread
    # evenly round it instead (in their order).
    ring_v.sort(key=lambda row: row[0])
    rings, current = [], [ring_v[0]]
    for row in ring_v[1:]:
        if row[0] - current[-1][0] > 0.0005 * m:
            rings.append(current)
            current = []
        current.append(row)
    rings.append(current)
    n_even = 0
    for ring in rings:
        if len(ring) < 6:
            continue
        t0 = ring[0][3]
        e1 = np.cross(normal, t0)
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(t0, e1)
        ang = np.array([np.arctan2((new[i] - c) @ e2, (new[i] - c) @ e1) for _y, i, c, _t, _a, _r in ring])
        order = np.argsort(ang)
        n = len(ring)
        even = 2 * np.pi * np.arange(n) / n
        theta0 = np.angle(np.exp(1j * (ang[order] - even)).mean())
        for rank, k in enumerate(order):
            _y, i, c, t, a, r = ring[k]
            th = theta0 + even[rank]
            new[i] = c + t * a + (e1 * np.cos(th) + e2 * np.sin(th)) * r
        n_even += n
    n_pressed = 0
    for p in pressed:
        rows = []
        for i in p:
            c, t, a, u, rho = polar(P[i])
            tgt, surf = target(P[i], c, u)
            rows.append((i, c, t, a, u, rho - surf, tgt))
        above = np.array([row[5] for row in rows])
        lo, hi = np.percentile(above, 1), np.percentile(above, 99)
        for i, c, t, a, u, ab, tgt in rows:
            shell = r_in - r_core + (r_out - r_in) * float(np.clip((ab - lo) / max(hi - lo, 1e-9), 0.0, 1.0))
            new[i] = c + t * a + u * (tgt + shell)
        n_pressed += len(p)
    moved = float(np.linalg.norm(new - P, axis=1).max() * s)
    set_co(me, new)
    # The frame: origin at the butt, +Y toward the edge, square to the grip line.
    y = np.cross(z, normal)
    y /= np.linalg.norm(y)
    y *= np.sign((blade.mean(axis=0) - butt) @ y)
    x = np.cross(y, z)
    R = np.column_stack([x, y, z])
    to_local = Matrix.Scale(s, 4) @ Matrix(R.T.tolist()).to_4x4() @ Matrix.Translation(Vector(-butt))
    me.transform(to_local)
    flipped = outward_normals(me)
    in_pressed = np.zeros(len(P), bool)
    for p in pressed:
        in_pressed[p] = True
    axis_l = np.array([to_local @ Vector(p) for p in cl])                  # the haft's centreline, framed
    bm = bmesh.new()
    bm.from_mesh(me)
    hidden = []
    for fc in bm.faces:
        if all(in_pressed[v.index] for v in fc.verts):
            cen = fc.calc_center_median()
            ax_x, ax_y = (float(np.interp(cen.z, axis_l[:, 2], axis_l[:, k])) for k in (0, 1))
            away = Vector((cen.x - ax_x, cen.y - ax_y, 0.0))
            if away.length > 1e-6 and fc.normal.dot(away.normalized()) < 0.3:
                hidden.append(fc)
    bmesh.ops.delete(bm, geom=hidden, context="FACES_ONLY")
    bm.to_mesh(me)
    bm.free()
    me.update()
    img = bpy.data.images.load(str(Path(bpy.data.filepath).parent / "Axe_Diffuse.jpg"))
    mat, tex, mean = texture_material("varangian_danish_axe", img, 1024, key)
    for mesh in (me, as_downloaded):
        mesh.materials.clear()
        mesh.materials.append(mat)
        for p in mesh.polygons:
            p.material_index = 0
    # The model as downloaded, framed and scaled the same way: the look check's lineup shows it beside ours.
    as_downloaded.transform(to_local)
    as_downloaded.name = "Varangian_Gear_Danish_Axe_As_Downloaded_Mesh"
    as_downloaded["gear_model"] = "danish_axe_as_downloaded"
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.data.libraries.write(str(OUT / "danish_axe_as_downloaded.blend"), {as_downloaded}, fake_user=True, compress=True)
    # Measurements in the framed mesh (m).
    Q = co(me)
    ph, pa = Q[haft_i], Q[head_i]
    outer = np.concatenate([haft_i] + pressed)
    e_all = edges(me)
    e_out = e_all[np.all(np.isin(e_all, outer), axis=1)]
    e_haft = e_all[np.all(np.isin(e_all, haft_i), axis=1)]
    grips = {}
    for name, zz in (("left", DANISH_AXE["grip_l"]), ("right", DANISH_AXE["grip_r"])):
        for dz in (-0.045, 0.0, 0.045):
            ring = section(Q, e_out, 2, zz + dz)
            grips[f"{name} {dz:+.3f}"] = [round(float(v) * 1000, 1) for v in np.ptp(ring[:, :2], axis=0)]
    haft = {}
    for zz in (0.40, 0.50, 0.70, 0.90, 1.00, 1.10):
        ring = section(Q, e_haft, 2, zz)
        haft[f"z={zz:.2f}"] = [round(float(v) * 1000, 1) for v in np.ptp(ring[:, :2], axis=0)] if len(ring) else None
    t_up = np.array(R.T @ u_dir)
    report = {
        "scale": round(s, 5),
        "source_size_m": {"overall_butt_to_head_top": round(yt - yb, 4),
                          "haft_x_y_mid": [round(float(v), 4) for v in np.ptp(section(H, E_h, 1, (yb + yt) / 2), axis=0)[[0, 2]]]},
        "overall_length_m": round(DANISH_AXE["length"], 3),
        "butt_z_m": round(float(ph[:, 2].min()), 4), "top_z_m": round(float(Q[:, 2].max()), 4),
        "grip_zone_m": [0.0, DANISH_AXE["zone"]],
        "eye_bottom_m": round(h_eye * s, 4), "neck_m": round(neck * s, 4),
        "grips_outer_width_xy_mm_by_offset": grips,
        "haft_width_xy_mm_by_height": haft,
        "straps_pressed": len(pressed), "strap_vertices_pressed": n_pressed,
        "haft_ring_vertices_spread_evenly": n_even,
        "hidden_strap_faces_removed": len(hidden), "faces_turned_outward": flipped,
        "largest_point_move_mm": round(moved * 1000, 1),
        "curve_upper_haft_vs_grip_axis_deg": round(float(np.degrees(np.arccos(np.clip(t_up @ [0, 0, 1], -1, 1)))), 2),
        "head_z_range_m": [round(float(pa[:, 2].min()), 4), round(float(pa[:, 2].max()), 4)],
        "edge_reach_y_m": round(float(pa[:, 1].max()), 4), "poll_y_m": round(float(pa[:, 1].min()), 4),
        "blade_mid_x_m": round(float(pa[pa[:, 1] > 0.05, 0].mean()), 4),
        "edge_points": edge_points(pa),
        "texture": {tex.name: [round(float(v), 3) for v in mean]},
    }
    print("## frame in source units: butt", butt.round(4), "axis", z.round(4), "edge", y.round(4),
          "parts", len(parts), "pressed", [(round(float(lo), 3), round(float(hi), 3)) for lo, hi in spans])
    save(key, me, report, src)


def prepare_viking_sword():
    """The author's CGTrader "High Quality Viking Sword" (licence and author still unverified): blade (with its
    tang), crossguard, a wire-wound grip and a lobed pommel, four meshes; its textures were not downloaded.

    - Scaled uniformly so the blade runs 0.84 m from the guard to the point, the procedural sword's; the whole
      sword is then 1.02 m (Viking swords: 84 to 105 cm overall, blades 70 to 90 cm).
    - Framed as var_common.build_sword: origin at the fist's grip socket, on the grip's line 4.5 cm below the
      guard; +Z toward the point; +Y across the blade (an edge's direction).
    - The fist closes on about 31 mm (HAND_AXE); the grip is a flat 38 x 17 mm wire winding round the tang.
      So a round core, 30.2 mm across, is added from the pommel to the guard, the winding is pressed into a
      shell 30.6 to 31.4 mm across on it (its hidden inner and side faces removed), and the tang, hidden in
      the grip, is removed.
    - Flat colours as the procedural sword's: steel blade, dark iron guard and pommel, leather grip."""
    key, src = "sword", SOURCES["viking_sword"]
    names = {"blade": "pCube1", "guard": "Cross_guard_low:pCube2", "grip": "pHelix1", "pommel": "swordtop2:pCube1"}
    meshes = {k: baked(n) for k, n in names.items()}
    pts = {k: co(me) for k, me in meshes.items()}
    B = pts["blade"]
    _c, _w, b_v = pca(B)
    axis = b_v[:, 2] * np.sign(b_v[0, 2])                     # along the blade, toward the point (+X here)
    across = b_v[:, 1] - axis * (b_v[:, 1] @ axis)
    across /= np.linalg.norm(across)                          # the blade's width: an edge's direction
    along = lambda p: p @ axis                                # noqa: E731
    guard_low = along(pts["guard"]).min()                     # the guard's face toward the grip
    tip = along(B).max()
    s = SWORD["blade"] / (tip - guard_low)
    m = 1.0 / s
    G = pts["grip"]
    centre = np.array([(G[:, k].min() + G[:, k].max()) / 2 for k in range(3)])
    centre = centre - axis * (centre @ axis)                  # a point on the grip's line
    socket = centre + axis * (guard_low - SWORD["socket_below_guard"] * m)
    pommel_in = along(pts["pommel"]).max()                    # the pommel's face toward the grip

    def polar(p):
        d = p - socket
        a = d @ axis
        dp = d - axis * a
        rho = float(np.linalg.norm(dp))
        return a, dp / max(rho, 1e-12), rho

    r_bare = HAND_AXE["haft_d"] / 2 * m
    r_out, r_in, r_core = r_bare + 0.0002 * m, r_bare - 0.0002 * m, r_bare - 0.0004 * m
    # The winding into a thin shell on the core.
    radii = np.array([polar(p)[2] for p in G])
    lo, hi = np.percentile(radii, 1), np.percentile(radii, 99)
    new = G.copy()
    for i, p in enumerate(G):
        a, u, rho = polar(p)
        new[i] = socket + axis * a + u * (r_in + (r_out - r_in) * float(np.clip((rho - lo) / (hi - lo), 0.0, 1.0)))
    set_co(meshes["grip"], new)
    # The tang, hidden in the grip, is removed: the enclosure gate takes the first surface out from the grip's
    # line as the grip's, and the tang is inside the core.
    tang = np.array([along(p) < guard_low + 0.002 * m for p in B])
    bm = bmesh.new()
    bm.from_mesh(meshes["blade"])
    bm.verts.ensure_lookup_table()
    n_tang = len([v for v in bm.verts if tang[v.index]])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if tang[v.index]], context="VERTS")
    bm.to_mesh(meshes["blade"])
    bm.free()
    meshes["blade"].update()
    pts["blade"] = B = co(meshes["blade"])
    # The core: a round rod from inside the pommel to inside the guard.
    a0 = pommel_in - 0.003 * m - (socket @ axis)
    a1 = guard_low + 0.003 * m - (socket @ axis)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=32, radius1=r_core, radius2=r_core, depth=a1 - a0)
    core = bpy.data.meshes.new("Varangian_Gear_Sword_Grip_Core")
    bm.to_mesh(core)
    bm.free()
    z = axis
    y = across
    x = np.cross(y, z)
    R = np.column_stack([x, y, z])
    core.transform(Matrix.Translation(Vector(tuple(socket + axis * (a0 + a1) / 2))) @ Matrix(R.tolist()).to_4x4())
    mats = [flat_material(f"varangian_sword_{k}", SWORD_COLOURS[k], key) for k in ("steel", "iron", "grip")]
    parts_in_order = [("blade", 0), ("guard", 1), ("pommel", 1), ("grip", 2)]
    for k, mi in parts_in_order:
        for p in meshes[k].polygons:
            p.material_index = mi
    for p in core.polygons:
        p.material_index = 2
    me = join([meshes[k] for k, _mi in parts_in_order] + [core], "Varangian_Gear_Sword_Mesh")
    for mat in mats:
        me.materials.append(mat)
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    to_local = Matrix.Scale(s, 4) @ Matrix(R.T.tolist()).to_4x4() @ Matrix.Translation(Vector(tuple(-socket)))
    me.transform(to_local)
    flipped = outward_normals(me)
    counts = [len(pts[k]) for k, _mi in parts_in_order]
    g0 = sum(counts[:3])
    grip_v = np.zeros(len(me.vertices), bool)
    grip_v[g0:g0 + counts[3]] = True
    bm = bmesh.new()
    bm.from_mesh(me)
    hidden = []
    for fc in bm.faces:
        if all(grip_v[v.index] for v in fc.verts):
            cen = fc.calc_center_median()
            away = Vector((cen.x, cen.y, 0.0))
            if away.length > 1e-6 and fc.normal.dot(away.normalized()) < 0.3:
                hidden.append(fc)
    bmesh.ops.delete(bm, geom=hidden, context="FACES_ONLY")
    bm.to_mesh(me)
    bm.free()
    me.update()
    # Measurements in the framed mesh (m).
    Q = co(me)
    blade_l = Q[:counts[0]]
    guard_l = Q[counts[0]:counts[0] + counts[1]]
    pommel_l = Q[counts[0] + counts[1]:g0]
    outer = Q[g0:]                                            # the grip's shell and core
    grip = {}
    for zz in (-0.045, 0.0, 0.04):
        ring = outer[np.abs(outer[:, 2] - zz) < 0.003]
        grip[f"z={zz:+.3f}"] = round(float(2 * np.linalg.norm(ring[:, :2], axis=1).max()) * 1000, 1)
    report = {
        "scale": round(s, 5),
        "source_size_m": {"overall": round(float(along(np.vstack(list(pts.values()))).max()
                                                  - along(np.vstack(list(pts.values()))).min()), 4),
                          "blade_guard_to_point": round(float(tip - guard_low), 4),
                          "grip_across_widest_narrowest": [round(float(np.ptp(G @ across)), 4),
                                                           round(float(np.ptp(G @ np.cross(axis, across))), 4)]},
        "overall_length_m": round(float(np.ptp(Q[:, 2])), 4),
        "point_z_m": round(float(blade_l[:, 2].max()), 4), "pommel_end_z_m": round(float(pommel_l[:, 2].min()), 4),
        "guard_z_m": [round(float(guard_l[:, 2].min()), 4), round(float(guard_l[:, 2].max()), 4)],
        "guard_width_m": round(float(np.ptp(guard_l[:, 1])), 4),
        "blade_width_at_guard_m": round(float(np.ptp(blade_l[np.abs(blade_l[:, 2] - guard_l[:, 2].max() - 0.01) < 0.01, 1])), 4),
        "blade_thickness_m": round(float(np.ptp(blade_l[blade_l[:, 2] > 0.2, 0])), 4),
        "pommel_width_m": round(float(np.ptp(pommel_l[:, 1])), 4),
        "grip_length_m": round(float(guard_l[:, 2].min() - pommel_l[:, 2].max()), 4),
        "grip_outer_diameter_mm_by_z": grip,
        "grip_shell_mm": [round(2 * r_in * s * 1000, 1), round(2 * r_out * s * 1000, 1)],
        "grip_core_mm": round(2 * r_core * s * 1000, 1),
        "tang_vertices_removed": n_tang,
        "hidden_grip_faces_removed": len(hidden), "faces_turned_outward": flipped,
        "colours_srgb": SWORD_COLOURS,
    }
    print("## frame in source units: socket", socket.round(4), "axis", axis.round(4), "across", across.round(4))
    save(key, me, report, src)


# --------------------------------------------------------------------------- the shield

def prepare_round_shield():
    key = "round_shield"
    keep = ("shield_wooden_base_low", "shield_rim_low", "shield_center_base_low", "shield_center_low")
    left_out = [o.name for o in bpy.data.objects if o.type == "MESH" and o.name not in keep]
    parts = {n: baked(n) for n in keep}
    board, rim = co(parts["shield_wooden_base_low"]), co(parts["shield_rim_low"])
    boss = np.vstack([co(parts[n]) for n in ("shield_center_base_low", "shield_center_low")])
    centre = np.array([(board[:, 0].min() + board[:, 0].max()) / 2, (board[:, 1].min() + board[:, 1].max()) / 2,
                       (board[:, 2].min() + board[:, 2].max()) / 2])
    rim_r = np.linalg.norm((rim - centre)[:, [0, 2]], axis=1).max()
    board_r = np.linalg.norm((board - centre)[:, [0, 2]], axis=1).max()
    front = -1.0 if (boss[:, 1].mean() - centre[1]) < 0 else 1.0            # the boss side
    s = (SHIELD["radius"] + SHIELD["rim"]) / rim_r
    turn = Matrix.Rotation(np.pi, 4, "Z") if front < 0 else Matrix.Identity(4)
    to_local = Matrix.Scale(s, 4) @ turn @ Matrix.Translation(Vector(-centre))
    me = join([parts[n] for n in keep], "Varangian_Gear_Round_Shield_Mesh")
    me.transform(to_local)
    # The model's material, kept to its base colour: the painted raven reads at sprite scale.
    img = base_colour(bpy.data.materials["Shield"])
    mat, tex, mean = texture_material("varangian_round_shield", img, SHIELD["texture_px"], key)
    me.materials.clear()
    me.materials.append(mat)
    for p in me.polygons:
        p.material_index = 0
    me["gear_reference_radius"] = SHIELD["radius"]           # var_common.model_mesh rescales from this board
    P = co(me)
    rad = np.linalg.norm(P[:, [0, 2]], axis=1)
    nb, nr = len(board), len(rim)
    assert P[nb + nr:, 1].mean() > P[:nb, 1].mean(), "the boss must face +Y"
    report = {
        "scale": round(s, 5), "left_out": left_out,
        "source_size_m": {"rim_diameter": round(2 * rim_r, 4), "board_diameter": round(2 * board_r, 4),
                          "board_thickness": round(float(np.ptp(board[:, 1])), 4),
                          "front_axis": "-Y" if front < 0 else "+Y"},
        "rim_diameter_m": round(float(2 * rad.max()), 4),
        "board_diameter_m": round(float(2 * rad[:nb].max()), 4),
        "board_y_m": [round(float(P[:nb, 1].min()), 4), round(float(P[:nb, 1].max()), 4)],
        "front_y_max_m": round(float(P[:, 1].max()), 4), "back_y_min_m": round(float(P[:, 1].min()), 4),
        "rim_y_m": [round(float(P[nb:nb + nr, 1].min()), 4), round(float(P[nb:nb + nr, 1].max()), 4)],
        "boss_diameter_m": round(float(2 * rad[nb + nr:].max()), 4),
        "boss_front_y_m": round(float(P[nb + nr:, 1].max()), 4),
        "texture": {"image": tex.name, "px": SHIELD["texture_px"], "mean_srgb": [round(float(v), 3) for v in mean]},
    }
    save(key, me, report, SOURCES[key])


ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if KEY == "hand_axe" and "viking_axe" in ARGS:
    prepare_viking_axe()
elif KEY == "hand_axe":
    prepare_cyril43_axe()
elif KEY == "danish_axe":
    prepare_taylor_axe()
elif KEY == "sword":
    prepare_viking_sword()
elif KEY == "round_shield":
    prepare_round_shield()
else:
    raise SystemExit(f"prepare_gear.py: pass hand_axe [viking_axe], danish_axe or round_shield after --, not {KEY!r}")
