"""Measure actual existing action cuff fits before proposing any source edit.

A different bind is a transfer incompatibility, not automatically a visible
defect. Finite native surface distances below are separate from anatomy/contact
and author acceptance. No source scene is saved or mutated on disk.
"""
from pathlib import Path
import bpy, json, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H = Path(__file__).resolve().parent; R = H.parents[3]
sys.path[:0] = [str(R / 'art/cataphract/review/relaxed_idle_r109'), str(R / 'art/cataphract/review/wrist_connection_r111')]
import native as n
from wrist_metrics import surface
inputs = n.read(H / 'inputs.json')
compat = n.read(H / 'fit_transfer_preflight.json')
targets = [x['action'] for x in compat['actions'] if not x['compatible']]
right_rim = n.read(R / 'art/cataphract/review/wrist_connection_r111/_work/rim_raw_ids.json')['raw_vertex_ids']
left_rec = n.read(R / 'art/cataphract/review/variant_fit_finish_r114/fit_receipt.json')
left_rim = next(x['original_rim_ids'] for name, x in left_rec['parts'].items() if name.endswith('boots'))
out = H / 'baseline_wrist_distances.json'; assert not out.exists()
results = []
for spec in inputs['actions']:
    if spec['action'] not in targets: continue
    source = R / spec['scene']; assert n.sha(source) == spec['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(source)); s = bpy.context.scene
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    hand = bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
    outer = next(o for o in s.objects if o.name.endswith('Full_Original_boots'))
    before = n.c.mesh_hash(hand)
    phases = sorted(set(range(s.frame_start, s.frame_end + 1, 6)) | {s.frame_end})
    row = {'action': spec['action'], 'source_sha256': spec['sha256'], 'phases': []}
    for frame in phases:
        s.frame_set(frame); bpy.context.view_layer.update()
        q, t, raw, weights = surface(hand); v, vt, vr, vw = surface(outer)
        lookup = {int(i): k for k, i in enumerate(vr)}
        phase = {'frame': frame, 'sides': {}}
        for side, ids in [('l', left_rim), ('r', right_rim)]:
            w = np.array(rig.matrix_world @ rig.pose.bones['hand_' + side].head)
            e = np.array(rig.matrix_world @ rig.pose.bones['lowerarm_' + side].head)
            axis = w - e; axis /= np.linalg.norm(axis)
            station = (q - w) @ axis
            radius = np.linalg.norm(q - w - station[:, None] * axis, axis=1)
            local = set(np.flatnonzero((station > -.09) & (station < .10) & (radius < .11)))
            tri = np.array([face for face in t if all(int(i) in local for i in face)], np.int32)
            missing = sorted(set(ids) - set(lookup))
            result = {'actual_local_hand_triangles': len(tri), 'missing_rim_vertices': missing}
            if len(tri) > 20 and not missing:
                tree = BVHTree.FromPolygons(q.tolist(), tri.tolist(), all_triangles=True)
                distance = [float(tree.find_nearest(Vector(v[lookup[i]]))[3]) for i in ids]
                result.update(maximum_rim_to_hand_distance_m=max(distance), minimum_rim_to_hand_distance_m=min(distance))
            else: result['measurement'] = 'UNAVAILABLE; not a pass'
            phase['sides'][side] = result
        row['phases'].append(phase)
    assert n.c.mesh_hash(hand) == before and n.sha(source) == spec['sha256']
    row['original_hand_and_source_unchanged'] = True
    results.append(row)
    print('## R115 existing wrist baseline', spec['action'], {side: max(x['sides'][side].get('maximum_rim_to_hand_distance_m', float('inf')) for x in row['phases']) for side in ['l', 'r']}, flush=True)
out.write_text(json.dumps({'status': 'READ-ONLY existing-action wrist baseline; no source fitting/new acceptance',
                          'actions': results, 'limits': 'Finite existing outer-rim/local-original-hand proximity only, not continuous contacts, full human anatomy or visual verdict.'}, indent=2) + '\n', encoding='utf8')
