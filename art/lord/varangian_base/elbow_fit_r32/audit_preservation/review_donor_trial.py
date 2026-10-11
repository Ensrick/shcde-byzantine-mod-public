"""Pure readback of the proposed co recipe and existing first-fit lower arrays.

No Blender launch or model save. Does not select root's final PLAN or claim
complete preservation/appearance. All desired co comes from donor's prior plan.
"""
import json
from pathlib import Path
import numpy as np
import elbow_guard as eg

BASE = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32')
PLAN = BASE/'donor_fit/plan_v2/plan.json'
PLAN_SHA = '98c19265618a60f756f8ee93384d4ea6d9ba338244fb8a83a338445c6df8484b'
FIT = BASE/'donor_fit/fit_v1'
CANDIDATE_SHA = '95a619f9b378db12404a1bf42d2514a3f7dbb055fc854973602dac16e1e0b3cc'
RECEIPT_SHA = 'c1f240bd626f9bcb54376beb595bab3b25640e3723dda451fdacdbbc1a95bda5'

baseline = eg.load_baseline(BASE/'baseline_v1', RECEIPT_SHA)
eg.require(eg.file_sha(PLAN) == PLAN_SHA, 'Donor proposal changed')
native_path = FIT/'Lord_R32_Elbow_Profile_Fit.blend'
eg.require(eg.file_sha(native_path) == CANDIDATE_SHA, 'Trial native changed')
raw = json.loads(PLAN.read_text())
eg.require(raw['source_sha256'] == eg.SOURCE_SHA, 'Wrong donor proposal source')
converted = {'source_sha256': eg.SOURCE_SHA, 'baseline_receipt_sha256': RECEIPT_SHA, 'objects': {}}
source_mapping_checks = {}
for name, row in raw['objects'].items():
    eg.require(name in {'Lord_R30_Scale_lower_l', 'Lord_R30_Scale_lower_r'}, 'Unexpected donor scope')
    eg.require(row['allowed_fields'] == ['co'], 'Only proposed co changes are reviewed')
    obj = baseline['capture']['objects'][name]
    ids = row['vertex_ids']
    eg.require(len(ids) == len(row['persistent_source_vertex_ids']) == len(row['before_co']) == len(row['expected_co']),
               (name, 'Incomplete recipe arrays'))
    eg.require(row['before_co'] == [obj['state']['co'][i] for i in ids], (name, 'Donor before co differs from source'))
    converted['objects'][name] = {
        'allowed_vertex_ids': ids, 'allowed_fields': ['co'],
        'source_vertex_ids': {str(i): source_id for i, source_id in zip(ids, row['persistent_source_vertex_ids'])},
        'anatomical_selection_receipt': {'path': str(PLAN), 'sha256': PLAN_SHA, 'status': 'PROPOSED; ROOT SELECTION REQUIRED'},
        'expected_co': {str(i): co for i, co in zip(ids, row['expected_co'])}, 'expected_weights': {}}
    source_mapping_checks[name] = {'ids': len(ids), 'source_before_co': 'EXACT', 'persistent_source_ids': 'EXACT'}
eg.check_plan(converted, eg.digest(converted), baseline)

report = {'status': 'PASS LIMITED EXISTING LOWER-ARRAY/PROPOSED-PLAN READBACK',
          'source_sha256': eg.SOURCE_SHA, 'baseline_receipt_sha256': RECEIPT_SHA,
          'donor_plan': str(PLAN), 'donor_plan_sha256': PLAN_SHA,
          'candidate': str(native_path), 'candidate_sha256': CANDIDATE_SHA,
          'native_lower_npz_sha256': eg.file_sha(FIT/'native_lower_world.npz'),
          'source_mapping_checks': source_mapping_checks, 'native_lower_complements': {},
          'limits': 'Existing donor arrays only; no fresh candidate open, complete global native preservation, seam/appearance verdict, root selected PLAN, or author acceptance.'}
with np.load(FIT/'native_lower_world.npz') as candidate, np.load(BASE/'baseline_v1/motion.npz') as source:
    eg.require(np.array_equal(candidate['frames'], source['frames']) and len(candidate['frames']) == 241,
               'Partial/mismatched lower native phases')
    for name, row in converted['objects'].items():
        obj = baseline['capture']['objects'][name]
        before, after = source['world_' + str(obj['index'])], candidate[name]
        eg.require(before.shape == after.shape and np.isfinite(after).all(), (name, 'Invalid lower native array'))
        held = sorted(set(range(before.shape[1]))-set(row['allowed_vertex_ids']))
        distance = np.linalg.norm(after[:, held]-before[:, held], axis=2)
        error = float(distance.max())
        eg.require(error <= 1e-6, (name, error, 'Unchanged lower IDs drifted'))
        report['native_lower_complements'][name] = {'protected_vertices': len(held), 'phases': 241, 'max_error_m': error}
    for key in ['chain_bone_heads', 'chain_bone_tails']:
        error = float(np.abs(candidate[key]-source[key]).max())
        eg.require(error <= 1e-6, (key, error, 'Source arm chain drifted'))
        report[key] = {'max_abs_error': error}
own = Path(__file__).parent
out = BASE/'audit_preservation'
for folder in [own, out]:
    (folder/'LOWER_TRIAL_READBACK.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    (folder/'PROPOSED_GEOMETRY_PLAN.json').write_text(json.dumps(converted, indent=2), encoding='utf-8')
print(json.dumps(report, indent=2))
