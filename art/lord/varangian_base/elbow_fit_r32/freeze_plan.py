"""Convert a pre-edit donor prescription to the narrow root audit contract."""
import hashlib
import json
import sys
from pathlib import Path

own = Path(__file__).resolve().parent
repo = own.parents[3]
sys.path.insert(0, str(own / 'audit_preservation'))
import elbow_guard as guard

sha = guard.file_sha
baseline_path = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/baseline_v1')
baseline_sha = 'c1f240bd626f9bcb54376beb595bab3b25640e3723dda451fdacdbbc1a95bda5'
baseline = guard.load_baseline(baseline_path, baseline_sha)
receipt_path = Path(sys.argv[1]).resolve()
receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
donor_path = Path(receipt['plan'])
assert sha(donor_path) == receipt['plan_sha256']
donor = json.loads(donor_path.read_text(encoding='utf-8'))
assert donor['source_sha256'] == guard.SOURCE_SHA
assert sha(receipt['source']) == guard.SOURCE_SHA
assert sha(receipt['candidate']) == receipt['candidate_sha256']
plan = {'source_sha256': guard.SOURCE_SHA,
        'baseline_receipt_sha256': baseline_sha, 'objects': {}}
for name, row in donor['objects'].items():
    assert name in {'Lord_R30_Scale_lower_l', 'Lord_R30_Scale_lower_r'}
    ids = row['vertex_ids']
    raw = baseline['capture']['objects'][name]
    assert row['allowed_fields'] == ['co'] and row['expected_preserve_volume'] is False
    assert row['before_co'] == [raw['state']['co'][i] for i in ids]
    assert row['persistent_source_vertex_ids'] == [raw['source_id_attributes']['R30_original_source_vertex'][i]-1 for i in ids]
    assert len(ids) == len(row['expected_co']) == len(row['persistent_source_vertex_ids'])
    plan['objects'][name] = {'allowed_vertex_ids': ids, 'allowed_fields': ['co'],
        'source_vertex_ids': {str(i): sid for i, sid in zip(ids, row['persistent_source_vertex_ids'])},
        'expected_co': {str(i): co for i, co in zip(ids, row['expected_co'])},
        'expected_weights': {},
        'anatomical_selection_receipt': {'path': str(donor_path), 'sha256': sha(donor_path),
            'basis': 'Pre-edit source-arm anatomical section guides the existing open donor arcs; tapered local profile, not a closed donor tube centroid.'}}
guard.check_plan(plan, guard.digest(plan), baseline)
plan_path = own / 'PLAN.json'
authority_path = own / 'PLAN_AUTHORITY.json'
assert not plan_path.exists() and not authority_path.exists(), 'Never overwrite a frozen selection'
plan_path.write_text(json.dumps(plan, indent=2, allow_nan=False), encoding='utf-8')
deps = dict(baseline['receipt']['dependencies'])
for name in ['elbow_guard.py', 'modifier_metadata.py']:
    p = own / 'audit_preservation' / name
    deps[str(p)] = sha(p)
authority = {'mode': 'ELBOW_SOURCE_LBS_COORDINATE_WEIGHT_FIT',
    'source_sha256': guard.SOURCE_SHA, 'baseline_receipt_sha256': baseline_sha,
    'plan_file_sha256': sha(plan_path), 'plan_digest_sha256': guard.digest(plan),
    'candidate_path': receipt['candidate'], 'candidate_sha256': receipt['candidate_sha256'],
    'capture_recipe_sha256': sha(own / 'audit_preservation/capture_candidate.py'),
    'dependencies': deps}
authority_path.write_text(json.dumps(authority, indent=2, allow_nan=False), encoding='utf-8')
print(json.dumps({'selection': 'SCOPED SAVED AUDIT ONLY; NO FIT/ AUTHOR APPROVAL',
                  'candidate': receipt['candidate'], 'sha256': receipt['candidate_sha256'],
                  'plan_sha256': sha(plan_path), 'authority_sha256': sha(authority_path)}))
