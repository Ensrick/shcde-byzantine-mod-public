"""A separate same-clock 120..240 diagnostic consumer; source tools stay frozen."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from measure_folds import metrics, sha, self_test

OWN = Path(__file__).resolve().parent
ROOT = OWN.parent.parent / 'walk_cloak_r37'
sys.path.insert(0, str(ROOT / 'diagnosis'))
from measure_bounce import region_metrics

BASE = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r37/uniform_v1')
INPUT = BASE.parent / 'input_uniform_v1'
FROZEN = {
    INPUT / 'input.npz': 'ec0f9e65202df47ae39ec071723ed5028d44d6b8747189948f1838469979913f',
    BASE / 'native_samples.npz': '941a2ce7ea8dca850310ffb74b31c27b3d4b35c77ea88e38699ed40baae2a2a6',
    BASE / 'setup.json': '5675f443c21de5058e3b81f863e6a95a4a545a2026f07ead7c49d61c8aab3e26',
    BASE / 'pin_binding.npz': 'b6280c718c74847502d4abf3be31963d79bf8eb51c75dbddfbbbb53ddb0a0eac',
}


def read(path):
    with np.load(path, allow_pickle=False) as archive:
        return {k: archive[k].copy() for k in archive.files}


def oriented_sha(tri):
    tri = np.asarray(tri, dtype=np.int64)
    first = np.argmin(tri, axis=1)
    tri = tri[np.arange(len(tri))[:, None], (first[:, None] + np.arange(3)) % 3]
    tri = tri[np.lexsort((tri[:, 2], tri[:, 1], tri[:, 0]))]
    return hashlib.sha256(np.ascontiguousarray(tri).tobytes()).hexdigest()


def validate(raw, data, binding):
    count = len(raw['positions'])
    assert raw['positions'].shape == (count, 3256, 3) and np.isfinite(raw['positions']).all()
    assert np.array_equal(raw['frames'], np.arange(count))
    assert np.array_equal(raw['triangle_frames'], np.arange(count))
    assert np.array_equal(raw['faces'], data['faces']) and np.array_equal(raw['pins'], data['pins'])
    assert oriented_sha(raw['triangles']) == oriented_sha(data['triangles'])
    digest = oriented_sha(data['triangles'])
    assert raw['triangle_connectivity_sha256'].shape == (count,)
    assert (raw['triangle_connectivity_sha256'] == digest).all()
    target = binding['targets'][np.arange(count) % 120]
    error = float(np.linalg.norm(raw['positions'][:, data['pins']] - target, axis=2).max())
    assert error < 1e-6
    return {'actual_samples': count, 'maximum_pin_world_error_m': error,
            'actual_recorded_oriented_triangle_sha256': digest}


def compensate(samples, transforms):
    inv = np.linalg.inv(transforms[np.arange(len(samples)) % 120])
    local = np.einsum('fij,fvj->fvi', inv[:, :3, :3], samples) + inv[:, None, :3, 3]
    return np.einsum('ij,fvj->fvi', transforms[0, :3, :3], local) + transforms[0, :3, 3]


def motion(world, fixed, pins):
    old_r, old_c = np.arange(1554) // 37, np.arange(1554) % 37
    mapped = np.where(old_r <= 18, old_r, 18 + 3 * (old_r - 18)) * 37 + old_c
    free = np.ones(3256, dtype=bool); free[pins] = False
    regions = {
        'all3256_unpinned': np.flatnonzero(free),
        'original_material_upper': mapped[(old_r <= 18) & free[mapped]],
        'original_material_lower': mapped[(old_r >= 19) & free[mapped]],
        'original_material_hem': mapped[(old_r >= 38) & free[mapped]],
    }
    return {name: {'world': region_metrics(world[120:241], ids, 60),
                   'spine_relative': region_metrics(fixed[120:241], ids, 60)}
            for name, ids in regions.items()}


def compact(m):
    return {region: {space: {axis: {'median_p2p_mm': values['native_p2p_mm']['median'],
                                  'centroid_p2p_mm': values['centroid_p2p_mm'],
                                  'p95_velocity_m_s': values['velocity_abs_m_s']['p95'],
                                  'p95_acceleration_m_s2': values['acceleration_abs_m_s2']['p95']}
                              for axis, values in payload['axes'].items()
                              if axis in ('fore_aft_y', 'vertical_z')}
                     for space, payload in spaces.items()} for region, spaces in m.items()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--probe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists(), 'Preserve old receipt'
    self_test()
    for path, digest in FROZEN.items(): assert sha(path) == digest, ('Protected evidence changed', path)
    completion = json.loads((args.probe / 'PROBE_COMPLETE.json').read_text())
    assert completion['actual_samples'] == 241 and completion['selected'] == [120, 240]
    assert completion['status'] == 'DIAGNOSTIC ONLY; no saved candidate or promotion'
    assert sha(args.probe / 'native_samples.npz') == completion['native_samples_sha256']
    paths = list(FROZEN) + [BASE / 'source_actor_phases.json']
    paths += [args.probe / n for n in ('native_samples.npz', 'setup.json', 'pin_binding.npz',
                                     'source_actor_phases.json', 'PROBE_COMPLETE.json')]
    before = {str(p): sha(p) for p in paths}
    data, baseline, candidate = read(INPUT / 'input.npz'), read(BASE / 'native_samples.npz'), read(args.probe / 'native_samples.npz')
    binding, new_binding = read(BASE / 'pin_binding.npz'), read(args.probe / 'pin_binding.npz')
    assert set(binding) == set(new_binding)
    for key in binding: assert np.array_equal(binding[key], new_binding[key]), ('Attachment changed', key)
    assert before[str(BASE / 'source_actor_phases.json')] == before[str(args.probe / 'source_actor_phases.json')]
    original_setup = json.loads((BASE / 'setup.json').read_text())
    setup = json.loads((args.probe / 'setup.json').read_text())
    assert original_setup['source_sha256'] == setup['source_sha256'] == completion['source_sha256']
    exclusions = {'recipe_sha256', 'maximum_native_steps', 'physical_controls', 'change_from_R36',
                  'historical_change_from_R36', 'diagnostic_change_from_R37'}
    for key in (set(setup) | set(original_setup)) - exclusions:
        assert original_setup.get(key) == setup.get(key), ('Unexpected setup change', key)
    assert setup['maximum_native_steps'] == 241
    for key, value in original_setup['physical_controls'].items():
        expected = .02 if key == 'bending_damping' else value
        assert np.isclose(setup['physical_controls'][key], expected, atol=1e-9, rtol=1e-6), ('Unexpected physical change', key)
    proofs = {'baseline': validate(baseline, data, binding), 'probe': validate(candidate, data, binding),
              'all_binding_arrays_exact': True, 'all121_recorded_source_actor_phases_exact': True,
              'only_material_change': 'bending damping0.1 to0.02'}
    all_results = {}
    for label, raw, damping in [('baseline', baseline, .1), ('probe', candidate, .02)]:
        samples = raw['positions'][:241]
        fixed = compensate(samples, binding['transforms'])
        full_motion = motion(samples, fixed, data['pins'])
        seam = np.linalg.norm(samples[240] - samples[120], axis=1)
        all_results[label] = {
            'folds_and_strain': metrics(data['positions'], data['triangles'], samples[120:241], 60, .006, damping, 22, 37, 18),
            'full_motion': full_motion, 'compact_motion': compact(full_motion),
            'separate_actual_boundary': {'start': 120, 'end': 240, 'maximum_gap_mm': float(seam.max() * 1000),
                                         'rms_gap_mm': float(np.sqrt(np.mean(seam ** 2)) * 1000)},
        }
    after = {str(p): sha(p) for p in paths}
    assert before == after
    result = {'status': 'SHORT SAME-CLOCK MATERIAL PROBE; NOT SAVED/CONTACT/VISUAL/AUTHOR ACCEPTANCE',
              'clock': 'Both actual native120..240, same protected actor phases240..360, early second cycle only',
              'proofs': proofs, 'results': all_results, 'inputs_before': before, 'inputs_after': after,
              'readers': {str(p): sha(p) for p in [Path(__file__), OWN / 'measure_folds.py', ROOT / 'diagnosis/measure_bounce.py']},
              'limits': ['Early settling only; later equilibrated response is untested.',
                         'Native triangulation labels plus recorded actual triangle arrays are checked; saved scene is absent.',
                         'Full contact, protected static inventory, all source fields and visible stiffness/weight remain untested.',
                         'Force terms use finite-difference velocities and are not solver substep readback.',
                         'No native source/samples copied, edited, resampled, filtered or solved by this reader.']}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'sha256': sha(args.output), 'comparison': {k: {'folds': v['folds_and_strain']['regions'],
          'strain': v['folds_and_strain']['absolute_strain_p50_p95_p99_max'], 'motion': v['compact_motion'],
          'boundary': v['separate_actual_boundary']} for k, v in all_results.items()}}, indent=2))
