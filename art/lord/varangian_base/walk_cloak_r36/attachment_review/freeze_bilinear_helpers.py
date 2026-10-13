"""Freeze only new bilinear gate/audit evidence; never writes native/input files."""
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).parent
EXTERNAL = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36')
REPO = OWN.parents[4]
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
gate_path = OWN/'contact_gate_bilinear.py'
audit_path = OWN/'audit_focused_bilinear.py'
gate_sha = sha(gate_path)
assert "DENSE_GATE_SHA = '"+gate_sha+"'" in audit_path.read_text()
assert '1554' not in audit_path.read_text() and '3108' not in audit_path.read_text() and '6212' not in audit_path.read_text()
assert 'v // cg.COLS' in audit_path.read_text() and 'v % cg.COLS' in audit_path.read_text()
assert '17516' in audit_path.read_text() and '8760' in audit_path.read_text()
probes = json.loads((OWN/'BILINEAR_GUARD_PROBES.json').read_text())
assert probes['status'] == 'PASS 12 NARROW NEGATIVE GUARDS AND ACTUAL34 INPUT'
assert len(probes['negative_probes']) == 12
assert all(sha(OWN/name) == value for name, value in probes['files'].items())
actual = json.loads((OWN/'BILINEAR_ACTUAL_INPUT_GATE.json').read_text())
assert actual['status'] == 'PASS' and actual['surface_count'] == 34 and actual['total_contact_pairs'] == 0
assert actual['cloth_vertices'] == 4380 and actual['cloth_triangles'] == 8496 and actual['upper_strip_triangles'] == 5328
assert actual['pin_binding']['pin_id_mapping'] == [[0, 0], [1, 2], [17, 34], [18, 36], [19, 38], [20, 40], [35, 70], [36, 72]]
assert sha(EXTERNAL/'input_bilinear_v1/input.npz') == probes['input_sha256'] == actual['input_sha256']
assert sha(EXTERNAL/'input_bilinear_v1/inventory.json') == actual['inventory_sha256']
preserved = {name: sha(OWN/name) for name in ['contact_gate.py', 'contact_gate_dense.py',
                'contact_gate_dense18.py', 'audit_focused.py', 'audit_focused_dense18.py']}
assert preserved['contact_gate_dense18.py'] == '161158c9eb64a429fabb19f24431c47231e821004e1c7bed55c78de9abec2918'
files = ['contact_gate_bilinear.py', 'audit_focused_bilinear.py', 'test_contact_gate_bilinear.py',
         'BILINEAR_GUARD_PROBES.json', 'BILINEAR_ACTUAL_INPUT_GATE.json',
         'BILINEAR_CLAIM.json', 'prepare_bilinear_helpers.py', 'freeze_bilinear_helpers.py']
dependencies = [REPO/'art/lord/varangian_base/elbow_fit_r32/audit_join/triangle_contact.py',
                EXTERNAL/'native_v1/pin_binding.npz', EXTERNAL/'native_v1/source_actor_phases.json',
                EXTERNAL/'attachment_review/saved_v2/source_state.json',
                REPO/'art/lord/varangian_base/boot_gold_r34/SAVED_MOTION.json', REPO/'art/tools/gear_kit.py']
dependencies.extend(REPO/'art/lord/varangian_base/walk_cloak_r35/audit_review'/name
                    for name in ['guard.py', 'native_capture.py', 'replay_v2.py'])
manifest = {'status': 'FROZEN BILINEAR60x73 GATE/AUDIT READY; ACTUAL34 INPUT PASS; SAVED NATIVE AUDIT PENDING',
            'files': {name: sha(OWN/name) for name in files}, 'preserved_old_helpers': preserved,
            'dependencies': {str(path): sha(path) for path in dependencies},
            'source_sha256': actual['source_sha256'], 'input_sha256': actual['input_sha256'],
            'inventory_sha256': actual['inventory_sha256'], 'grid': [60, 73],
            'upper_intervals': 36, 'lower_intervals': 23, 'vertices': 4380, 'quads': 4248,
            'triangles': 8496, 'upper_strip_and_boundary_triangles': 5328,
            'actual2mm_shell_vertices': 8760, 'actual2mm_shell_triangles': 17516,
            'original_reference_pin_ids': [0, 1, 17, 18, 19, 20, 35, 36],
            'bilinear_pin_ids': [0, 2, 34, 36, 38, 40, 70, 72],
            'pin_policy': 'Exact source anchor positions indexed by reference pins; exact source bone-local coordinates,121 transforms and121 targets; only declared new indices differ',
            'inventory_policy': 'Exactly all34 frozen equipped source names; no neck/clasp/pin-adjacent contact exemption',
            'regression': '12 negative guards PASS; row36-to37 actual synthetic crossing remains RED; current initial input0pairs/34 surfaces',
            'native_runs': 0, 'native_saves': 0, 'old_helper_edits': 0,
            'limits': 'Focused saved audit preserves old source authority and original121 actor phases; full static preservation remains OPEN. Initial contact/guard passes do not establish native motion, continuous collision, seamless wrap, natural drape or author acceptance.'}
target = OWN/'BILINEAR_HELPER_FREEZE.json'
assert not target.exists(), 'Preserve immutable helper freeze'
target.write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
folder = EXTERNAL/'attachment_review/bilinear_guard_v1'
assert not (folder/target.name).exists()
(folder/target.name).write_bytes(target.read_bytes())
print(json.dumps({'status': manifest['status'], 'gate_sha256': gate_sha,
                  'audit_sha256': sha(audit_path), 'freeze_sha256': sha(target),
                  'actual_input_gate_sha256': sha(OWN/'BILINEAR_ACTUAL_INPUT_GATE.json')}, indent=2))
