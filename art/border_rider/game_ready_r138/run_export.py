"""Run frozen export sequentially, record actual progress, stop on any failure."""
import argparse,json,hashlib,os,shutil,subprocess,sys,time
from pathlib import Path
from export_support import check_space,raw_receipt,finished_receipt,packed_receipts
O=Path(__file__).resolve().parent;R=O.parents[2];W=O/'_work';logdir=W/'logs';logdir.mkdir(parents=True,exist_ok=True)
ap=argparse.ArgumentParser();ap.add_argument('--plan',action='store_true');args=ap.parse_args()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
dependencies={'art/hoplite/sprites/render_sprites.py':'51d45f16ba195982ccfbd5607c2f599cbe12cf5da06223c4889a4169ab1c96a8',
              'art/tools/gear_kit.py':'b81c1a7f81324af231025b328990c8814907a1e36821478f0b5f5cfa39a2207e'}
for path,expected in dependencies.items():assert sha(R/path)==expected,('Frozen render dependency changed',path)
inputs=json.loads((O/'inputs.json').read_bytes());head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
protected={n:sha(O/n) for n in ('inputs.json','render.py','finish.py','pack.py','run_export.py','export_support.py')}
for n,h in protected.items():
    b=subprocess.check_output(['git','show',head+':art/border_rider/game_ready_r138/'+n],cwd=R);assert hashlib.sha256(b).hexdigest()==h,('Export code differs from committed input',n)
assert not (W/'running.json').exists(),'Another export lock exists; inspect actual PID/progress before restarting'
def inspect(row):
    block=row['id'];raw=W/'raw'/block/'frames.json';fin=W/'finished'/block/'frames.json'
    r=raw_receipt(raw.parent,row,protected['render.py'],protected['inputs.json'])
    if r is None:return 'render'
    f=finished_receipt(fin.parent,raw,protected['finish.py'])
    if f is None:return 'finish'
    p=packed_receipts(W/'atlas'/block,fin,row['samples']*8)
    return 'complete' if p is not None else 'pack'
plan={row['id']:inspect(row) for row in inputs['actions']}
print('VERIFIED PLAN',json.dumps(plan),flush=True)
if args.plan:sys.exit(0)
check_space(W,2*1024**3)
(W/'running.json').write_text(json.dumps(dict(pid=os.getpid(),commit=head,start=time.time(),protected=protected))+'\n')
completed=[block for block,stage in plan.items() if stage=='complete'];state=dict(schema='border_rider_export_job/2',pid=os.getpid(),commit=head,state='running',total_actions=len(inputs['actions']),completed_actions=completed,current_action=None,stage='verified_resume',started=time.time(),installed=False,stage_timings=[])
def progress():
    state['updated']=time.time()
    temp=W/'progress.tmp.json';temp.write_text(json.dumps(state,indent=2)+'\n');temp.replace(W/'progress.json')
def run(cmd,name):
    logfile=logdir/(name+'.log')
    assert not logfile.exists(),('Preserve old execution log; new run needs a fresh log tag',name)
    check_space(W,2*1024**3);started=time.time();state['stage_started']=started;progress()
    with logfile.open('w',encoding='utf8') as log:
        flags=(subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS) if os.name=='nt' else 0
        p=subprocess.Popen([str(v) for v in cmd],cwd=R,stdout=log,stderr=subprocess.STDOUT,creationflags=flags)
        state['worker_pid']=p.pid;progress()
        while p.poll() is None:
            if time.time()-started>5400:
                p.terminate();p.wait();raise TimeoutError(('Worker exceeded 90 minutes',name))
            try:check_space(W,512*1024**2)
            except OSError:
                # Renderer is a direct child: terminate only our recorded worker.
                p.terminate();p.wait()
                raise
            time.sleep(5);progress()
    state['stage_timings'].append(dict(action=state['current_action'],stage=state['stage'],seconds=time.time()-started,exit_code=p.returncode))
    state.pop('worker_pid',None);progress()
    assert p.returncode==0,(name,p.returncode,'See retained log')
    for n,h in protected.items():assert sha(O/n)==h,('Frozen code changed during export',n)
    for path,h in dependencies.items():assert sha(R/path)==h,('Frozen render dependency changed during export',path)
try:
    for row in inputs['actions']:
        if row['id'] in completed:continue
        block=row['id'];state['current_action']=block;progress()
        stamp=str(int(time.time()))
        raw=W/'raw'/block/'frames.json'
        if not raw.exists():
            state['stage']='render'
            run([r'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background','-t','2','--factory-startup','--python-exit-code','1','--python',O/'render.py','--',block],'render_'+block+'_'+stamp)
        r=raw_receipt(raw.parent,row,protected['render.py'],protected['inputs.json'])
        assert r and len(r['frames'])==row['samples']*8
        fin=W/'finished'/block
        if finished_receipt(fin,raw,protected['finish.py']) is None:
            if fin.exists():fin.rename(fin.with_name(block+'_interrupted_'+stamp))
            state['stage']='finish';run([sys.executable,'-u',O/'finish.py',block],'finish_'+block+'_'+stamp)
        state['stage']='pack';run([sys.executable,'-u',O/'pack.py',block],'pack_'+block+'_'+stamp)
        assert inspect(row)=='complete'
        completed.append(block);progress();print('COMPLETE ACTION',block,len(completed),'/',len(inputs['actions']),flush=True)
    state['state']='base_bank_complete';state['stage']='complete';state['current_action']=None;state['ended']=time.time();progress()
    print('COMPLETE BASE ACTION BANK; coat/shield variants, native routing and live QA remain open',flush=True)
except BaseException as e:
    state['state']='failed';state['failure']=str(e);state['ended']=time.time()
    print('EXPORT FAILED',json.dumps(state),file=sys.stderr,flush=True)
    try:progress()
    except OSError as writing:print('FAILURE RECEIPT WRITE ALSO FAILED',str(writing),file=sys.stderr,flush=True)
    raise
finally:
    lock=W/'running.json'
    if lock.exists():lock.rename(W/('run_'+str(os.getpid())+'_receipt.json'))
