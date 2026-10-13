"""Serial native media preparation after phase inspection; no approval."""
import json,sys,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_natural_guard_r4'
p=O/'progress_c.json';x=json.loads(p.read_text());assert x['state']=='NATIVE_CHECKS_PHASE_RENDER_COMPLETE_SELF_REVIEW_PENDING'
for n in ['render_c','package_c','encode_c']:
 x.update(active_stage=n,state='PREPARING_NATIVE_MEDIA');p.write_text(json.dumps(x,indent=2));z=subprocess.run([sys.executable,'-X','utf8',str(H/'run_stage.py'),n],cwd=R);x['stages'][n]='COMPLETE' if z.returncode==0 else 'FAILED';p.write_text(json.dumps(x,indent=2));assert z.returncode==0,n
x['state']='COMPLETE_MEDIA_PENDING_SELF_REVIEW';p.write_text(json.dumps(x,indent=2));print('MEDIA_C_READY',flush=True)
