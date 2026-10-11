import subprocess,sys,json,os
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_arm_guard_r3';p=O/'progress_b.json';assert not p.exists();x={'runner_pid':os.getpid(),'state':'RUNNING','author_review':'PENDING'}
for name in ['check_b','proof_b']:
 x['stage']=name;p.write_text(json.dumps(x,indent=2)+'\n');code=subprocess.call([sys.executable,'-X','utf8',str(H/'run_stage.py'),name],cwd=R)
 if code:x.update(state='FAILED',exit_code=code);p.write_text(json.dumps(x,indent=2)+'\n');raise SystemExit(code)
x.update(state='COMPLETE_CHECKS_PHASE_INSPECTION_PENDING',stage=None);p.write_text(json.dumps(x,indent=2)+'\n');print('GUARDED_B_PHASES_READY',flush=True)
