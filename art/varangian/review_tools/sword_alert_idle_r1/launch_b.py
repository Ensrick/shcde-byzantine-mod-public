"""Owned serial pipeline; failed A2 source/report remains frozen before correction."""
import json,sys,time,os,hashlib,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_idle_r1';p=O/'progress_b.json';assert not p.exists();sha=lambda f:hashlib.file_digest(f.open('rb'),'sha256').hexdigest();r={'runner_pid':os.getpid(),'state':'WAITING_OWNED_A2','stage':None,'author_review':'PENDING'};p.write_text(json.dumps(r,indent=2))
while json.loads((O/'check_a2_worker.json').read_text())['state']=='RUNNING':time.sleep(1)
paths=[H/'check_a2.py',O/'check_a2_worker.json',O/'check_a2.log',O/'check_a2.err']+[x for x in [O/'manifest_a2.json',O/'source_preservation_a2.json'] if x.exists()]
(H/'A2_REPRODUCTION_RECEIPT.json').write_text(json.dumps({'candidate_sha256':sha(O/'candidate_a.blend'),'state':json.loads((O/'check_a2_worker.json').read_text())['state'],'evidence':{f.relative_to(R).as_posix():sha(f) for f in paths}},indent=2)+'\n')
for name in ['build_b','proof_b','check_b','render_b','package_b','encode_b']:
 r.update(state='RUNNING',stage=name);p.write_text(json.dumps(r,indent=2));print('ALERT_PIPELINE',name,flush=True)
 if name=='render_b':
  r.update(state='WAITING_PHASE_SELF_REVIEW');p.write_text(json.dumps(r,indent=2))
  while not (H/'PHASE_VISUAL_B.json').exists():time.sleep(1)
 code=subprocess.call([sys.executable,'-X','utf8',str(H/'run_stage.py'),name],cwd=R)
 if code:r.update(state='FAILED',exit_code=code);p.write_text(json.dumps(r,indent=2));raise SystemExit(code)
r.update(state='COMPLETE_MEDIA_PENDING_SELF_REVIEW',stage=None);p.write_text(json.dumps(r,indent=2));print('ALERT_PIPELINE_MEDIA_COMPLETE',flush=True)
