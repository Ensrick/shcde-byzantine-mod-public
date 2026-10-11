"""Freeze v3 after complete native source smoke, retaining both failed audits."""
import hashlib
import json
from pathlib import Path

own = Path(__file__).parent
ext = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/audit_preservation')
root_external = ext.parent
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
prior = {}
for name in ['FITTED_ADDITION_HELPER_FREEZE.json', 'FITTED_ADDITION_HELPER_FREEZE_V2.json']:
    path = own/name
    freeze = json.loads(path.read_text())
    assert all(sha(own/n) == h for n, h in freeze['files'].items()), ('Preserve old helper bytes', name)
    prior[name] = sha(path)
old = freeze
smoke_path = ext/'modifier_source_smoke_v3_complete/receipt.json'
smoke = json.loads(smoke_path.read_text())
assert smoke['status'] == 'PASS COMPLETE SOURCE MODIFIER RNA SMOKE AND FRESH REOPEN'
assert smoke['source_sha256'] == old['source_sha256'] == smoke['source_bytes_after']
assert smoke['native_saves'] == 0 and smoke['native_model_edits'] == 0
assert all(sha(Path(path)) == value for path, value in smoke['helper_hashes'].items())
assert sha(Path(smoke['snapshot_file'])) == smoke['snapshot_sha256']
probes = json.loads((own/'MODIFIER_METADATA_V3_PROBES.json').read_text())
assert probes['status'] == 'PASS 13 FOCUSED PURE RNA CYCLE/NUMERIC PROBES'
assert all(sha(own/n) == h for n, h in probes['files'].items())
files = ['capture_fitted_addition_v3.py', 'fitted_addition_guard.py', 'freeze_fitted_addition_v3.py',
         'radial_profile.py', 'RADIAL_PROFILE.json', 'elbow_guard.py', 'addition_guard.py',
         'modifier_metadata_v3.py', 'test_modifier_metadata_v3.py', 'MODIFIER_METADATA_V3_PROBES.json',
         'smoke_modifier_metadata_v3.py', 'test_fitted_addition_guard.py', 'FITTED_ADDITION_GUARD_PROBES.json']
result = {
    'status': 'FROZEN V3 SERIALIZER READY; COMPLETE NATIVE SOURCE SMOKE PASS; SAVED NATIVE AUDIT_V3 PENDING',
    'files': {n: sha(own/n) for n in files},
    'source_sha256': old['source_sha256'],
    'baseline_receipt_sha256': old['baseline_receipt_sha256'],
    'root_selected_candidate_sha256': old['root_selected_candidate_sha256'],
    'donor_plan_sha256': old['donor_plan_sha256'],
    'preserved_prior_manifest_hashes': prior, 'prior_manifest_files_unchanged': True,
    'fix': 'Exact recurring ancestor (pointer, RNA type) uses stable ancestor path/type reference. Distinct RNA view sharing a pointer retains all its controls once. Explicit mathutils numeric classes support native sequence iteration without requiring an __iter__ attribute. No global memo, no Cloth exclusion; new noncyclic node at depth12 still fails.',
    'pure_probes': '13 focused probes PASS: actual V2 self-cycle RED, V3 GREEN; altered controls/topology/path, deep noncycle, unsupported fields and nonfinite native numeric values reject.',
    'independent_review': 'r31_motion_guard_review read-only V3 review: no blocker/fail-open; no edits/native run.',
    'native_source_smoke': {'receipt': str(smoke_path), 'receipt_sha256': sha(smoke_path),
                            'snapshot': smoke['snapshot_file'], 'snapshot_sha256': smoke['snapshot_sha256'],
                            'object_count': smoke['object_count'], 'modifier_count': smoke['modifier_count'],
                            'rna_types': smoke['rna_types'], 'back_reference_count': smoke['back_reference_count'],
                            'fresh_reopen_snapshot': smoke['modifier_snapshot_fresh_reopen']},
    'native_processes_started': 3, 'native_saves': 0,
    'limits': 'Complete actual R31 source modifier serialization is verified. Reopened candidate metadata and241-phase preservation still require fresh full audit; no model acceptance claim.'}
path = own/'FITTED_ADDITION_HELPER_FREEZE_V3.json'
assert not path.exists(), 'Preserve immutable V3 freeze'
path.write_text(json.dumps(result, indent=2), encoding='utf-8')
(ext/path.name).write_bytes(path.read_bytes())
evidence = []
for name in ['saved_audit_v1', 'saved_audit_v2']:
    evidence.extend([root_external/(name+'.dispatch')/'dispatch.json',
                     root_external/(name+'.dispatch')/'recipe.py',
                     root_external/name/'plan.json', root_external/name/'plan_authority.json'])
assert all(path.is_file() for path in evidence), 'Missing failed audit evidence'
evidence.extend([ext/'modifier_source_smoke_v3.dispatch/dispatch.json',
                 ext/'modifier_source_smoke_v3.dispatch/recipe.py'])
evidence.extend((own/'serializer_v3_pre_alias').iterdir())
evidence.extend([ext/'modifier_source_smoke_v3_typed.dispatch/dispatch.json',
                 ext/'modifier_source_smoke_v3_typed.dispatch/recipe.py'])
evidence.extend((own/'serializer_v3_pre_vector').iterdir())
review = {'status': 'V1 IDPROPERTY AND V2 POINTCACHE CYCLE AUDIT FAILURES PRESERVED; NO NATIVE MODEL CHANGE',
          'reported_v2_failure': 'Lord_Full_Cloak/1/Cloth/point_cache/point_caches/0: PreservationViolation cyclic/deep settings',
          'failed_source_first_before_candidate_comparison': True,
          'pre_freeze_v3_smoke_failure': 'Same native pointer exposed distinct stock PointCache RNA views. Initial same-pointer/different-type rejection preserved; final serializer traverses each typed view completely.',
          'pre_freeze_v3_typed_smoke_failure': 'Cloth.settings.gravity native mathutils Vector supports sequence iteration without an explicit __iter__ attribute. Failed helper and recipe retained; final serializer uses explicit numeric native classes.',
          'failed_evidence_hashes': {str(p): sha(p) for p in evidence},
          'old_helper_sha256': sha(own/'modifier_metadata_v2.py'),
          'correction_helper_sha256': sha(own/'modifier_metadata_v3.py'),
          'regression': 'MODIFIER_METADATA_V3_PROBES.json', 'source_smoke_receipt_sha256': sha(smoke_path),
          'independent_review': 'r31_motion_guard_review', 'native_saves': 0}
path = own/'MODIFIER_METADATA_V3_FAILURE_REVIEW.json'
assert not path.exists()
path.write_text(json.dumps(review, indent=2), encoding='utf-8')
(ext/path.name).write_bytes(path.read_bytes())
print(json.dumps(result, indent=2))
