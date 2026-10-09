"""Inventory downloaded model geometry and original shader slots, without saving source files."""
import argparse
import json
import sys
from pathlib import Path

import bpy


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    suffix = path.suffix.lower()
    if suffix == '.blend':
        bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    elif suffix == '.fbx':
        bpy.ops.import_scene.fbx(filepath=str(path))
    elif suffix == '.obj':
        bpy.ops.wm.obj_import(filepath=str(path))
    elif suffix in ('.gltf', '.glb'):
        bpy.ops.import_scene.gltf(filepath=str(path))
    else:
        raise ValueError(suffix)
    bpy.context.view_layer.update()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--jobs', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert not args.out.exists()
    records = []
    for job in json.loads(args.jobs.read_text()):
        path = Path(job['source'])
        try:
            load(path)
            objects = []
            for obj in bpy.data.objects:
                if obj.type != 'MESH':
                    continue
                points = [obj.matrix_world @ v.co for v in obj.data.vertices]
                objects.append(dict(name=obj.name, vertices=len(obj.data.vertices), polygons=len(obj.data.polygons),
                    minimum=[min(v[i] for v in points) for i in range(3)],
                    maximum=[max(v[i] for v in points) for i in range(3)],
                    matrix_world=[list(row) for row in obj.matrix_world],
                    local_minimum=[min(v.co[i] for v in obj.data.vertices) for i in range(3)],
                    local_maximum=[max(v.co[i] for v in obj.data.vertices) for i in range(3)],
                    materials=[m.name if m else None for m in obj.data.materials],
                    parent=obj.parent.name if obj.parent else None))
            mats = []
            for mat in bpy.data.materials:
                nodes = []
                if mat.use_nodes:
                    for node in mat.node_tree.nodes:
                        if node.type == 'TEX_IMAGE':
                            nodes.append(dict(image=node.image.name if node.image else None,
                                              path=node.image.filepath if node.image else None,
                                              packed=bool(node.image.packed_file) if node.image else None,
                                              linked_outputs=[link.to_socket.name for o in node.outputs for link in o.links]))
                mats.append(dict(name=mat.name, users=mat.users, images=nodes))
            records.append(dict(id=job['id'], source=str(path), objects=objects, materials=mats))
            print('PROBED', job['id'], len(objects), flush=True)
        except Exception as error:
            records.append(dict(id=job['id'], source=str(path), error=str(error)))
            print('SOURCE ERROR', job['id'], str(error), flush=True)
        args.out.write_text(json.dumps(records, indent=2) + '\n')


if __name__ == '__main__':
    main()
