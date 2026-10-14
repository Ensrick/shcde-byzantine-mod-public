"""Explicit UNACCEPTED V20 motion draft; reuse the cleared retained-Popen Windows monitor."""
from pathlib import Path
import argparse,json,hashlib,math,subprocess,sys,time

REPO=Path('${REPO_FWD}')
OWN=REPO/'art/lord/varangian_base/remaining_actions_r39/mapping_review'
MONITOR=OWN.parent/'cloth_pipeline/dispatch_v5'
sys.path.insert(0,str(MONITOR))
from owned_process import Windows,monitor_owned
sys.path.insert(0,str(OWN))
from pending_contract_v22 import validate_pending
BLENDER=Path('C:/Program Files/Blender Foundation/Blender 4.4/blender.exe')
SOURCE=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')
SOURCE_SHA='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/mapping_review')
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def write(p,v):Path(p).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def require(value,message):
    if not value:raise RuntimeError(message)
def command(snapshot,out):
    return [str(BLENDER),'--background','--factory-startup',str(SOURCE),'--threads','2','--python-exit-code','1','--python',str(snapshot),'--',str(out)]
class StartupDip(RuntimeError):pass
def stable_gate(api,started,rows,validator,clock=time.monotonic,sleep=time.sleep):
    stable=None
    while True:
        now=clock();free=api.ram();rows.append(dict(elapsed_seconds=now-started,available_gib=free,stage='sustained'))
        require(now-started<300,'Sustained5GiB gate unavailable within300s; NO CHILD')
        stable=(stable if stable is not None else now) if free>=5 else None
        if stable is not None and now-stable>=15:
            validator();fresh=api.ram();now=clock()
            rows.append(dict(elapsed_seconds=now-started,available_gib=fresh,stage='post-validation fresh'))
            require(now-started<300,'Post-validation gate exceeded300s; NO CHILD')
            if fresh>=5:return fresh
            stable=None
        sleep(.5)
def resource_clean(r):
    minimum=r.get('minimum_available_ram_gib_observed');elapsed=r.get('elapsed_seconds')
    return (r.get('owned_child_exited') is True and r.get('priority_readback')=='BelowNormal' and
        bool(r.get('actual_native_identity')) and r.get('native_launches')==1 and
        r.get('monitor_returned') is True and
        not any(k in r for k in ('termination','monitor_failure','exception_cleanup_owned_child_stopped')) and
        isinstance(minimum,(int,float)) and math.isfinite(minimum) and minimum>=2 and
        isinstance(elapsed,(int,float)) and math.isfinite(elapsed) and 0<=elapsed<=600 and
        r.get('actual_pre_popen_available_gib',0)>=5)
def validate_package():
    package=read(OWN/'OVERHEAD_V22_POPEN_R3_FREEZE.json')
    for path,digest in package['inputs'].items():require(sha(path)==digest,'Frozen dispatcher input changed '+path)
    native=read(OWN/'OVERHEAD_V22_FREEZE.json')
    for path,digest in native['sha256'].items():require(sha(path)==digest,'Frozen V12 input changed '+path)
    require(sha(SOURCE)==SOURCE_SHA,'Protected original source changed')
    return package
def validate_output(out,exit_code):
    reference=read(out/'PREKEY_REFERENCE.json')
    require(sha(reference['prekey'])==reference['prekey_sha256'] and sha(reference['matrices'])==reference['matrices_sha256'] and sha(reference['surfaces'])==reference['surfaces_sha256'],'Changed durable complete pre-key domain')
    prekey=read(reference['prekey'])
    require(prekey['source_sha256']==SOURCE_SHA and prekey['samples']==len(prekey['rows'])==181,'Incomplete/wrong-source native phase receipt')
    require(all(r['frame']==240+i and r['source_phase']==i*.5 for i,r in enumerate(prekey['rows'])),'Missing native phase or wrong duration')
    require(sha(prekey['actual_surfaces'])==prekey['actual_surfaces_sha256'] and
        sha(prekey['source_provenance'])==prekey['source_provenance_sha256'] and
        sha(reference['matrices'])==prekey['actual_matrices_sha256'],'Changed actual native capture')
    matrices=read(reference['matrices'])
    require(matrices['source_sha256']==SOURCE_SHA and matrices['plan_sha256']==prekey['plan_sha256'] and
        len(matrices['rows'])==181,'Incomplete/misassociated actual matrix capture')
    stage=validate_pending(out,SOURCE_SHA,prekey['plan_sha256'],sha(OWN/'stage_overhead_pending_v22.py'),sha(OWN/'OVERHEAD_V22_FREEZE.json'))
    completed=read(out/'INPROCESS_COMPLETE.json');keyed=read(out/'KEYED_ACTUAL_READBACK.json')
    require(exit_code==0 and completed['status'].startswith('PENDING-AUDIT only;') and
        completed['prekey_samples']==completed['keyed_samples']==181 and completed['review_eligible'] is False and
        completed['saved_reopen_complete181'] is False,'Incomplete or mislabelled inprocess pending-stage result')
    require(completed['source_sha256']==SOURCE_SHA and completed['plan_sha256']==prekey['plan_sha256'] and
        Path(completed['pending']).resolve()==(out/'PENDING.json').resolve() and
        sha(completed['pending'])==completed['pending_sha256'],'Wrong inprocess pending/source/plan binding')
    require(Path(completed['keyed_readback']).resolve()==(out/'KEYED_ACTUAL_READBACK.json').resolve() and
        sha(completed['keyed_readback'])==completed['keyed_readback_sha256'],'Changed inprocess keyed proof')
    require(keyed['source_sha256']==SOURCE_SHA and keyed['status'].startswith('PENDING-AUDIT;') and
        len(keyed['rows'])==len(keyed['matrices'])==181,'Incomplete or mislabelled keyed proof')
    require(all(r['frame']==240+i and r['source_phase']==i*.5 and r.get('keyed_actual_geometry_identity')
        for i,r in enumerate(keyed['rows'])),'Missing keyed actual geometry phase')
    require(all(r['frame']==240+i and r['source_phase']==i*.5 for i,r in enumerate(keyed['matrices'])),
        'Missing keyed actual matrix phase')
    def critical(v):
        return v['kind'] in ('weapon_equipped_surface','weapon_nonpalm_hand_surface') or (
            v['kind']=='unclassified_arm_body_contact' and v['object'].startswith('Lord_R30_Original_Closed_Hands/'))
    require(not any(critical(v) for v in prekey['violations']+keyed['quality_RED']),'Hard physical safety violation')
    return 'PRIVATE PENDING-AUDIT STAGE; COMPLETE181 INPROCESS CHECKS ONLY; INDEPENDENT SAVED181 AUDIT REQUIRED; NO REVIEW/MOVIE'

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--resource-grant',required=True)
    args=parser.parse_args();require(bool(args.resource_grant.strip()),'Explicit root native grant required')
    validate_package()
    job=WORK/'native_overhead_pending_v22_r3';job.mkdir(exist_ok=False)
    snapshot=job/'frozen_builder.py';snapshot.write_bytes((OWN/'stage_overhead_pending_v22.py').read_bytes())
    require(sha(snapshot)==sha(OWN/'stage_overhead_pending_v22.py'),'Frozen launch copy differs')
    api=Windows();gate_start=time.monotonic();gate=[];held={}
    record=dict(status='WAITING5GiB SUSTAINED15s',resource_grant=args.resource_grant,native_launches=0,
        source_sha256=SOURCE_SHA,observer_sha256=sha(snapshot),dispatcher_sha256=sha(__file__),
        dispatcher_freeze_sha256=sha(OWN/'OVERHEAD_V22_POPEN_R3_FREEZE.json'),
        policy=dict(startup_gib=5,stable_seconds=15,gate_seconds=300,reserve_gib=2,wall_seconds=600,threads=2,priority='BelowNormal'))
    write(job/'PROCESS.json',record);code=1
    try:
        while True:
            stable_gate(api,gate_start,gate,validate_package)
            argv=command(snapshot,job/'output');record['command']=argv
            try:
                with (job/'stdout.log').open('wb') as stdout,(job/'stderr.log').open('wb') as stderr,(job/'MEMORY.jsonl').open('w',encoding='utf-8') as trace:
                    def factory():
                        free=api.ram();record['actual_pre_popen_available_gib']=free
                        gate.append(dict(elapsed_seconds=time.monotonic()-gate_start,available_gib=free,stage='immediate pre-Popen'))
                        require(time.monotonic()-gate_start<300,'Immediate startup gate exhausted300s; NO CHILD')
                        if free<5:raise StartupDip('Fresh final sample dipped; reset15s gate, NO CHILD')
                        child=subprocess.Popen(argv,cwd=REPO,stdout=stdout,stderr=stderr,
                            creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
                        held['child']=child;return child
                    def started(observation):
                        record.update(observation,status='RUNNING')
                        write(job/'PROCESS.json',record);print('OVERHEAD_NATIVE_PID',record['owned_pid'],flush=True)
                    def sample(row):trace.write(json.dumps(row,allow_nan=False)+'\n');trace.flush()
                    monitor_owned(factory,api,argv[0],api.now(),started,sample,
                        wall_seconds=600,reserve_gib=2,poll_seconds=.5,clock=time.monotonic,outcome=record)
                    record['monitor_returned']=True
                break
            except StartupDip:
                require(not held and record['native_launches']==0,'Startup retry attempted after actual child')
                require(time.monotonic()-gate_start<300,'Final startup dip exhausted300s; NO CHILD')
                continue
            except BaseException as error:
                record['monitor_failure']=repr(error);raise
        record['owned_child_exited']=held['child'].poll() is not None
        require(resource_clean(record),'Final owned resource outcome refused before completed-output')
        validate_package();record['status']=validate_output(job/'output',record['exit_code']);record['complete181_inprocess_observed']=True;record['review_eligible']=False;record['movie_ready']=False;code=0
    except BaseException as error:
        record.update(status='REFUSED/INCOMPLETE; ORIGINAL SOURCE PRESERVED',caller_failure=repr(error),complete181_inprocess_observed=False,review_eligible=False,movie_ready=False)
        # A resource refusal may preserve a private stage; never a run/audit pass.
        if (job/'output/PENDING.json').exists():
            try:
                validate_package()
                record['durable_private_pending_stage']=validate_pending(job/'output',SOURCE_SHA,
                    '46f0db2bf9905daccf79d36d15ce0c654faa805c9ddfeaa3edaad40a41cf5c02',
                    sha(OWN/'stage_overhead_pending_v22.py'),sha(OWN/'OVERHEAD_V22_FREEZE.json'))
            except BaseException as stage_error:record['private_pending_stage_invalid']=repr(stage_error)
        failure_path=job/'output/FAILURE.json'
        if failure_path.exists():
            try:
                native_failure=read(failure_path)
                record['actual_native_failure']={k:native_failure[k] for k in
                    ('type','error','completed_native_phases','source_sha256','arm_keys_written','native_saved')}
            except BaseException as evidence_error:
                record['native_failure_receipt_error']=repr(evidence_error)
    finally:
        record.update(gate_samples=gate,total_elapsed_with_gate_seconds=time.monotonic()-gate_start,caller_exit_code=code,
            owned_child_exited=bool(held and held['child'].poll() is not None),source_hash_unchanged=sha(SOURCE)==SOURCE_SHA)
        if held and record.get('exit_code') is None:record['exit_code']=held['child'].poll()
        record['clean_resource_outcome']=resource_clean(record)
        write(job/'PROCESS.json',record);print(json.dumps(record,allow_nan=False),flush=True)
    return code
if __name__=='__main__':raise SystemExit(main())
