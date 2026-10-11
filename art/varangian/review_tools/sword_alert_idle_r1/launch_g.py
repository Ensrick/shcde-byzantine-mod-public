"""Owned serial pipeline; failed A2 source/report remains frozen before correction."""
import json,sys,time,os,hashlib,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_idle_r1';p=O/'progress_g.json';assert not p.exists();sha=lambda f:hashlib.file_digest(f.open('rb'),'sha256').hexdigest();r={'runner_pid':os.getpid(),'state':'WAITING_OWNED_A2','stage':None,'author_review':'PENDING'};p.write_text(json.dumps(r,indent=2))
for name in ['build_g','proof_g','check_g','render_g','package_g','encode_g']:
 r.update(state='RUNNING',stage=name);p.write_text(json.dumps(r,indent=2));print('ALERT_PIPELINE',name,flush=True)
 if name=='render_g':
  r.update(state='WAITING_PHASE_SELF_REVIEW');p.write_text(json.dumps(r,indent=2))
  while not (H/'PHASE_VISUAL_G.json').exists():time.sleep(1)
 code=subprocess.call([sys.executable,'-X','utf8',str(H/'run_stage.py'),name],cwd=R)
 if code:r.update(state='FAILED',exit_code=code);p.write_text(json.dumps(r,indent=2));raise SystemExit(code)
r.update(state='COMPLETE_MEDIA_PENDING_SELF_REVIEW',stage=None);p.write_text(json.dumps(r,indent=2));print('ALERT_PIPELINE_MEDIA_COMPLETE',flush=True)
