"""Freeze exact original-human elbow face subsets before any model creation."""
import json
import sys
from pathlib import Path
import numpy as np

BASE = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/baseline_v1')
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=False)
factor = float(sys.argv[2]) if len(sys.argv) > 2 else 1.
assert factor in [1., .72], 'Only independently authorized trial factors'
metadata = json.loads((BASE / 'baseline.json').read_text())
source = metadata['objects']['Lord_R26_Original_Quaternius_Arms']
source_binding = json.loads((BASE/'signature.json').read_text())['bindings']['Lord_R26_Original_Quaternius_Arms']
raw = np.asarray(source['state']['co'])
faces = source['state']['faces']
weights = source['state']['weights']
loop_starts = np.cumsum([0] + [len(f) for f in faces])
patches = {}
for si, side in enumerate(['l', 'r']):
    E = np.asarray(metadata['rest_heads_local'][si][1]); W = np.asarray(metadata['rest_heads_local'][si][2])
    axis = (W-E) / np.linalg.norm(W-E)
    along = (raw-E) @ axis
    limb = np.array([row.get('upperarm_'+side, 0.) + row.get('lowerarm_'+side, 0.) for row in weights])
    hand = np.array([sum(w for n, w in row.items() if n.startswith(('hand_', 'thumb_', 'index_', 'middle_', 'ring_', 'pinky_'))) for row in weights])
    selected_faces = [i for i, face in enumerate(faces)
                      if -.075 <= along[face].mean() <= .100
                      and np.min(limb[face]) >= .99 and np.max(hand[face]) <= .001]
    ids = sorted({i for fi in selected_faces for i in faces[fi]})
    assert len(ids) > 50 and len(ids) < 400
    index = {v: i for i, v in enumerate(ids)}
    selected_loops = [i for fi in selected_faces for i in range(loop_starts[fi], loop_starts[fi+1])]
    used_edges = {tuple(sorted((faces[fi][j], faces[fi][(j+1) % len(faces[fi])])))
                  for fi in selected_faces for j in range(len(faces[fi]))}
    selected_edges = [i for i, edge in enumerate(source['edges']) if tuple(sorted(edge)) in used_edges]
    expected_binding = dict(source_binding)
    expected_binding['hidden'] = False; expected_binding['hide_render'] = False
    S = np.asarray(metadata['rest_heads_local'][si][0])
    branch = np.where(along[ids] < 0., 0, 1)
    centers = []; axes = []; coordinates = []
    for original, part in zip(ids, branch):
        origin, end = (S, E) if part == 0 else (E, W)
        local_axis = (end-origin)/np.linalg.norm(end-origin)
        coordinate = np.dot(raw[original]-origin, local_axis)
        centers.append(origin+coordinate*local_axis)
        axes.append(local_axis); coordinates.append(coordinate)
    centers = np.asarray(centers); axes = np.asarray(axes)
    fitted = (centers + factor*(raw[ids]-centers)).astype(np.float32).astype(float)
    assert np.max(abs(np.sum((fitted-raw[ids])*axes, axis=1))) < 1e-7
    name = 'Lord_R32_Elbow_Underlay_' + side
    patches[name] = {
        'mesh_name': name+'_Mesh', 'source_object': 'Lord_R26_Original_Quaternius_Arms',
        'source_vertex_ids': ids, 'source_face_ids': selected_faces,
        'source_edge_ids': selected_edges,
        'expected_edges': [[index[v] for v in source['edges'][i]] for i in selected_edges],
        'source_co': raw[ids].tolist(), 'expected_co': fitted.tolist(),
        'fitting_rule': {'kind': 'exact_source' if factor == 1. else 'piecewise_bone_centerline_radial_inset',
                         'factor': factor, 'rest_shoulder': S.tolist(), 'rest_elbow': E.tolist(),
                         'rest_wrist': W.tolist(), 'part_by_vertex': branch.tolist(),
                         'centerline_by_vertex': centers.tolist(), 'axis_by_vertex': axes.tolist(),
                         'axial_coordinate_by_vertex': coordinates,
                         'maximum_displacement_m': float(np.linalg.norm(fitted-raw[ids], axis=1).max()),
                         'axial_dimensions_preserved': True,
                         'note': 'Direct source coordinates only, never cumulative shrink. Existing R31 body/rig/scale/cuff/hands unchanged.'},
        'expected_faces': [[index[i] for i in faces[fi]] for fi in selected_faces],
        'expected_uv': [[layer[i] for i in selected_loops] for layer in source['state']['uv']],
        'expected_weights': [weights[i] for i in ids], 'expected_groups': source['state']['groups'],
        'expected_materials': ['Lord_R30_Proximal_Shoulder_Leather'],
        'expected_material_indices': [0]*len(selected_faces),
        'expected_modifiers': source['modifiers'],
        'expected_binding': expected_binding,
        'attribute_vertex': 'R32_original_arm_source_vertex', 'attribute_face': 'R32_original_arm_source_face',
        'attributes_convention': 'persistent original R31 source vertex/face native index+1',
        'anatomical_selection': {'actual_rest_elbow': E.tolist(), 'actual_rest_axis': axis.tolist(),
                                 'face_centroid_extent_m': [-.075, .100],
                                 'actual_selected_vertex_extent_m': [float(along[ids].min()), float(along[ids].max())],
                                 'same_side_upper_lower_min_share': .99, 'hand_finger_max_share': .001,
                                 'reason': 'Full closed source human elbow section only; hidden proximal/distal laps sit under unchanged upper scales/rigid cuff. No shoulder caps, hands or generic cylinder.'}}
plan = {'status': 'FROZEN EXACT-SOURCE ELBOW PATCH PLAN; NO EXISTING MODEL EDIT',
        'source_sha256': metadata['source_sha256'], 'baseline': str(BASE),
        'patches': patches, 'existing_objects_all_exact': True,
        'scope': 'Clone narrowly selected original CC0 human elbow faces; prescribed radial inset only on new mesh if factor<1, source UV/weights/DQ binding held. Assign existing brown joint-underlay material without editing it.'}
(OUT/'patch_plan.json').write_text(json.dumps(plan, indent=2), encoding='utf-8')
print('## source elbow patches frozen', [(n, len(p['source_vertex_ids']), len(p['source_face_ids']), p['anatomical_selection']['actual_selected_vertex_extent_m']) for n, p in patches.items()], flush=True)
