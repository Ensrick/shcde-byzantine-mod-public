"""The author's sulitsa (CGTrader "Javelin Medieval" by diolator, Royalty Free License, No AI) prepared as
the Vanguard's javelin: one mesh in the old procedural javelin's frame and length, wood and iron, written
to art/vanguard/gear/_source/prepared/sulitsa.blend with its measurements in sulitsa.json (both
git-ignored: the licence forbids passing the model on; NOTES.md).

  - Length: scaled uniformly (no proportion changed) to the old javelin's 1.71 m from butt to point.
  - Frame (build_vanguard.javelin's): the origin on the shaft's axis GRIP_FROM_BUTT from the butt, where
    the fist and the shield-hand bundle hold it; +Z along the shaft to the point; +X across the blade's
    width, so the bundle's spares, set side by side along X, show their blades edge to edge.
  - Material: the model's one flat grey is replaced by wood on the shaft and iron on the socket and blade
    (its loose parts: the shaft and its butt cap are wood, the socket and the blade iron); its UVs are
    kept. The Vanguard's own wood, steel and leather replace these when the javelins are put on
    (sulitsa.py).
  - Grip binding (the lead, 2026-09-27): a leather binding BINDING_DIAMETER across over BINDING (along the
    shaft, about the grip), wider than the fist, where the right fist closes on the 25 mm shaft: the size on
    which the B3 power grip passes art/tools/grip_enclosure.py. A tube eased onto the shaft at its ends,
    in place of the shaft's own faces under it (the gate measures the first surface out from the axis,
    so a shaft left inside would read as the grip).

Run once after convert_sulitsa.py, from the repository root (Blender 4.4, headless):
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      --python art/vanguard/gear/prepare_sulitsa.py
"""

import json
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "_source" / "sulitsa.glb"
OUT = HERE / "_source" / "prepared"
KEY = "sulitsa"
CREDIT = {"title": "Javelin Medieval", "author": "diolator", "site": "CGTrader",
          "url": "https://www.cgtrader.com/free-3d-models/military/other/throwing-weapon-medieval",
          "licence": "CGTrader Royalty Free License (No AI)", "file": "sulitsa.FBX (ASCII FBX 7400)"}
# the old procedural javelin (build_vanguard.javelin): butt -0.76 m, point +0.95 m about the grip, a 33 mm
# shaft, a 0.20 m cone head 70 mm across and a 0.05 m butt spike
OLD = {"length_m": 1.71, "grip_from_butt_m": 0.76, "shaft_diameter_mm": 33.0, "head_length_m": 0.20,
       "head_width_mm": 70.0, "butt_spike_m": 0.05}
LENGTH = OLD["length_m"]
GRIP_FROM_BUTT = OLD["grip_from_butt_m"]
WOOD = ((0.32, 0.19, 0.085, 1.0), 0.0, 0.83)          # build_vanguard's Vanguard_Javelin_Wood
IRON = ((0.64, 0.69, 0.73, 1.0), 0.83, 0.28)          # build_vanguard's Vanguard_Weapon_Steel
LEATHER = ((0.29, 0.16, 0.085, 1.0), 0.0, 0.8)        # build_vanguard's Vanguard_Shield_Leather
# the fist spans about 54 mm below its centre and 49 mm above along a grip (measured on the B3 grip on the
# Vanguard's sword); the binding covers that and a little more, easing to the shaft over its ends
BINDING = (-0.060, 0.056)
BINDING_DIAMETER = 0.031
BINDING_EASE = 0.004
BINDING_SIDES = 20


def backup(path):
    if path.exists():
        n = 1
        while path.with_name(f"{path.name}.bak.v{n}").exists():
            n += 1
        path.rename(path.with_name(f"{path.name}.bak.v{n}"))


def material(name, spec):
    rgba, metallic, roughness = spec
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgba
    mat.metallic, mat.roughness = metallic, roughness
    mat["gear_model"] = KEY
    return mat


def loose_parts(bm):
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
        parts.append(comp)
    return parts


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(SOURCE))
    src = next(o for o in bpy.data.objects if o.type == "MESH")
    me = src.data.copy()
    me.transform(src.matrix_world)
    me.name = "Sulitsa_Javelin_Model"
    bm = bmesh.new()
    bm.from_mesh(me)
    merged = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)       # glTF splits vertices at UV seams
    merged -= len(bm.verts)

    # the shaft's axis and its two ends; the point is the end that narrows to nothing
    co = np.array([v.co for v in bm.verts])
    centre = co.mean(axis=0)
    axis = np.linalg.svd(co - centre)[2][0]
    t = (co - centre) @ axis
    radial = np.linalg.norm((co - centre) - np.outer(t, axis), axis=1)
    near_hi = radial[t > t.max() - 0.02].max()
    near_lo = radial[t < t.min() + 0.02].max()
    if near_lo < near_hi:
        axis, t = -axis, -t
    native = float(t.max() - t.min())
    scale = LENGTH / native
    u = (t - t.min()) / native                                      # 0 at the butt, 1 at the point

    # wood and iron by loose part: the parts beyond the shaft's middle are the socket and the blade
    wood, iron = material("Sulitsa_Wood", WOOD), material("Sulitsa_Iron", IRON)
    me.materials.clear()
    me.materials.append(wood)
    me.materials.append(iron)
    is_iron = np.zeros(len(co), bool)
    parts = loose_parts(bm)
    for comp in parts:
        if u[comp].min() > 0.5:
            is_iron[comp] = True
    for f in bm.faces:
        f.material_index = int(all(is_iron[v.index] for v in f.verts))
    socket_u = float(u[is_iron].min())

    # the blade's width across the shaft (its flat faces' normal is the thickness)
    blade = u > socket_u + 0.5 * (1.0 - socket_u)
    across = (co[blade] - centre) - np.outer((co[blade] - centre) @ axis, axis)
    width_dir = np.linalg.svd(across - across.mean(axis=0))[2][0]
    width_dir -= axis * (width_dir @ axis)
    width_dir /= np.linalg.norm(width_dir)
    thick_dir = np.cross(axis, width_dir)

    def profile(lo, hi):
        sel = (u >= lo) & (u <= hi)
        rel = co[sel] - centre
        w = rel @ width_dir
        h = rel @ thick_dir
        return float(w.max() - w.min()) * scale, float(h.max() - h.min()) * scale

    band = 0.01
    bands = [(round(float(a), 3), *profile(a, a + band)) for a in np.arange(socket_u, 1.0, band) if
             ((u >= a) & (u <= a + band)).any()]
    blade_start = next(a for a, w, h in bands if w > 2.5 * h)
    blade_w = max(w for a, w, h in bands if a >= blade_start)
    blade_h = min(h for a, w, h in bands if a >= blade_start and w > 0.8 * blade_w)

    # the frame: origin on the axis GRIP_FROM_BUTT from the butt, +Z to the point, +X across the blade
    origin = centre + axis * (t.min() + GRIP_FROM_BUTT / scale)
    rot = Matrix((width_dir, thick_dir, axis)).to_4x4()             # rows: native directions -> local x, y, z
    to_local = Matrix.Scale(scale, 4) @ rot @ Matrix.Translation(-Vector(origin))
    bm.transform(to_local)
    bm.to_mesh(me)
    bm.free()
    me.update()

    # shaft diameter at the butt, at the grip and under the socket: chords through the axis
    tree = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices for p in me.polygons])

    def diameter(z):
        out = []
        for a in np.radians(np.arange(0, 180, 15)):
            d = Vector((np.cos(a), np.sin(a), 0.0))
            hits = [tree.ray_cast(Vector((0, 0, z)) + d * 0.1 * s, -d * s, 0.1) for s in (1, -1)]
            if all(h[0] is not None for h in hits):
                out.append((hits[0][0] - hits[1][0]).length)
        return round(float(np.mean(out)) * 1000, 1) if out else None

    zs = np.array([v.co.z for v in me.vertices])
    butt, point = float(zs.min()), float(zs.max())
    socket_z = butt + socket_u * LENGTH
    shaft_r = {z: (diameter(z) or 25.2) / 2000.0 for z in BINDING}
    shaft_mm = {"butt": diameter(butt + 0.05), "grip": diameter(0.0),
                "grip_plus_minus_45mm": [diameter(-0.045), diameter(0.045)], "under_socket": diameter(socket_z - 0.03)}

    # the grip binding: the shaft's faces under it cut away, a tube eased from the shaft's cut ends out to
    # BINDING_DIAMETER in their place
    leather = material("Sulitsa_Leather", LEATHER)
    me.materials.append(leather)
    bm = bmesh.new()
    bm.from_mesh(me)
    lo, hi = BINDING
    for z in BINDING:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0.0, 0.0, z),
                               plane_no=(0.0, 0.0, 1.0))
    under = [f for f in bm.faces if all(lo - 1e-6 <= v.co.z <= hi + 1e-6 for v in f.verts)]
    bmesh.ops.delete(bm, geom=under, context="FACES")
    rings = [(lo, shaft_r[lo]), (lo + BINDING_EASE, BINDING_DIAMETER / 2), (hi - BINDING_EASE, BINDING_DIAMETER / 2),
             (hi, shaft_r[hi])]
    loops = []
    for z, r in rings:
        loops.append([bm.verts.new((r * np.cos(2 * np.pi * k / BINDING_SIDES), r * np.sin(2 * np.pi * k / BINDING_SIDES), z))
                      for k in range(BINDING_SIDES)])
    for a, b in zip(loops, loops[1:]):
        for k in range(BINDING_SIDES):
            f = bm.faces.new((a[k], a[(k + 1) % BINDING_SIDES], b[(k + 1) % BINDING_SIDES], b[k]))
            f.material_index = 2
            f.smooth = True
    bm.to_mesh(me)
    bm.free()
    me.update()
    tree = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices for p in me.polygons])
    report = {
        "source": {**CREDIT, "converted": SOURCE.name},
        "native_length_m": round(native, 4), "scale": round(scale, 5), "length_m": round(point - butt, 4),
        "butt_z_m": round(butt, 4), "point_z_m": round(point, 4), "grip_from_butt_m": GRIP_FROM_BUTT,
        "shaft_diameter_mm": shaft_mm,
        "head": {"from_socket_m": round(point - socket_z, 4), "socket_m": round((blade_start - socket_u) * LENGTH, 4),
                 "blade_m": round((1.0 - blade_start) * LENGTH, 4), "blade_width_mm": round(blade_w * 1000, 1),
                 "blade_thickness_mm": round(blade_h * 1000, 1)},
        "at_57_37_px_per_m": {"head_px": round((point - socket_z) * 57.37, 1),
                              "blade_width_px": round(blade_w * 57.37, 2),
                              "shaft_px": round((shaft_mm["grip"] or 0) / 1000 * 57.37, 2)},
        "binding": {"from_to_m": list(BINDING), "diameter_mm": BINDING_DIAMETER * 1000,
                    "shaft_under_it_mm": [round(2000 * r, 1) for r in shaft_r.values()],
                    "shaft_faces_replaced": len(under), "measured_at_grip_mm": diameter(0.0)},
        "old_procedural": OLD,
        "merged_seam_vertices": merged, "loose_parts": len(parts),
        "vertices": len(me.vertices), "faces": len(me.polygons),
        "iron_faces": sum(1 for p in me.polygons if p.material_index == 1),
        "uv_layers": [uv.name for uv in me.uv_layers]}
    me["gear_model"] = KEY
    me["gear_source"] = f"{CREDIT['title']} by {CREDIT['author']} ({CREDIT['site']}, {CREDIT['licence']}), {CREDIT['url']}"
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{KEY}.blend"
    backup(path)
    bpy.data.libraries.write(str(path), {me, wood, iron, leather}, fake_user=True, compress=True)
    js = OUT / f"{KEY}.json"
    backup(js)
    js.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", path)
    print("## report", json.dumps(report))


main()
