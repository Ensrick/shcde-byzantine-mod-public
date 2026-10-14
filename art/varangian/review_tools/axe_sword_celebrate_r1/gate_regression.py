import json,hashlib
from pathlib import Path
from review_gate import require_ready
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/axe_sword_celebrate_r1';p=O/'failures/initial_idle_mount/native_checks.json';old=json.loads(p.read_text());red=False
try:require_ready(old,old['candidate_sha256'])
except ValueError as e:red=True;reason=str(e)
assert red
x={'failed_candidate_sha256':old['candidate_sha256'],'actual_original_failed_report_sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),'old_grip_failure_refused':red,'old_refusal_reason':reason,'scope':'Same actual require_ready function called by corrected native checker and renderer, using preserved failed production report. No geometry mocks.'}
if (O/'native_checks.json').exists():
 current=json.loads((O/'native_checks.json').read_text());assert require_ready(current,current['candidate_sha256']);x['corrected_report_passed']=True;x['candidate_sha256']=current['candidate_sha256'];refused=False
 try:require_ready(current,'different-candidate')
 except ValueError:refused=True
 assert refused;x['stale_candidate_refused']=True
(O/'render_gate_regression.json').write_text(json.dumps(x,indent=2));print('RENDER_GATE_REGRESSION',x)
