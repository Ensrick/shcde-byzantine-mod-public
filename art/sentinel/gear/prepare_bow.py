"""Sentinel gear: frame the author's downloaded CGTrader "Recurve Bow" by formidabelt (gear/NOTES.md) as the
Sentinel's bow and arrow, and save the meshes to art/sentinel/gear/_source/prepared/recurve_bow.blend with their
measurements in recurve_bow.json. Nothing written here is committed: the model's licence forbids redistribution.

Run from the repository root (the source .blend is opened read only, never saved):
  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/gear/_source/Bow.blend \
       -Script art/sentinel/gear/prepare_bow.py -Tag prepare_bow

The bow: the model's riser, limbs, leather grip and cord bindings, scaled uniformly to 1.20 m tip to tip (the
middle of the Byzantine bow's 1.17-1.25 m in art/GEAR_AND_OUTFITS.md). Its own bowstring is left out: 1 mm thick
and straight from nock to nock, it passes through both recurves, and it has no rig left to pull it (the file's
armature was deleted). sentinel_gear.py strings the bow instead, from the model's string nocks over the recurves
to the nocking point. Framed as Sol's bow (art/sentinel/build_sentinel.py): the grip's centre at (0, -0.10, 0),
+Z the upper limb along the grip, the string on +Y, the string plane x = 0. The leather grip is made round, 31 mm
across and straight over the fist's width (GRIP), for the B3 fist to close on it.

The arrow: sized to the draw, scaled uniformly (x1.03, to 0.73 m) so its head's base stands 0.65 m from the nock:
the B3 shot's draw is 0.605 m to the arrow's crossing of the bow at full draw and 0.62 m at its longest, so the
head stays just clear of the bow. Framed as Sol's arrow: the nock, where the string sits, at (0, 0, -0.09), +Z to
the head, the cock feather along +X. A second mesh keeps only the nock end, for the arrows standing in the quiver.

Flat materials in the model's colours (sample_colours.py): Workbench cannot show its node materials.
"""

import json
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

GEAR = Path(__file__).resolve().parent
OUT = GEAR / "_source" / "prepared"
SOURCE = {"title": "Recurve Bow", "author": "formidabelt", "file": "Bow.blend",
          "url": "https://www.cgtrader.com/free-3d-models/sports/equipment/recurve-bow-d66eac16-4ffd-4aca-99a7-6038b553f9bc",
          "licence": "CGTrader Royalty Free License (No AI)"}
KEY = "recurve_bow"
BOW_LENGTH = 1.20                      # m tip to tip, straight: art/GEAR_AND_OUTFITS.md gives 1.17-1.25 m
SOL_GRIP = Vector((0.0, -0.10, 0.0))   # Sol's bow mesh: the grip's centre (build_sentinel.bow_mesh)
SOL_NOCK = Vector((0.0, 0.0, -0.09))   # Sol's arrow mesh: the nock end (build_sentinel.arrow)
NOCK_DEPTH = 0.004                     # the string sits this far inside the arrow's end (native size)
# The arrow's nock to the base of its head: the B3 shot's longest pull (release 5's creep past full draw) puts the
# nock 0.62 m behind the arrow's crossing of the bow, and the riser's back is 19 mm in front of the crossing, so
# at 0.65 m the head stays 8 mm clear of the bow (the model's own 0.63 m would run the head into the riser)
ARROW_NOCK_TO_HEAD = 0.65
QUIVER_KEEP = 0.26                     # m of the arrow kept for the quiver, from the nock end
STRING_RADIUS = 0.0045                 # the procedural string's (br_common.string_mesh), kept clear of the limbs
PASS_HEIGHT = 0.05                     # b3/build_shot.ARROW_PASS: the arrow crosses the bow this far above the grip
# The grip made round, 31 mm across, over the fist's width (|z| <= 34 mm), fading back to the model's section at the
# leather's ends (42 mm): the size on which the B3 power grip passes art/tools/grip_enclosure.py's gate (the
# Varangian's axe haft, art/varangian/gear/NOTES.md). The model's leather is a slightly curved 31 x 33 mm oval.
GRIP = {"radius": 0.0155, "full": 0.034}
# The model's apparent colours (sRGB): medians of sample_colours.py's Cycles render under the model's own light.
# The black leather's texture files are not in the download; its median (0.161, 0.149, 0.161) loses their
# magenta cast here.
COLOURS = {"bow_wood": (0.757, 0.459, 0.298), "grip_leather": (0.157, 0.157, 0.157), "cord": (0.804, 0.706, 0.682),
           "arrow_wood": (0.894, 0.561, 0.392), "arrow_leather": (0.302, 0.122, 0.090),
           "arrow_metal": (0.416, 0.416, 0.416), "feather": (0.510, 0.322, 0.212)}
BOW_MATERIALS = {"WoodBow": "bow_wood", "LeatherBlack": "grip_leather", "RopeBow": "cord"}
ARROW_MATERIALS = {"WoodBow": "arrow_wood", "LeatherBrown": "arrow_leather", "Metal": "arrow_metal", "Feather": "feather"}


def srgb_to_linear(c):
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def flat_material(key):
    mat = bpy.data.materials.new(f"sentinel_gear_{key}")
    lin = srgb_to_linear(COLOURS[key])
    mat.diffuse_color = (*lin, 1.0)
    mat.use_nodes = True
    mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (*lin, 1.0)
    mat["gear_model"] = KEY
    return mat


def evaluated(name):
    """The object's evaluated mesh in its own (local) space."""
    obj = bpy.data.objects[name]
    deps = bpy.context.evaluated_depsgraph_get()
    return bpy.data.meshes.new_from_object(obj.evaluated_get(deps), depsgraph=deps), obj


def co(me):
    a = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def material_vertices(me, name):
    index = [m.name for m in me.materials].index(name)
    return np.unique([v for p in me.polygons if p.material_index == index for v in p.vertices])


def loose_parts(bm):
    bm.verts.ensure_lookup_table()
    seen, parts = set(), []
    for v0 in bm.verts:
        if v0.index in seen:
            continue
        stack, part = [v0], []
        seen.add(v0.index)
        while stack:
            v = stack.pop()
            part.append(v.index)
            for e in v.link_edges:
                o = e.other_vert(v)
                if o.index not in seen:
                    seen.add(o.index)
                    stack.append(o)
        parts.append(part)
    return parts


def section(pts, me, axis, value):
    """Where the mesh's edges cross the plane pts[:, axis] == value."""
    e = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    a, b = pts[e[:, 0]], pts[e[:, 1]]
    da, db = a[:, axis] - value, b[:, axis] - value
    cut = da * db < 0
    t = (da[cut] / (da[cut] - db[cut]))[:, None]
    return a[cut] + t * (b[cut] - a[cut])


def retype(me, table):
    """Give the mesh flat materials in the model's colours, in the same slot order."""
    names = [m.name for m in me.materials]
    index = np.empty(len(me.polygons), dtype=np.int32)
    me.polygons.foreach_get("material_index", index)
    me.materials.clear()                                  # (this also zeroes every face's material index)
    for n in names:
        me.materials.append(flat_material(table[n]))
    me.polygons.foreach_set("material_index", index)
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])


def round_grip(me):
    """Round the grip's leather to GRIP["radius"] about the grip's axis (Sol's x = 0, y = -0.10) and straighten it
    onto that axis over the fist's width, fading back to the model's section at the leather's ends. Each point's
    distance from the section's centre scales by (target radius / the outer surface's radius that way), so the
    3 mm leather shell keeps its thickness in proportion; the wooden riser inside follows the section's centre."""
    P = co(me)
    leather = [i for i, m in enumerate(me.materials) if m.name == "sentinel_gear_grip_leather"][0]
    wood = [i for i, m in enumerate(me.materials) if m.name == "sentinel_gear_bow_wood"][0]
    axis = np.array([SOL_GRIP.x, SOL_GRIP.y])
    outer = [tuple(p.vertices) for p in me.polygons if p.material_index == leather
             and np.dot(np.array(p.center)[:2] - axis, np.array(p.normal)[:2]) > 0.0]
    tree = BVHTree.FromPolygons(P.tolist(), outer)
    O = P[np.unique([v for f in outer for v in f])]
    end = float(np.abs(O[:, 2]).max())
    zs, cx, cy = [], [], []
    for z0 in np.arange(O[:, 2].min(), O[:, 2].max(), 0.002):
        band = O[(O[:, 2] >= z0) & (O[:, 2] < z0 + 0.002)]
        if len(band) >= 8:
            zs.append(band[:, 2].mean())
            cx.append((band[:, 0].min() + band[:, 0].max()) / 2)
            cy.append((band[:, 1].min() + band[:, 1].max()) / 2)

    def centre(z):
        return np.array([np.interp(z, zs, cx), np.interp(z, zs, cy)])

    def weight(z):
        return float(np.clip((end - abs(z)) / (end - GRIP["full"]), 0.0, 1.0))

    def section_size(pts):
        band = pts[np.abs(pts[:, 2]) < 0.002]
        return [round(float(np.ptp(band[:, 0])) * 1000, 1), round(float(np.ptp(band[:, 1])) * 1000, 1)]

    before = section_size(O)
    new = P.copy()
    for i in material_vertices(me, "sentinel_gear_grip_leather"):
        v = P[i]
        c = centre(v[2])
        d = v[:2] - c
        rho = float(np.linalg.norm(d))
        if rho < 1e-7:
            continue
        u = d / rho
        hit = tree.ray_cast(Vector((*(c + u * 0.05), v[2])), Vector((-u[0], -u[1], 0.0)), 0.1)
        if hit[0] is None:
            continue
        target = np.array([*(axis + u * rho * GRIP["radius"] / (0.05 - hit[3])), v[2]])
        new[i] = v + weight(v[2]) * (target - v)
    for i in material_vertices(me, "sentinel_gear_bow_wood"):
        v = P[i]
        if abs(v[2]) <= end:
            new[i] = v + weight(v[2]) * np.array([*(axis - centre(v[2])), 0.0])
    me.vertices.foreach_set("co", new.reshape(-1))
    me.update()
    shift = np.linalg.norm(new - P, axis=1)
    return {"radius_m": GRIP["radius"], "full_over_z_m": [-GRIP["full"], GRIP["full"]], "leather_half_length_m": round(end, 4),
            "section_mm_x_y_before": before, "section_mm_x_y_after": section_size(new[np.unique([v for f in outer for v in f])]),
            "centre_line_off_axis_mm_max": round(float(np.max(np.linalg.norm(np.column_stack([cx, cy]) - axis, axis=1))) * 1000, 2),
            "largest_move_mm": round(float(shift.max()) * 1000, 2)}


def upper_hull(points):
    """The upper convex hull of 2-D points (u, v), sorted by u: the taut string over them."""
    pts = sorted(points)
    hull = []
    for p in pts:
        while len(hull) >= 2 and ((hull[-1][0] - hull[-2][0]) * (p[1] - hull[-2][1])
                                  - (hull[-1][1] - hull[-2][1]) * (p[0] - hull[-2][0])) >= 0.0:
            hull.pop()
        hull.append(p)
    return hull


# --------------------------------------------------------------------------- the bow

def prepare_bow():
    me, obj = evaluated("Bow")
    me.transform(obj.matrix_world)
    src = co(me)
    # the model's own string: the one loose part running nock to nock, under 2 mm thick
    bm = bmesh.new()
    bm.from_mesh(me)
    string = None
    for part in loose_parts(bm):
        p = src[part]
        size = np.ptp(p, axis=0)
        if size[0] > 1.3 and size[1] < 0.002 and size[2] < 0.002:
            string = part
    assert string is not None, "the model's string was not found"
    s_pts = src[string]
    ends = [s_pts[s_pts[:, 0] < s_pts[:, 0].min() + 0.001].mean(axis=0),
            s_pts[s_pts[:, 0] > s_pts[:, 0].max() - 0.001].mean(axis=0)]
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in string], context="VERTS")
    bm.to_mesh(me)
    bm.free()
    P = co(me)
    wood = P[material_vertices(me, "WoodBow")]
    leather_ids = material_vertices(me, "LeatherBlack")
    leather = P[leather_ids]
    # the grip: the leather's cross-section at the bow's middle (x = 0: the model is mirror-symmetric in x)
    ring = section(P, me, 0, 0.0005)                 # (clear of any vertex on the mirror plane)
    ring = ring[(np.abs(ring[:, 1] - leather[:, 1].mean()) < 0.03)]
    lring = ring[(ring[:, 1] >= leather[:, 1].min() - 1e-6) & (ring[:, 1] <= leather[:, 1].max() + 1e-6)]
    grip = np.array([0.0, (lring[:, 1].min() + lring[:, 1].max()) / 2, (lring[:, 2].min() + lring[:, 2].max()) / 2])
    tip_to_tip = float(np.ptp(wood[:, 0]))
    s = BOW_LENGTH / tip_to_tip
    # source +X (the bow's length) -> +Z, source +Y (the string side) stays +Y, source +Z -> -X
    R = Matrix(((0.0, 0.0, -1.0), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0))).to_4x4()
    to_sol = Matrix.Translation(SOL_GRIP) @ R @ Matrix.Scale(s, 4) @ Matrix.Translation(Vector(-grip))
    me.transform(to_sol)
    retype(me, BOW_MATERIALS)
    me.name = "Sentinel_Gear_Bow_Mesh"
    grip_report = round_grip(me)
    Q = co(me)
    wood_q, leather_q = Q[material_vertices(me, "sentinel_gear_bow_wood")], Q[leather_ids]
    cord_q = Q[material_vertices(me, "sentinel_gear_cord")]
    nocks = [to_sol @ Vector(tuple(e)) for e in ends]
    nocks.sort(key=lambda v: -v.z)                     # upper first
    # the belly (the string side, +Y) of each limb: its highest point every 5 mm along the bow, the string's
    # radius above it; sentinel_gear.py keeps the string on this side of it
    limb = np.vstack([wood_q, cord_q])
    belly = {}
    for name, sign in (("upper", 1.0), ("lower", -1.0)):
        rows = []
        tip = abs(nocks[0 if sign > 0 else 1].z)
        for z0 in np.arange(0.10, tip - 0.012, 0.005):
            band = limb[(sign * limb[:, 2] >= z0) & (sign * limb[:, 2] < z0 + 0.005)]
            if len(band):
                k = band[:, 1].argmax()
                rows.append([round(float(band[k, 2]), 5), round(float(band[k, 1] + STRING_RADIUS), 5)])
        belly[name] = rows
    # the string at rest (braced): taut from nock to nock over both bellies
    pts = [(v.z, v.y) for v in nocks] + [tuple(r) for r in belly["upper"] + belly["lower"]]
    rest = upper_hull(pts)
    rest_y0 = float(np.interp(0.0, [p[0] for p in rest], [p[1] for p in rest]))
    # the arrow's pass: the riser's width and the string side just above the grip
    near = Q[np.abs(Q[:, 2] - PASS_HEIGHT) < 0.004]
    grip_ring = Q[np.abs(Q[:, 2]) < 0.002]
    lq = leather_q
    native_leather = leather
    report = {
        "scale": round(s, 5),
        "source_size_m": {
            "tip_to_tip": round(tip_to_tip, 4),
            "string_nock_to_nock": round(float(np.linalg.norm(ends[1] - ends[0])), 4),
            "string_thickness": round(float(max(np.ptp(s_pts[:, 1]), np.ptp(s_pts[:, 2]))), 4),
            "recurve_past_string_line": round(float(wood[:, 1].max() - s_pts[:, 1].mean()), 4),
            "grip_leather_length_width_depth": [round(float(np.ptp(native_leather[:, 0])), 4),
                                                round(float(np.ptp(native_leather[:, 2])), 4),
                                                round(float(np.ptp(native_leather[:, 1])), 4)],
            "riser_width": round(float(np.ptp(wood[np.abs(wood[:, 0]) < 0.01][:, 2])), 4),
            "limb_width_near_tips": round(float(np.ptp(wood[np.abs(wood[:, 0]) > 0.66][:, 2])), 4),
        },
        "tip_to_tip_m": round(float(np.ptp(wood_q[:, 2])), 4),
        "string_nocks_sol": [[round(v, 5) for v in n] for n in nocks],
        "string_nock_to_nock_m": round((nocks[0] - nocks[1]).length, 4),
        "grip_centre_sol": list(SOL_GRIP),
        "grip_leather_m": {"length": round(float(np.ptp(lq[:, 2])), 4), "width_x": round(float(np.ptp(lq[:, 0])), 4),
                           "depth_y": round(float(np.ptp(lq[:, 1])), 4),
                           "string_side_y": round(float(lq[np.abs(lq[:, 2]) < 0.005][:, 1].max()), 4)},
        "grip_section_y_range_m": [round(float(grip_ring[:, 1].min()), 4), round(float(grip_ring[:, 1].max()), 4)],
        "grip_rounding": grip_report,
        "at_arrow_pass": {"z": PASS_HEIGHT, "half_width_x": round(float(np.abs(near[:, 0]).max()), 4),
                          "y_range": [round(float(near[:, 1].min()), 4), round(float(near[:, 1].max()), 4)]},
        "string_radius": STRING_RADIUS,
        "belly": belly,
        "rest_string_sol": [[round(u, 5), round(v, 5)] for u, v in rest],
        "brace_from_grip_centre_m": round(rest_y0 - SOL_GRIP.y, 4),
        "brace_from_grip_face_m": round(rest_y0 - float(lq[np.abs(lq[:, 2]) < 0.005][:, 1].max()), 4),
        "colours_srgb": {k: COLOURS[k] for k in ("bow_wood", "grip_leather", "cord")},
    }
    return me, report


# --------------------------------------------------------------------------- the arrow

def prepare_arrow():
    me, _obj = evaluated("Arrow")                         # local: the shaft along Z, the head at -Z
    A = co(me)
    metal = A[material_vertices(me, "Metal")]
    feather = A[material_vertices(me, "Feather")]
    shaft = A[material_vertices(me, "WoodBow")]
    wrap = A[material_vertices(me, "LeatherBrown")]
    z_end, z_tip = float(A[:, 2].max()), float(A[:, 2].min())
    head = metal[metal[:, 2] < 0.0]
    vane = feather[feather[:, 1].argmax()]
    assert abs(vane[0]) < 0.002 and vane[1] > 0.015, "the cock feather should stand along the model's +Y"
    native_to_head = z_end - NOCK_DEPTH - float(head[:, 2].max())
    k = ARROW_NOCK_TO_HEAD / native_to_head
    # +Z to the head, the cock feather along +X, the nock at SOL_NOCK, scaled about the nock
    R = Matrix(((0.0, 1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, -1.0))).to_4x4()
    to_sol = (Matrix.Translation(SOL_NOCK) @ R @ Matrix.Scale(k, 4)
              @ Matrix.Translation((0.0, 0.0, -(z_end - NOCK_DEPTH))))
    me.transform(to_sol)
    retype(me, ARROW_MATERIALS)
    me.name = "Sentinel_Gear_Arrow_Mesh"
    radius = lambda pts: float(np.linalg.norm(pts[:, :2], axis=1).max())  # noqa: E731
    report = {
        "scale": round(k, 5),
        "source_size_m": {"length": round(z_end - z_tip, 4), "nock_to_head_base": round(native_to_head, 4),
                          "shaft_diameter": round(2 * radius(shaft), 4)},
        "length_m": round(k * (z_end - z_tip), 4),
        "nock_to_head_base_m": round(k * native_to_head, 4),
        "nock_to_tip_m": round(k * (z_end - NOCK_DEPTH - z_tip), 4),
        "nock_end_sol_z": round(SOL_NOCK.z - k * NOCK_DEPTH, 5),
        "shaft_diameter_m": round(k * 2 * radius(shaft), 4),
        "head_length_m": round(k * (float(head[:, 2].max()) - z_tip), 4),
        "head_diameter_m": round(k * 2 * radius(head), 4),
        "fletching_from_end_m": [round(k * (z_end - float(feather[:, 2].max())), 4),
                                 round(k * (z_end - float(feather[:, 2].min())), 4)],
        "fletching_span_m": round(k * 2 * radius(feather), 4),
        "bindings_from_end_m": [round(k * (z_end - float(wrap[:, 2].max())), 4), round(k * (z_end - float(wrap[:, 2].min())), 4)],
        "nock_depth_m": round(k * NOCK_DEPTH, 4),
        "colours_srgb": {c: COLOURS[c] for c in ("arrow_wood", "arrow_leather", "arrow_metal", "feather")},
    }
    # the quiver's arrows: the nock end only (the rest would pass out of the bottom of Sol's short case)
    quiver = me.copy()
    quiver.name = "Sentinel_Gear_Quiver_Arrow_Mesh"
    bm = bmesh.new()
    bm.from_mesh(quiver)
    cut = report["nock_end_sol_z"] + QUIVER_KEEP
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0.0, 0.0, cut),
                           plane_no=(0.0, 0.0, 1.0), clear_outer=True)
    bm.to_mesh(quiver)
    bm.free()
    report["quiver_arrow_kept_m"] = QUIVER_KEEP
    return me, quiver, report


def main():
    bow, bow_rep = prepare_bow()
    arrow, quiver, arrow_rep = prepare_arrow()
    OUT.mkdir(parents=True, exist_ok=True)
    source = f"{SOURCE['title']} by {SOURCE['author']}, {SOURCE['url']}"
    for me, part in ((bow, "bow"), (arrow, "arrow"), (quiver, "quiver_arrow")):
        me["gear_model"] = KEY
        me["gear_part"] = part
        me["gear_source"] = source
    path = OUT / f"{KEY}.blend"
    if path.exists():
        n = 1
        while path.with_name(f"{path.name}.bak.v{n}").exists():
            n += 1
        path.rename(path.with_name(f"{path.name}.bak.v{n}"))
    bpy.data.libraries.write(str(path), {bow, arrow, quiver}, fake_user=True, compress=True)
    report = {"key": KEY, "source": SOURCE, "blend": path.name,
              "meshes": {"bow": bow.name, "arrow": arrow.name, "quiver_arrow": quiver.name},
              "vertices": {"bow": len(bow.vertices), "arrow": len(arrow.vertices), "quiver_arrow": len(quiver.vertices)},
              "faces": {"bow": len(bow.polygons), "arrow": len(arrow.polygons), "quiver_arrow": len(quiver.polygons)},
              "bow": bow_rep, "arrow": arrow_rep}
    (OUT / f"{KEY}.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", path)
    for k, v in report.items():
        if k not in ("bow", "arrow"):
            print(f"## {k}: {json.dumps(v)}")
    for part in ("bow", "arrow"):
        for k, v in report[part].items():
            if k not in ("belly", "rest_string_sol"):
                print(f"## {part} {k}: {json.dumps(v)}")
    print("## bow rest string (sol z, y):", json.dumps(bow_rep["rest_string_sol"]))


main()
