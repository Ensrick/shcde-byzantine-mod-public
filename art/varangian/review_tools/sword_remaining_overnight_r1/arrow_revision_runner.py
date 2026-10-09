"""Prepare the isolated arrow correction serially after the climb revision worker exits."""
import os,sys,json,time,subprocess,datetime,ctypes
from pathlib import Path
os.environ['VARANGIAN_OVERNIGHT_ACTION']='arrow';os.environ['VARANGIAN_OVERNIGHT_ROUND']='r2'
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import ROOT,H,OUT
O=OUT.parent;progress=O/'progress_arrow_r2.json'
def alive(pid):
 handle=ctypes.windll.kernel32.OpenProcess(0x1000,False,pid) if pid else 0
 if not handle:return False
 code=ctypes.c_ulong();ctypes.windll.kernel32.GetExitCodeProcess(handle,ctypes.byref(code));ctypes.windll.kernel32.CloseHandle(handle);return code.value==259
old=json.loads(progress.read_text()) if progress.exists() else {}
assert not alive(old.get('runner_pid')) and not alive(old.get('worker_pid')),'Arrow revision worker already active'
r={'runner_pid':os.getpid(),'state':'waiting_for_climb_revision','stages':old.get('stages',{})}
def save():
 tmp=progress.with_suffix('.tmp');tmp.write_text(json.dumps(r,indent=2));tmp.replace(progress)
save()
for _ in range(840):
 q=json.loads((O/'progress_climb_r2.json').read_text())
 if not alive(q.get('runner_pid')) and not alive(q.get('worker_pid')):break
 time.sleep(15)
else:raise SystemExit('Climb worker still active; no competing batch launched')
r['state']='running';save()
for stage,script,kind in [('build','arrow_fit.py','blender'),('assets','asset_checks.py','blender'),('checks','checks.py','blender'),('gear','arrow_gear_checks.py','blender'),('baseline','contact_audit.py','blender'),('cameras','fit_camera.py','blender'),('render','render.py','blender'),('package','package.py','python'),('video','encode_video.py','blender'),('video_checks','check_video.py','python')]:
 if r['stages'].get(stage,{}).get('exit_code')==0:continue
 log=OUT/f'{stage}_{datetime.datetime.now().strftime("%Y%m%d_%H%M%S")}.log';env=dict(os.environ,OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
 cmd=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background','--threads','2','--python-exit-code','1','--python',str(H/script)] if kind=='blender' else [sys.executable,str(H/script)]
 with log.open('w',encoding='utf-8') as f:
  p=subprocess.Popen(cmd,cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
  r.update(stage=stage,worker_pid=p.pid);r['stages'][stage]={'log':str(log),'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()};save();code=p.wait()
 r['stages'][stage].update(exit_code=code,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());r.pop('worker_pid',None);save()
 if code!=0:r.update(state='needs_repair',error=f'{stage} failed; preserve evidence before correction');save();break
else:r['state']='rendered_awaiting_full_visual_inspection';save()
r.pop('runner_pid',None);save()
