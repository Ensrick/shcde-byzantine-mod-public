"""Focused pure bilinear grid/remapped-anchor probes; no native evaluation."""
import json
from pathlib import Path
import time
import numpy as np
import contact_gate_bilinear as gate

OWN = Path(__file__).parent
EXTERNAL = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36')
INPUT = EXTERNAL/'input_bilinear_v1'
INPUT_SHA = '07f65358650d365c91b73161e111fa4d855a00bcc0d4d1a43ee186e33682f864'
started = time.monotonic()
assert gate.sha(INPUT/'input.npz') == INPUT_SHA
with np.load(INPUT/'input.npz', allow_pickle=False) as data:
    positions = data['positions'].copy()
    triangles = data['triangles'].copy()
    pins = data['pins'].copy()
reference = gate.reference_binding()
assert np.array_equal(pins, gate.R36_PINS)
assert np.array_equal(positions[pins], reference['positions'][reference['pins']])
binding = gate.audit_binding(positions, pins, reference['bound'], reference['transforms'], reference['targets'], np.arange(121))
assert binding['status'] == 'PASS' and binding['pin_id_mapping'] == gate.PIN_REMAP
remote = {'Synthetic remote body': (np.array([[10., 10., -1.], [11., 10., 1.], [10., 11., 1.]]),
                                      np.array([[0, 1, 2]], dtype=np.int64))}
positive = gate.check_frame(positions, triangles, remote, pins=pins,
                            source_positions=reference['positions'], source_pins=reference['pins'],
                            binding_declaration=binding)
assert positive['status'] == 'PASS'
assert positive['pin_binding']['pin_location_changed'] is False
assert positive['upper_strip_triangles'] == 5328
probes = []
def refusal(name, call):
    try:
        call()
    except gate.GateFailure as error:
        probes.append({'name': name, 'status': 'PASS EXPECTED REFUSAL', 'reason': str(error)})
    else:
        raise AssertionError('Guard accepted ' + name)

refusal('old_source_pin_IDs_used_as_new_bilinear_pins', lambda: gate.check_frame(
    positions, triangles, remote, pins=reference['pins']))
wrong = pins.copy(); wrong[1] = 1
refusal('wrong_single_new_remap', lambda: gate.audit_binding(
    positions, wrong, reference['bound'], reference['transforms'], reference['targets'], np.arange(121)))
refusal('new_pin_IDs_used_to_index_old_reference_grid', lambda: gate.check_frame(
    positions, triangles, remote, pins=pins,
    source_positions=reference['positions'], source_pins=pins))
refusal('missing_source_pins_in_anchor_comparison', lambda: gate.check_frame(
    positions, triangles, remote, pins=pins, source_positions=reference['positions']))
moved = positions.copy(); moved[int(pins[1]), 2] += .001
refusal('moved_original_anchor', lambda: gate.audit_binding(
    moved, pins, reference['bound'], reference['transforms'], reference['targets'], np.arange(121)))
refusal('incomplete_bilinear_sheet', lambda: gate.check_frame(positions, triangles[:-1], remote, pins=pins))
duplicate = triangles.copy(); duplicate[-2:] = triangles[:2]
refusal('duplicate_cell_and_missing_cell', lambda: gate.check_frame(positions, duplicate, remote, pins=pins))
refusal('old_dense18_vertex_grid', lambda: gate.check_frame(positions[:1554], triangles, remote, pins=pins))
bad_targets = reference['targets'].copy(); bad_targets[60, 0, 2] += .001
refusal('altered_original121_pin_target', lambda: gate.audit_binding(
    positions, pins, reference['bound'], reference['transforms'], bad_targets, np.arange(121)))
refusal('incomplete121_target_sequence', lambda: gate.audit_binding(
    positions, pins, reference['bound'], reference['transforms'][:-1], reference['targets'][:-1], np.arange(120)))
refusal('wrong_expected_body_inventory', lambda: gate.check_frame(
    positions, triangles, remote, pins=pins, expected_surface_names=gate.EXPECTED_SURFACE_NAMES))
stale = dict(binding); stale['pin_id_mapping'] = [[int(v), int(v)] for v in reference['pins']]
refusal('old_binding_declared_without_explicit_remap', lambda: gate.check_frame(
    positions, triangles, remote, pins=pins, binding_declaration=stale))

# Contact at the row36-to37 boundary remains included; no pin/neck exemption.
c, r = np.meshgrid(np.arange(gate.COLS), np.arange(gate.ROWS))
flat = np.column_stack([c.ravel()*.01, r.ravel()*.01, np.zeros(r.size)])
boundary = {'Synthetic upper boundary': (np.array([[.101, .3601, -.1], [.101, .3699, -.1], [.101, .365, .1]]),
                                         np.array([[0, 1, 2]], dtype=np.int64))}
contact = gate.check_frame(flat, triangles, boundary, pins=pins)
assert contact['status'] == 'REJECT' and contact['total_upper_strip_pairs'] > 0
assert 37 in contact['objects']['Synthetic upper boundary']['grid_rows']

# Actual full34 input gate, including fixed inventory and source anchor math.
actual = gate.check_input(INPUT/'input.npz', INPUT/'inventory.json')
assert actual['status'] == 'PASS', ('Actual input contact gate rejected', actual['total_contact_pairs'])
assert actual['surface_count'] == 34 and actual['cloth_vertices'] == 4380 and actual['cloth_triangles'] == 8496
assert actual['pin_binding']['reference_pin_ids'] == reference['pins'].tolist()
assert actual['pin_binding']['pin_id_mapping'] == gate.PIN_REMAP
report = {'status': 'PASS 12 NARROW NEGATIVE GUARDS AND ACTUAL34 INPUT',
          'grid': [60, 73], 'upper_intervals': 36, 'lower_intervals': 23,
          'pin_ids': pins.tolist(), 'reference_pin_ids': reference['pins'].tolist(),
          'pin_id_mapping': gate.PIN_REMAP, 'source_sha256': gate.SOURCE_SHA,
          'input_sha256': INPUT_SHA, 'reference_binding_sha256': gate.REFERENCE_BINDING_SHA,
          'positive_binding': binding, 'negative_probes': probes,
          'upper_boundary_contact': {'status': contact['status'], 'upper_pairs': contact['total_upper_strip_pairs'],
                                     'grid_rows': contact['objects']['Synthetic upper boundary']['grid_rows']},
          'actual_input': {'status': actual['status'], 'surface_count': actual['surface_count'],
                           'cloth_vertices': actual['cloth_vertices'], 'cloth_triangles': actual['cloth_triangles'],
                           'upper_strip_triangles': actual['upper_strip_triangles'],
                           'total_contact_pairs': actual['total_contact_pairs'],
                           'positions_sha256': actual['positions_sha256']},
          'files': {name: gate.sha(OWN/name) for name in ['contact_gate_bilinear.py', 'audit_focused_bilinear.py', 'test_contact_gate_bilinear.py']},
          'elapsed_seconds': time.monotonic()-started, 'native_runs': 0, 'native_saves': 0,
          'limits': 'Actual initial input only. Native cloth, saved replay/shell contacts, loop continuity, broad static preservation and author acceptance remain pending.'}
external = EXTERNAL/'attachment_review/bilinear_guard_v1'
external.mkdir(parents=True, exist_ok=False)
for name, value in [('BILINEAR_GUARD_PROBES.json', report), ('BILINEAR_ACTUAL_INPUT_GATE.json', actual)]:
    path = OWN/name
    assert not path.exists()
    path.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    (external/name).write_bytes(path.read_bytes())
print(json.dumps({'status': report['status'], 'negative_probes': len(probes),
                  'actual_contacts': actual['total_contact_pairs'], 'elapsed_seconds': report['elapsed_seconds']}, indent=2))
