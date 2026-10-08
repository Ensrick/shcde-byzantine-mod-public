"""Fresh isolated low-priority native workers, sequential and logged."""
import subprocess,os,json,sys,time
from pathlib import Path
R=Path(__file__).absolute().parents[4];H=Path(__file__).parent;O=R/'art/varangian/review/sword_disease_r4'
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2',MKL_NUM_THREADS='1')
flags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS
stages=sys.argv[1:] or ['physics_body.py','bake_only.py','guide_arm.py','fit_props.py','coupled_sword.py','onset_check.py','check.py','arms_floor.py']
status={'state':'running','completed':[],'owned_runner_pid':os.getpid()}
for stage in stages:
    name,*args=stage.split(':');status.update(active=stage,started=time.time());(O/'worker_status.json').write_text(json.dumps(status,indent=2))
    with (O/('worker_'+stage.replace(':','_')+'.log')).open('wb') as log:
        cmd=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background','--threads','2','--python-exit-code','1','--python',str(H/name)]
        if args:cmd+=['--',*args]
        proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,cwd=R,env=env,creationflags=flags);status['owned_native_pid']=proc.pid;(O/'worker_status.json').write_text(json.dumps(status,indent=2));ret=proc.wait()
    if ret:
        status.update(state='failed',exit_code=ret);(O/'worker_status.json').write_text(json.dumps(status,indent=2));sys.exit(ret)
    status['completed'].append(stage)
    if name=='check.py':(O/('final_body_checks.json' if args else 'released_body_checks.json')).write_bytes((O/'saved_checks.json').read_bytes())
status.update(state='complete',active=None,owned_native_pid=None);(O/'worker_status.json').write_text(json.dumps(status,indent=2))
