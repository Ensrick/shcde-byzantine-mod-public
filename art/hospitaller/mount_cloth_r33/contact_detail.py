"""Read-only location evidence for the first native contact failure."""
import argparse
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'mounted_posture_r14'))
import bpy
import fit
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--raw', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--frames', type=int, nargs='+')
p.add_argument('--control', default='R32 native standing back cape')
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
s = bpy.context.scene
for obj in s.objects:
    for mod in obj.modifiers:
        if mod.type in ('CLOTH', 'COLLISION'):
            mod.show_viewport = mod.show_render = False
s.frame_set(1)
cape = bpy.data.objects[a.control]
rest = np.array([v.co[:] for v in cape.data.shape_keys.key_blocks['Basis'].data])
initial = np.array([v.co[:] for v in cape.data.shape_keys.key_blocks[1].data])
edges = np.array([e.vertices[:] for e in cape.data.edges])
lengths = np.linalg.norm(rest[edges[:, 0]] - rest[edges[:, 1]], axis=1)
body = bpy.data.objects['R21 | transfer body and dependent drape']
body_points, body_faces = fit.evaluated(body)
tree = BVHTree.FromPolygons(body_points, body_faces, all_triangles=True)
raw = np.load(a.raw)['raw']
phases = []
for index in ([frame - 1 for frame in a.frames] if a.frames else range(min(len(raw), 8))):
    s.frame_set(index + 1)
    points, faces = fit.evaluated(body)
    bv = BVHTree.FromPolygons(points, faces, all_triangles=True)
    ratios = np.linalg.norm(raw[index, edges[:, 0]] - raw[index, edges[:, 1]], axis=1) / lengths
    rows = []
    for edge in np.argsort(ratios)[-12:][::-1]:
        ends = []
        for v in edges[edge]:
            q, normal, tri, distance = bv.find_nearest(Vector(raw[index, v]))
            ends.append(dict(vertex=int(v), grid=[int(v // 41), int(v % 41)],
                initial=initial[v].tolist(), current=raw[index, v].tolist(),
                body_triangle=tri, body_point=list(q), body_normal=list(normal),
                distance=distance, signed_distance=float((Vector(raw[index, v]) - q).dot(normal))))
        rows.append(dict(ratio=float(ratios[edge]), rest_length=float(lengths[edge]), endpoints=ends))
    phases.append(dict(frame=index + 1, edges=rows))
s.frame_set(1)
rig = bpy.data.objects['Templar']
bones = {b.name: dict(head=list(rig.matrix_world @ b.head), tail=list(rig.matrix_world @ b.tail))
         for b in rig.pose.bones if any(t in b.name for t in ('Hips', 'Spine', 'Shoulder', 'Neck', 'Arm'))}
seam = []
for v in range(0, 123, 4):
    q, normal, tri, distance = tree.find_nearest(Vector(initial[v]))
    seam.append(dict(vertex=v, point=initial[v].tolist(), body_point=list(q), body_normal=list(normal),
        distance=distance, signed_distance=float((Vector(initial[v]) - q).dot(normal))))
report = dict(bones=bones, seam=seam, phases=phases)
a.out.write_text(json.dumps(report, indent=2) + '\n')
print('CONTACT_DETAIL', json.dumps(dict(bones=bones, seam=seam, first_failure=phases[1])), flush=True)
