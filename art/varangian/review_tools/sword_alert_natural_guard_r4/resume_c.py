import json,sys,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_natural_guard_r4';p=O/'progress_c.json';x=json.loads(p.read_text());assert x['stages']['regression_c']=='FAILED' and (O/'progress_c.failed-regression.json').exists()
for n in ['regression_d','check_c','proof_c']:
 x['active_stage']=n;p.write_text(json.dumps(x,indent=2));z=subprocess.run([sys.executable,'-X','utf8',str(H/'run_stage.py'),n],cwd=R);x['stages'][n]='COMPLETE' if z.returncode==0 else 'FAILED';p.write_text(json.dumps(x,indent=2));assert z.returncode==0,n
x['state']='NATIVE_CHECKS_PHASE_RENDER_COMPLETE_SELF_REVIEW_PENDING';p.write_text(json.dumps(x,indent=2));print('PREPARATION_C_READY',flush=True)
