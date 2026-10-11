"""Freeze owned v2 helper evidence; never writes root model/plan authorities."""
import hashlib
import json
from pathlib import Path
own = Path(__file__).parent
ext = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/audit_preservation')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
old = json.loads((own/'FITTED_ADDITION_HELPER_FREEZE.json').read_text())
assert all(sha(own/n) == h for n, h in old['files'].items()), 'Preserve all old helper bytes'
files = ['capture_fitted_addition_v2.py', 'fitted_addition_guard.py', 'freeze_fitted_addition_v2.py',
         'radial_profile.py', 'RADIAL_PROFILE.json', 'elbow_guard.py', 'addition_guard.py',
         'modifier_metadata_v2.py', 'test_modifier_metadata_v2.py', 'MODIFIER_METADATA_V2_PROBES.json',
         'test_fitted_addition_guard.py', 'FITTED_ADDITION_GUARD_PROBES.json']
result = {
    'status': 'FROZEN V2 SERIALIZER FIX READY; SAVED NATIVE AUDIT_V2 PENDING',
    'files': {n: sha(own/n) for n in files},
    'source_sha256': old['source_sha256'],
    'baseline_receipt_sha256': old['baseline_receipt_sha256'],
    'root_selected_candidate_sha256': old['root_selected_candidate_sha256'],
    'donor_plan_sha256': old['donor_plan_sha256'],
    'preserved_v1_manifest_sha256': sha(own/'FITTED_ADDITION_HELPER_FREEZE.json'),
    'v1_manifest_files_unchanged': True,
    'fix': 'Only the exact Blender4.4 unsupported-IDProperties keys() TypeError receives an explicit capability marker. All writable RNA/containers remain; other unsupported values fail closed.',
    'pure_probes': '7 focused probes PASS: actual old serializer RED, v2 GREEN. Prior geometry 27 probes remain valid; all617 prescribed coordinates exact.',
    'independent_review': 'r31_motion_guard_review read-only review: no blocker/fail-open; no edits/native run.',
    'native_processes_started': 0, 'native_saves': 0,
    'limits': 'Pure RNA stub reproduces reported C-API boundary only. Full native source/candidate metadata and241-phase preservation still required; no model acceptance claim.'}
path = own/'FITTED_ADDITION_HELPER_FREEZE_V2.json'
assert not path.exists(), 'Preserve immutable v2 freeze'
path.write_text(json.dumps(result, indent=2), encoding='utf-8')
(ext/path.name).write_bytes(path.read_bytes())
failed = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32')
evidence = [failed/'saved_audit_v1.dispatch/dispatch.json', failed/'saved_audit_v1.dispatch/recipe.py',
            failed/'saved_audit_v1/plan.json', failed/'saved_audit_v1/plan_authority.json']
review = {'status': 'AUDIT_V1 SERIALIZER FAILURE PRESERVED; NO NATIVE MODEL CHANGE',
          'reported_failure': "modifier_metadata.rna line72 value.keys(): TypeError bpy_struct.keys(): this type doesn't support IDProperties",
          'failed_source_first_before_candidate_comparison': True,
          'failed_evidence_hashes': {str(p): sha(p) for p in evidence},
          'old_helper_sha256': sha(own/'modifier_metadata.py'),
          'correction_helper_sha256': sha(own/'modifier_metadata_v2.py'),
          'coverage': 'Recognized API refusal explicitly distinguishes unsupported from supported-empty custom properties; all writable fields/settings still serialized.',
          'regression': 'MODIFIER_METADATA_V2_PROBES.json', 'independent_review': 'r31_motion_guard_review',
          'native_saves': 0}
path = own/'MODIFIER_METADATA_V2_FAILURE_REVIEW.json'
assert not path.exists()
path.write_text(json.dumps(review, indent=2), encoding='utf-8')
(ext/path.name).write_bytes(path.read_bytes())
print(json.dumps(result, indent=2))
