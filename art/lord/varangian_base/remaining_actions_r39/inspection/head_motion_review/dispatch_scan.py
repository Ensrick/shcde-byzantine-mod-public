"""Exact root-granted child; original5GiB/15s/startup300s/live2GiB/600s policy."""
import argparse, hashlib, json, math, subprocess, sys, time
from pathlib import Path
OWN=Path(__file__).resolve().parent; REPO=OWN.parents[5]
sys.path.insert(0,str(REPO/'art/lord/varangian_base/remaining_actions_r39/cloth_pipeline/dispatch_v5'))
from owned_process import Windows, monitor_owned
SOURCE=Path('D:/CodexArtBackups/lord-varangian/remaining_actions_r39/inspection/body_v6/Lord_R39_Building_Inspection.blend')
BLENDER='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
def write(p,v):Path(p).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def verify():
    freeze=read(OWN/'FREEZE.json')
    assert sha(SOURCE)==freeze['source_sha256']
    for p,digest in freeze['repository_relative_dependencies'].items():
        assert sha(REPO/p)==digest,('Frozen correction dependency changed',p)
    for p,digest in freeze['external_dependencies'].items():
        assert sha(p)==digest,('Frozen external calibration changed',p)
    return freeze
def main():
    p=argparse.ArgumentParser();p.add_argument('--resource-grant',required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--job',type=Path,required=True)
    a=p.parse_args();assert a.resource_grant.strip() and not a.out.exists()
    a.job.mkdir(parents=True,exist_ok=False);verify()
    api=Windows();gate_start=time.monotonic();stable=None;gate=[];held={}
    record=dict(status='WAITING5GiB SUSTAINED15s',resource_grant=a.resource_grant,native_launches=0,
        policy=dict(startup_gib=5,stable_seconds=15,gate_seconds=300,reserve_gib=2,wall_seconds=600,threads=2,priority='BelowNormal'))
    write(a.job/'PROCESS.json',record);code=1
    try:
        while True:
            now=time.monotonic();free=api.ram();gate.append(dict(seconds=now-gate_start,available_gib=free))
            assert now-gate_start<300,'Startup300second bound; no child'
            stable=(stable if stable is not None else now) if free>=5 else None
            if stable is not None and now-stable>=15:break
            time.sleep(.5)
        verify()
        command=[BLENDER,'--background','--factory-startup',str(SOURCE),'--threads','2',
                 '--python-exit-code','1','--python',str(OWN/'build_scan.py'),'--',str(a.out)]
        record['command']=command
        with (a.job/'stdout.log').open('wb') as stdout,(a.job/'stderr.log').open('wb') as stderr,(a.job/'MEMORY.jsonl').open('w',encoding='utf-8') as trace:
            def factory():
                free=api.ram();record['actual_pre_popen_available_gib']=free
                assert free>=5 and time.monotonic()-gate_start<300,'Fresh launch policy dip; no child'
                child=subprocess.Popen(command,cwd=REPO,stdout=stdout,stderr=stderr,
                    creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
                held['child']=child;return child
            def started(value):
                record.update(value,status='RUNNING');write(a.job/'PROCESS.json',record)
                print('SLOW_SCAN_NATIVE_PID',record['owned_pid'],flush=True)
            def sample(value):trace.write(json.dumps(value,allow_nan=False)+'\n');trace.flush()
            monitor_owned(factory,api,BLENDER,api.now(),started,sample,wall_seconds=600,
                reserve_gib=2,poll_seconds=.5,clock=time.monotonic,outcome=record)
            record['monitor_returned']=True
        record['owned_child_exited']=held['child'].poll() is not None
        assert record['owned_child_exited'] and record['exit_code']==0 and record['native_launches']==1
        assert record['priority_readback']=='BelowNormal' and record['minimum_available_ram_gib_observed']>=2
        assert 0<=record['elapsed_seconds']<=600 and not any(x in record for x in ('termination','monitor_failure','exception_cleanup_owned_child_stopped'))
        verify();result=read(a.out/'RESULT.json')
        assert result['motion_samples']==len(result['rows'])==571 and sha(result['candidate'])==result['candidate_sha256']
        record['status']='COMPLETE saved571half-frame correction; pixels/cape/author review pending';code=0
    except BaseException as error:record.update(status='REFUSED/INCOMPLETE; source preserved',failure=repr(error))
    finally:
        record.update(gate_samples=gate,caller_exit_code=code,total_elapsed_with_gate_seconds=time.monotonic()-gate_start,
            owned_child_exited=bool(held and held['child'].poll() is not None),source_hash_unchanged=sha(SOURCE)==verify()['source_sha256'])
        write(a.job/'PROCESS.json',record);print(json.dumps(record,allow_nan=False),flush=True)
    return code
if __name__=='__main__':raise SystemExit(main())
