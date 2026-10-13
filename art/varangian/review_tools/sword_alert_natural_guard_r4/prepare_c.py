"""Continue saved C through actual regression, complete checks and native phases."""
import json,sys,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_natural_guard_r4'
assert json.loads((O/'build_i_worker.json').read_text())['state']=='COMPLETE'
b=json.loads((O/'build_receipt_c.json').read_text());p=O/'progress_c.json';assert not p.exists();x={'candidate_sha256':b['candidate_sha256'],'state':'PREPARING_NATIVE_CHECKS','author_review':'PENDING','stages':{'build_i':'COMPLETE'}};p.write_text(json.dumps(x,indent=2))
for n in ['regression_c','check_c','proof_c']:
 x['active_stage']=n;p.write_text(json.dumps(x,indent=2));z=subprocess.run([sys.executable,'-X','utf8',str(H/'run_stage.py'),n],cwd=R);x['stages'][n]='COMPLETE' if z.returncode==0 else 'FAILED';p.write_text(json.dumps(x,indent=2));assert z.returncode==0,n
x['state']='NATIVE_CHECKS_PHASE_RENDER_COMPLETE_SELF_REVIEW_PENDING';p.write_text(json.dumps(x,indent=2));print('PREPARATION_C_READY',flush=True)
