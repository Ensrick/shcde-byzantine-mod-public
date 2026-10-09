"""Serialize the new climb revision after the still-running death preview batch."""
import os,sys,json,time,subprocess,datetime
from pathlib import Path
os.environ['VARANGIAN_OVERNIGHT_ACTION']='climb';os.environ['VARANGIAN_OVERNIGHT_ROUND']='r2'
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import ROOT,H,OUT
O=OUT.parent;progress=O/'progress_climb_r2.json';main=O/'progress.json'
BLENDER='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
r={'runner_pid':os.getpid(),'state':'waiting_for_main_batch','round':'r2','output':str(OUT),'stages':{}}
if progress.exists():
 old=json.loads(progress.read_text());r['stages']=old.get('stages',{})
def save():
 tmp=progress.with_suffix('.tmp');tmp.write_text(json.dumps(r,indent=2));tmp.replace(progress)
save()
for _ in range(840):
 if json.loads(main.read_text()).get('state')=='finished':break
 time.sleep(15)
else:raise SystemExit('Main batch still active; no competing climb solve started')
r['state']='running';save()
for stage,script,kind in [('cloth','climb_cloth.py','blender'),('assets','asset_checks.py','blender'),('checks','checks.py','blender'),('cameras','fit_camera.py','blender'),('render','render.py','blender'),('package','package.py','python'),('video','encode_video.py','blender'),('video_checks','check_video.py','python')]:
 if r['stages'].get(stage,{}).get('exit_code')==0:continue
 log=OUT/f'{stage}_{datetime.datetime.now().strftime("%Y%m%d_%H%M%S")}.log'
 env=dict(os.environ,OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
 cmd=[BLENDER,'--background','--threads','2','--python-exit-code','1','--python',str(H/script)] if kind=='blender' else [sys.executable,str(H/script)]
 with log.open('w',encoding='utf-8') as f:
  p=subprocess.Popen(cmd,cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
  r.update(stage=stage,worker_pid=p.pid);r['stages'][stage]={'log':str(log),'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()};save()
  code=p.wait()
 r['stages'][stage].update(exit_code=code,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());r.pop('worker_pid',None);save()
 if code!=0:r.update(state='needs_repair',error=f'{stage} failed; preserve {log} before correction');save();break
else:r['state']='rendered_awaiting_full_visual_inspection';save()
r.pop('runner_pid',None);save()
