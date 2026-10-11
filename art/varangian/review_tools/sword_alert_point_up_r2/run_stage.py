"""One owned stage, hidden native child, exact command and result retained."""
import os,sys,subprocess,json,datetime
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_point_up_r2'
name=sys.argv[1];p=O/(name+'_worker.json');assert not p.exists();cmd=([sys.executable,'-X','utf8',str(H/(name+'.py'))] if name.startswith('package') else ['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background','--factory-startup','--threads','4','--python-exit-code','1','--python',str(H/(name+'.py'))])
r={'stage':name,'runner_pid':os.getpid(),'command':cmd,'state':'RUNNING','start_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
with (O/(name+'.log')).open('xb') as out,(O/(name+'.err')).open('xb') as err:
 child=subprocess.Popen(cmd,cwd=R,stdout=out,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW);r['child_pid']=child.pid;p.write_text(json.dumps(r,indent=2));code=child.wait()
r.update(exit_code=code,state='COMPLETE' if code==0 else 'FAILED',end_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());p.write_text(json.dumps(r,indent=2));raise SystemExit(code)
