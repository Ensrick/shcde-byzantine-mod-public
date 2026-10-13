"""Freeze regression-helper path failure, restore exact historical B reference."""
import hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_natural_guard_r4';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
files=[H/'regression_c.py',O/'regression_c.err',O/'regression_c.log',O/'regression_c_worker.json',O/'progress_c.json'];assert not (H/'FAILED_REGRESSION_C_PATH.json').exists()
(O/'progress_c.failed-regression.json').write_bytes((O/'progress_c.json').read_bytes())
(H/'FAILED_REGRESSION_C_PATH.json').write_text(json.dumps({'state':'FAILED_HELPER_INPUT_REFERENCE','reason':'Global batch rename accidentally renamed the historical R3 B baseline to nonexistent C. Actual R2 native RED ran, current C was not loaded; no scene changed.','files':{p.relative_to(R).as_posix():sha(p) for p in files if p.name!='progress_c.json'},'failed_progress_archive':{'file':(O/'progress_c.failed-regression.json').relative_to(R).as_posix(),'sha256':sha(O/'progress_c.failed-regression.json')}},indent=2)+'\n')
s=(H/'regression_c.py').read_text().replace("previous=R/'art/varangian/review/sword_alert_arm_guard_r3/candidate_c.blend';previous_build=json.loads((previous.parent/'build_receipt_c.json')","previous=R/'art/varangian/review/sword_alert_arm_guard_r3/candidate_b.blend';previous_build=json.loads((previous.parent/'build_receipt_b.json')")
assert 'sword_alert_arm_guard_r3/candidate_c.blend' not in s
(H/'regression_d.py').write_text(s)
s=(H/'proof_c.py').read_text().replace('sword_alert_arm_guard_r3/candidate_c.blend','sword_alert_arm_guard_r3/candidate_b.blend');(H/'proof_c.py').write_text(s)
print('HISTORICAL_BASELINE_PATH_REPAIRED')
