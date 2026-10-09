"""Bounded inspection of shield face directions, materials and bank identities."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--names', nargs='*')
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    s = bpy.context.scene
    for name in ('r12_bank', 'r18_bank'):
        if name in s:
            bank = json.loads(s[name])
            print(name, json.dumps({k: v for k, v in bank.items() if 'shield' in k}), flush=True)
    objects = [bpy.data.objects[n] for n in args.names] if args.names else [o for o in bpy.data.objects if o.type == 'MESH']
    for obj in objects:
        pts = np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices])
        print(obj.name, 'verts', len(pts), 'bounds', pts.min(0).tolist(), pts.max(0).tolist(),
              'matrix', [list(r) for r in obj.matrix_world], flush=True)
        normal = obj.matrix_world.to_3x3().inverted().transposed()
        for slot, mat in enumerate(obj.data.materials):
            faces = [f for f in obj.data.polygons if f.material_index == slot]
            front = [f for f in faces if (normal @ f.normal).normalized().y < -.35]
            print(' SLOT', slot, mat.name if mat else None, 'faces', len(faces), 'front', len(front),
                  'local-front', sum(f.normal.y < -.35 for f in faces), flush=True)
    print('GLYPHS', [im.name for im in bpy.data.images if 'cross' in im.name.lower() or 'emblem' in im.name.lower()], flush=True)


if __name__ == '__main__':
    main()
