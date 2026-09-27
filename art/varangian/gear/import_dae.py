"""Import a downloaded Collada (.dae) model into an empty scene and save it as a .blend beside it, for the other gear
scripts, then print what it holds: objects, meshes, materials, images and the world bounds. Read only for the .dae;
the .blend it writes stays in the git-ignored gear/_source/.

  pwsh -File art/varangian/gear/run_blender.ps1 -Script art/varangian/gear/import_dae.py -Tag import_armour \
       -ScriptArgs art/varangian/gear/_source/nordwar_armour/source/model/model.dae
"""

import sys
from pathlib import Path

import bpy
import numpy as np

src = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj)
bpy.ops.wm.collada_import(filepath=str(src))
textures = src.parent / "textures"
for img in bpy.data.images:                      # the .dae names its textures; they sit in ./textures
    if img.source == "FILE" and not Path(bpy.path.abspath(img.filepath)).exists():
        found = textures / Path(img.filepath.replace("\\", "/")).name
        if found.exists():
            img.filepath = str(found)
            img.reload()
        print("## image", img.name, "->", img.filepath, "found" if found.exists() else "MISSING")
lo, hi = np.full(3, 1e9), np.full(3, -1e9)
for obj in bpy.data.objects:
    line = f"## object {obj.name} type {obj.type} parent {obj.parent.name if obj.parent else None}"
    if obj.type == "MESH":
        me = obj.data
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        m = np.array(obj.matrix_world)
        w = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        lo, hi = np.minimum(lo, w.min(axis=0)), np.maximum(hi, w.max(axis=0))
        line += (f" verts {len(me.vertices)} faces {len(me.polygons)} mats {[s.material.name if s.material else None for s in obj.material_slots]}"
                 f" world min {np.round(w.min(axis=0), 3).tolist()} max {np.round(w.max(axis=0), 3).tolist()}"
                 f" modifiers {[md.type for md in obj.modifiers]} groups {len(obj.vertex_groups)}")
    print(line)
for mat in bpy.data.materials:
    nodes = [f"{n.type}:{getattr(n, 'image', None).name if getattr(n, 'image', None) else ''}" for n in mat.node_tree.nodes] if mat.use_nodes else []
    print("## material", mat.name, nodes)
for img in bpy.data.images:
    print("## image", img.name, img.size[:], img.filepath)
print("## world bounds", np.round(lo, 3).tolist(), np.round(hi, 3).tolist(), "size", np.round(hi - lo, 3).tolist())
out = src.with_suffix(".blend")
bpy.ops.wm.save_as_mainfile(filepath=str(out))
print("## saved", out)
