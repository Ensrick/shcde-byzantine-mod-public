"""Bounded in-memory tamper fixtures on actual completed probe data."""
import json
from pathlib import Path
import sys
import numpy as np
from compare_probe import BASE, INPUT, read, validate, sha

probe = Path(sys.argv[1])
output = Path(sys.argv[2])
assert not output.exists()
paths = [INPUT / 'input.npz', BASE / 'pin_binding.npz', probe / 'native_samples.npz']
before = {str(p): sha(p) for p in paths}
data, binding, raw = read(paths[0]), read(paths[1]), read(paths[2])
validate(raw, data, binding)
assert np.array_equal(raw['review_positions'], raw['positions'][120:241])
tests = {'completed_review_is_actual120_240': 'PASS'}


def refusal(name, key, mutation):
    altered = dict(raw)
    altered[key] = mutation(raw[key].copy())
    try:
        validate(altered, data, binding)
    except (AssertionError, ValueError, KeyError):
        tests[name] = 'REFUSED'
    else:
        raise AssertionError(('Corrupt actual evidence accepted', name))


refusal('missing_actual_sample', 'positions', lambda a: a[:-1])
refusal('nonfinite_actual_position', 'positions', lambda a: np.where(np.indices(a.shape)[0] == 100, np.nan, a))
refusal('moved_actual_sewn_vertex', 'positions', lambda a: a + np.where(
    np.indices(a.shape)[1] == int(data['pins'][0]), .01, 0))
refusal('reversed_actual_triangle_orientation', 'triangles', lambda a: a[:, [0, 2, 1]])
refusal('changed_actual_topology_label', 'triangle_connectivity_sha256', lambda a: np.full_like(a, '0' * 64))
refusal('missing_actual_topology_phase', 'triangle_frames', lambda a: a + 1)
refusal('wrong_declared_sewn_id', 'pins', lambda a: a + 1)
# Triangle cyclic corner rotation/list order is a representation change;
# its oriented connectivity must still pass without changing sample vertices.
equivalent = dict(raw)
equivalent['triangles'] = np.roll(raw['triangles'][::-1], 1, axis=1)
validate(equivalent, data, binding)
tests['equivalent_oriented_triangle_representation'] = 'PASS'
after = {str(p): sha(p) for p in paths}
assert after == before
result = {'status': 'PASS bounded actual-data tamper and representation probes',
          'tests': tests, 'source_before': before, 'source_after': after,
          'readers': {str(p): sha(p) for p in [Path(__file__), Path(__file__).with_name('compare_probe.py'),
                                              Path(__file__).with_name('measure_folds.py')]},
          'limits': 'No solver/scene/contact/pixel/author acceptance tested; no source or native array was written.'}
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'receipt': str(output), 'sha256': sha(output), 'tests': tests}, indent=2))
