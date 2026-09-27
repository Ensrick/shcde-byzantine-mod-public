"""Cataphract gear: frame the author's downloaded ornate mace (gear/NOTES.md) as family A's mace and save it as
one mesh to art/cataphract/gear/_source/prepared/ornate_mace.blend, with its measurements in ornate_mace.json
beside it. Nothing written here is committed: the model's licence forbids redistribution.

Run from the repository root (one headless Blender at below-normal priority):
  pwsh -File art/cataphract/gear/run_blender.ps1 -Script art/cataphract/gear/prepare_mace.py -Tag prepare
  (-ScriptArgs full writes the undecimated ornate_mace_full.blend, for the decimation check only)

- Source: gear/_source/scene/ornate_spiked_mace_pbr_v1.obj (a copy of the zip in the author's Downloads,
  which is never touched) and its base colour and normal maps.
- Frame: as cat_common.build_mace's (the gear kit's flanged mace, 20 % larger): the butt at the origin, +Z up
  the haft to the head, 0.792 m overall (butt to the spike's tip); one flange of the head toward +Y. The fist's
  line (+Z) is the haft's centreline fitted over the fist's width round the grip, 0.12 m above the butt.
- The haft is made round, 31 mm across, where the fist closes (0.05-0.19 m above the butt, fading back to the
  model's ornamented haft over 1-3 cm): the one round size on which the B3 power grip passes
  art/tools/grip_enclosure.py (varangian-gear's finding for the Varangian's axe).
- Decimated (collapse) to about a tenth; the grip is rounded after the decimation, so it stays exactly round.
- Material: the model's base colour and normal maps (downscaled to 1024 px) on a Principled BSDF made a little
  shiny: metallic 0.85, roughness 0.30. Workbench shows the base colour texture (the active image).
"""

import json
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

GEAR = Path(__file__).resolve().parent
SRC = GEAR / "_source"
OUT = SRC / "prepared"
OBJ = SRC / "scene" / "ornate_spiked_mace_pbr_v1.obj"
TEX = {"basecolor": SRC / "textures" / "ornate_spiked_mace_pbr_v1_basecolor.jpg",
       "normal": SRC / "textures" / "ornate_spiked_mace_pbr_v1_normal.png"}
KEY = "ornate_mace"
SOURCE = {"title": "Ornate Fantasy Mace - Game-Ready PBR Melee Weapon", "author": "neofigurelab",
          "licence": "CGTrader Royalty Free License",
          "url": "https://www.cgtrader.com/free-3d-models/military/other/ornate-fantasy-mace-game-ready-pbr-melee-weapon",
          "file": "ornate_spiked_mace_pbr_v1.zip"}
# The old mace (art/tools/gear_kit.build_mace, x1.2 in cat_common.build_mace) and the B3 grip.
MACE = {"length": 0.792, "grip": 0.12, "haft_d": 0.031, "round": (0.05, 0.19), "fade": (0.01, 0.03),
        "fist_half": 0.045}
DECIMATE = 0.10                 # collapse ratio (the whole mesh; the grip is rounded afterwards)
SHINE = {"metallic": 0.85, "roughness": 0.30}        # tuned by eye in Cycles (mace_look.py tune: 0.25-0.45)
TEXTURE_PX = 1024
ARGS = dict(a.split("=") if "=" in a else (a, "1") for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []))
OUT_NAME = KEY
if "full" in ARGS:              # -- full: no decimation, written as ornate_mace_full.blend (the decimation check)
    DECIMATE, OUT_NAME = 1.0, f"{KEY}_full"


def co_of(me):
    a = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def set_co(me, pts):
    me.vertices.foreach_set("co", np.asarray(pts, dtype=float).reshape(-1))
    me.update()


def edges_of(me):
    a = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get("vertices", a)
    return a.reshape(-1, 2)


def section(pts, edge_ix, z):
    """Where the mesh's edges cross the plane pts[:, 2] == z: the cross-section's outline points."""
    a, b = pts[edge_ix[:, 0]], pts[edge_ix[:, 1]]
    da, db = a[:, 2] - z, b[:, 2] - z
    cut = da * db < 0
    t = (da[cut] / (da[cut] - db[cut]))[:, None]
    return a[cut] + t * (b[cut] - a[cut])


def pca(pts):
    c = pts.mean(axis=0)
    w, v = np.linalg.eigh(np.cov((pts - c).T))
    return c, w, v


def srgb_to_linear(c):
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def small_image(path, name, colorspace):
    """The texture downscaled to TEXTURE_PX, saved as PNG in prepared/ and packed."""
    img = bpy.data.images.load(str(path))
    src_size = tuple(img.size)
    img.scale(TEXTURE_PX, TEXTURE_PX)
    px = np.empty(TEXTURE_PX * TEXTURE_PX * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    out = OUT / f"{KEY}_{name}_{TEXTURE_PX}.png"
    small = bpy.data.images.new(f"{KEY}_{name}_{TEXTURE_PX}", TEXTURE_PX, TEXTURE_PX, alpha=True)
    small.colorspace_settings.name = colorspace
    small.pixels.foreach_set(px)
    small.filepath_raw, small.file_format = str(out), "PNG"
    small.save()
    bpy.data.images.remove(small)
    bpy.data.images.remove(img)
    tex = bpy.data.images.load(str(out))
    tex.name = f"{KEY}_{name}_{TEXTURE_PX}"
    tex.colorspace_settings.name = colorspace
    tex.pack()
    tex["gear_model"] = KEY
    return tex, src_size, px.reshape(-1, 4)


def shiny_material(base, normal, mean_srgb):
    mat = bpy.data.materials.new(f"cataphract_{KEY}")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    t_base = nodes.new("ShaderNodeTexImage")
    t_base.image = base
    t_norm = nodes.new("ShaderNodeTexImage")
    t_norm.image = normal
    n_map = nodes.new("ShaderNodeNormalMap")
    n_map.uv_map = "UVMap"
    links.new(t_base.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(t_norm.outputs["Color"], n_map.inputs["Color"])
    links.new(n_map.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = SHINE["metallic"]
    bsdf.inputs["Roughness"].default_value = SHINE["roughness"]
    nodes.active = t_base                               # Workbench's texture colour shows the active image
    mat.diffuse_color = (*srgb_to_linear(mean_srgb), 1.0)
    mat.metallic, mat.roughness = SHINE["metallic"], SHINE["roughness"]
    mat["gear_model"] = KEY
    return mat


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.obj_import(filepath=str(OBJ))
    obj = next(o for o in bpy.data.objects if o.type == "MESH")
    me = obj.data
    me.transform(obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)
    P = co_of(me)
    n_src = {"vertices": len(me.vertices), "faces": len(me.polygons),
             "triangles": sum(len(p.vertices) - 2 for p in me.polygons)}
    # the long axis; the head is the end with the wide flanges
    c, _w, v = pca(P)
    u = v[:, 2]
    t = (P - c) @ u
    r = np.linalg.norm((P - c) - np.outer(t, u), axis=1)
    lo, hi = t.min(), t.max()
    span = hi - lo
    head_hi = r[t > hi - 0.15 * span].max() > r[t < lo + 0.15 * span].max()
    if not head_hi:
        u, t = -u, -t
        lo, hi = -hi, -lo
    s = MACE["length"] / (hi - lo)
    # the haft's centreline: cross-section middles every 5 mm (scaled) between the pommel and the head
    x0 = np.cross(u, [0.0, 0.0, 1.0]) if abs(u[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    x0 /= np.linalg.norm(x0)
    y0 = np.cross(u, x0)
    R0 = np.column_stack([x0, y0, u])
    L0 = (P - c) @ R0                                      # the model in a frame with z along the long axis
    E = edges_of(me)
    rows = []
    for z in np.arange(lo + 0.06 / s, lo + 0.58 / s, 0.005 / s):
        ring = section(L0, E, z)
        if len(ring) >= 16:
            rows.append(((ring[:, 0].min() + ring[:, 0].max()) / 2, (ring[:, 1].min() + ring[:, 1].max()) / 2, z,
                         float(np.median(np.linalg.norm(ring[:, :2] - [(ring[:, 0].min() + ring[:, 0].max()) / 2,
                                                                          (ring[:, 1].min() + ring[:, 1].max()) / 2], axis=1)))))
    cl = np.array(rows)
    # the fist's line: the centreline fitted over the fist's width round the grip
    zg = lo + MACE["grip"] / s
    fist = cl[np.abs(cl[:, 2] - zg) <= MACE["fist_half"] / s][:, :3]
    f_c, _w, f_v = pca(fist)
    zl = f_v[:, 2] * np.sign(f_v[2, 2])
    # the butt: the fist's line at the model's lowest point along it
    L1 = L0 - f_c
    tz = L1 @ zl
    butt = f_c + zl * tz.min()
    # roll: one of the head's flanges toward +Y (the widest head section's farthest points)
    xl = np.cross([0.0, 1.0, 0.0], zl)
    xl /= np.linalg.norm(xl)
    yl = np.cross(zl, xl)
    Rz = np.column_stack([xl, yl, zl])
    L = (L0 - butt) @ Rz                                   # butt at the origin, z along the fist's line
    head = L[L[:, 2] > 0.70 * L[:, 2].max()]
    rad = np.linalg.norm(head[:, :2], axis=1)
    widest = head[rad > 0.97 * rad.max()]
    ang = np.arctan2(widest[:, 1], widest[:, 0])
    flange = float(np.arctan2(np.sin(ang).mean(), np.cos(ang).mean()))
    turn = np.pi / 2 - flange
    Rt = np.array([[np.cos(turn), -np.sin(turn), 0.0], [np.sin(turn), np.cos(turn), 0.0], [0.0, 0.0, 1.0]])
    L = (L @ Rt.T) * s
    set_co(me, L)
    me.update()
    # flange count: peaks of the head's radius round the axis at its widest height
    band = L[(L[:, 2] > 0.70 * L[:, 2].max())]
    bins = np.zeros(72)
    for a_, rr in zip(np.arctan2(band[:, 1], band[:, 0]), np.linalg.norm(band[:, :2], axis=1)):
        k = int((a_ + np.pi) / (2 * np.pi) * 72) % 72
        bins[k] = max(bins[k], rr)
    peaks = [k for k in range(72) if bins[k] > 0.9 * bins.max() and bins[k] >= bins[k - 1] and bins[k] >= bins[(k + 1) % 72]]
    # decimate the framed mesh (collapse, UVs kept), then make the grip round on the result
    dec = obj.modifiers.new("decimate", "DECIMATE")
    dec.decimate_type = "COLLAPSE"
    dec.ratio = DECIMATE
    dec.use_collapse_triangulate = False
    deps = bpy.context.evaluated_depsgraph_get()
    dme = bpy.data.meshes.new_from_object(obj.evaluated_get(deps), depsgraph=deps)
    dme.name = "Cataphract_Gear_Ornate_Mace_Mesh"
    D = co_of(dme)
    # the grip: round, 31 mm across, on the fist's line (the z axis)
    zr0, zr1 = MACE["round"]
    fd0, fd1 = MACE["fade"]
    target = MACE["haft_d"] / 2
    before = {}
    E = edges_of(dme)
    for zz in (0.075, 0.12, 0.165):
        ring = section(D, E, zz)
        rr = np.linalg.norm(ring[:, :2], axis=1)
        before[f"z={zz:.3f}"] = [round(float(rr.min()) * 1000, 1), round(float(np.median(rr)) * 1000, 1),
                                 round(float(rr.max()) * 1000, 1)]
    z = D[:, 2]
    w = np.clip((z - (zr0 - fd0)) / fd0, 0.0, 1.0) * np.clip(((zr1 + fd1) - z) / fd1, 0.0, 1.0)
    rho = np.linalg.norm(D[:, :2], axis=1)
    inside = (w > 0) & (rho > 1e-6)
    new = D.copy()
    scale = np.ones(len(D))
    scale[inside] = 1.0 + (target / rho[inside] - 1.0) * w[inside]
    new[:, 0] *= scale
    new[:, 1] *= scale
    moved = float(np.linalg.norm(new - D, axis=1).max())
    set_co(dme, new)
    # checks on the prepared mesh
    Q = co_of(dme)
    E2 = edges_of(dme)
    grip = {}
    for zz in (0.06, 0.075, 0.12, 0.165, 0.18):
        ring = section(Q, E2, zz)
        rr = np.linalg.norm(ring[:, :2], axis=1)
        grip[f"z={zz:.3f}"] = {"radius_mm_min_median_max": [round(float(rr.min()) * 1000, 2),
                                                            round(float(np.median(rr)) * 1000, 2),
                                                            round(float(rr.max()) * 1000, 2)],
                               "outline_points": int(len(ring))}
    prof = []
    for zz in np.linspace(0.01, MACE["length"] - 0.01, 17):
        sel = np.abs(Q[:, 2] - zz) < 0.012
        if sel.any():
            prof.append([round(float(zz), 3), round(float(np.linalg.norm(Q[sel, :2], axis=1).max()) * 1000, 1)])
    # material
    base, base_src, bpx = small_image(TEX["basecolor"], "basecolor", "sRGB")
    normal, normal_src, _n = small_image(TEX["normal"], "normal", "Non-Color")
    mean = [float(v) for v in bpx[:, :3].mean(axis=0)]
    mat = shiny_material(base, normal, mean)
    dme.materials.clear()
    dme.materials.append(mat)
    for p in dme.polygons:
        p.material_index = 0
        p.use_smooth = True
    dme["gear_model"] = KEY
    dme["gear_source"] = f"{SOURCE['title']} by {SOURCE['author']}, {SOURCE['url']} ({SOURCE['licence']})"
    path = OUT / f"{OUT_NAME}.blend"
    if path.exists():
        n = 1
        while path.with_name(f"{path.name}.bak.v{n}").exists():
            n += 1
        path.rename(path.with_name(f"{path.name}.bak.v{n}"))
    bpy.data.libraries.write(str(path), {dme}, fake_user=True, compress=True)
    report = {
        "key": KEY, "source": SOURCE, "source_mesh": n_src,
        "prepared_mesh": {"vertices": len(dme.vertices), "faces": len(dme.polygons),
                          "triangles": sum(len(p.vertices) - 2 for p in dme.polygons)},
        "scale": round(s, 7), "source_length_units": round(float(hi - lo), 3),
        "overall_length_m": round(float(Q[:, 2].max() - Q[:, 2].min()), 4),
        "butt_z_m": round(float(Q[:, 2].min()), 4), "tip_z_m": round(float(Q[:, 2].max()), 4),
        "fist_line_vs_long_axis_deg": round(float(np.degrees(np.arccos(abs(zl[2])))), 3),
        "haft_centreline_radius_mm_median": round(float(np.median(cl[:, 3])) * s * 1000, 2),
        "grip_radius_before_mm_min_median_max": before,
        "grip_after": grip, "grip_rounding_largest_move_mm": round(moved * 1000, 2),
        "head_flanges_found": len(peaks), "head_radius_m": round(float(bins.max()), 4),
        "profile_z_m_max_radius_mm": prof,
        "decimate_ratio": DECIMATE,
        "material": {"metallic": SHINE["metallic"], "roughness": SHINE["roughness"],
                     "textures_px": TEXTURE_PX, "basecolor_source_px": list(base_src),
                     "normal_source_px": list(normal_src), "basecolor_mean_srgb": [round(v, 4) for v in mean]},
    }
    (OUT / f"{OUT_NAME}.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", path)
    for k, v in report.items():
        print(f"## {k}: {json.dumps(v)}")


main()
