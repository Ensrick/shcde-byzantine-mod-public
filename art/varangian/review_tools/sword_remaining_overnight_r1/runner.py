"""Serial low-priority headless stages. Restart skips verified completed stages."""
import os,sys,json,subprocess,datetime,traceback,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import ROOT,H
O=ROOT/'art/varangian/review/sword_remaining_overnight_r1'
BLENDER=Path('C:/Program Files/Blender Foundation/Blender 4.4/blender.exe')
PYTHON=Path(sys.executable)
progress=O/'progress.json'
r=json.loads(progress.read_text()) if progress.exists() else {'actions':{}}
r['runner_pid']=os.getpid();r['state']='running';r['started_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
def save():
    tmp=progress.with_suffix('.tmp');tmp.write_text(json.dumps(r,indent=2),encoding='utf-8');tmp.replace(progress)
save()
try:
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
except Exception:pass
for action in ('melee','arrow','climb'):
    out=O/action;out.mkdir(exist_ok=True)
    ar=r['actions'].setdefault(action,{'stages':{}});ar['state']='running';ar.pop('error',None);save()
    stages=[('build','climb.py' if action=='climb' else 'death.py','blender')]
    if action=='climb':stages.append(('cloth','climb_cloth.py','blender'))
    stages += [('assets','asset_checks.py','blender'),('checks','checks.py','blender'),('cameras','fit_camera.py','blender'),('render','render.py','blender'),('package','package.py','python'),('video','encode_video.py','blender'),('video_checks','check_video.py','python')]
    for stage,script,kind in stages:
        if ar['stages'].get(stage,{}).get('exit_code')==0:continue
        log=out/f'{stage}_{datetime.datetime.now().strftime("%Y%m%d_%H%M%S")}.log'
        env=dict(os.environ,VARANGIAN_OVERNIGHT_ACTION=action,OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
        cmd=[str(BLENDER),'--background','--threads','2','--python-exit-code','1','--python',str(H/script)] if kind=='blender' else [str(PYTHON),str(H/script)]
        try:
            with log.open('w',encoding='utf-8') as output:
                worker=subprocess.Popen(cmd,cwd=ROOT,env=env,stdout=output,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
                ar['stage']=stage;ar['worker_pid']=worker.pid;ar['stages'][stage]={'log':str(log),'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()};save()
                code=worker.wait(timeout=18000)
            ar['stages'][stage].update(exit_code=code,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());ar.pop('worker_pid',None);save()
            if code!=0:raise RuntimeError(f'{action}/{stage} failed: {log}')
        except Exception as exc:
            ar['state']='needs_repair';ar['error']=str(exc);save();break
    else:ar['state']='rendered_awaiting_full_visual_inspection';save()
r['state']='finished';r['finished_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();r.pop('runner_pid',None);save()
