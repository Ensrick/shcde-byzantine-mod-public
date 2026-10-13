"""Bounded actual R35 RED and narrow array guard tests; no native evaluation."""
import argparse
import json
from pathlib import Path
import time

import numpy as np

import contact_gate as gate


def run():
    started = time.monotonic()
    frozen = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35')
    red = gate.frozen_r35_red(frozen / 'input_fit_review/diagnostic_v1/source_surfaces.npz',
                              frozen / 'native_v6/initial.npz', frozen / 'source/inventory.json')
    assert red['status'] == 'REJECT' and red['total_upper_strip_pairs'] > 0
    expected = {'Lord_R14_Lamellar_Torso': 94, 'Male_Peasant_Body': 24,
                'Varangian_Armour_Throat': 1, 'Lord_R17_Neck_and_Upper_Chest_Guard': 244,
                'Lord_Helmet_Cylinder.001': 152}
    for name, count in expected.items():
        assert red['objects'][name]['contact_pairs'] == count, (name, red['objects'][name])
    assert all(red['objects'][name]['upper_strip_pairs'] == count for name, count in expected.items())
    c, r = np.meshgrid(np.arange(gate.COLS), np.arange(gate.ROWS))
    positions = np.column_stack([c.ravel() * .01, r.ravel() * .01, np.zeros(r.size)])
    triangles = []
    for row in range(gate.ROWS - 1):
        for col in range(gate.COLS - 1):
            a = row * gate.COLS + col
            triangles.extend([(a, a + 1, a + gate.COLS + 1), (a, a + gate.COLS + 1, a + gate.COLS)])
    triangles = np.array(triangles, dtype=np.int64)
    clear_body = np.array([[10., 10., -1.], [11., 10., 1.], [10., 11., 1.]])
    body_tri = np.array([[0, 1, 2]], dtype=np.int64)
    surfaces = {'Synthetic remote triangle': (clear_body, body_tri)}
    clear = gate.check_frame(positions, triangles, surfaces)
    assert clear['status'] == 'PASS' and clear['total_contact_pairs'] == 0
    crossing_body = np.array([[.101, .050, -.1], [.101, .065, -.1], [.101, .055, .1]])
    upper = gate.check_frame(positions, triangles, {'Synthetic upper boundary': (crossing_body, body_tri)})
    assert upper['status'] == 'REJECT' and upper['total_upper_strip_pairs'] > 0
    assert 6 in upper['objects']['Synthetic upper boundary']['grid_rows'], 'Must include row5-to6 boundary'
    probes = {}
    def refusal(label, function):
        try:
            function()
        except gate.GateFailure as error:
            probes[label] = str(error)
        else:
            raise AssertionError('Guard accepted ' + label)
    refusal('empty_inventory', lambda: gate.check_frame(positions, triangles, {}))
    refusal('empty_surface', lambda: gate.check_frame(positions, triangles, {'Empty': (np.empty((0, 3)), body_tri)}))
    refusal('partial_expected_inventory', lambda: gate.check_frame(positions, triangles, surfaces,
                                                                  expected_surface_names=['Synthetic remote triangle', 'Missing actual body']))
    refusal('missing_sheet_triangle', lambda: gate.check_frame(positions, triangles[:-1], surfaces))
    refusal('duplicate_grid_cell', lambda: gate.check_frame(positions, np.concatenate([triangles[:-2], triangles[:2]]), surfaces))
    local = positions[gate.R36_PINS].copy()
    transforms = np.tile(np.eye(4), (2, 1, 1))
    transforms[1, 0, 3] = .001
    targets = np.stack([local, local + [.001, 0, 0]])
    binding = gate.audit_binding(positions, gate.R36_PINS, local, transforms, targets, [0, 1])
    assert binding['status'] == 'PASS'
    bound_clear = gate.check_frame(positions, triangles, surfaces, binding_declaration=binding)
    assert bound_clear['status'] == 'PASS'
    changed = targets.copy()
    changed[1, 0, 2] += .002
    refusal('incorrect_native_pin_target', lambda: gate.audit_binding(positions, gate.R36_PINS, local,
                                                                     transforms, changed, [0, 1]))
    moved = positions.copy()
    moved[0, 2] = .002
    refusal('binding_for_different_fitted_pins', lambda: gate.check_frame(moved, triangles, surfaces,
                                                                        binding_declaration=binding))
    return {'status': 'PASS', 'actual_r35': red, 'synthetic_clear': clear,
            'synthetic_upper_boundary_contact': upper, 'binding_guard_positive': binding,
            'refusal_probes': probes, 'elapsed_seconds': time.monotonic() - started,
            'limits': 'Actual R35 rejection reproduced; synthetic passes test guard arithmetic only. No R36 fit, physics, visual quality or actor preservation is certified.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    report = run()
    if args.out:
        assert not args.out.exists(), 'Do not overwrite prior evidence'
        args.out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'actual_r35_status': report['actual_r35']['status'],
                      'actual_r35_contacts': report['actual_r35']['total_contact_pairs'],
                      'actual_r35_upper_contacts': report['actual_r35']['total_upper_strip_pairs'],
                      'refusal_probes': len(report['refusal_probes']), 'elapsed_seconds': report['elapsed_seconds']}, indent=2))


if __name__ == '__main__':
    main()
