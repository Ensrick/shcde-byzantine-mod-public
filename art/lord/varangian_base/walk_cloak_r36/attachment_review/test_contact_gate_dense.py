"""Dense array-gate regressions using frozen RED evidence; no native evaluation.

Legacy samples exercise the generic exact predicate and remain legacy topology.
The recorded R36 shell receipt is checked against its native control topology;
this does not reconstruct evaluated shell/body geometry or rerun its crossings.
"""
import argparse
import copy
import json
from pathlib import Path
import time

import numpy as np

import contact_gate as legacy
import contact_gate_dense as gate

OWN = Path(__file__).resolve().parent
BACKUP = Path('C:/CodexArtBackups/lord-varangian')
R35 = BACKUP / 'walk_cloak_r35'
R36 = BACKUP / 'walk_cloak_r36'


def arrays(path):
    with np.load(path, allow_pickle=False) as data:
        return {key: data[key].copy() for key in data.files}


def frozen_r35():
    capture_path = R35 / 'input_fit_review/diagnostic_v1/source_surfaces.npz'
    input_path = R35 / 'native_v6/initial.npz'
    inventory_path = R35 / 'source/inventory.json'
    authority_path = OWN / 'REGRESSION.json'
    capture, initial = arrays(capture_path), arrays(input_path)
    expected = json.loads(authority_path.read_text())['actual_r35']
    assert gate.array_sha(initial['positions']) == expected['positions_sha256']
    assert gate.array_sha(capture['triangles']) == expected['triangles_sha256']
    surfaces, empty = legacy.load_frozen_surfaces(capture, inventory_path)
    assert len(surfaces) == 34 and set(surfaces) == set(expected['surface_names'])
    result = {}
    for name, (positions, triangles) in surfaces.items():
        pairs, tested = gate.bounded_crossings(initial['positions'][capture['triangles']], positions[triangles])
        assert pairs == {tuple(p) for p in expected['objects'][name]['pairs']}, name
        result[name] = {'contact_pairs': len(pairs), 'pairs': [list(p) for p in sorted(pairs)],
                        'broadphase_pairs_tested': tested}
    count = sum(row['contact_pairs'] for row in result.values())
    assert count == expected['total_contact_pairs'] == 525
    return {'status': 'REJECT', 'predicate_pair_equality': 'EXACT', 'surface_count': 34,
            'total_contact_pairs': count, 'objects': result, 'legacy_grid': [29, 37],
            'scope': 'Actual frozen R35 RED reproduced through dense generic predicate; legacy topology is not accepted as dense.',
            'authorities_sha256': {str(p): gate.sha(p) for p in (capture_path, input_path, inventory_path, authority_path)},
            'documented_empty_source_objects': empty}, initial['positions'], capture['triangles'], surfaces


def frozen_input_v1():
    input_path, inventory_path = R36 / 'input_v1/input.npz', R36 / 'input_v1/inventory.json'
    authority_path = OWN / 'INPUT_V1_REJECT.json'
    data = arrays(input_path)
    inventory = json.loads(inventory_path.read_text())
    expected = json.loads(authority_path.read_text())
    assert inventory['source_sha256'] == gate.SOURCE_SHA and inventory['frame'] == 240
    assert gate.array_sha(data['positions']) == expected['positions_sha256']
    assert gate.array_sha(data['triangles']) == expected['triangles_sha256']
    names = [row['name'] for row in inventory['surfaces']]
    assert len(names) == len(set(names)) == 34 and set(names) == set(expected['surface_names'])
    result = {}
    for row in inventory['surfaces']:
        name, key = row['name'], row['key']
        vertices, triangles = gate.mesh_arrays(data['world_' + key], data['triangles_' + key], name)
        pairs, tested = gate.bounded_crossings(data['positions'][data['triangles']], vertices[triangles])
        assert pairs == {tuple(p) for p in expected['objects'][name]['pairs']}, name
        result[name] = {'contact_pairs': len(pairs), 'pairs': [list(p) for p in sorted(pairs)],
                        'broadphase_pairs_tested': tested}
    assert sum(row['contact_pairs'] for row in result.values()) == 15
    assert result['Chest clasp inset']['contact_pairs'] == 15
    return {'status': 'REJECT', 'predicate_pair_equality': 'EXACT', 'surface_count': 34,
            'total_contact_pairs': 15, 'objects': result, 'legacy_grid': [29, 37],
            'scope': 'Immutable R36 input V1 clasp RED; generic predicate only, not a dense-grid input.',
            'authorities_sha256': {str(p): gate.sha(p) for p in (input_path, inventory_path, authority_path)}}


def recorded_r36():
    folder = R36 / 'attachment_review/focused_v1'
    contacts_path, summary_path = folder / 'contacts_actual121.jsonl', folder / 'baseline_contacts_summary.json'
    raw_path, build_path = R36 / 'recovered_v1/native_samples.npz', R36 / 'recovered_v1/build.json'
    setup_path = R36 / 'native_v1/setup.json'
    summary, build = json.loads(summary_path.read_text()), json.loads(build_path.read_text())
    setup = json.loads(setup_path.read_text())
    assert gate.sha(contacts_path) == summary['actual_jsonl_sha256']
    assert gate.sha(raw_path) == build['native_samples_sha256']
    assert gate.sha(setup_path) == build['setup_sha256']
    assert build['source_sha256'] == gate.SOURCE_SHA and build['candidate_sha256'] == 'cdb25411dbff1e25f38385335c4c17edc46187f20c59330aaf3e6dd451e56a48'
    raw = arrays(raw_path)
    assert raw['positions'].shape == (361, 1073, 3) and np.isfinite(raw['positions']).all()
    assert np.array_equal(raw['frames'], np.arange(361))
    assert np.array_equal(raw['review_positions'], raw['positions'][240:361])
    assert np.array_equal(raw['pins'], gate.R36_PINS) and raw['faces'].shape == (1008, 4)
    assert summary['status'] == 'REJECT' and summary['actual_integer_phases'] == 121 and summary['actual_targets'] == 34
    assert summary['actual_frames'] == list(range(240, 361))
    expected_names = set(setup['colliders'])
    assert len(expected_names) == 34 and set(summary['per_target']) == expected_names
    totals = {name: {'frames_with_contacts': 0, 'actual_frames': [], 'total_pairs': 0,
                    'upper_pairs': 0, 'maximum_pairs': 0, 'source_ids': set()} for name in expected_names}
    rows, red_rows = [], []
    expected_face = 3 * 36 + 29
    expected_ids = sorted(raw['faces'][expected_face].tolist())
    assert expected_ids == [140, 141, 177, 178]
    for line in contacts_path.open(encoding='utf-8'):
        row = json.loads(line)
        frame = row['frame']; rows.append(frame)
        assert 240 <= frame <= 360 and set(row['targets']) == expected_names
        assert row['shell_vertices'] == 2146 and row['shell_triangles'] == 4288
        assert row['solidify_source_midpoint_error_m'] <= 1e-6
        for name, target in row['targets'].items():
            pairs = [tuple(pair) for pair in target['pairs']]
            assert len(pairs) == len(set(pairs)) == target['contact_pairs']
            assert all(0 <= a < row['shell_triangles'] and 0 <= b < target['triangles'] for a, b in pairs)
            assert target['vertices'] > 0 and target['triangles'] > 0
            ids = target['source_vertex_ids']
            assert ids == sorted(set(ids)) and all(0 <= v < 1073 for v in ids)
            assert target['source_rows'] == sorted({v // 37 for v in ids})
            assert target['source_columns'] == sorted({v % 37 for v in ids})
            total = totals[name]
            if pairs:
                assert name == 'Lord_R30_Scale_shoulder_l'
                # Saved native shell has 2016 triangles per sheet, followed by rims.
                # Both triangles of each source quad remain contiguous; its diagonal
                # may vary with phase, so only the original face/locus is asserted.
                assert all(a < 4032 and (a % 2016) // 2 == expected_face for a, _ in pairs)
                assert ids == expected_ids and target['source_rows'] == [3, 4] and target['source_columns'] == [29, 30]
                assert target['upper_strip_pairs'] == len(pairs)
                total['frames_with_contacts'] += 1
                total['actual_frames'].append(frame)
                total['total_pairs'] += len(pairs)
                total['upper_pairs'] += target['upper_strip_pairs']
                total['maximum_pairs'] = max(total['maximum_pairs'], len(pairs))
                total['source_ids'].update(ids)
                red_rows.append({'frame': frame, 'target': name, 'pairs': target['pairs'],
                    'source_vertex_ids': ids, 'source_face_id': expected_face,
                    'native_control_positions_m': raw['positions'][frame, ids].tolist()})
            else:
                assert not ids and target['upper_strip_pairs'] == 0
    assert len(rows) == len(set(rows)) == 121 and sorted(rows) == list(range(240, 361))
    for name, total in totals.items():
        expected = summary['per_target'][name]
        for key in ('frames_with_contacts', 'total_pairs', 'upper_pairs', 'maximum_pairs'):
            assert total[key] == expected[key], (name, key)
        assert sorted(total['actual_frames']) == expected['actual_frames']
        assert sorted(total['source_ids']) == expected['source_vertex_ids']
    assert sum(total['total_pairs'] for total in totals.values()) == summary['total_pairs'] == 2096
    assert len(red_rows) == 86
    return {'status': 'REJECT', 'recorded_evidence_consistency': 'EXACT', 'integer_phases': 121,
            'actual_targets': 34, 'total_contact_pairs': 2096, 'phases_with_contacts': 86,
            'source_grid': [29, 37], 'source_face_id': expected_face, 'source_vertex_ids': expected_ids,
            'source_rows': [3, 4], 'source_columns': [29, 30], 'red_rows': sorted(red_rows, key=lambda row: row['frame']),
            'authorities_sha256': {str(p): gate.sha(p) for p in (contacts_path, summary_path, raw_path, build_path, setup_path)},
            'scope': 'Stored actual 2mm shell RED pairs and complete phase/target coverage validated against original native control topology and raw coordinates; evaluated shell/body arrays were not retained, so crossings are not recomputed here.'}


def synthetic_grid(module=gate):
    columns, rows = np.meshgrid(np.arange(module.COLS), np.arange(module.ROWS))
    positions = np.column_stack((columns.ravel() * .01, rows.ravel() * .01, np.zeros(rows.size)))
    triangles = []
    for row in range(module.ROWS - 1):
        for column in range(module.COLS - 1):
            a = row * module.COLS + column
            triangles.extend(((a, a + 1, a + module.COLS + 1), (a, a + module.COLS + 1, a + module.COLS)))
    return positions, np.asarray(triangles, np.int64)


def run():
    started = time.monotonic()
    assert (gate.ROWS, gate.COLS, gate.UPPER_INTERVALS) == (36, 37, 12)
    assert np.array_equal(gate.R36_PINS, [0, 1, 17, 18, 19, 20, 35, 36])
    r35, legacy_positions, legacy_triangles, legacy_surfaces = frozen_r35()
    input_v1 = frozen_input_v1()
    r36 = recorded_r36()
    positions, triangles = synthetic_grid()
    body_tri = np.asarray([[0, 1, 2]], np.int64)
    surfaces = {'Synthetic remote triangle': (np.asarray([[10., 10., -1.], [11., 10., 1.], [10., 11., 1.]]), body_tri)}
    clear = gate.check_frame(positions, triangles, surfaces)
    assert clear['status'] == 'PASS' and clear['total_contact_pairs'] == 0
    assert clear['cloth_vertices'] == 1332 and clear['cloth_triangles'] == 2520 and clear['upper_strip_triangles'] == 936
    crossing = np.asarray([[.101, .122, -.1], [.101, .128, -.1], [.101, .125, .1]])
    upper = gate.check_frame(positions, triangles, {'Synthetic row12-to13 boundary': (crossing, body_tri)})
    assert upper['status'] == 'REJECT' and upper['total_upper_strip_pairs'] == upper['total_contact_pairs'] > 0
    assert upper['objects']['Synthetic row12-to13 boundary']['grid_rows'] == [12, 13]
    lower = gate.check_frame(positions, triangles, {'Synthetic lower row13-to14': (crossing + [0, .01, 0], body_tri)})
    assert lower['status'] == 'REJECT' and lower['total_contact_pairs'] > 0 and lower['total_upper_strip_pairs'] == 0
    refusals = {}
    def refusal(label, operation):
        try:
            operation()
        except gate.GateFailure as error:
            refusals[label] = str(error)
        else:
            raise AssertionError('Dense guard accepted ' + label)
    refusal('legacy_grid_not_dense', lambda: gate.check_frame(legacy_positions, legacy_triangles, legacy_surfaces))
    refusal('missing_triangle', lambda: gate.check_frame(positions, triangles[:-1], surfaces))
    refusal('missing_cell', lambda: gate.check_frame(positions, triangles[:-2], surfaces))
    refusal('duplicate_cell', lambda: gate.check_frame(positions, np.concatenate((triangles[:-2], triangles[:2])), surfaces))
    refusal('empty_inventory', lambda: gate.check_frame(positions, triangles, {}))
    refusal('empty_body', lambda: gate.check_frame(positions, triangles, {'Empty': (np.empty((0, 3)), body_tri)}))
    refusal('missing_expected_body', lambda: gate.check_frame(positions, triangles, surfaces, expected_surface_names=[*surfaces, 'Missing body']))
    wrong_pins = gate.R36_PINS.copy(); wrong_pins[-1] = 37
    refusal('wrong_eight_pins', lambda: gate.check_frame(positions, triangles, surfaces, pins=wrong_pins))
    refusal('missing_pin', lambda: gate.check_frame(positions, triangles, surfaces, pins=gate.R36_PINS[:-1]))
    nonfinite = positions.copy(); nonfinite[500, 0] = np.nan
    refusal('nonfinite_cloth', lambda: gate.check_frame(nonfinite, triangles, surfaces))
    nonfinite_body = surfaces['Synthetic remote triangle'][0].copy(); nonfinite_body[0, 0] = np.inf
    refusal('nonfinite_body', lambda: gate.check_frame(positions, triangles, {'Nonfinite': (nonfinite_body, body_tri)}))
    reference_path = R36 / 'native_v1/pin_binding.npz'
    reference = arrays(reference_path)
    initial = positions.copy(); initial[gate.R36_PINS] = reference['positions'][gate.R36_PINS]
    frames = np.arange(121)
    binding = gate.audit_binding(initial, gate.R36_PINS, reference['bound'], reference['transforms'], reference['targets'], frames)
    assert binding['status'] == 'PASS' and binding['native_samples_checked'] == 121
    bound_clear = gate.check_frame(initial, triangles, surfaces, binding_declaration=binding)
    assert bound_clear['status'] == 'PASS'
    targets = reference['targets'].copy(); targets[50, 0, 2] += .002
    refusal('incorrect_target', lambda: gate.audit_binding(initial, gate.R36_PINS, reference['bound'], reference['transforms'], targets, frames))
    altered_transforms = reference['transforms'].copy(); altered_transforms[50, 0, 3] += .002
    consistent_targets = np.einsum('fij,pj->fpi', altered_transforms[:, :3, :3], reference['bound']) + altered_transforms[:, None, :3, 3]
    refusal('consistent_but_changed_reference_spine', lambda: gate.audit_binding(initial, gate.R36_PINS, reference['bound'], altered_transforms, consistent_targets, frames))
    altered_initial = initial.copy(); delta = np.asarray([.002, 0, 0]); altered_initial[gate.R36_PINS] += delta
    altered_bound = reference['bound'] + np.linalg.solve(reference['transforms'][0, :3, :3], delta)
    relocated_targets = np.einsum('fij,pj->fpi', reference['transforms'][:, :3, :3], altered_bound) + reference['transforms'][:, None, :3, 3]
    refusal('consistent_but_relocated_anchors', lambda: gate.audit_binding(altered_initial, gate.R36_PINS, altered_bound, reference['transforms'], relocated_targets, frames))
    refusal('incomplete_binding_phases', lambda: gate.audit_binding(initial, gate.R36_PINS, reference['bound'], reference['transforms'][:-1], reference['targets'][:-1], frames[:-1]))
    moved = initial.copy(); moved[gate.R36_PINS[0], 2] += .002
    refusal('stale_binding_initial_pins', lambda: gate.check_frame(moved, triangles, surfaces, binding_declaration=binding))
    stale = copy.deepcopy(binding); stale['source_sha256'] = '0' * 64
    refusal('stale_binding_source', lambda: gate.check_frame(initial, triangles, surfaces, binding_declaration=stale))
    return {'status': 'PASS', 'dense_contract': {'rows': 36, 'columns': 37, 'vertices': 1332, 'triangles': 2520, 'upper_triangles': 936},
            'actual_frozen_r35_red': r35, 'actual_input_v1_red': input_v1, 'actual_saved_r36_red': r36,
            'synthetic_clear': clear, 'synthetic_upper_boundary': upper, 'synthetic_lower_contact': lower,
            'binding_positive': binding, 'binding_reference_sha256': gate.sha(reference_path),
            'refusal_probes': refusals, 'elapsed_seconds': time.monotonic() - started,
            'tooling_sha256': {p.name: gate.sha(p) for p in (Path(__file__), OWN / 'contact_gate_dense.py')},
            'limits': 'Tests establish dense gate refusal/coverage and reproduce frozen generic contact RED; recorded R36 shell RED is validated as retained evidence. No new dense input fit, solve, saved scene, naturalness, author acceptance or actor preservation is certified.'}


def dense18_guards():
    """Focused42x37 topology/boundary/binding guards, without broad legacy runs."""
    import contact_gate_dense18 as gate18
    started = time.monotonic()
    assert (gate18.ROWS, gate18.COLS, gate18.UPPER_INTERVALS) == (42, 37, 18)
    positions, triangles = synthetic_grid(gate18)
    body_tri = np.asarray([[0, 1, 2]], np.int64)
    surfaces = {'Synthetic remote triangle': (np.asarray([[10., 10., -1.], [11., 10., 1.], [10., 11., 1.]]), body_tri)}
    clear = gate18.check_frame(positions, triangles, surfaces)
    assert clear['status'] == 'PASS' and clear['total_contact_pairs'] == 0
    assert clear['cloth_vertices'] == 1554 and clear['cloth_triangles'] == 2952 and clear['upper_strip_triangles'] == 1368
    crossing = np.asarray([[.101, .182, -.1], [.101, .188, -.1], [.101, .185, .1]])
    upper = gate18.check_frame(positions, triangles, {'Synthetic row18-to19 boundary': (crossing, body_tri)})
    assert upper['status'] == 'REJECT' and upper['total_upper_strip_pairs'] == upper['total_contact_pairs'] > 0
    assert upper['objects']['Synthetic row18-to19 boundary']['grid_rows'] == [18, 19]
    lower = gate18.check_frame(positions, triangles, {'Synthetic lower row19-to20': (crossing + [0, .01, 0], body_tri)})
    assert lower['status'] == 'REJECT' and lower['total_contact_pairs'] > 0 and lower['total_upper_strip_pairs'] == 0
    refusals = {}
    def refusal(label, operation):
        try:
            operation()
        except gate18.GateFailure as error:
            refusals[label] = str(error)
        else:
            raise AssertionError('Dense18 guard accepted ' + label)
    refusal('missing_triangle', lambda: gate18.check_frame(positions, triangles[:-1], surfaces))
    refusal('missing_cell', lambda: gate18.check_frame(positions, triangles[:-2], surfaces))
    refusal('duplicate_cell', lambda: gate18.check_frame(positions, np.concatenate((triangles[:-2], triangles[:2])), surfaces))
    wrong_pins = gate18.R36_PINS.copy(); wrong_pins[-1] = 37
    refusal('wrong_eight_pins', lambda: gate18.check_frame(positions, triangles, surfaces, pins=wrong_pins))
    nonfinite = positions.copy(); nonfinite[500, 0] = np.nan
    refusal('nonfinite_cloth', lambda: gate18.check_frame(nonfinite, triangles, surfaces))
    reference = arrays(gate18.REFERENCE_BINDING)
    initial = positions.copy(); initial[gate18.R36_PINS] = reference['positions'][gate18.R36_PINS]
    binding = gate18.audit_binding(initial, gate18.R36_PINS, reference['bound'], reference['transforms'], reference['targets'], np.arange(121))
    assert binding['status'] == 'PASS' and binding['native_samples_checked'] == 121
    assert gate18.check_frame(initial, triangles, surfaces, binding_declaration=binding)['status'] == 'PASS'
    return {'status': 'PASS', 'grid': [42, 37], 'vertices': 1554, 'triangles': 2952, 'upper_triangles': 1368,
            'synthetic_clear': clear, 'synthetic_upper_boundary': upper, 'synthetic_lower_contact': lower,
            'binding_positive': binding, 'refusal_probes': refusals, 'elapsed_seconds': time.monotonic() - started,
            'tooling_sha256': {p.name: gate18.sha(p) for p in (Path(__file__), OWN / 'contact_gate_dense18.py')},
            'limits': 'Focused synthetic42x37 guards only; no repeated legacy reproduction, no native scene/solve/render, no actual dense fitted-input or motion acceptance.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--dense18-guards', action='store_true', help='Only focused42x37 guards; skip broad legacy evidence checks')
    args = parser.parse_args()
    report = dense18_guards() if args.dense18_guards else run()
    if args.out:
        assert not args.out.exists(), 'Refusing to overwrite prior evidence'
        args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    result = {'status': report['status'], 'refusal_probes': len(report['refusal_probes']), 'elapsed_seconds': report['elapsed_seconds']}
    if args.dense18_guards:
        result.update(grid=report['grid'], upper_triangles=report['upper_triangles'])
    else:
        result.update(frozen_r35_pairs=report['actual_frozen_r35_red']['total_contact_pairs'],
                      input_v1_pairs=report['actual_input_v1_red']['total_contact_pairs'],
                      saved_r36_recorded_pairs=report['actual_saved_r36_red']['total_contact_pairs'])
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
