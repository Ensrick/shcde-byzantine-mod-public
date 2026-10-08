"""Refine native cape BVH candidates into strict non-adjacent edge crossings."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector, geometry
from mathutils.bvhtree import BVHTree

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--samples', type=Path, required=True)
p.add_argument('--control', required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
mesh = bpy.data.objects[a.control].data
mesh.calc_loop_triangles()
faces = [tuple(t.vertices) for t in mesh.loop_triangles]
raw = np.load(a.samples)['raw']
assert len(raw) == 144 and raw.shape[1] == len(mesh.vertices)


def crosses(first, second):
    for start, end in zip(first, first[1:] + first[:1]):
        delta = end - start
        length = delta.length
        if length < 1e-8:
            continue
        hit = geometry.intersect_ray_tri(*second, delta / length, start, True)
        if hit is not None and 1e-6 < (hit - start).dot(delta / length) < length - 1e-6:
            return True
    return False


rows = []
for frame, points in enumerate(raw, 1):
    tree = BVHTree.FromPolygons(points.tolist(), faces, all_triangles=True)
    pairs = [(i, j) for i, j in tree.overlap(tree)
             if i < j and not set(faces[i]).intersection(faces[j])]
    crossing, coplanar = [], []
    for i, j in pairs:
        first = [Vector(points[k]) for k in faces[i]]
        second = [Vector(points[k]) for k in faces[j]]
        n1 = (first[1] - first[0]).cross(first[2] - first[0]).normalized()
        n2 = (second[1] - second[0]).cross(second[2] - second[0]).normalized()
        if n1.cross(n2).length < 1e-7:
            coplanar.append([i, j])
        elif crosses(first, second) or crosses(second, first):
            crossing.append([i, j])
    rows.append(dict(frame=frame, broadphase_pairs=len(pairs),
                     strict_crossing_pairs=crossing, unresolved_coplanar_pairs=coplanar,
                     crossing_vertex_rows=sorted({k // 41 for i, j in crossing
                                                 for face in (faces[i], faces[j]) for k in face})))
report = dict(scene_sha256=hashlib.sha256(a.scene.read_bytes()).hexdigest(),
              samples_sha256=hashlib.sha256(a.samples.read_bytes()).hexdigest(),
              control=a.control, phases=rows,
              limitations=['Native midsurface only, not dense paired display shell',
                           'Shared-vertex pairs excluded; containment and proximity not certified',
                           'Numerical strict edge/triangle crossing, with coplanar candidates reported separately'])
a.out.write_text(json.dumps(report, indent=2) + '\n')
print('R33_SELF_CONTACTS', max(len(r['strict_crossing_pairs']) for r in rows),
      'strict peak;', sum(bool(r['strict_crossing_pairs']) for r in rows), 'affected frames', flush=True)
