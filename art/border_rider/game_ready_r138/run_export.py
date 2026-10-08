"""Run frozen export sequentially, record actual progress, stop on any failure."""
import json,hashlib,os,subprocess,sys,time
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[2];W=O/'_work';logdir=W/'logs';logdir.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs=json.loads((O/'inputs.json').read_bytes());head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
protected={n:sha(O/n) for n in ('inputs.json','render.py','finish.py','pack.py','run_export.py')}
for n,h in protected.items():
    b=subprocess.check_output(['git','show',head+':art/border_rider/game_ready_r138/'+n],cwd=R);assert hashlib.sha256(b).hexdigest()==h,('Export code differs from committed input',n)
assert not (W/'running.json').exists(),'Another export lock exists; inspect actual PID/progress before restarting'
(W/'running.json').write_text(json.dumps(dict(pid=os.getpid(),commit=head,start=time.time(),protected=protected))+'\n')
completed=[];state=dict(schema='border_rider_export_job/1',pid=os.getpid(),commit=head,state='running',total_actions=len(inputs['actions']),completed_actions=completed,current_action=None,started=time.time(),installed=False)
def progress():
    (W/'progress.json').write_text(json.dumps(state,indent=2)+'\n')
def run(cmd,name):
    logfile=logdir/(name+'.log')
    assert not logfile.exists(),('Preserve old execution log; new run needs a fresh log tag',name)
    with logfile.open('w',encoding='utf8') as log:p=subprocess.run([str(v) for v in cmd],cwd=R,stdout=log,stderr=subprocess.STDOUT)
    assert p.returncode==0,(name,p.returncode,'See retained log')
    for n,h in protected.items():assert sha(O/n)==h,('Frozen code changed during export',n)
try:
    for row in inputs['actions']:
        block=row['id'];state['current_action']=block;progress()
        stamp=str(int(time.time()))
        raw=W/'raw'/block/'frames.json'
        if raw.exists():
            r=json.loads(raw.read_bytes());assert r['complete'] and r['exporter_sha256']==protected['render.py'] and r['inputs_sha256']==protected['inputs.json'],('Untrusted existing output',block)
        else:run(['pwsh','-NoProfile','-File',R/'art/varangian/gear/run_blender.ps1','-Script',O/'render.py','-ScriptArgs',block,'-Tag','br_r138_'+block+'_'+stamp,'-TimeoutSec','5400'],'render_'+block+'_'+stamp)
        r=json.loads(raw.read_bytes());assert len(r['frames'])==row['samples']*8
        run([sys.executable,O/'finish.py',block],'finish_'+block+'_'+stamp)
        run([sys.executable,O/'pack.py',block],'pack_'+block+'_'+stamp)
        completed.append(block);progress();print('COMPLETE ACTION',block,len(completed),'/',len(inputs['actions']),flush=True)
    state['state']='base_bank_complete';state['current_action']=None;state['ended']=time.time();progress()
    print('COMPLETE BASE ACTION BANK; coat/shield variants, native routing and live QA remain open',flush=True)
except BaseException as e:
    state['state']='failed';state['failure']=str(e);state['ended']=time.time();progress();raise
finally:
    lock=W/'running.json'
    if lock.exists():lock.rename(W/('run_'+str(os.getpid())+'_receipt.json'))
