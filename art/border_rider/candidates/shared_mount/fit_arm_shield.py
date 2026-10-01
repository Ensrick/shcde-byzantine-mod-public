"""Search a rigid forearm mount, keeping all bones and the original shield."""
import json
import math
import sys
from pathlib import Path
import numpy as np
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree
import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import review as base
import bow_arm_space
import small_shield
OUT = HERE / '_work' / 'arm_shield_r2'
base.rr.wear_on_build(shield=True, team=base.cs.RED)
stage = base.bid.Stage()
bow_arm_space.calibrate(stage)
base.warrior.build_parts()
frames, _sway = base.bid.idle_props(stage, base.bid.idle_frames(stage))
sc = stage.sc
shield = base.rr._SCENE['shields']['arm']
samples = []
for p in range(1, 33):
    base.apply(stage, frames[p - 1])
    dco, dtr = base.hc.ac.world_mesh(base.warrior._STATE['display'])
    left = base.rr.forearm_mask()[dtr].any(axis=1)
    rider = BVHTree.FromPolygons(dco.tolist(), dtr[~left].tolist(), all_triangles=True)
    arms = bpy.data.objects['Male_Peasant_Arms']
    co, tr = base.hc.ac.world_mesh(arms)
    # The outfit masks the old arm mesh down to its mitten hands, changing
    # evaluated vertex indices. Select the posed left hand spatially instead
    # of applying rest-mesh group indices to the evaluated topology.
    palm = sc.rig.matrix_world @ sc.rig.pose.bones['hand_l'].matrix @ sc.grip['l']['socket'].translation
    allowed = np.linalg.norm(co - np.array(palm), axis=1) < .13
    assert allowed.any() and (~allowed).any(), 'Resolve both visible hand regions'
    hands = BVHTree.FromPolygons(co.tolist(), tr[~allowed[tr].any(axis=1)].tolist(), all_triangles=True)
    bow_hand = BVHTree.FromPolygons(co.tolist(), tr[allowed[tr].any(axis=1)].tolist(), all_triangles=True)
    samples.append({'phase': p, 'bone': sc.rig.matrix_world @ sc.rig.pose.bones['lowerarm_l'].matrix,
                    'bow': base.bm.tree_of([stage.kit['bow']]),
                    'spear': base.bm.tree_of([stage.kit['spear'], stage.kit['strap']]),
                    'rider': rider, 'arms': hands, 'horse': base.bm.tree_of([sc.horse_mesh]),
                    'rider_tris': dtr[~left], 'bow_hand': bow_hand,
                    'forearm': BVHTree.FromPolygons(dco.tolist(),dtr[left].tolist(),all_triangles=True),
                    'tack': base.bm.tree_of([stage.kit['tack'],stage.kit['reins']])})
base.apply(stage, frames[0])
bone = sc.rig.pose.bones['lowerarm_l']
head, tail = sc.rig.matrix_world @ bone.head, sc.rig.matrix_world @ bone.tail
axis = (tail - head).normalized()
left = Vector((1, 0, 0))
out = (left - axis * left.dot(axis)).normalized()
top = axis.cross(out)
if top.z < 0:
    top = -top
shield.data.calc_loop_triangles()
tri = [tuple(t.vertices) for t in shield.data.loop_triangles]
points = [v.co.copy() for v in shield.data.vertices]
enarmes = {i for p in shield.data.polygons
           if shield.data.materials[p.material_index].name.endswith('_Leather')
           for i in p.vertices if abs(shield.data.vertices[i].co.x) > .028}
assert len(enarmes) == 16, ('Expected two 8-vertex loop boxes', len(enarmes))
results = []
for along in (.05, .2, .35):
    for off in (.085, .105, .125):
      for drop in (.18, .22, .26):
        for angle in (-30, 0, 30):
            normal = Quaternion(Vector((0,0,1)), math.radians(angle)) @ Vector((1,0,0))
            up = Vector((0,0,1))
            world = base.cs.frame(head.lerp(tail, along) + normal * off - up * drop, normal, up)
            local = samples[0]['bone'].inverted() @ world
            hits = {}
            for s in samples:
                m = s['bone'] @ local
                shifted = [Vector((p.x, .13 if p.y < 0 else drop + .056,
                                   -off + .01 if p.z < -.0112 else p.z))
                           if i in enarmes else p for i, p in enumerate(points)]
                tree = BVHTree.FromPolygons([m @ p for p in shifted], tri, all_triangles=True)
                for key in ('bow', 'spear', 'rider', 'arms', 'horse', 'tack'):
                    hits[key] = max(hits.get(key, 0), len(tree.overlap(s[key])))
                board_tri = [t for t in shield.data.loop_triangles
                             if not shield.data.materials[t.material_index].name.endswith('_Leather')]
                board = BVHTree.FromPolygons([m @ p for p in shifted], [tuple(t.vertices) for t in board_tri], all_triangles=True)
                hits['bow_hand_board'] = max(hits.get('bow_hand_board', 0), len(board.overlap(s['bow_hand'])))
                hits['forearm_board'] = max(hits.get('forearm_board',0),len(board.overlap(s['forearm'])))
            score = 10 * (hits['bow'] + hits['horse'] + hits['bow_hand_board'] + hits['forearm_board']) + hits['spear'] + hits['rider'] + hits['arms'] + hits['tack']
            results.append({'score': score, 'hits': hits, 'along': along, 'out': off, 'angle': angle, 'drop': drop,
                            'lowerarm_local_matrix': [list(row) for row in local]})
results.sort(key=lambda x: (x['score'], abs(x['along'] - .55), abs(x['out'] - .065), abs(x['angle'])))
from collections import Counter
from mathutils import Matrix
best = results[0]
s = samples[0]
m = s['bone'] @ Matrix(best['lowerarm_local_matrix'])
shifted = [Vector((p.x, .13 if p.y < 0 else best['drop'] + .056,
                   -best['out']+.01 if p.z < -.0112 else p.z))
           if i in enarmes else p for i,p in enumerate(points)]
tree = BVHTree.FromPolygons([m @ p for p in shifted], tri, all_triangles=True)
src = base.warrior._STATE['source']
names = {g.index:g.name for g in src.vertex_groups}
region = Counter()
shield_regions = Counter()
for a, b in tree.overlap(s['rider']):
    weights = Counter()
    for i in s['rider_tris'][b]:
        for g in src.data.vertices[int(i)].groups:
            weights[names[g.group]] += g.weight
    region[weights.most_common(1)[0][0]] += 1
    shield_regions[shield.data.materials[shield.data.loop_triangles[a].material_index].name] += 1
best['rider_contact_bones_phase1'] = dict(region)
best['rider_contact_shield_materials_phase1'] = dict(shield_regions)
OUT.mkdir(parents=True, exist_ok=True)
(OUT / 'mount_search.json').write_text(json.dumps({'phases': list(range(1,33)), 'best': results[:12],
    'coverage': 'Triangle crossings excluding left forearm/hand contact; no containment test.'}, indent=2))
(OUT / 'mount.json').write_text(json.dumps(results[0], indent=2))
print('## best mount', results[0], flush=True)
