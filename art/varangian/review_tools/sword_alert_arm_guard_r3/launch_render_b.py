import subprocess,sys,json,os
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_arm_guard_r3';p=O/'progress_b.json';x=json.loads(p.read_text());assert x['state']=='COMPLETE_CHECKS_PHASE_INSPECTION_PENDING';v=json.loads((H/'PHASE_VISUAL_B.json').read_text());assert v['state']=='PHASE_SELF_REVIEW_COMPLETE';x['runner_pid']=os.getpid()
for name in ['render_b','package_b','encode_b']:
 x.update(state='RUNNING',stage=name);p.write_text(json.dumps(x,indent=2)+'\n');code=subprocess.call([sys.executable,'-X','utf8',str(H/'run_stage.py'),name],cwd=R)
 if code:x.update(state='FAILED',exit_code=code);p.write_text(json.dumps(x,indent=2)+'\n');raise SystemExit(code)
x.update(state='COMPLETE_MEDIA_PENDING_SELF_REVIEW',stage=None);p.write_text(json.dumps(x,indent=2)+'\n');print('GUARDED_B_NATIVE_MEDIA_READY',flush=True)
