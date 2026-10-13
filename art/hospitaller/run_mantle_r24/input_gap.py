"""Locate remaining run skin contacts relative to actual animated closed inputs."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import fit, frame, sha, dump

p = argparse.ArgumentParser()
p.add_argument('--source', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--frames', type=int, nargs='+', default=[121, 122, 140, 148])
p.add_argument('--step', type=float)
a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
r = json.loads(a.source.with_name('bake.json').read_text())
assert sha(a.source) == r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
inputs = [bpy.data.objects[x['object']] for x in r['mantle_correction']['closed_collision_inputs']]
for obj in inputs + [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.hide_render]:
    obj.hide_viewport = False
    obj.hide_set(False)
body = bpy.data.objects['Foot R1 | body']
mantle = bpy.data.objects['R23 | frozen native mantle']
groups = {g.index:g.name for g in body.vertex_groups}
left = {v.index for v in body.data.vertices if any(groups[g.group] in
    ('mixamorig:LeftShoulder', 'mixamorig:LeftArm') and g.weight>.05 for g in v.groups)}
rows = []
for phase in np.arange(121,241.001,a.step) if a.step else a.frames:
    frame(float(phase))
    shell = fit.evaluated(mantle)
    skin = fit.evaluated(body)
    pairs = fit.crossings(*shell, *skin)
    ids = sorted({b for _,b in pairs if any(v in left for v in skin[1][b])})
    trees = [(o, BVHTree.FromPolygons(*fit.evaluated(o), all_triangles=True)) for o in inputs if not o.name.endswith('heater')]
    outside = []
    for face in ids:
        points = [skin[0][v] for v in skin[1][face]]
        samples = points + [sum(points,Vector())/3] + [(points[i]+points[(i+1)%3])/2 for i in range(3)]
        for sample_index, point in enumerate(samples):
            distances = []
            for obj, tree in trees:
                near, normal, _, _ = tree.find_nearest(point)
                signed = (point-near).dot(normal)
                distances.append((signed-obj.collision.thickness_outer, signed, obj.name))
            best = min(distances)
            outside.append(dict(body_face=face, sample=sample_index, nearest_input=best[2],
                signed_surface_distance=best[1], beyond_input_outer_margin=best[0], point=list(point)))
    board = bpy.data.objects['R9 board | templar_heater']
    bp, bf = fit.evaluated(board)
    tree = BVHTree.FromPolygons(bp,bf,all_triangles=True)
    contained = []
    direction = Vector((.231,.557,.797)).normalized()
    for vertex, point in enumerate(shell[0]):
        near, normal, _, _ = tree.find_nearest(point)
        signed = (point-near).dot(normal)
        if signed >= -1e-5:
            continue
        start, hits = point.copy(), 0
        for _ in range(64):
            loc, _, _, _ = tree.ray_cast(start,direction,20)
            if loc is None:
                break
            hits += 1
            start = loc + direction*1e-5
        else:
            raise AssertionError('Ray parity did not terminate')
        contained.append(dict(vertex=vertex, signed_nearest=signed, ray_hits=hits, ray_inside=bool(hits%2),point=list(point)))
    shield = {o.name:len(fit.crossings(*shell,*fit.evaluated(o))) for o in bpy.context.scene.objects
        if o.type=='MESH' and not o.hide_render and o.name.startswith(('R9 board |','R9 support |','R6 shield |'))}
    rows.append(dict(frame=float(phase), contacted_left_body_faces=len(ids),
        maximum_beyond_outer_margin=max((x['beyond_input_outer_margin'] for x in outside),default=None),
        samples_beyond_outer_margin=sum(x['beyond_input_outer_margin']>0 for x in outside),samples=outside,
        shield=shield,negative_nearest_points=contained,ray_inside=sum(x['ray_inside'] for x in contained)))
    print('R24 INPUT GAP',phase,len(ids),rows[-1]['maximum_beyond_outer_margin'],shield,'ray-inside',rows[-1]['ray_inside'],flush=True)
dump(a.out,dict(source_sha256=sha(a.source),rows=rows,
    limits='Contacted rendered left-shoulder/upper-arm face vertices, centroids and edge mids against closed source-input union; diagnostic, not complete surface coverage. Shield parity checks negative-nearest points with a fixed non-axis ray.'))
