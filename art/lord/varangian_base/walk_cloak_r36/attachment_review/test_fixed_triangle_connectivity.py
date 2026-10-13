"""Pure focused orientation/diagonal guard probes; no native process."""
import json
from pathlib import Path
import numpy as np
import fixed_triangle_connectivity as fixed

OWN = Path(__file__).parent
INPUT = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36/input_bilinear_fixed_v1/input.npz')
with np.load(INPUT, allow_pickle=False) as data:
    faces, actual = data['faces'].copy(), data['triangles'].copy()
expected = fixed.fixed_triangles_from_quads(faces)
baseline = fixed.require_fixed_connectivity(actual, faces, 'actual fixed input')
assert fixed.connectivity_sha256(expected) == baseline['triangle_connectivity_sha256']
grouped = np.concatenate([expected[::2], expected[1::2]])
assert fixed.connectivity_sha256(grouped) == fixed.connectivity_sha256(expected)
assert fixed.connectivity_sha256(expected[::-1, [1, 2, 0]]) == fixed.connectivity_sha256(expected)
rows = []
def rejects(label, value):
    try:
        fixed.require_fixed_connectivity(value, faces, label)
    except fixed.cg.GateFailure as error:
        rows.append({'name': label, 'status': 'PASS EXPECTED REFUSAL', 'reason': str(error)})
    else:
        raise AssertionError('Accepted '+label)
alternate = expected.copy(); face = faces[0]
alternate[:2] = [[face[0], face[1], face[3]], [face[1], face[2], face[3]]]
rejects('one_quad_diagonal_flip', alternate)
reverse = expected.copy(); reverse[0] = reverse[0, [0, 2, 1]]
rejects('one_triangle_reversed_winding', reverse)
rejects('incomplete_fixed_triangle_selection', expected[:-1])
duplicate = expected.copy(); duplicate[-1] = duplicate[0]
rejects('duplicate_and_missing_fixed_triangle', duplicate)
report = {'status': 'PASS ORIENTED FIXED INPUT/ORDER/ROTATION AND4 NEGATIVE PROBES',
          'actual_input_sha256': fixed.cg.sha(INPUT), 'connectivity': baseline,
          'positive_grouped_half_order': 'EXACT', 'positive_cyclic_rotations_and_reverse_list': 'EXACT',
          'negative_probes': rows, 'files': {name: fixed.cg.sha(OWN/name) for name in [
              'fixed_triangle_connectivity.py', 'test_fixed_triangle_connectivity.py']},
          'native_runs': 0, 'native_saves': 0,
          'limits': 'Input connectivity only; actual native/saved241 connectivity and shell contacts remain pending.'}
target = OWN/'FIXED_TRIANGLE_CONNECTIVITY_PROBES.json'
assert not target.exists()
target.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
manifest = {'status': 'FROZEN ORIENTED FIXED CONNECTIVITY HELPER READY',
            'files': {name: fixed.cg.sha(OWN/name) for name in ['fixed_triangle_connectivity.py',
                'test_fixed_triangle_connectivity.py', 'FIXED_TRIANGLE_CONNECTIVITY_PROBES.json']},
            'gate_sha256': fixed.GATE_SHA, 'actual_input_sha256': fixed.cg.sha(INPUT),
            'expected_oriented_connectivity_sha256': baseline['triangle_connectivity_sha256'],
            'source_sha256': fixed.cg.SOURCE_SHA, 'native_runs': 0, 'native_saves': 0}
target = OWN/'FIXED_CONNECTIVITY_HELPER_FREEZE.json'
assert not target.exists()
target.write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
external = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36/attachment_review/fixed_connectivity_v1')
external.mkdir(parents=True, exist_ok=False)
for name in ['FIXED_TRIANGLE_CONNECTIVITY_PROBES.json', 'FIXED_CONNECTIVITY_HELPER_FREEZE.json']:
    (external/name).write_bytes((OWN/name).read_bytes())
print(json.dumps(manifest, indent=2))
