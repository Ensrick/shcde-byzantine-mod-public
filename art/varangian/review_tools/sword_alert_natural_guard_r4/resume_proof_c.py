"""Freeze exited partial phase render and resume exact pinned native frames."""
import json,hashlib,datetime,subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_natural_guard_r4';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
b=json.loads((O/'build_receipt_c.json').read_text());assert sha(O/b['candidate'])==b['candidate_sha256'];assert not (O/'proof_receipt_c.json').exists()
f=H/'FAILED_PROOF_C_INTERRUPTION.json';assert not f.exists()
paths=[H/'proof_c.py',O/'proof_c_worker.json',O/'proof_c.log',O/'proof_c.err']+sorted((O/'proof_c').glob('*.png'));assert len(paths)==16
f.write_text(json.dumps({'state':'INTERRUPTED_NATIVE_PHASE_RENDER','collection_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'observation':'Owned proof runner and child no longer present; worker remains RUNNING, no completed receipt,12 partial frames. Actual termination time/cause unknown. No process killed or scene changed.','candidate_sha256':b['candidate_sha256'],'files':{p.relative_to(R).as_posix():sha(p) for p in paths},'resume':'Same candidate and renderer/camera recipes; preserve12 exact native PNGs in new proof_d and render only four missing phase images.'},indent=2)+'\n')
s=(H/'proof_c.py').read_text().replace("folder=O/'proof_c';folder.mkdir(exist_ok=False);rows=[]","folder=O/'proof_d';folder.mkdir(exist_ok=False);rows=[]\nfreeze=json.loads((H/'FAILED_PROOF_C_INTERRUPTION.json').read_text());assert freeze['candidate_sha256']==sha(C)\nfor name,digest in freeze['files'].items():\n q=R/name\n if q.suffix=='.png':\n  assert sha(q)==digest;(folder/q.name).write_bytes(q.read_bytes())")
s=s.replace('comp.shot(p);rows.append',"\n   if not p.exists():comp.shot(p)\n   rows.append",1)
old="cam.data.ortho_scale=1.3;p=folder/f'diagnostic_{name}.png';comp.shot(p);rows.append"
new="cam.data.ortho_scale=1.3;p=folder/f'diagnostic_{name}.png'\n    if not p.exists():comp.shot(p)\n    rows.append"
assert old in s;s=s.replace(old,new).replace('proof_receipt_c.json','proof_receipt_d.json');(H/'proof_d.py').write_text(s)
p=O/'progress_c.json';(O/'progress_c.interrupted-proof.json').write_bytes(p.read_bytes());x=json.loads(p.read_text());x['stages']['proof_c']='INTERRUPTED';x['active_stage']='proof_d';p.write_text(json.dumps(x,indent=2));z=subprocess.run([sys.executable,'-X','utf8',str(H/'run_stage.py'),'proof_d'],cwd=R);x['stages']['proof_d']='COMPLETE' if z.returncode==0 else 'FAILED';p.write_text(json.dumps(x,indent=2));assert z.returncode==0;x['state']='NATIVE_CHECKS_PHASE_RENDER_COMPLETE_SELF_REVIEW_PENDING';p.write_text(json.dumps(x,indent=2));print('RESUMED_NATIVE_PHASES_COMPLETE',flush=True)
