"""Hidden owned serial batch, stop on failures, never restart/overwrite stages."""
from pathlib import Path
import sys,subprocess,os,json,hashlib,datetime,ctypes
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_weighted_shield_idle_r4';blender='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe';progress=O/'progress_b.json';assert progress.exists()
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
r=json.loads(progress.read_text());assert r['active_stage']=='build' and not (O/'check_b.log').exists();b=json.loads((O/'build_receipt_b.json').read_text());assert hashlib.file_digest((O/b['candidate']).open('rb'),'sha256').hexdigest()==b['candidate_sha256'];r['candidate_sha256']=b['candidate_sha256'];r['stages']['build'].update({'state':'COMPLETE','completion_evidence':'Saved receipt and exact candidate hash verified; old runner stopped alone while owned builder finished.'});r['runner_pid']=os.getpid();r['state']='RUNNING'
def save():progress.write_text(json.dumps(r,indent=2)+'\n')
save()
for name,command in [('check',[blender,'--background','--factory-startup','--threads','2','--python-exit-code','1','--python',str(H/'check_b.py')]),('proof',[blender,'--background','--factory-startup','--threads','2','--python-exit-code','1','--python',str(H/'proof_b.py')]),('render',[blender,'--background','--factory-startup','--threads','2','--python-exit-code','1','--python',str(H/'render_b.py')]),('package',[sys.executable,'-X','utf8',str(H/'package_b.py')]),('encode',[blender,'--background','--factory-startup','--threads','2','--python-exit-code','1','--python',str(H/'encode_b.py')])]:
 log=O/(name+'_b.log');err=O/(name+'_b.err');assert not log.exists() and not err.exists();r['active_stage']=name;r['stages'][name]={'state':'RUNNING','command':command,'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()};save()
 with log.open('wb') as out,err.open('wb') as stderr:
  worker=subprocess.Popen(command,cwd=R,stdout=out,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS);r['stages'][name]['pid']=worker.pid;save();code=worker.wait()
 r['stages'][name].update({'exit_code':code,'state':'COMPLETE' if code==0 else 'FAILED','finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()});save()
 if code:r['state']='FAILED';save();raise SystemExit(code)
 expected={'check':'manifest_b.json','proof':'proof_receipt_b.json','render':'render_receipt_b.json','package':'media_receipt_b.json','encode':'video_receipt_b.json'}[name];assert (O/expected).exists(),expected
 if name=='check':assert not json.loads((O/expected).read_text())['failures']
r['state']='COMPLETE_MEDIA_READY_FOR_SELF_REVIEW';r['active_stage']=None;save()
