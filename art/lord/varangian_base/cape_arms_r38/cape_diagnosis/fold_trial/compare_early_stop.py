"""Separate bounded481-sample schema: compare actual360..480, never fill missing time."""
from pathlib import Path
import argparse
import json
import sys
import numpy as np

OWN = Path(__file__).resolve().parent
sys.path.insert(0, str(OWN.parent / 'pattern_native_force'))
import compare_material_trials as c

BASE = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/pattern_mass4_v1')
PARENT_RAW_SHA = '37f6a074280a7e5defbe6e4663853af9e46f230e1b878f9b1875e79ca2c71b88'


def native(folder, count, damping, data):
    build = json.loads((folder / 'build.json').read_text())
    setup = json.loads((folder / 'setup.json').read_text())
    raw = c.read(folder / 'native_samples.npz')
    assert build['source_sha256'] == setup['source_sha256'] == c.EXPECTED[c.SOURCE]
    assert build['input_sha256'] == setup['input_sha256'] == c.EXPECTED[c.INPUT]
    assert c.sha(folder / 'native_samples.npz') == build['native_samples_sha256']
    assert c.sha(build['candidate']) == build['candidate_sha256']
    assert build['native_steps'] == count and raw['positions'].shape == (count, 1413, 3)
    assert np.isfinite(raw['positions']).all() and np.array_equal(raw['frames'], np.arange(count))
    assert np.array_equal(raw['faces'], data['faces']) and np.array_equal(raw['pins'], data['pins'])
    digest = c.triangle_sha(data['triangles'])
    assert c.triangle_sha(raw['triangles']) == digest == build['exact_fixed_triangle_sha256']
    assert (raw['triangle_connectivity_sha256'] == digest).all()
    clock = np.r_[np.zeros(121, dtype=int), np.arange(1, count - 120) % 120]
    assert np.array_equal(raw['binding_phase'], clock)
    assert np.array_equal(np.array(setup['binding_clock'])[:count], clock)
    assert setup['final_step'] == 600 and setup['warmup'] == 120
    start, end = build['selected']; assert end == count - 1 and start == end - 120
    assert np.array_equal(raw['review_positions'], raw['positions'][start:end + 1])
    if count == 481:
        gap = np.linalg.norm(raw['positions'][480] - raw['positions'][360], axis=1)
        assert gap.max() < .012 and np.sqrt(np.mean(gap ** 2)) < .004
    error = float(np.linalg.norm(raw['positions'][:, data['pins']] - data['targets'][clock], axis=2).max())
    assert error < 1e-6
    assert np.isclose(setup['profile']['mass'], 4 * 2.6825 / 1413, atol=1e-9)
    assert np.isclose(setup['profile']['bending_damping'], damping, atol=1e-9)
    return raw, setup, build, error


def descriptor(raw, setup, data, start, end):
    assert 0 <= start < end < len(raw['positions'])
    x = raw['positions']; relative = c.compensated(raw, data)
    free = np.ones(1413, dtype=bool); free[data['pins']] = False
    y = data['rest_flat'][:, 1]
    regions = {'front_flaps': np.flatnonzero(free & (y < -.10)),
               'shoulder_neck_band': np.flatnonzero(free & (y >= -.10) & (y <= .35)),
               'lower_panel': np.flatnonzero(free & (y >= .50)),
               'hem': np.flatnonzero(free & (y >= 1.15))}
    assert all(len(ids) for ids in regions.values())
    edges, bends, a, b = c.topology(data['triangles'])
    rest_l = np.linalg.norm(data['rest_flat'][edges[:, 0]] - data['rest_flat'][edges[:, 1]], axis=1)
    p = x[start:end + 1]
    strain = np.linalg.norm(p[:, edges[:, 0]] - p[:, edges[:, 1]], axis=2) / rest_l[None] - 1
    angle, _, _ = c.angular_state(p, bends, a, b)
    gap = np.linalg.norm(x[end] - x[start], axis=1)
    return {'actual_native_window': [start, end],
        'strain_absolute_p50_p95_p99_max': np.quantile(np.abs(strain), [.5, .95, .99, 1]).tolist(),
        'signed_strain_min_max': [float(strain.min()), float(strain.max())],
        'angular_fold_range_degrees_p50_p95_p99_max': np.rad2deg(np.quantile(np.ptp(np.unwrap(angle, axis=0), axis=0), [.5, .95, .99, 1])).tolist(),
        'motion': {name: {'world': c.region_metrics(p, ids, 60),
                         'spine_relative': c.region_metrics(relative[start:end + 1], ids, 60)} for name, ids in regions.items()},
        'separate_boundary': {'maximum_mm': float(gap.max() * 1000), 'rms_mm': float(np.sqrt(np.mean(gap ** 2)) * 1000),
                              'label': 'Warmup drift' if start == 0 else 'Actual native boundary'}}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--trial', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True); args = parser.parse_args()
    assert not args.output.exists()
    for label in ['PREPARED_FREEZE.json']:
        prepared = json.loads((OWN / label).read_text())
        for section in ['owned_files', 'frozen_descriptor_dependencies']:
            for path, expected in prepared[section].items(): assert c.sha(path) == expected
    assert c.sha(c.INPUT) == c.EXPECTED[c.INPUT] and c.sha(c.SOURCE) == c.EXPECTED[c.SOURCE]
    assert c.sha(BASE / 'native_samples.npz') == PARENT_RAW_SHA
    paths = [c.INPUT, c.SOURCE]
    for folder in [BASE, args.trial]: paths += [folder / n for n in ['native_samples.npz', 'build.json', 'setup.json', 'source_actor_phases.json']]
    before = {str(p): c.sha(p) for p in paths}
    data = c.read(c.INPUT)
    parent, setup0, build0, pin0 = native(BASE, 601, .02, data)
    trial, setup1, build1, pin1 = native(args.trial, 481, .002, data)
    assert c.sha(BASE / 'source_actor_phases.json') == c.sha(args.trial / 'source_actor_phases.json')
    for key in setup0['profile']:
        if key != 'bending_damping': assert setup0['profile'][key] == setup1['profile'][key]
    for key in ['pins', 'vertices', 'warmup', 'final_step', 'binding_clock', 'wind', 'rest', 'colliders']:
        assert setup0[key] == setup1[key], ('Unapproved setup difference', key)
    windows = {name: {f'{start}_{end}': descriptor(raw, setup, data, start, end)
                      for start, end in [(0, 120), (120, 240), (240, 360), (360, 480)]}
               for name, raw, setup in [('mass4_parent', parent, setup0), ('fold002', trial, setup1)]}
    after = {str(p): c.sha(p) for p in paths}; assert before == after
    result = {'status': 'READ-ONLY ACTUAL481 EARLY-STOP COMPARISON; VISUAL/CONTACT ACCEPTANCE OPEN',
        'recipe_sha256': c.sha(__file__), 'input_before': before, 'input_after': after,
        'original_actor_phase_record_exact': True, 'raw_pin_world_errors_m': [pin0, pin1],
        'actual_counts': {'parent': 601, 'fold002': 481}, 'comparison_clock': 'Latest common genuine cycle360..480; both actual source phases240..360',
        'missing_future_reference_window': 'Fold002 has no actual481..600; no samples invented or differently settled window substituted.',
        'only_profile_change': 'bending damping0.02 to0.002; both mass4', 'windows': windows,
        'limits': ['Native/replay body and self contacts, material/pixel quality and author verdict remain separate.',
            'Meets a sampled endpoint gap, not an independently certified steady-state/smooth loop.',
            'Recorded60fps derivatives/fold ranges are descriptors, not native substep force measurements.'],
        'native_solves': 0, 'source_or_raw_writes': 0}
    args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'receipt': str(args.output), 'sha256': c.sha(args.output),
        'latest_common': {name: {'strain': w['360_480']['strain_absolute_p50_p95_p99_max'],
             'fold_range': w['360_480']['angular_fold_range_degrees_p50_p95_p99_max'],
             'boundary': w['360_480']['separate_boundary']} for name, w in windows.items()}}, indent=2))


if __name__ == '__main__': main()
