"""Retain saved B/193 checks, new CPU-native media only, mandatory phase self-review."""
from pathlib import Path
import sys,subprocess,os,json,hashlib,datetime,ctypes
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_weighted_shield_idle_r4';blender='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe';progress=O/'progress_b.json';r=json.loads(progress.read_text());assert r['active_stage']=='proof';assert not (O/'proof_b_cpu.log').exists();m=json.loads((O/'manifest_b.json').read_text());assert not m['failures'];assert hashlib.file_digest((O/m['candidate']).open('rb'),'sha256').hexdigest()==m['candidate_sha256'];ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000);r['gpu_attempt']=dict(r['stages'].pop('proof'));r['gpu_attempt']['state']='STOPPED_SLOW_GPU_STARTUP_WITH_TWO_PRESERVED_PHASE_STILLS';r['runner_pid']=os.getpid();r['state']='RUNNING'
def save():progress.write_text(json.dumps(r,indent=2)+'\n')
save()
for name,script in [('proof','proof_b_cpu.py'),('render','render_b_cpu.py'),('package','package_b.py'),('encode','encode_b.py')]:
 command=[sys.executable,'-X','utf8',str(H/script)] if name=='package' else [blender,'--background','--factory-startup','--threads','2','--python-exit-code','1','--python',str(H/script)];log=O/(name+'_b_cpu.log');err=O/(name+'_b_cpu.err');assert not log.exists() and not err.exists();r['active_stage']=name;r['stages'][name]={'state':'RUNNING','command':command,'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()};save()
 with log.open('wb') as out,err.open('wb') as stderr:
  child=subprocess.Popen(command,cwd=R,stdout=out,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS);r['stages'][name]['pid']=child.pid;save();code=child.wait()
 r['stages'][name].update({'exit_code':code,'state':'COMPLETE' if code==0 else 'FAILED','finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()});save()
 if code:r['state']='FAILED';save();raise SystemExit(code)
 expected={'proof':'proof_receipt_b.json','render':'render_receipt_b.json','package':'media_receipt_b.json','encode':'video_receipt_b.json'}[name];assert (O/expected).exists(),expected
r['state']='COMPLETE_MEDIA_READY_FOR_SELF_REVIEW';r['active_stage']=None;save()
