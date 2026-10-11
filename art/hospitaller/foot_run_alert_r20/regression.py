"""Retain the saved sprint A failures as negatives for the selected new body."""
import argparse
import hashlib
import json
from pathlib import Path

def read(p):
    return json.loads(p.read_text())

def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

p=argparse.ArgumentParser()
p.add_argument('--baseline',type=Path,required=True)
p.add_argument('--candidate',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
old,new=read(a.baseline),read(a.candidate)
metrics=lambda r:dict(body_equipment_clear=r['body_equipment_clear'],
    minimum_blade_z=min(x['blade_min_z'] for x in r['geometry_samples']),
    minimum_sole_z=r['minimum_sole_z'],maximum_half_frame_degrees=r['maximum_half_frame_degrees'])
before,after=metrics(old),metrics(new)
assert not before['body_equipment_clear'] and before['minimum_blade_z']<-.5 and before['minimum_sole_z']<-.09 and before['maximum_half_frame_degrees']>80
assert after['body_equipment_clear'] and after['minimum_blade_z']>0 and after['minimum_sole_z']>-.003 and after['maximum_half_frame_degrees']<15
assert new['source_assets_preserved'] and new['native_limits_preserved']
a.out.write_text(json.dumps(dict(candidate_sha256=new['candidate_sha256'],
    baseline_report_sha256=sha(a.baseline),candidate_report_sha256=sha(a.candidate),
    baseline_expected_failure=True,candidate_sampled_regression_pass=True,
    baseline=before,candidate=after,
    limitations='Saved body/grip/gear/ground/continuity only. Not cloth quality, clinical anatomy, all loadouts, runtime travel or author approval.'),indent=2)+'\n')
print('SPRINT NEGATIVE BASELINE RETAINED; SELECTED BODY REGRESSION PASS',after)
