"""Owned serial headless Blender worker, refusal to overwrite prior evidence."""
import subprocess,sys,os,json,datetime
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_natural_guard_r4';O.mkdir(exist_ok=True)
n=sys.argv[1];p=O/(n+'_worker.json');assert not p.exists()
cmd=([sys.executable,'-X','utf8',str(H/(n+'.py'))] if n.startswith('package') else ['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background','--factory-startup','--threads','4','--python-exit-code','1','--python',str(H/(n+'.py'))])
x={'stage':n,'runner_pid':os.getpid(),'command':cmd,'state':'RUNNING','start_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
with (O/(n+'.log')).open('xb') as out,(O/(n+'.err')).open('xb') as err:
 c=subprocess.Popen(cmd,cwd=R,stdout=out,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW);x['child_pid']=c.pid;p.write_text(json.dumps(x,indent=2));code=c.wait()
x.update(exit_code=code,state='COMPLETE' if code==0 else 'FAILED',end_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());p.write_text(json.dumps(x,indent=2));raise SystemExit(code)
