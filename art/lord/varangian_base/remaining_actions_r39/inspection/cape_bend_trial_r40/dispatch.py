"""One root-granted partial-physics child with unchanged retained-handle resource gates."""
import argparse,json,subprocess,sys,time
from pathlib import Path
OWN=Path(__file__).resolve().parent;V2=OWN.parent/'cape_inspection_r40_v2'
sys.path.insert(0,str(V2))
from case_common import c
from owned_process import Windows,monitor_owned
BLENDER='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
def main():
    p=argparse.ArgumentParser();p.add_argument('--freeze',type=Path,required=True);p.add_argument('--resource-grant',required=True);a=p.parse_args()
    assert a.resource_grant.strip();f=c.read(a.freeze);snapshot=c.sha(a.freeze);c.verify_files(f['files_sha256'])
    job=Path(f['out']).parent/'dispatch';job.mkdir(parents=True,exist_ok=False)
    api=Windows();start=time.monotonic();stable=None;record={'status':'WAITING','resource_grant':a.resource_grant,'native_launches':0,'freeze_sha256':snapshot,
        'policy':{'entry_gib':6,'stable_seconds':15,'startup_seconds':300,'reserve_gib':2,'child_seconds':600,'native_work_seconds':600,'threads':2,'priority':'BelowNormal'}}
    code=1
    try:
        while True:
            now=time.monotonic();ram=api.ram();assert now-start<300,'Startup300s exhausted; no native'
            stable=(stable if stable is not None else now) if ram>=6 else None
            c.write(job/'WAITING.json',dict(record,available_gib=ram,gate_seconds=now-start))
            if stable is not None and now-stable>=15:break
            time.sleep(.5)
        c.verify_files(f['files_sha256']);assert c.sha(a.freeze)==snapshot
        cmd=[BLENDER,'--factory-startup','-b',f['source'],'-t','2','--python-exit-code','1','--python',str(OWN/'trial.py'),'--',str(a.freeze.resolve())]
        record['command']=cmd
        with (job/'stdout.log').open('wb') as stdout,(job/'stderr.log').open('wb') as stderr,(job/'MEMORY.jsonl').open('w',encoding='utf-8') as trace:
            def factory():
                free=api.ram();record['actual_pre_popen_available_gib']=free
                assert free>=6 and time.monotonic()-start<300,'Fresh prelaunch gate refused'
                return subprocess.Popen(cmd,cwd=c.REPO,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            def started(v):record.update(v,status='RUNNING');c.write(job/'STARTED.json',record)
            def sample(v):trace.write(json.dumps(v)+'\n');trace.flush()
            monitor_owned(factory,api,BLENDER,api.now(),started,sample,wall_seconds=600,reserve_gib=2,poll_seconds=.5,clock=time.monotonic,outcome=record)
        assert record['exit_code']==0 and record['native_launches']==1 and record['priority_readback']=='BelowNormal'
        assert not any(k in record for k in ('termination','monitor_failure','exception_cleanup_owned_child_stopped'))
        assert record['minimum_available_ram_gib_observed']>=2 and record['elapsed_seconds']<=600
        c.verify_files(f['files_sha256']);assert c.sha(a.freeze)==snapshot
        result=c.read(Path(f['out'])/'TRIAL_RESULT.json');assert result['status']=='COMPLETE_PARTIAL_TRIAL_NO_PROMOTION'
        assert result['native_saves']==result['native_renders']==0 and result['native_solves']==1 and result['native_samples']==130 and result['actual_130_source_hashes_exact']
        record.update(status='COMPLETED:partial physics experiment only; no promotion',result_sha256=c.sha(Path(f['out'])/'TRIAL_RESULT.json'));code=0
    except BaseException as e:record.update(status='REFUSED',failure=repr(e))
    finally:
        record.update(caller_exit_code=code,total_with_gate_seconds=time.monotonic()-start)
        c.write(job/'COMPLETED.json',record);print(json.dumps(record),flush=True)
    return code
if __name__=='__main__':raise SystemExit(main())
