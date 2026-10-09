"""Read-only connected-surface inventory for an explicit source object."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np


def components(mesh):
    neighbors = [set() for _ in mesh.vertices]
    for edge in mesh.edges:
        a, b = edge.vertices
        neighbors[a].add(b)
        neighbors[b].add(a)
    unseen = set(range(len(neighbors)))
    groups = []
    while unseen:
        stack = [unseen.pop()]
        group = set(stack)
        while stack:
            for index in neighbors[stack.pop()] & unseen:
                unseen.remove(index)
                group.add(index)
                stack.append(index)
        groups.append(sorted(group))
    return groups


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--object', required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    obj = bpy.data.objects[args.object]
    records = []
    for indices in components(obj.data):
        points = np.array([tuple(obj.matrix_world @ obj.data.vertices[i].co) for i in indices])
        records.append(dict(vertices=len(indices), lo=points.min(0).tolist(), hi=points.max(0).tolist(),
                            center=points.mean(0).tolist(), indices=indices))
    args.out.write_text(json.dumps(records, indent=2) + '\n')
    print(json.dumps([{k: v for k, v in r.items() if k != 'indices'} for r in records]), flush=True)


if __name__ == '__main__':
    main()
