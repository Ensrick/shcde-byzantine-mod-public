"""Freeze new FIXED audit only; native/candidate audit remains pending."""
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
import fixed_triangle_connectivity as fixed

OWN = Path(__file__).parent
EXTERNAL = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36')
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
prior = json.loads((OWN/'BILINEAR_HELPER_FREEZE.json').read_text())
assert all(sha(OWN/name) == value for name, value in prior['files'].items())
connectivity = json.loads((OWN/'FIXED_CONNECTIVITY_HELPER_FREEZE.json').read_text())
assert all(sha(OWN/name) == value for name, value in connectivity['files'].items())
input_path = EXTERNAL/'input_bilinear_fixed_v1/input.npz'
assert sha(input_path) == connectivity['actual_input_sha256']
with np.load(input_path, allow_pickle=False) as data:
    triangle_evidence = fixed.require_fixed_connectivity(data['triangles'], data['faces'], 'frozen fixed input')
    expected_native_sha = hashlib.sha256(fixed.canonical_oriented_triangles(data['triangles']).tobytes()).hexdigest()
# Actual imported new audit hashing API equals producer's declared raw-byte
# codec; importing this pure module invokes no Blender call or source capture.
sys.path.insert(0, str(OWN))
import audit_focused_bilinear_fixed as audit
with np.load(input_path, allow_pickle=False) as data:
    assert audit.native_connectivity_sha256(data['triangles']) == expected_native_sha
assert audit.FIXED_CONNECTIVITY_SHA == sha(OWN/'fixed_triangle_connectivity.py')
assert audit.DENSE_GATE_SHA == sha(OWN/'contact_gate_bilinear.py')
report = {'status': 'FROZEN FIXED BILINEAR AUDIT READY; NATIVE/SAVED AUDIT PENDING',
          'files': {name: sha(OWN/name) for name in ['audit_focused_bilinear_fixed.py',
              'fixed_triangle_connectivity.py', 'FIXED_CONNECTIVITY_HELPER_FREEZE.json',
              'prepare_fixed_audit.py', 'freeze_fixed_audit.py']},
          'preserved_bilinear_freeze_sha256': sha(OWN/'BILINEAR_HELPER_FREEZE.json'),
          'preserved_old_helpers_exact': True,
          'source_sha256': prior['source_sha256'], 'input_sha256': sha(input_path),
          'input_oriented_connectivity': triangle_evidence,
          'native_raw_byte_oriented_connectivity_sha256': expected_native_sha,
          'native_digest_codec': 'sha256 contiguous cyclic-min-rotated and lexsorted Nx3 int64 bytes; winding retained; no dtype/shape prefix',
          'required_native_npz_fields': {'triangles': 'Actual first evaluated native connectivity',
              'triangle_connectivity_sha256': 'Unicode SHA strings for every actual recorded native sample',
              'triangle_frames': 'arange(native_steps)'},
          'required_source_setup_field': "triangulate_modifier=modifier_metadata_v3.rna(native_fixed,'R36/Triangulate') recorded before solve",
          'modifier_policy': 'Exactly TRIANGULATE(name R36 fixed native fabric diagonals,quad FIXED,ngon CLIP,keep_custom_normalsFalse,min_vertices4) followed by unchanged source2mmSolidify; all source-before-solve writable Triangulate RNA exact',
          'saved_replay_connectivity': 'Mandatory prescribed oriented0-to2 connectivity at all121 integer+120 half phases',
          'actual_shell_connectivity': 'Both triangulated sheet layers fixed with opposing winding at all121 phases; all16992 sheet+524 rim triangles checked against every34 targets',
          'native_runs': 0, 'native_saves': 0,
          'limits': 'Input orientation/probe and static recipe checks only. Actual native241 replay/shell audit not run; full broad static preservation OPEN; no loop closure/naturalness/author acceptance claim.'}
target = OWN/'BILINEAR_FIXED_AUDIT_FREEZE.json'
assert not target.exists()
target.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
external = EXTERNAL/'attachment_review/fixed_connectivity_v1'
assert not (external/target.name).exists()
(external/target.name).write_bytes(target.read_bytes())
print(json.dumps({'status': report['status'], 'audit_sha256': sha(OWN/'audit_focused_bilinear_fixed.py'),
                  'freeze_sha256': sha(target), 'native_raw_connectivity_sha256': expected_native_sha}, indent=2))
