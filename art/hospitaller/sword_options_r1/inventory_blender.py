"""Inventory imported local sword meshes and authored materials headlessly."""
import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def load(root):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    models = list(root.rglob("*.fbx")) + list(root.rglob("*.obj")) + list(root.rglob("*.gltf"))
    assert len(models) == 1, models
    file = models[0]
    if file.suffix == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(file))
    elif file.suffix == ".obj":
        bpy.ops.wm.obj_import(filepath=str(file))
    else:
        bpy.ops.import_scene.gltf(filepath=str(file))
    return file


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    result = []
    for letter in "ABCD":
        file = load(args.root / letter)
        meshes = [o for o in bpy.data.objects if o.type == "MESH"]
        points = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
        bounds = [[min(v[i] for v in points), max(v[i] for v in points)] for i in range(3)]
        mats = []
        for m in bpy.data.materials:
            if m.users:
                mats.append({"name": m.name, "diffuse": list(m.diffuse_color),
                             "nodes": [{"name": n.name, "type": n.type,
                                        "image": n.image.filepath if n.type == "TEX_IMAGE" and n.image else None,
                                        "base_color": list(n.inputs['Base Color'].default_value) if n.type == 'BSDF_PRINCIPLED' else None}
                                       for n in m.node_tree.nodes] if m.use_nodes else []})
        result.append({"id": letter, "source": str(file.relative_to(args.root)).replace("\\", "/"),
                       "bounds": bounds, "objects": [{"name": o.name, "verts": len(o.data.vertices),
                                                        "polygons": len(o.data.polygons),
                                                        "materials": [m.name if m else None for m in o.data.materials]}
                                                       for o in meshes], "materials": mats})
    (args.root / "import_inventory.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
