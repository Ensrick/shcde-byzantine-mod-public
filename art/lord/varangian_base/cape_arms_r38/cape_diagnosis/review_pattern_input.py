"""Independent read-only schema/geometry/binding review of the selected clean cut."""
from pathlib import Path
import hashlib
import json
import numpy as np

INPUT = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/cape_pattern/candidate_v5/input.npz')
SOURCE = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r37/input_uniform_v1/input.npz')
BINDING = SOURCE.parent.parent / 'uniform_v1/pin_binding.npz'
OUT = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/cape_diagnosis/PATTERN_INPUT_REVIEW.json')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
paths = [INPUT, SOURCE, BINDING, INPUT.parent / 'MANIFEST.json', INPUT.parent / 'static_gate_original34.json']
before = {str(p): sha(p) for p in paths}
assert before[str(INPUT)] == 'cdcbd78336e8f0e87d7cc486662082b0c7fb98996703b318633e0db4450b605a'
assert before[str(SOURCE)] == 'ec0f9e65202df47ae39ec071723ed5028d44d6b8747189948f1838469979913f'
assert before[str(BINDING)] == 'b6280c718c74847502d4abf3be31963d79bf8eb51c75dbddfbbbb53ddb0a0eac'


def read(p):
    with np.load(p, allow_pickle=False) as data: return {k: data[k].copy() for k in data.files}


d, s, b = read(INPUT), read(SOURCE), read(BINDING)
assert d['positions'].shape == d['rest_flat'].shape == (1413, 3)
assert d['triangles'].shape == d['faces'].shape == (2629, 3)
assert np.array_equal(d['faces'], d['triangles'])
assert d['uv'].shape == (7887, 2) and d['uv_vertices'].shape == (1413, 2)
assert np.array_equal(d['uv'], d['uv_vertices'][d['triangles']].reshape(-1, 2))
for key in ['positions', 'rest_flat', 'uv', 'targets', 'bound', 'transforms']: assert np.isfinite(d[key]).all()
assert (d['uv'] >= 0).all() and (d['uv'] <= 1).all()
assert d['triangles'].min() >= 0 and d['triangles'].max() < len(d['positions'])
assert np.array_equal(np.unique(d['triangles']), np.arange(1413)), 'Unreferenced vertex'
assert not d['rest_flat'][:, 2].any(), 'Material rest is not planar'
q = d['rest_flat'][d['triangles']]
normals = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
assert (normals[:, 2] > 1e-12).all() and not normals[:, :2].any()
area = normals[:, 2].sum() * .5
e = np.sort(np.vstack([d['triangles'][:, [0, 1]], d['triangles'][:, [1, 2]], d['triangles'][:, [2, 0]]]), axis=1)
unique, counts = np.unique(e, axis=0, return_counts=True)
assert counts.max() == 2 and np.array_equal(unique, d['edges'])
assert np.array_equal(unique[counts == 1], d['boundary'])
assert len(unique[counts == 1]) == 195 and len(d['positions']) - len(unique) + len(d['triangles']) == 1
adjacency = [set() for _ in range(len(d['positions']))]
for i, j in unique: adjacency[i].add(j); adjacency[j].add(i)
seen, stack = {0}, [0]
while stack:
    current = stack.pop()
    for neighbor in adjacency[current] - seen: seen.add(neighbor); stack.append(neighbor)
assert len(seen) == 1413, 'Disconnected pattern'
assert len(d['pins']) == len(np.unique(d['pins'])) == 8
assert np.array_equal(d['source_pin_ids'], s['pins'])
assert np.array_equal(d['positions'][d['pins']], s['positions'][s['pins']])
for key in ['bound', 'targets', 'transforms']: assert np.array_equal(d[key], b[key]), ('Original anatomical binding changed', key)
rest_l = np.linalg.norm(d['rest_flat'][unique[:, 1]] - d['rest_flat'][unique[:, 0]], axis=1)
strain = np.linalg.norm(d['positions'][unique[:, 1]] - d['positions'][unique[:, 0]], axis=1) / rest_l - 1
assert rest_l.min() > .013 and np.max(np.abs(strain)) < .02
manifest = json.loads((INPUT.parent / 'MANIFEST.json').read_text())
assert manifest['output_sha256'] == sha(INPUT) and abs(manifest['rest_area_m2'] - area) < 1e-12
gate = json.loads((INPUT.parent / 'static_gate_original34.json').read_text())
assert gate['status'] == 'PASS' and gate['contact_pairs'] == 0 and gate['surfaces'] == 34
after = {str(p): sha(p) for p in paths}; assert before == after
result = {'status': 'PASS independent candidatev5 input geometry/binding review; native/appearance open',
    'recipe_sha256': sha(__file__), 'inputs_before': before, 'inputs_after': after,
    'checks': {'finite': True, 'single_connected_planar_oriented_panel': True,
        'all1413_vertices_referenced': True, 'nondegenerate_positive_rest_triangles': 2629,
        'same_uv_triangle_winding_and_corners': True, 'unique_anatomical_anchors': 8,
        'source_anchor_worlds_exact': True, 'all121_source_bindings_targets_transforms_exact': True,
        'minimum_edge_m': float(rest_l.min()), 'maximum_absolute_initial_edge_strain': float(np.max(np.abs(strain))),
        'rest_area_m2': float(area), 'original34_static_receipt_pass': True},
    'limits': ['Static crossing predicate was not rerun here; its existing receipt is hash-bound.',
        'No correctedarmv2 or moving body/cape/continuous/self-contact test.',
        'No solver, saved scene, native profile, cloth material/UV scale or visible drape review.',
        'The planar pattern is new cape geometry, not preservation of the rejected intrinsic metric.'],
    'source_writes': 0, 'raw_array_copies': 0, 'blender_jobs': 0}
assert not OUT.exists(); OUT.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'receipt': str(OUT), 'sha256': sha(OUT), 'checks': result['checks']}, indent=2))
