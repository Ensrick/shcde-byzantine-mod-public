"""Fork only new bilinear helpers; never changes frozen dense18 files."""
import hashlib
from pathlib import Path

own = Path(__file__).parent
text = (own/'contact_gate_dense18.py').read_text()
text = text.replace('42x37', '60x73').replace('rows0..18', 'rows0..36')
text = text.replace('row18-to19', 'row36-to37').replace('1554-vertex', '4380-vertex')
text = text.replace('ROWS, COLS = 42, 37', 'ROWS, COLS = 60, 73')
text = text.replace('UPPER_INTERVALS = 18', 'UPPER_INTERVALS = 36')
text = text.replace("R36_PINS = np.array([0, 1, 17, 18, 19, 20, 35, 36], dtype=np.int64)",
'''REFERENCE_PINS = np.array([0, 1, 17, 18, 19, 20, 35, 36], dtype=np.int64)
R36_PINS = np.array([0, 2, 34, 36, 38, 40, 70, 72], dtype=np.int64)
PIN_REMAP = np.column_stack([REFERENCE_PINS, R36_PINS]).tolist()''')
old = '''    if source_positions is not None:
        source_positions = np.asarray(source_positions)
        require(source_positions.ndim == 2 and source_positions.shape[1] == 3 and len(source_positions) > int(pins.max()) and np.isfinite(source_positions).all(),
                'Invalid source pin comparison')
        pin_record['pin_location_changed'] = not np.array_equal(positions[pins], source_positions[pins])
        pin_record['maximum_pin_relocation_m'] = float(np.linalg.norm(positions[pins] - source_positions[pins], axis=1).max())
    if source_pins is not None:
        pin_record['pin_selection_changed'] = not np.array_equal(pins, np.asarray(source_pins))
'''
new = '''    if source_positions is not None or source_pins is not None:
        require(source_positions is not None and source_pins is not None,
                'Source anchor comparison needs original positions and original pin IDs')
        source_positions, source_pins = np.asarray(source_positions), np.asarray(source_pins)
        require(source_pins.ndim == 1 and np.issubdtype(source_pins.dtype, np.integer)
                and np.array_equal(source_pins, REFERENCE_PINS), 'Wrong original source pin IDs for bilinear remap')
        require(source_positions.ndim == 2 and source_positions.shape[1] == 3
                and len(source_positions) > int(source_pins.max()) and np.isfinite(source_positions).all(),
                'Invalid source pin comparison')
        original_anchors = source_positions[source_pins]
        require(np.array_equal(positions[pins], original_anchors), 'Original eight attachment anchors were relocated')
        pin_record.update(reference_pin_ids=source_pins.tolist(), pin_id_mapping=PIN_REMAP,
                          pin_index_remapped=True, pin_selection_changed=False,
                          pin_location_changed=False,
                          maximum_pin_relocation_m=float(np.linalg.norm(positions[pins]-original_anchors, axis=1).max()))
'''
assert old in text
text = text.replace(old, new)
text = text.replace("and binding_declaration.get('native_samples_checked') == 121,",
                    "and binding_declaration.get('native_samples_checked') == 121\n                and binding_declaration.get('reference_pin_ids') == REFERENCE_PINS.tolist()\n                and binding_declaration.get('pin_id_mapping') == PIN_REMAP,")
old = "    require(np.array_equal(pins, reference['pins']) and np.array_equal(initial[pins], reference['positions'][pins]), 'Original eight attachment anchors were relocated')"
new = """    reference_pins = np.asarray(reference['pins'])
    require(np.array_equal(reference_pins, REFERENCE_PINS), 'Frozen reference pin IDs changed')
    require(np.array_equal(initial[pins], reference['positions'][reference_pins]), 'Original eight attachment anchors were relocated')"""
assert old in text
text = text.replace(old, new)
text = text.replace("    require(np.array_equal(local, reference['bound']), 'Original bone-local attachment coordinates changed')",
                    "    require(np.array_equal(local, reference['bound']), 'Original bone-local attachment coordinates changed')\n    require(np.array_equal(targets, reference['targets']), 'Original121 attachment target coordinates changed')")
text = text.replace("'source_sha256': source_sha256, 'bone': bone, 'pin_ids': pins.tolist(),",
                    "'source_sha256': source_sha256, 'bone': bone, 'pin_ids': pins.tolist(),\n            'reference_pin_ids': reference_pins.tolist(), 'pin_id_mapping': PIN_REMAP,\n            'original121_targets': 'EXACT',")
text = text.replace('Exact complete dense input contact', 'Exact complete bilinear input contact')
target = own/'contact_gate_bilinear.py'
assert not target.exists(), 'Preserve existing recipe versions'
target.write_text(text, encoding='utf-8')
gate_sha = hashlib.sha256(target.read_bytes()).hexdigest()

text = (own/'audit_focused_dense18.py').read_text()
text = text.replace('dense18 R36', 'bilinear60x73 R36')
text = text.replace('contact_gate_dense18', 'contact_gate_bilinear')
text = text.replace("DENSE_GATE_SHA = '161158c9eb64a429fabb19f24431c47231e821004e1c7bed55c78de9abec2918'",
                    "DENSE_GATE_SHA = '" + gate_sha + "'")
text = text.replace('1554', '4380').replace('3108', '8760').replace('6212', '17516')
text = text.replace('source_rows\': sorted({v // 37', "source_rows': sorted({v // cg.COLS")
text = text.replace('source_columns\': sorted({v % 37', "source_columns': sorted({v % cg.COLS")
text = text.replace('Saved dense UV', 'Saved bilinear UV').replace('Actual dense2mm shell', 'Actual bilinear2mm shell')
target = own/'audit_focused_bilinear.py'
assert not target.exists()
target.write_text(text, encoding='utf-8')
print('contact_gate_bilinear.py', gate_sha)
print('audit_focused_bilinear.py', hashlib.sha256(target.read_bytes()).hexdigest())
