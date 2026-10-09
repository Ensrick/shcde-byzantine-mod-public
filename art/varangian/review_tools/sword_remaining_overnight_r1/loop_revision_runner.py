"""Queue this isolated frozen-cloth revision behind existing owned batches."""
import os,sys,json,time,subprocess,datetime,ctypes
from pathlib import Path
os.environ['VARANGIAN_OVERNIGHT_ACTION']='climb';os.environ['VARANGIAN_OVERNIGHT_ROUND']='r3'
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import ROOT,H,OUT,sha
O=OUT.parent;progress=O/'progress_climb_r3.json';deadline=datetime.datetime(2026,10,9,13,tzinfo=datetime.timezone.utc)
def alive(pid):
 handle=ctypes.windll.kernel32.OpenProcess(0x1000,False,pid) if pid else 0
 if not handle:return False
 code=ctypes.c_ulong();ctypes.windll.kernel32.GetExitCodeProcess(handle,ctypes.byref(code));ctypes.windll.kernel32.CloseHandle(handle);return code.value==259
old=json.loads(progress.read_text()) if progress.exists() else {}
assert not alive(old.get('runner_pid')) and not alive(old.get('worker_pid')),'Loop revision already active'
m=json.loads((OUT/'manifest.json').read_text());candidate_sha=m['candidate_sha256'];assert sha(OUT/m['candidate'])==candidate_sha
r={'runner_pid':os.getpid(),'state':'waiting_for_owned_batches','candidate_sha256':candidate_sha,'stages':old.get('stages',{})}
def save():
 tmp=progress.with_suffix('.tmp');tmp.write_text(json.dumps(r,indent=2));tmp.replace(progress)
def before_deadline():return datetime.datetime.now(datetime.timezone.utc)<deadline
save()
while before_deadline():
 active=False
 for name in ('progress.json','progress_climb_r2.json','progress_arrow_r2.json'):
  path=O/name
  if path.exists():
   q=json.loads(path.read_text());active|=alive(q.get('runner_pid')) or alive(q.get('worker_pid'))
 if not active:break
 time.sleep(15)
else:r['state']='morning_deadline_requires_review';r.pop('runner_pid',None);save();raise SystemExit(0)
# Reuse only the complete read-only diagnostics on this exact frozen candidate.
for name in ('native_checks.json','cloth_checks.json','pin_anchor_checks.json'):
 q=json.loads((OUT/name).read_text());assert q['candidate_sha256']==candidate_sha,('Stale diagnostic',name)
assert not json.loads((OUT/'native_checks.json').read_text())['issues']
assert json.loads((OUT/'cloth_checks.json').read_text())['loop_position_within_1cm']
assert json.loads((OUT/'pin_anchor_checks.json').read_text())['within_2mm']
# Cloth overlaps and pinned velocity residual remain recorded for full visual review.
r['state']='running';save()
for stage,script,kind in [('assets','asset_checks.py','blender'),('cameras','fit_camera.py','blender'),('render','render.py','blender'),('package','package.py','python'),('video','encode_video.py','blender'),('video_checks','check_video.py','python')]:
 if not before_deadline():r['state']='morning_deadline_requires_review';save();break
 assert sha(OUT/m['candidate'])==candidate_sha,'Candidate changed after queue; refuse mixed outputs'
 if r['stages'].get(stage,{}).get('exit_code')==0:continue
 log=OUT/f'{stage}_{datetime.datetime.now().strftime("%Y%m%d_%H%M%S")}.log';env=dict(os.environ,OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
 cmd=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background','--threads','2','--python-exit-code','1','--python',str(H/script)] if kind=='blender' else [sys.executable,str(H/script)]
 with log.open('w',encoding='utf-8') as f:
  p=subprocess.Popen(cmd,cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
  r.update(stage=stage,worker_pid=p.pid);r['stages'][stage]={'log':str(log),'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'helper_sha256':sha(H/script)};save();code=p.wait()
 r['stages'][stage].update(exit_code=code,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());r.pop('worker_pid',None);save()
 if code!=0:r.update(state='needs_repair',error=f'{stage} failed; preserve candidate/log/receipt before correction');save();break
else:r['state']='rendered_awaiting_full_visual_inspection';save()
r.pop('runner_pid',None);save()
