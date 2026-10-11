"""Hidden owned serial render/package/encode worker; immutable-source review."""
from pathlib import Path
import sys,subprocess,os,json,datetime
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_rear_cloak_review_r1';P=O/'progress.json';assert not P.exists()
r={'state':'RUNNING','runner_pid':os.getpid(),'scope':H.relative_to(R).as_posix(),'stages':{},'active_stage':None}
def save():P.write_text(json.dumps(r,indent=2)+'\n')
for name in ['render','package','encode']:
 script=H/(name+'.py');cmd=[sys.executable,'-X','utf8',str(script)] if name=='package' else ['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background','--factory-startup','--threads','4','--python-exit-code','1','--python',str(script)];log=O/(name+'.log');err=O/(name+'.err');assert not log.exists() and not err.exists();r['active_stage']=name;r['stages'][name]={'state':'RUNNING','command':cmd,'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()};save()
 with log.open('wb') as out,err.open('wb') as stderr:
  child=subprocess.Popen(cmd,cwd=R,stdout=out,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW);r['stages'][name]['pid']=child.pid;save();code=child.wait()
 r['stages'][name].update(state='COMPLETE' if code==0 else 'FAILED',exit_code=code,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());save()
 if code:r['state']='FAILED';save();raise SystemExit(code)
r.update(state='COMPLETE_MEDIA_PENDING_VISUAL_REVIEW',active_stage=None);save();print('REAR_BATCH_COMPLETE',flush=True)
