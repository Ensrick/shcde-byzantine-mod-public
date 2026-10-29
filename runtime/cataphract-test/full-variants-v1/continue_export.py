"""Continue one finite frozen bake across expected resource/time preemption.

Wait for the existing owned supervisor first. Never alter its producer, admission,
watchdogs, source scenes, failure logs or game installation. Unknown failures stop.
"""
from pathlib import Path
import argparse,ctypes,hashlib,importlib.util,json,os,re,subprocess,sys,time

H=Path(__file__).resolve().parent;R=H.parents[2];W=R/'_work/cataphract-full-variants-20261028'
P=R/'art/cataphract/production/full_variants_20261028/run_production.py'
s=importlib.util.spec_from_file_location('frozen_bake_driver',P);b=importlib.util.module_from_spec(s);s.loader.exec_module(b)

def completed(root):
    count=0
    for path in root.glob('*/progress.json'): count+=int(b.read(path).get('phases_done',0))
    return count
def retry_reason(job,before,after):
    if not job.get('finished') or job.get('exit_code')==0: return None
    failure=job.get('failure') or ''
    if 'Game started; owned bake stopped' in failure: return 'game-session-preemption'
    if 'Owned bake resource/time guard' in failure and after>before: return 'checkpointed-resource-or-time-preemption'
    return None
def wait_existing(pid):
    k=ctypes.windll.kernel32;k.OpenProcess.restype=ctypes.c_void_p
    handle=k.OpenProcess(0x100000,False,pid)
    if not handle:
        error=k.GetLastError()
        if error!=87: raise OSError(error,'Cannot establish owned supervisor exit')
        return
    try:
        while k.WaitForSingleObject(ctypes.c_void_p(handle),15000)==258: pass
    finally: k.CloseHandle(ctypes.c_void_p(handle))
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--ref',required=True);p.add_argument('--existing-pid',type=int,required=True);p.add_argument('--policy-ref');p.add_argument('--label',default=time.strftime('%Y%m%d-%H%M%S',time.gmtime()));p.add_argument('--test',action='store_true');a=p.parse_args()
    assert re.fullmatch('[a-zA-Z0-9_-]{1,40}',a.label),'Bounded filename-safe session label required'
    if a.test:
        good={'finished':100,'started':1,'exit_code':1,'failure':"RuntimeError('Owned bake resource/time guard')"}
        assert retry_reason(good,1,2)
        assert retry_reason(good,1,1) is None
        assert retry_reason(dict(good,failure='Unknown native source failure'),1,2) is None
        assert retry_reason(dict(good,exit_code=0),1,2) is None
        assert retry_reason(dict(good,failure='Game started; owned bake stopped'),1,1)
        assert retry_reason({'state':'STOP_REQUESTED'},1,2) is None
        print('PASS6 finite continuation refusal/preemption controls; no process started');return
    out=Path(a.out).resolve();assert out.is_relative_to(W.resolve()) and out!=W.resolve()
    ref=subprocess.check_output(['git','-C',str(R),'rev-parse',a.ref+'^{commit}']).decode().strip()
    for path in list(P.parent.glob('*.py'))+[P.parent/'inputs.json']:
        assert path.read_bytes().replace(b'\r\n',b'\n')==subprocess.check_output(['git','-C',str(R),'show',ref+':'+path.relative_to(R).as_posix()]),'Frozen producer changed'
    lock=out/'CONTINUATION_LOCK.json';fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    with os.fdopen(fd,'w',encoding='utf8') as f: json.dump({'pid':os.getpid(),'existing_pid':a.existing_pid,'source':ref,'launcher_sha256':b.sha(Path(__file__)),'created':time.time()},f)
    state={'pid':os.getpid(),'source':ref,'execution_policy_source':a.policy_ref,'state':'WAITING_FOR_OWNED_SUPERVISOR','existing_pid':a.existing_pid,'automatic_install':False,'started':time.time(),'label':a.label}
    before=completed(out)
    # At least one new verified phase is required for each RAM/time retry.
    # Bound the session by its actual unfinished workload rather than the old
    # arbitrary eight-retry cap, which stranded the export at phase99.
    total=sum(v['phases'] for v in b.read(P.parent/'inputs.json')['actions'])
    budget=max(0,total-before+1);state['resume_budget']=budget;b.write(out/'CONTINUATION.json',state)
    try:
        wait_existing(a.existing_pid)
        for attempt in range(1,budget+1):
            if (out/'CLOSED.json').exists(): state['state']='ALL_NATIVE_BANKS_CLOSED_NOT_INSTALLED';break
            if (out/'STOP').exists(): state['state']='STOP_REQUESTED';break
            job=b.read(out/'JOB.json');after=completed(out);reason=retry_reason(job,before,after)
            if not reason or time.time()-state['started']>72*3600:
                state.update(state='STOPPED_REQUIRES_REVIEW',last_job=job,phases=after);break
            assert job['source']==ref,'Foreign job source; do not resume'
            state.update(state='RESUMING_FROZEN_EXPORT',attempt=attempt,reason=reason,phases=after);b.write(out/'CONTINUATION.json',state)
            time.sleep(30);before=after
            command=[sys.executable,'-X','utf8',str(P),'--ref',ref,'--out',str(out)]
            if a.policy_ref:command=[sys.executable,'-X','utf8',str(H/'run_memory_policy.py'),'--ref',ref,'--policy-ref',a.policy_ref,'--out',str(out)]
            log=out/f'supervisor_{a.label}_resume_{attempt}.log'
            if log.exists(): raise RuntimeError('Preserve existing resume log; review before restarting continuation')
            env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false',OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='1')
            with log.open('wb') as f:
                child=subprocess.Popen(command,cwd=R,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
                state.update(supervisor_pid=child.pid);b.write(out/'CONTINUATION.json',state);state['supervisor_exit']=child.wait()
            if child.returncode and b.read(out/'JOB.json').get('finished')==job.get('finished'):
                raise RuntimeError('Supervisor failed before a new job record; preserve resume log and stop rather than reusing a stale preemption')
        else: state['state']='ALL_NATIVE_BANKS_CLOSED_NOT_INSTALLED' if (out/'CLOSED.json').exists() else 'BOUNDED_RESUMES_EXHAUSTED_REVIEW_REQUIRED'
    except BaseException as error:
        state.update(state='FAILED_REVIEW_REQUIRED',error=repr(error));raise
    finally:
        state['finished']=time.time();b.write(out/'CONTINUATION.json',state)
        if b.read(lock)['pid']==os.getpid(): lock.unlink()
if __name__=='__main__': main()
