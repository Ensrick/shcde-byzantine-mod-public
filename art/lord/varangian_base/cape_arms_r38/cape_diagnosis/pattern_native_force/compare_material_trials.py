"""Same-clock raw1413-node material comparison; never native solve or asset write."""
import argparse
from pathlib import Path
import json
import sys
import hashlib
import numpy as np

OWN = Path(__file__).resolve().parent
DIAG = OWN.parent
sys.path.insert(0, str(DIAG))
from measure_folds import topology, angular_state
sys.path.insert(0, str(DIAG.parent.parent / 'walk_cloak_r37/diagnosis'))
from measure_bounce import region_metrics

BASE = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/pattern_v5_native_v2')
INPUT = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/cape_pattern/candidate_v5/input.npz')
SOURCE = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')
EXPECTED = {INPUT: 'cdcbd78336e8f0e87d7cc486662082b0c7fb98996703b318633e0db4450b605a',
            BASE / 'native_samples.npz': '48b03c3a6d20a8e0f4c1fd156aa05fbc37fbdc4486b2429dcd151dd1d2797969',
            SOURCE: '33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'}


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(p):
    with np.load(p, allow_pickle=False) as data: return {k: data[k].copy() for k in data.files}


def triangle_sha(t):
    t = np.asarray(t, dtype=np.int64); first = np.argmin(t, axis=1)
    t = t[np.arange(len(t))[:, None], (first[:, None] + np.arange(3)) % 3]
    t = t[np.lexsort((t[:, 2], t[:, 1], t[:, 0]))]
    return hashlib.sha256(np.ascontiguousarray(t).tobytes()).hexdigest()


def load_native(folder, expected_mass, data):
    build = json.loads((folder / 'build.json').read_text())
    setup = json.loads((folder / 'setup.json').read_text())
    raw = read(folder / 'native_samples.npz')
    assert sha(folder / 'native_samples.npz') == build['native_samples_sha256']
    assert sha(build['candidate']) == build['candidate_sha256']
    assert build['source_sha256'] == setup['source_sha256'] == EXPECTED[SOURCE]
    assert build['input_sha256'] == setup['input_sha256'] == EXPECTED[INPUT]
    assert len(raw['positions']) == build['native_steps'] == 601
    assert raw['positions'].shape == (601, 1413, 3) and np.isfinite(raw['positions']).all()
    assert np.array_equal(raw['frames'], np.arange(601))
    assert np.array_equal(raw['faces'], data['faces']) and np.array_equal(raw['pins'], data['pins'])
    digest = triangle_sha(data['triangles'])
    assert digest == build['exact_fixed_triangle_sha256'] == triangle_sha(raw['triangles'])
    assert (raw['triangle_connectivity_sha256'] == digest).all()
    clock = np.r_[np.zeros(121, dtype=int), np.arange(1, 481) % 120]
    assert np.array_equal(raw['binding_phase'], clock) and np.array_equal(setup['binding_clock'], clock)
    assert build['selected'] == [480, 600]
    assert np.array_equal(raw['review_positions'], raw['positions'][480:601])
    pinerror = float(np.linalg.norm(raw['positions'][:, data['pins']] - data['targets'][clock], axis=2).max())
    assert pinerror < 1e-6
    assert np.isclose(setup['profile']['mass'], expected_mass, rtol=1e-6, atol=1e-9)
    assert setup['wind'] == {'strength': 2, 'noise': 0, 'flow': 0}
    return raw, setup, build, pinerror


def compensated(raw, data):
    trans = data['transforms']; inv = np.linalg.inv(trans[raw['binding_phase']])
    local = np.einsum('fij,fvj->fvi', inv[:, :3, :3], raw['positions']) + inv[:, None, :3, 3]
    return np.einsum('ij,fvj->fvi', trans[0, :3, :3], local) + trans[0, :3, 3]


def descriptor(raw, setup, data):
    x = raw['positions']; relative = compensated(raw, data)
    free = np.ones(1413, dtype=bool); free[data['pins']] = False
    y = data['rest_flat'][:, 1]
    regions = {'front_flaps': np.flatnonzero(free & (y < -.10)),
               'shoulder_neck_band': np.flatnonzero(free & (y >= -.10) & (y <= .35)),
               'lower_panel': np.flatnonzero(free & (y >= .50)),
               'hem': np.flatnonzero(free & (y >= 1.15))}
    assert all(len(ids) > 0 for ids in regions.values())
    edges, bends, face_a, face_b = topology(data['triangles'])
    rest_l = np.linalg.norm(data['rest_flat'][edges[:, 0]] - data['rest_flat'][edges[:, 1]], axis=1)
    windows = {}
    for start, end in [(0, 120), (120, 240), (480, 600)]:
        p = x[start:end + 1]
        length = np.linalg.norm(p[:, edges[:, 0]] - p[:, edges[:, 1]], axis=2)
        strain = length / rest_l[None] - 1
        angle, _, _ = angular_state(p, bends, face_a, face_b)
        boundaries = np.linalg.norm(x[end] - x[start], axis=1)
        tri = p[:, data['triangles']]
        normals = np.cross(tri[:, :, 1] - tri[:, :, 0], tri[:, :, 2] - tri[:, :, 0])
        twice_area = np.linalg.norm(normals, axis=-1)
        unit_n = normals / np.maximum(twice_area[:, :, None], 1e-15)
        # Constant plane field / falloff1, all/wind weights1 and60fps force conversion.
        # An analytical force-path estimate, not native substep force readback.
        pressure = unit_n[:, :, 1] * (2 / 60)
        face_force = .02 * (.5 * twice_area)[:, :, None] * pressure[:, :, None] * unit_n
        force_total = face_force.sum(axis=1)
        gravity_sum = 1413 * setup['profile']['mass'] * 9.81 * .001
        windows[f'{start}_{end}'] = {
            'actual_window': [start, end],
            'strain_absolute_p50_p95_p99_max': np.quantile(np.abs(strain), [.5, .95, .99, 1]).tolist(),
            'signed_strain_min_max': [float(strain.min()), float(strain.max())],
            'angular_fold_range_degrees_p50_p95_p99_max': np.rad2deg(np.quantile(np.ptp(np.unwrap(angle, axis=0), axis=0), [.5, .95, .99, 1])).tolist(),
            'motion': {name: {'world': region_metrics(p, ids, 60),
                             'spine_relative': region_metrics(relative[start:end + 1], ids, 60)}
                       for name, ids in regions.items()},
            'analytical_nominal_wind_force': {'median_xyz_internal_force_units': np.median(force_total, axis=0).tolist(),
                 'maximum_vector_norm_internal_force_units': float(np.linalg.norm(force_total, axis=1).max()),
                 'maximum_upward_component_internal_force_units': float(force_total[:, 2].max()),
                 'aggregate_gravity_internal_force_units': gravity_sum,
                 'maximum_net_wind_norm_over_gravity': float(np.linalg.norm(force_total, axis=1).max() / gravity_sum),
                 'limits': 'Constant plane/falloff1/no flow assumed from builder/defaults; actual native field/substep forces not recorded. Net force includes sewn nodes.'},
            'separate_endpoints': {'max_mm': float(boundaries.max() * 1000),
                                   'rms_mm': float(np.sqrt(np.mean(boundaries ** 2)) * 1000),
                                   'label': 'Warmup drift' if start == 0 else 'Actual native cycle boundary'},
        }
    return windows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--trial', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); assert not args.output.exists()
    for p, expected in EXPECTED.items(): assert sha(p) == expected, ('Protected evidence changed', p)
    paths = list(EXPECTED)
    for folder in [BASE, args.trial]:
        paths += [folder / n for n in ['native_samples.npz', 'build.json', 'setup.json', 'source_actor_phases.json']]
    before = {str(p): sha(p) for p in paths}
    data = read(INPUT)
    baseline, setup0, build0, pins0 = load_native(BASE, 2.6825 / 1413, data)
    trial, setup1, build1, pins1 = load_native(args.trial, 4 * 2.6825 / 1413, data)
    assert sha(BASE / 'source_actor_phases.json') == sha(args.trial / 'source_actor_phases.json')
    for key in setup0['profile']:
        if key != 'mass': assert setup0['profile'][key] == setup1['profile'][key], ('Unexpected material difference', key)
    for key in ['pins', 'vertices', 'warmup', 'final_step', 'binding_clock', 'wind', 'rest', 'colliders']:
        assert setup0[key] == setup1[key], ('Unexpected physical/input difference', key)
    comparison = {'baseline': descriptor(baseline, setup0, data), 'mass4': descriptor(trial, setup1, data)}
    after = {str(p): sha(p) for p in paths}; assert before == after
    report = {'status': 'COMPLETE SAME-CLOCK RAW MATERIAL COMPARISON; VISUAL/CONTACT ACCEPTANCE OPEN',
              'recipe_sha256': sha(__file__), 'input_before': before, 'input_after': after,
              'raw_pin_world_errors_m': [pins0, pins1], 'verified_only_profile_change': 'mass x4',
              'original_actor_phase_record_exact': True, 'windows': comparison,
              'limits': ['Recorded60fps derivatives are not native substep force/velocity measurements.',
                         'World and spine-relative displacement, drift and boundary are reported separately.',
                         'Saved whole-state/material/contact proof, visible softness/weight and author acceptance remain separate.'],
              'native_solves': 0, 'source_or_raw_writes': 0}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'receipt': str(args.output), 'sha256': sha(args.output),
        'final': {name: {'strain': windows['480_600']['strain_absolute_p50_p95_p99_max'],
                        'fold_range': windows['480_600']['angular_fold_range_degrees_p50_p95_p99_max'],
                        'force': windows['480_600']['analytical_nominal_wind_force'],
                        'boundary': windows['480_600']['separate_endpoints']} for name, windows in comparison.items()}}, indent=2))


if __name__ == '__main__': main()
