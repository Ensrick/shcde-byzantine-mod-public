"""Read-only look at the downloaded ornate mace (gear/NOTES.md): size, axis, which end is the head, the haft's
cross-section along it, UVs and textures. Prints only; writes nothing.

  pwsh -File art/cataphract/gear/run_blender.ps1 -Script art/cataphract/gear/inspect_mace.py -Tag inspect
"""

from pathlib import Path

import bpy
import numpy as np

GEAR = Path(__file__).resolve().parent
OBJ = GEAR / "_source" / "scene" / "ornate_spiked_mace_pbr_v1.obj"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=str(OBJ))
objs = [o for o in bpy.data.objects if o.type == "MESH"]
print("## objects", [(o.name, len(o.data.vertices), len(o.data.polygons), [m.name for m in o.data.materials],
                     [uv.name for uv in o.data.uv_layers]) for o in objs])
o = objs[0]
print("## matrix_world", [tuple(round(v, 4) for v in r) for r in o.matrix_world])
me = o.data.copy()
me.transform(o.matrix_world)
co = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
print("## bbox", co.min(axis=0).round(4).tolist(), co.max(axis=0).round(4).tolist())
c = co.mean(axis=0)
w, v = np.linalg.eigh(np.cov((co - c).T))
axis = v[:, 2]
print("## pca eigen", w.round(6).tolist(), "long axis", axis.round(4).tolist())
t = (co - c) @ axis
r = np.linalg.norm((co - c) - np.outer(t, axis), axis=1)
lo, hi = t.min(), t.max()
print("## length along axis", round(float(hi - lo), 4))
for k in range(40):
    a, b = lo + (hi - lo) * k / 40, lo + (hi - lo) * (k + 1) / 40
    sel = (t >= a) & (t < b)
    if sel.any():
        print(f"## slice {k:2d} t {a - lo:7.4f}-{b - lo:7.4f} n {int(sel.sum()):6d} r_max {r[sel].max():.4f} "
              f"r_med {np.median(r[sel]):.4f}")
tris = sum(len(p.vertices) - 2 for p in me.polygons)
print("## triangles", tris, "polygons", len(me.polygons), "vertices", len(me.vertices))
for img in bpy.data.images:
    print("## image", img.name, tuple(img.size), img.colorspace_settings.name, img.filepath)
for mat in bpy.data.materials:
    if mat.use_nodes:
        print("## material", mat.name, [(n.type, n.name) for n in mat.node_tree.nodes])
