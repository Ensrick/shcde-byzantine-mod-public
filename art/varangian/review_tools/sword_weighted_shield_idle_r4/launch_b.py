"""Hidden owned serial batch, stop on failures, never restart/overwrite stages."""
from pathlib import Path
import sys,subprocess,os,json,hashlib,datetime,ctypes
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_weighted_shield_idle_r4';blender='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe';progress=O/'progress_b.json';assert not progress.exists()
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
r={'state':'RUNNING','runner_pid':os.getpid(),'scope':H.relative_to(R).as_posix(),'stages':{},'candidate':'candidate_b.blend','author_motion':'PENDING'}
def save():progress.write_text(json.dumps(r,indent=2)+'\n')
save()
for name,command in [('build',[blender,'--background','--factory-startup','--threads','2','--python',str(H/'build_b.py')]),('check',[blender,'--background','--factory-startup','--threads','2','--python',str(H/'check_b.py')]),('proof',[blender,'--background','--factory-startup','--threads','2','--python',str(H/'proof_b.py')]),('render',[blender,'--background','--factory-startup','--threads','2','--python',str(H/'render_b.py')]),('package',[sys.executable,'-X','utf8',str(H/'package_b.py')]),('encode',[blender,'--background','--factory-startup','--threads','2','--python',str(H/'encode_b.py')])]:
 log=O/(name+'_b.log');err=O/(name+'_b.err');assert not log.exists() and not err.exists();r['active_stage']=name;r['stages'][name]={'state':'RUNNING','command':command,'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()};save()
 with log.open('wb') as out,err.open('wb') as stderr:
  worker=subprocess.Popen(command,cwd=R,stdout=out,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS);r['stages'][name]['pid']=worker.pid;save();code=worker.wait()
 r['stages'][name].update({'exit_code':code,'state':'COMPLETE' if code==0 else 'FAILED','finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()});save()
 if code:r['state']='FAILED';save();raise SystemExit(code)
 if name=='build':r['candidate_sha256']=hashlib.file_digest((O/r['candidate']).open('rb'),'sha256').hexdigest();save()
r['state']='COMPLETE_MEDIA_READY_FOR_SELF_REVIEW';r['active_stage']=None;save()
