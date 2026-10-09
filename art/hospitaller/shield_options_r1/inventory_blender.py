"""Inspect original source objects without changing the Downloads files."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np


def load(root):
    blends = list(root.rglob('*.blend'))
    glbs = list(root.rglob('*.glb'))
    gltfs = list(root.rglob('*.gltf'))
    fbxs = list(root.rglob('*.fbx'))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if blends:
        source = blends[0]
        bpy.ops.wm.open_mainfile(filepath=str(source))
    elif glbs or gltfs:
        source = (glbs or gltfs)[0]
        bpy.ops.import_scene.gltf(filepath=str(source))
    else:
        source = fbxs[0]
        bpy.ops.import_scene.fbx(filepath=str(source))
    return source


def inspect():
    out = []
    bpy.context.view_layer.update()
    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        points = np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices])
        out.append(dict(name=obj.name, vertices=len(points), faces=len(obj.data.polygons),
                        minimum=points.min(axis=0).tolist(), maximum=points.max(axis=0).tolist(),
                        dimensions=np.ptp(points, axis=0).tolist(),
                        materials=[m.name if m else None for m in obj.data.materials],
                        images=[dict(name=n.image.name, path=n.image.filepath, packed=bool(n.image.packed_file))
                                for m in obj.data.materials if m and m.use_nodes
                                for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]))
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    results = []
    for key in ('H', 'K', 'T'):
        source = load(args.root / key)
        results.append(dict(id=key, source=str(source), objects=inspect()))
    (args.root / 'objects.json').write_text(json.dumps(results, indent=2) + '\n')
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
