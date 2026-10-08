"""Exact normal-standing entry comparison, including an injected wrong drape."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

p = argparse.ArgumentParser()
p.add_argument('--standing',type=Path,required=True)
p.add_argument('--baseline',type=Path,required=True)
p.add_argument('--candidate',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--cape-only',action='store_true')
a = p.parse_args()
assert not a.out.exists()
standing, baseline, candidate = [dict(np.load(path)) for path in (a.standing,a.baseline,a.candidate)]
transform = baseline['frame::Spine2'] @ np.linalg.inv(standing['frame::Spine2'])
roles = {'back cape':'R31 frozen material back cape','shoulder mantle':'R29 guided frozen shoulder mantle'}
rows = {}
for role,baseline_name in roles.items():
    if a.cape_only and role == 'shoulder mantle':
        error = np.linalg.norm(candidate[role+'::display'][0]-baseline[baseline_name],axis=1).max()
        assert error < 1e-5
        rows[role] = dict(state='UNCHANGED rejected-source mantle, not standing restoration',playback_error_m=float(error))
        continue
    source = standing['Hospitaller '+role+' | baked display']
    source = source @ transform[:3,:3].T + transform[:3,3]
    n = len(source)//2
    expected = (source[:n]+source[n:])/2
    old = baseline[baseline_name]
    old_mid = (old[:n]+old[n:])/2
    new = candidate[role+'::display'][0]
    new_mid = (new[:n]+new[n:])/2
    def metric(co):
        error = np.linalg.norm(co-expected,axis=1)
        return dict(maximum_midpoint_error_m=float(error.max()),rms_point_error_m=float(np.sqrt(np.mean(error**2))),
                    hem_z_min=float(co[:,2].min()),passed=bool(error.max()<1e-5))
    old_result,new_result = metric(old_mid),metric(new_mid)
    corrupt = new_mid.copy()
    corrupt[-41:,2] += .05
    injected = metric(corrupt)
    assert not old_result['passed'] and new_result['passed'] and not injected['passed']
    rows[role] = dict(baseline=old_result,candidate=new_result,injected_raised_hem=injected)
a.out.write_text(json.dumps(dict(state='RED/GREEN/RED',tolerance_m=1e-5,results=rows,
    inputs={path.name:hashlib.sha256(path.read_bytes()).hexdigest() for path in (a.standing,a.baseline,a.candidate)},
    limitations=['Exact supplied starting shape only, not complete native drape or continuous contact clearance',
                 'Midpoints preserve the original mounting shell thickness separately']),indent=2)+'\n')
print(json.dumps(rows))
