"""Wait for the owned original runner, then retry failed stages once with corrected helpers."""
import sys,time,json,ctypes,subprocess,datetime
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import ROOT,H
O=ROOT/'art/varangian/review/sword_remaining_overnight_r1';p=O/'progress.json'
original=json.loads(p.read_text())['runner_pid']
receipt=O/'continuation.json'
receipt.write_text(json.dumps(dict(pid=__import__('os').getpid(),waiting_for_runner_pid=original,state='waiting'),indent=2))
for _ in range(840):
    r=json.loads(p.read_text())
    if r.get('state')=='finished':break
    time.sleep(30)
else:raise SystemExit('Original owned batch still running after seven hours; no duplicate launched')
if any(a.get('state')=='needs_repair' for a in r['actions'].values()):
    result=subprocess.run([sys.executable,str(H/'launch.py')],cwd=ROOT,capture_output=True,text=True)
    receipt.write_text(json.dumps(dict(state='continuation_launched' if result.returncode==0 else 'launch_failed',exit_code=result.returncode,output=result.stdout,error=result.stderr),indent=2))
else:receipt.write_text(json.dumps(dict(state='nothing_to_retry'),indent=2))
