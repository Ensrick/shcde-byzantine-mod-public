"""Reopen/check source-specific forward cap candidate over the complete action."""
from pathlib import Path
import bpy, json, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H = Path(__file__).resolve().parent; R = H.parents[3]
sys.path[:0] = [str(R / 'art/cataphract/review/relaxed_idle_r109'), str(R / 'art/cataphract/review/wrist_connection_r111')]
import native as n
from wrist_metrics import surface
rec = n.read(H / 'forward_cuff_receipt.json')
left = n.read(R / 'art/cataphract/review/variant_fit_finish_r114/fit_receipt.json')
right = n.read(R / 'art/cataphract/review/wrist_connection_r111/_work/reference_patch.json')
rims = {'l': next(x['original_rim_ids'] for key, x in left['parts'].items() if key.endswith('boots')),
        'r': n.read(R / 'art/cataphract/review/wrist_connection_r111/_work/rim_raw_ids.json')['raw_vertex_ids']}
path = R / rec['scene']; assert n.sha(path) == rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(path)); s = bpy.context.scene; s.frame_set(0); bpy.context.view_layer.update()
saved = n.protected(); allowed = set(rec['parts']) | {'Cataphract_Varangian_Gloved_Hands_R2'}
for key, values in rec['protected_before'].items():
    assert all(saved[key].get(name) == val for name, val in values.items() if key != 'meshes' or name not in allowed), key
hand = bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
assert n.c.mesh_hash(hand, exclude_group=right['mask_group']) == rec['hand_excluding_only_visibility_group_sha256']
for name, patch in rec['parts'].items():
    assert np.array_equal(np.array([bpy.data.objects[name].data.vertices[i].co[:] for i in patch['changed_vertex_ids']], np.float32), np.array(patch['final'], np.float32))
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']; outer = next(o for o in s.objects if o.name.endswith('Full_Original_boots'))
rows = []
for frame in np.arange(0, 100.1, .5):
    s.frame_set(int(frame), subframe=float(frame % 1)); bpy.context.view_layer.update()
    q, t, raw, ws = surface(hand); v, vt, vr, vw = surface(outer); lookup = {int(i): k for k, i in enumerate(vr)}
    row = {'frame': float(frame), 'sides': {}}
    for side in ['l', 'r']:
        w = np.array(rig.matrix_world @ rig.pose.bones['hand_' + side].head)
        e = np.array(rig.matrix_world @ rig.pose.bones['lowerarm_' + side].head)
        axis = w - e; axis /= np.linalg.norm(axis)
        station = (q - w) @ axis; radius = np.linalg.norm(q - w - station[:, None] * axis, axis=1)
        ids = set(np.flatnonzero((station > -.09) & (station < .10) & (radius < .11)))
        tri = np.array([face for face in t if all(int(i) in ids for i in face)], np.int32)
        assert len(tri) > 20 and set(rims[side]) <= set(lookup)
        tree = BVHTree.FromPolygons(q.tolist(), tri.tolist(), all_triangles=True)
        distance = [float(tree.find_nearest(Vector(v[lookup[i]]))[3]) for i in rims[side]]
        row['sides'][side] = {'actual_hand_triangles': len(tri), 'maximum_rim_to_hand_distance_m': max(distance)}
    rows.append(row)
summary = {side: max(x['sides'][side]['maximum_rim_to_hand_distance_m'] for x in rows) for side in ['l', 'r']}
result = {'scene_sha256': rec['scene_sha256'], 'reopened_native': True, 'complete_half_phase_samples': 201,
          'maximum_outer_rim_to_original_hand_m': summary, 'phases': rows,
          'source_original_fist_joint_actions_rest_UV_deform_weights_materials_and_secondary_motion_protected': True,
          'scope': 'Finite complete-action cap proximity and native preservation. Board/fist crossings, whole body contacts and visual review remain separate.'}
(H / 'forward_cuff_checks.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
assert max(summary.values()) < .010, ('Complete source-specific cuff distance exceeds prior10mm gate; preserve trial', summary)
print('## R115 complete forward cap checks', summary, flush=True)
