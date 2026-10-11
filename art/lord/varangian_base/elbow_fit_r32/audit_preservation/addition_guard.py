"""Two bounded native-arm elbow patches; every existing R31 field stays exact.

Pure-data checks only. New patch geometry, topology, UVs and skin are derived
from the independently frozen original arm, never from candidate desired data.
Preservation and source-subset equivalence do not certify visible elbow fit.
"""
import copy
import hashlib
import json
import struct
from array import array
from pathlib import Path

from elbow_guard import (SOURCE_SHA, HIDDEN_ARM, canonical, digest, exact,
                         require, check_motion as original_motion)

SOURCE_OBJECT = HIDDEN_ARM
PATCH_COUNTS = {'Lord_R32_Elbow_Underlay_l': (297, 483),
                'Lord_R32_Elbow_Underlay_r': (320, 525)}
ADDITIONS = frozenset(PATCH_COUNTS)
MATERIAL = 'Lord_R30_Proximal_Shoulder_Leather'
VERTEX_ATTRIBUTE = 'R32_original_arm_source_vertex'
FACE_ATTRIBUTE = 'R32_original_arm_source_face'
SOURCE_ID_CONVENTION = ('Stored R32_original_arm_source_vertex/face value minus one '
                        'is original native arm vertex/polygon ID')
ROW_FIELDS = frozenset(['mesh_name', 'source_object', 'source_vertex_ids',
                        'source_face_ids', 'anatomical_selection_receipt', 'materials',
                        'face_material_indices', 'expected_binding', 'expected_signature',
                        'expected_state', 'expected_surface_layout'])


def make_plan(donor, donor_receipt, baseline):
    """Convert the donor's v2 source claims into independently derived authority.

    donor_receipt is a root-owned nonempty path/hash/evidence string. This
    conversion is not a native or visual verdict, and root must freeze its result.
    """
    require(type(donor_receipt) is str and donor_receipt,
            'Need a root-owned donor selection receipt string')
    require(set(donor) == {'status', 'source_sha256', 'baseline', 'patches',
                          'existing_objects_all_exact', 'scope'}, 'Unexpected donor plan schema')
    require(donor['source_sha256'] == SOURCE_SHA
            and Path(donor['baseline']).resolve() == baseline['folder'].resolve(),
            'Donor selected the wrong source/baseline')
    require(donor['existing_objects_all_exact'] is True and set(donor['patches']) == ADDITIONS,
            'Donor must preserve existing objects and select exactly the two elbow patches')
    objects = {}
    donor_fields = {'mesh_name', 'source_object', 'source_vertex_ids', 'source_face_ids',
                    'source_edge_ids', 'expected_edges', 'expected_co', 'expected_faces',
                    'expected_uv', 'expected_weights', 'expected_groups', 'expected_materials',
                    'expected_material_indices', 'expected_modifiers', 'expected_binding',
                    'attribute_vertex', 'attribute_face', 'attributes_convention', 'anatomical_selection'}
    for name in sorted(ADDITIONS):
        claims = donor['patches'][name]
        require(set(claims) == donor_fields, (name, 'Expected the selected face-aware v2 donor schema'))
        row = {'mesh_name': claims['mesh_name'], 'source_object': claims['source_object'],
               'source_vertex_ids': copy.deepcopy(claims['source_vertex_ids']),
               'source_face_ids': copy.deepcopy(claims['source_face_ids']),
               'anatomical_selection_receipt': donor_receipt,
               'materials': copy.deepcopy(claims['expected_materials']),
               'face_material_indices': copy.deepcopy(claims['expected_material_indices'])}
        _selection(row, baseline, name)
        state = derive_state(row, baseline)
        for field in ['co', 'faces', 'uv', 'weights', 'groups', 'materials']:
            require(exact(claims['expected_' + field], state[field]),
                    (name, field, 'Donor source claim differs from independently frozen original subset'))
        binding = derive_binding(row, baseline)
        require(exact(claims['expected_binding'], binding)
                and exact(claims['expected_modifiers'], binding['modifiers']),
                (name, 'Donor binding/deformation claim differs from original native source'))
        edges = derive_edges(row, baseline)
        require(exact(claims['expected_edges'], edges), (name, 'Donor edge order is not source-controlled'))
        source_faces = _source(baseline)['state']['faces']
        wanted = {tuple(sorted((source_faces[index][j], source_faces[index][(j+1) % 3])))
                  for index in row['source_face_ids'] for j in range(3)}
        edge_ids = [i for i, edge in enumerate(_source(baseline)['edges']) if tuple(sorted(edge)) in wanted]
        require(exact(claims['source_edge_ids'], edge_ids), (name, 'Wrong original edge IDs'))
        require(claims['attribute_vertex'] == VERTEX_ATTRIBUTE and claims['attribute_face'] == FACE_ATTRIBUTE,
                (name, 'Wrong persistent source attribute identities'))
        anatomy = claims['anatomical_selection']
        require(type(anatomy) is dict and type(anatomy.get('reason')) is str and anatomy['reason'],
                (name, 'Missing donor elbow anatomy diagnosis'))
        row.update({'expected_binding': binding, 'expected_signature': derive_signature(row, baseline),
                    'expected_state': state, 'expected_surface_layout': derive_surface_layout(row, baseline)})
        objects[name] = row
    plan = {'source_sha256': SOURCE_SHA, 'baseline_receipt_sha256': baseline['receipt_sha256'],
            'objects': objects}
    return check_plan(plan, digest(plan), baseline)


def _source(baseline):
    require(baseline['capture']['source_sha256'] == SOURCE_SHA,
            'Wrong immutable native-arm source')
    return baseline['capture']['objects'][SOURCE_OBJECT]


def _selection(row, baseline, name=None):
    source = _source(baseline)['state']
    require(row['source_object'] == SOURCE_OBJECT, 'Patch must clone the held original native arm')
    vertices, faces = row['source_vertex_ids'], row['source_face_ids']
    for values, count, role in [(vertices, len(source['co']), 'vertex'),
                                (faces, len(source['faces']), 'face')]:
        require(type(values) is list and values and all(type(i) is int and 0 <= i < count for i in values)
                and values == sorted(set(values)), ('Invalid/nonempty ordered original ' + role + ' IDs'))
        require(len(values) < count, 'Whole original arm cannot be a patch')
    if name is not None:
        require((len(vertices), len(faces)) == PATCH_COUNTS[name],
                (name, 'Patch exceeds/differs from explicitly diagnosed source bounds'))
    selected_vertices = {v for face in faces for v in source['faces'][face]}
    require(selected_vertices == set(vertices),
            'Selected original faces must use exactly the selected original vertices; no loose/additional vertices')
    # The actual frozen source contains only triangles. No implicit triangulation
    # or alternative diagonal is permitted for these specific source patches.
    require(all(len(source['faces'][i]) == 3 for i in faces),
            'Nontriangular source patch requires separately frozen triangulation')
    require(exact(row['materials'], [MATERIAL]) and MATERIAL in baseline['signature']['materials'],
            'Only the prescribed existing proximal leather material is allowed')
    require(exact(row['face_material_indices'], [0] * len(faces)),
            'Every selected source face must use prescribed existing slot zero')
    return source, vertices, faces


def derive_state(row, baseline):
    """Derive exact original coordinates/faces/UV loops/skin/group order."""
    source, vertices, faces = _selection(row, baseline)
    remap = {old: new for new, old in enumerate(vertices)}
    loop_starts, total = [], 0
    for face in source['faces']:
        loop_starts.append(total)
        total += len(face)
    require(all(len(layer) == total for layer in source['uv']), 'Incomplete frozen source UV loop coverage')
    uv = [[copy.deepcopy(layer[loop_starts[i] + j])
           for i in faces for j in range(len(source['faces'][i]))] for layer in source['uv']]
    return {'co': [copy.deepcopy(source['co'][i]) for i in vertices],
            'faces': [[remap[v] for v in source['faces'][i]] for i in faces],
            'uv': uv, 'weights': [copy.deepcopy(source['weights'][i]) for i in vertices],
            'groups': copy.deepcopy(source['groups']), 'materials': [MATERIAL]}


def derive_edges(row, baseline):
    """Original native edge order/orientation, filtered to selected face edges."""
    source, vertices, faces = _selection(row, baseline)
    remap = {old: new for new, old in enumerate(vertices)}
    wanted = {tuple(sorted((face[i], face[(i+1) % len(face)])))
              for index in faces for face in [source['faces'][index]] for i in range(len(face))}
    original_edges = _source(baseline)['edges']
    selected = [edge for edge in original_edges if tuple(sorted(edge)) in wanted]
    require(len(selected) == len(wanted)
            and {tuple(sorted(edge)) for edge in selected} == wanted,
            'Frozen source edges do not cover selected source faces exactly')
    return [[remap[a], remap[b]] for a, b in selected]


def _hash(values, code):
    return hashlib.sha256(array(code, values).tobytes()).hexdigest()


def _weights_hash(state):
    # Exact model_signature.weights_hash format. Source snapshot insertion order
    # is the native vertex-group order; do not sort dictionary keys here.
    groups = state['groups']
    indices = {name: i for i, name in enumerate(groups)}
    h = hashlib.sha256()
    h.update(json.dumps(groups).encode())
    for index, weights in enumerate(state['weights']):
        h.update(struct.pack('<II', index, len(weights)))
        for name, value in weights.items():
            require(name in indices, 'Source skin contains an unknown original group')
            h.update(struct.pack('<If', indices[name], value))
    return h.hexdigest()


def derive_signature(row, baseline):
    state = derive_state(row, baseline)
    require(baseline['signature']['meshes'][SOURCE_OBJECT]['shape_keys'] is None,
            'Original arm keys require a separate source-clone contract')
    return {'co': _hash((v for co in state['co'] for v in co), 'f'),
            'loops': _hash((v for face in state['faces'] for v in face), 'i'),
            'face_loops': _hash((len(face) for face in state['faces']), 'i'),
            'material_indices': _hash(row['face_material_indices'], 'i'),
            'uv': [_hash((v for uv in layer for v in uv), 'f') for layer in state['uv']],
            'materials': state['materials'], 'weights': _weights_hash(state), 'shape_keys': None}


def derive_binding(row, baseline):
    binding = copy.deepcopy(baseline['signature']['bindings'][SOURCE_OBJECT])
    require(binding['hide_viewport'] is False, 'Unexpected original source viewport binding')
    require(len(binding['modifiers']) == 1 and binding['modifiers'][0]['type'] == 'ARMATURE'
            and binding['modifiers'][0]['preserve_volume'] is True,
            'Patch must inherit the one exact native source DQS modifier')
    binding['hide_render'] = False
    binding['hidden'] = False
    return binding


def derive_surface_layout(row, baseline):
    state = derive_state(row, baseline)
    edges = derive_edges(row, baseline)
    source_layout = baseline['supplemental']['surface_layout'][_source(baseline)['mesh_name']]
    starts, offset = [], 0
    for face in state['faces']:
        starts.append(offset)
        offset += len(face)
    return {'vertex_count': len(state['co']), 'edge_count': len(edges),
            'edge_indices': _hash((v for edge in edges for v in edge), 'i'),
            'polygon_loop_starts': _hash(starts, 'i'),
            'uv_names': copy.deepcopy(source_layout['uv_names']),
            'uv_active_index': source_layout['uv_active_index'],
            'uv_render_flags': copy.deepcopy(source_layout['uv_render_flags'])}


def check_plan(plan, independently_frozen_digest, baseline):
    plan = canonical(plan)
    require(digest(plan) == independently_frozen_digest, 'Patch selection/recipe changed after root freeze')
    require(set(plan) == {'source_sha256', 'baseline_receipt_sha256', 'objects'},
            'Unknown addition-plan fields/exemptions')
    require(plan['source_sha256'] == SOURCE_SHA
            and plan['baseline_receipt_sha256'] == baseline['receipt_sha256'],
            'Wrong R31 source/baseline authority')
    require(set(plan['objects']) == ADDITIONS, 'Exactly the two declared elbow patches are permitted')
    existing_objects = set(baseline['signature']['bindings']) | set(baseline['signature']['meshes'])
    existing_meshes = set(baseline['supplemental']['surface_layout'])
    require(not (ADDITIONS & existing_objects), 'Patch collides with an original object name')
    for name, row in plan['objects'].items():
        require(set(row) == ROW_FIELDS, (name, 'Unknown/missing bounded patch recipe fields'))
        require(row['mesh_name'] == name + '_Mesh' and row['mesh_name'] not in existing_meshes,
                (name, 'Patch mesh identity must be the distinct prescribed new mesh'))
        require(type(row['anatomical_selection_receipt']) is str and row['anatomical_selection_receipt'],
                (name, 'Missing actual bounded elbow anatomy/source selection evidence'))
        _selection(row, baseline, name)
        for field, expected in [('expected_state', derive_state(row, baseline)),
                                ('expected_signature', derive_signature(row, baseline)),
                                ('expected_binding', derive_binding(row, baseline)),
                                ('expected_surface_layout', derive_surface_layout(row, baseline))]:
            require(exact(row[field], expected),
                    (name, field, 'Expected new patch is not independently derived from immutable original arm'))
    return plan


def check_signature(candidate, plan, baseline):
    candidate = canonical(candidate)
    source = baseline['signature']
    require(set(candidate) == set(source), 'Signature categories changed')
    for category in source:
        expected_names = set(source[category]) | (ADDITIONS if category in {'meshes', 'bindings'} else set())
        require(set(candidate[category]) == expected_names,
                (category, 'Original data missing or undeclared addition'))
        held = {name: row for name, row in candidate[category].items() if name not in ADDITIONS}
        require(exact(held, source[category]), (category, 'An existing R31 field changed'))
    for name, row in plan['objects'].items():
        require(exact(candidate['meshes'][name], derive_signature(row, baseline)),
                (name, 'Native patch mesh signature differs from source-derived subset'))
        require(exact(candidate['bindings'][name], derive_binding(row, baseline)),
                (name, 'Patch binding/DQS/source-frame differs from original source clone'))
    return {'all_original_signature_fields': 'EXACT', 'new_source_subsets': sorted(ADDITIONS)}


def _expected_object(name, row, baseline):
    expected = copy.deepcopy(_source(baseline))
    expected['index'] = 16 + sorted(ADDITIONS).index(name)
    expected['mesh_name'] = row['mesh_name']
    expected['state'] = derive_state(row, baseline)
    expected['triangles'] = copy.deepcopy(expected['state']['faces'])
    expected['edges'] = derive_edges(row, baseline)
    expected['face_material_indices'] = copy.deepcopy(row['face_material_indices'])
    expected['source_id_attributes'] = {VERTEX_ATTRIBUTE: [i+1 for i in row['source_vertex_ids']],
                                        FACE_ATTRIBUTE: [i+1 for i in row['source_face_ids']]}
    expected['source_id_convention'] = SOURCE_ID_CONVENTION
    binding = derive_binding(row, baseline)
    expected['visibility'] = {'hidden': False, 'hide_viewport': False, 'hide_render': False}
    expected['modifiers'] = binding['modifiers']
    # frame-240 matrix_world remains the original source binding, not a fitted
    # or normalized display frame.
    return expected


def check_objects(candidate_objects, plan, baseline):
    candidate_objects = canonical(candidate_objects)
    original = baseline['capture']['objects']
    require(set(candidate_objects) == set(original) | ADDITIONS,
            'Need all sixteen original surfaces and exactly two declared new patches')
    held = {name: row for name, row in candidate_objects.items() if name not in ADDITIONS}
    require(exact(held, original), 'Original R31 sixteen raw states/IDs/visibility/bindings changed')
    for name, row in plan['objects'].items():
        require(exact(candidate_objects[name], _expected_object(name, row, baseline)),
                (name, 'Patch raw topology/UVs/source IDs/material indices/group order/frame differs from derived source'))
    return {'all_sixteen_original_snapshots': 'EXACT',
            'patches': {name: {'vertices': len(row['source_vertex_ids']), 'faces': len(row['source_face_ids'])}
                        for name, row in plan['objects'].items()}}


def check_supplemental(candidate_supplemental, candidate_rig_rest, plan, baseline):
    candidate = canonical(candidate_supplemental)
    expected = copy.deepcopy(baseline['supplemental'])
    for name, row in plan['objects'].items():
        expected['surface_layout'][row['mesh_name']] = derive_surface_layout(row, baseline)
    require(exact(candidate, expected),
            'Only the two source-derived patch layouts may be added; original keys/images/layers remain exact')
    require(exact(candidate_rig_rest, baseline['rig_rest']), 'Original rig rest head/tail/length/connect state changed')
    return {'original_supplement_and_rig_rest': 'EXACT',
            'added_source_controlled_mesh_layouts': sorted(row['mesh_name'] for row in plan['objects'].values())}


def check_modifiers(candidate, frozen_source, plan):
    candidate = canonical(candidate)
    require(set(candidate) == set(frozen_source) | ADDITIONS,
            'Unexpected added/missing object in full modifier RNA inventory')
    held = {name: rows for name, rows in candidate.items() if name not in ADDITIONS}
    require(exact(held, frozen_source), 'Original modifier writable RNA changed')
    for name in plan['objects']:
        require(exact(candidate[name], frozen_source[SOURCE_OBJECT]),
                (name, 'Patch modifier RNA differs from exact original native arm DQS controls'))
    return {'all_original_modifier_RNA': 'EXACT', 'new_patch_DQS_RNA': 'EXACT_SOURCE_CLONE'}


def check_motion(candidate_arrays, plan, baseline, addition_arrays, max_error=1e-6):
    import numpy as np
    require(set(addition_arrays) == ADDITIONS, 'Missing/extra patch native world arrays')
    # No existing geometry/skin masks survive into this addition-only operation.
    report = original_motion(candidate_arrays, {'objects': {}}, baseline, max_error,
                             compare_hidden_arm_diagnostic=True)
    report['patch_source_subset_motion'] = {}
    source_key = 'world_' + str(_source(baseline)['index'])
    with np.load(baseline['folder']/'motion.npz') as source:
        original = source[source_key]
        frames = source['frames']
        for name, row in plan['objects'].items():
            expected = original[:, row['source_vertex_ids'], :]
            actual = np.asarray(addition_arrays[name])
            require(actual.shape == expected.shape == (241, len(row['source_vertex_ids']), 3)
                    and np.isfinite(actual).all(), (name, 'Invalid full-cycle patch native coverage'))
            distance = np.linalg.norm(actual-expected, axis=2)
            frame, vertex = np.unravel_index(np.argmax(distance), distance.shape)
            error = float(distance[frame, vertex])
            require(error <= max_error, (name, float(frames[frame]), row['source_vertex_ids'][vertex], error,
                                         'Patch differs from original source DQS vertex trajectory'))
            report['patch_source_subset_motion'][name] = {'vertices': len(row['source_vertex_ids']),
                'phases': 241, 'max_error_m': error, 'worst_frame': float(frames[frame]),
                'worst_source_vertex': row['source_vertex_ids'][vertex]}
    return report
