import subprocess,sys,json,os
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_point_up_r2';p=O/'progress_a.json';assert not p.exists();x={'runner_pid':os.getpid(),'state':'RUNNING','stage':None,'author_review':'PENDING'}
for name in ['render_a','package_a','encode_a']:
 x.update(state='RUNNING',stage=name);p.write_text(json.dumps(x,indent=2));code=subprocess.call([sys.executable,'-X','utf8',str(H/'run_stage.py'),name],cwd=R)
 if code:x.update(state='FAILED',exit_code=code);p.write_text(json.dumps(x,indent=2));raise SystemExit(code)
x.update(state='COMPLETE_MEDIA_PENDING_SELF_REVIEW',stage=None);p.write_text(json.dumps(x,indent=2));print('POINT_UP_MEDIA_COMPLETE',flush=True)
