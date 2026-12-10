"""Source-only candidate: one maintained phase0 film, stock/direct/stock.

No bank, shadow service, phase credit, packing correction or quality verdict.
The strict new stage is separately reviewed/activated by Root; current HOLD
cannot authorize this candidate merely because source/fake controls pass.
"""
import argparse
from contextlib import nullcontext
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import sys
import time
import traceback

ROOT = next(p for p in Path(__file__).resolve().parents if (p/'.git').exists())
FAST = ROOT/'runtime/cataphract-fast-export-20261102'
sys.path.insert(0,str(FAST))  # Blender --python does not guarantee the script directory on sys.path.
WORK = ROOT/'_work/cataphract-fast-export-20261102'
FROZEN = ROOT/'art/cataphract/production/full_variants_20261028'
WORKER = 'runtime/cataphract-fast-export-20261102/actor_same_film_probe.py'
STAGE, SCHEMA = 'adaptive-same-film-control', 'cat-adaptive-same-film-control-work-envelope/1'
JOB, RESIDENT, SECONDS = 6*2**30, 4*2**30, 300.
ENTRY, ACTION = 'shield_20__face_5', 'lance_walk'
QUALIFICATION_SCOPE = dict(schema='cat-original-full-group-control/1',action=ACTION,
    sourceFrame=0,facing=5,groupIndex=2,contexts=30,width=1536,height=326,target=ENTRY,
    renderJobs=3,fullPhase=False,qualityCredit=False)
SAME_FILM_SCOPE = dict(action=ACTION,phase=0,target=ENTRY,maximumContexts=30,
    renderJobs=3,labels=['A','B','A2'],samples=64,scale=2)
GPU_ENTRY_WAIT_POLICY = dict(mode='bounded-wait',maximumWaitSeconds=20,intervalSeconds=1,
    maximumQuerySeconds=1,cooperativeCheckSeconds=.25,maximumUtilizationPercent=15,
    minimumFreeMiB=8192,consecutivePassesAfterDefer=2)
CACHE = WORK/'prepared/references.cpr'
CACHE_SHA = '9b4fa9d283106073ecbe381ffc21c36e2f3eccd84ed0d55395b35be4512f92fb'
ORACLE = WORK/'image_key_oracle_20261103T064321Z/numeric/ORACLE.json'
OUTPUT_BUDGET, LOG_BUDGET, REPORT_RESERVE = 96*2**20, 8*2**20, 2*2**20


def need(value, message):
    if not value: raise RuntimeError(message)


def save(path, value, *, max_bytes=REPORT_RESERVE):
    raw=(json.dumps(value, allow_nan=False, sort_keys=True, separators=(',', ':'))+'\n').encode()
    need(type(max_bytes)is int and max_bytes in(REPORT_RESERVE,4*2**20) and len(raw)<=max_bytes,
        'Bounded diagnostic JSON required')
    with Path(path).open('xb') as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return dict(path=str(path), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def file_sha(path):
    digest=hashlib.sha256()
    with Path(path).open('rb')as stream:
        for block in iter(lambda:stream.read(2**20),b''):digest.update(block)
    return digest.hexdigest()


def acknowledge_result(gate,result):
    """ACK requested cleanup; the parent independently retires natural completion."""
    clean=result['cleanup']['complete']is True and not result['cleanup_errors']
    if clean and (result['yielded_for_memory']is True or result['complete']is True and gate.request is not None):
        gate.acknowledge_cleanup(result['cleanup'],checkpoint=None)
        return True
    return False


def validate_gpu_entry_wait_policy(hold, *, keeper14=False, depth_arm=None):
    value=hold.get('gpuEntryWait')
    selected=hold.get('gpuScheduling')
    if (type(selected)is dict and selected.get('priorityClass')==0
            or type(value)is dict and value.get('mode')=='owned-idle'):
        from ordinary_profiles import selected_gpu_scheduling
        need(depth_arm in ('original','current') and keeper14 is False,
            'Idle GPU entry requires an explicit standard original-depth14 arm')
        need(selected_gpu_scheduling(hold)is not None,'Exact selected Idle GPU entry required')
        return
    need(type(value)is dict and value.keys()==GPU_ENTRY_WAIT_POLICY.keys()
        and all(type(value[key])is type(expected)and value[key]==expected
                for key,expected in GPU_ENTRY_WAIT_POLICY.items()),'Exact bounded GPU entry wait permit required')


def wait_gpu_entry(check,query,report,*,clock=time.monotonic,sleep=time.sleep,idle_proof=None):
    """One initial query or finite recovery; no render, allocation or poll writes."""
    from catalogue_slice_probe import GpuEntryDeferred
    began=clock();deadline=began+20.;next_query=began;streak=0;waiting=False;executable=None;last_sample={}
    report.update(state='checking',maximum_wait_seconds=20.,interval_seconds=1.,samples=[])
    def pause_until(target):
        while True:
            check('gpu_entry_wait')
            remaining=min(target,deadline)-clock()
            if remaining<=0:return
            sleep(min(.25,remaining))
    for unused in range(20):
        pause_until(next_query)
        check('before_gpu_entry_query');now=clock()
        if now>=deadline:break
        failure=None
        try:sample=query(timeout=min(1.,deadline-now))
        except GpuEntryDeferred as error:
            failure=error;sample=error.sample
        last_sample=json.loads(json.dumps(sample,allow_nan=False))
        row=dict(query_started_seconds=now-began,sample=last_sample,
            reason='entry-predicate-passed'if failure is None else failure.reason,
            recoverable=False if failure is None else failure.recoverable)
        report['samples'].append(row)
        if failure is not None and failure.recoverable is not True:
            report.update(state='fatal',seconds=clock()-began);raise failure
        identity=json.dumps(sample.get('executable'),sort_keys=True,allow_nan=False)
        need(type(sample.get('executable'))is dict,'GPU entry query executable proof required')
        if executable is None:executable=identity
        elif executable!=identity:
            report.update(state='fatal',seconds=clock()-began)
            raise GpuEntryDeferred('GPU-query-identity-changed-between-observations',sample)
        check('after_gpu_entry_query')
        if clock()>=deadline:break
        accepted=failure is None
        if idle_proof is not None:
            need(0<=clock()-now<=1.,'Selected Idle GPU observation aged before admission')
            accepted=idle_proof.admits(sample,failure)
        if accepted:
            streak+=1
            if not waiting or streak>=2:
                if idle_proof is not None:
                    sample=idle_proof.first_admission(sample)
                    need(0<=clock()-now<=1.,'Selected Idle GPU observation aged during priority proof')
                    report['gpu_scheduling']=sample['ownedIdleGpu']
                report.update(state='admitted',seconds=clock()-began,consecutive_passes=streak)
                return sample
        else:waiting=True;streak=0
        next_query=now+1.
    pause_until(deadline)
    check('gpu_entry_wait_exhausted')
    report.update(state='deferred',seconds=clock()-began,consecutive_passes=streak)
    raise GpuEntryDeferred('bounded-GPU-entry-recovery-wait-exhausted',last_sample,
        recoverable=True,wait_exhausted=True)


class OwnedIdleGpuProof:
    """Read-only proof for this explicitly selected ordinary renderer.

    The parent owns setting priority and the retained Job handles. This actor
    uses only its current-process pseudo-handle, renews the pinned scope, and
    never treats serialized handles or priority inheritance as authority.
    A first-film receipt belongs to this instance; it cannot authorize a new
    scene or replace the caller's guarded same-scene repeat checks.
    """
    def __init__(self,hold,start_token,*,depth_arm,api=None,clock=time.perf_counter):
        from ordinary_profiles import selected_gpu_scheduling,exact
        from raw_float_mode import pinned,read_regular
        self.selection=selected_gpu_scheduling(hold)
        need(self.selection is not None and depth_arm in ('original','current'),
            'Explicit standard depth arm required for Idle self-readback')
        token=json.loads(pinned(start_token,16384)) if type(start_token)is dict else json.loads(read_regular(start_token,16384))
        need(token.get('pid')==os.getpid() and type(token.get('pid'))is int
            and type(token.get('supervisorPid'))is int and token['supervisorPid']==os.getppid()
            and exact(token.get('gpuScheduling'),self.selection),'START must bind this renderer and exact Idle selection')
        proof=token.get('gpuSchedulingProof')
        keys={'schema','pid','process_handle','job_handle','identity','priority_class','native_api','scope','measuredAt'}
        need(type(proof)is dict and set(proof)==keys
            and proof.get('schema')=='cat-owned-process-gpu-priority/1'
            and proof.get('native_api')=='D3DKMTSet/GetProcessSchedulingPriorityClass'
            and type(proof.get('pid'))is int and proof['pid']==os.getpid()
            and type(proof.get('priority_class'))is int and proof['priority_class']==0,
            'START requires the actual retained renderer Idle proof')
        self.clock=clock;self.scope_pin=json.loads(json.dumps(proof['scope'],allow_nan=False))
        self.scope=json.loads(pinned(self.scope_pin,131072))
        need(selected_gpu_scheduling(hold,self.scope)==self.selection
            and self.scope['owner']==hold['ordinaryDiagnosticOwner']
            and self.scope['sourceRef']==hold.get('authoritySource')==hold.get('runtimeSourceRef')==hold.get('actorSourceRef'),
            'START scope must match this actor HOLD and committed source')
        helper=FAST/'gpu_process_priority.py'
        need(file_sha(helper)==self.selection['helperSha256'],'Selected GPU helper bytes changed before import')
        import gpu_process_priority as priority
        need(Path(priority.__file__).resolve()==helper.resolve(),'Exact selected GPU-priority helper module required')
        self.api=priority.NativeApi() if api is None else api
        self.handle=self.api.k.GetCurrentProcess()
        self.identity=self.api.identity(self.handle)
        need(type(proof.get('identity'))is dict and exact(proof['identity'],self.identity)
            and self.identity.get('pid')==os.getpid() and self.identity.get('live')is True
            and type(self.identity.get('creation_filetime'))is int and self.identity['creation_filetime']>0,
            'START priority proof must identify this live renderer creation')
        measured=proof.get('measuredAt')
        need(type(measured)in(int,float) and math.isfinite(measured) and 0<=clock()-measured<=1.,
            'START GPU-priority proof is stale or invalid')
        self.admission=None
        self.record=dict(readbacks=0,last=None,scope=self.scope_pin,
            limitation='Process setting only; CUDA/OptiX scheduling and desktop latency remain unqualified')
        self.readback('post_START')

    def readback(self,where):
        from raw_float_mode import pinned
        began=self.clock()
        need(json.loads(pinned(self.scope_pin,131072))==self.scope,'Selected Idle scope changed')
        before=self.api.identity(self.handle);value=self.api.query(self.handle);after=self.api.identity(self.handle)
        need(before==after==self.identity and type(value)is int and value==0,
            'Own renderer GPU priority or creation identity changed')
        ended=self.clock()
        need(0<=ended-began<=1.,'Own GPU-priority readback exceeded freshness bound')
        row=dict(selection=dict(self.selection),identity=dict(self.identity),priority_class=value,
            measuredAt=ended,scope=dict(self.scope_pin),read_only=True)
        self.record.update(readbacks=self.record['readbacks']+1,last=dict(where=where,proof=row))
        return row

    def admits(self,sample,failure):
        """Only the existing sampler's fully validated busy observation relaxes15."""
        from catalogue_slice_probe import GPU_NAME,SMI_PATH
        need(type(sample)is dict and sample.get('name')==GPU_NAME
            and all(type(sample.get(k))is int for k in ('totalMiB','freeMiB','utilizationPercent'))
            and 0<sample['totalMiB'] and 0<=sample['freeMiB']<=sample['totalMiB'] and 0<=sample['utilizationPercent']<=100
            and type(sample.get('seconds'))in(int,float) and math.isfinite(sample['seconds']) and 0<=sample['seconds']<=1.,
            'Selected Idle admission requires coherent bounded GPU counters')
        executable=sample.get('executable')
        need(type(executable)is dict and set(executable)=={'path','bytes','sha256'}
            and executable['path']==str(SMI_PATH) and type(executable['bytes'])is int and executable['bytes']>0
            and type(executable['sha256'])is str and re.fullmatch('[0-9a-f]{64}',executable['sha256'])is not None,
            'Selected Idle admission requires the authenticated query executable')
        if failure is not None:
            need(failure.wait_exhausted is False and failure.recoverable is True
                and failure.reason in ('GPU-busy','busy-and-low-headroom','insufficient-VRAM-headroom'),
                'Unknown GPU entry rejection cannot authorize Idle work')
            expected=('busy-and-low-headroom' if sample['freeMiB']<8192 and sample['utilizationPercent']>15 else
                'insufficient-VRAM-headroom' if sample['freeMiB']<8192 else 'GPU-busy' if sample['utilizationPercent']>15 else None)
            need(failure.reason==expected,'GPU rejection reason does not match validated counters')
            if failure.reason!='GPU-busy':return False
        else:
            need(sample['utilizationPercent']<=15,'Busy admission requires the actual recoverable predicate rejection')
        need(sample['freeMiB']>=8192,'Selected Idle admission requires the startup8GiB VRAM floor')
        self.readback('gpu_entry_admission')
        return True

    def first_admission(self,sample):
        need(self.admission is None,'One first-film Idle admission per renderer')
        value=json.loads(json.dumps(sample,allow_nan=False))
        value['ownedIdleGpu']=self.readback('first_film_admitted')
        self.admission=json.loads(json.dumps(value,allow_nan=False))
        return value

    def validate_first(self,first):
        from ordinary_profiles import exact
        need(self.admission is not None and exact(first,self.admission),
            'Resident repeat requires this renderer first-film Idle admission')
        need(first['ownedIdleGpu']['selection']==self.selection
            and first['ownedIdleGpu']['identity']==self.identity,'First-film Idle proof identity changed')
        return self.readback('resident_repeat_admission')


def idle_gpu_proof(hold,start_token,*,depth_arm):
    """Default roles add no native calls; only the closed opt-in loads helpers."""
    selected=hold.get('gpuScheduling')
    if type(selected)is not dict or selected.get('priorityClass')!=0:return None
    return OwnedIdleGpuProof(hold,start_token,depth_arm=depth_arm)


def record_gpu_entry_deferral(error,result):
    deferred_type=getattr(sys.modules.get('catalogue_slice_probe'),'GpuEntryDeferred',None)
    if not isinstance(deferred_type,type)or not isinstance(error,deferred_type):return False
    result['gpu_entry_deferral']=json.loads(json.dumps(error.diagnostic,allow_nan=False))
    control=result.get('control')
    clean_defer=(error.recoverable is True and error.wait_exhausted is True and type(control)is dict
        and type(control.get('actual_bpy_jobs'))is int and control['actual_bpy_jobs']==0)
    if clean_defer:result.update(actual_render_calls=0,actual_bpy_jobs=0)
    return clean_defer


def memory_budget(hold, *, keeper14=False, depth_arm=None):
    """One explicit ordinary depth preset; default/keeper retain their limits.

    Private commitment limits and the conservative resident estimate are distinct.
    The immutable profile is loaded only for the already-selected depth diagnostic,
    preserving the default worker's existing source domain and budget.
    """
    if depth_arm is None:
        need('ordinaryMemoryPreset' not in hold,
            'Default/keeper worker cannot inherit the tight-memory preset')
        return JOB,RESIDENT
    need(not keeper14,'Tight memory cannot mix diagnostic selectors')
    from ordinary_profiles import memory_profile_for_actor
    profile=memory_profile_for_actor(hold,depth_arm=depth_arm)
    return (JOB,RESIDENT) if profile is None else (profile.limits['innerJobBytes'],profile.resident_bytes)


def authorize(*, keeper14=False, depth_arm=None, phase1_team=None, phase2_coverage=None):
    need(depth_arm in (None,'original','current') and not (keeper14 and depth_arm is not None),
        'One explicit diagnostic selection required')
    need(type(keeper14)is bool, 'Keeper14 selection must be an exact bool')
    need(phase1_team is None or (type(phase1_team) is str and not keeper14 and depth_arm is None),
         'Phase 1 TEAM requires an exclusive diagnostic selection')
    need(phase2_coverage is None or (type(phase2_coverage) is str and not keeper14
         and depth_arm is None and phase1_team is None), 'Phase 2 coverage requires an exclusive selection')
    qualification, films = QUALIFICATION_SCOPE, SAME_FILM_SCOPE
    if keeper14:
        from keeper14_control import QUALIFICATION_SCOPE as qualification, SAME_FILM_SCOPE as films
    elif depth_arm is not None:
        from original_depth14_control import QUALIFICATION_SCOPE as qualification, SAME_FILM_SCOPE as films
    import resource_safety as safety
    from action_export import authorize_metadata_reference
    hold=safety.require_released_hold();env=safety.load_work_envelope(hold)
    if phase1_team is not None:
        from ordinary_profiles import phase1_profile_for_actor
        selected = phase1_profile_for_actor(hold, phase1_team)
        qualification, films = selected.qualification, selected.films
    else:
        need('phase1Team' not in hold, 'Different actor roles cannot inherit phase 1 TEAM authority')
    if phase2_coverage is not None:
        from ordinary_profiles import phase2_profile_for_actor
        selected = phase2_profile_for_actor(hold, phase2_coverage)
        qualification, films = selected.qualification, selected.films
    else:
        need('phase2Coverage' not in hold, 'Different actor roles cannot inherit phase 2 coverage authority')
    if depth_arm is not None:
        from ordinary_profiles import depth_profile_for_actor
        selected=depth_profile_for_actor(hold,depth_arm)
        qualification,films=selected.qualification,selected.films
    else:
        need('originalDepth14Arm' not in hold, 'Other actor roles cannot inherit a single depth arm')
    record=hold['workEnvelope']
    need(record['stage']==STAGE and record['schema']==SCHEMA and env.workers.keys()=={WORKER}, 'Sole reviewed same-film stage required')
    scope=hold.get('qualificationScope')
    need(type(scope)is dict and scope.keys()==qualification.keys()
        and all(type(scope[key])is type(value) and scope[key]==value for key,value in qualification.items()),
        'Exact full-original30 qualification scope required')
    scope=hold.get('sameFilmScope')
    need(type(scope)is dict and scope.keys()==films.keys()
        and all(type(scope[key])is type(value) and scope[key]==value for key,value in films.items()),
        'Exact full-original30 same-film authority required')
    need('residentWindow'not in hold,'Same-film diagnostic cannot inherit an export window')
    if keeper14:
        need(hold.get('keeper14')is True and all(key not in hold for key in
            ('rawFloatWitness','rawFloatOwner','rawA0Authority','ordinaryResidentOwner')),
            'Separate ordinary keeper diagnostic scope; no resident2/Raw authority reuse')
        from keeper14_control import REFERENCE_RELATIVE, REFERENCE_BYTES, REFERENCE_SHA256
        need(hold.get('keeper14Reference')==dict(path=str(ROOT/REFERENCE_RELATIVE),
            bytes=REFERENCE_BYTES,sha256=REFERENCE_SHA256), 'Exact known old-reference packet association required')
    if depth_arm is not None:
        need(hold.get('originalDepth14')is True and all(key not in hold for key in
            ('rawFloatWitness','rawFloatOwner','rawA0Authority','ordinaryResidentOwner')),
            'Separate ordinary original-depth diagnostic; no resident2/Raw reuse')
        from original_depth14_control import REFERENCE_RELATIVE, REFERENCE_BYTES, REFERENCE_SHA256
        need(hold.get('originalDepth14Reference')==dict(path=str(ROOT/REFERENCE_RELATIVE),
            bytes=REFERENCE_BYTES,sha256=REFERENCE_SHA256), 'Exact original-depth reference association required')
    validate_gpu_entry_wait_policy(hold,keeper14=keeper14,depth_arm=depth_arm)
    need(type(hold.get('cyclesConcurrentStatesFactor'))is str and hold['cyclesConcurrentStatesFactor']=='0.25'
        and os.environ.get('CYCLES_CONCURRENT_STATES_FACTOR')=='0.25', 'Exact child-only quarter-state factor required')
    need(Path(__file__).resolve()==ROOT/WORKER, 'Published exact same-film worker required')
    job_budget,resident_estimate=memory_budget(hold,keeper14=keeper14,depth_arm=depth_arm)
    env.validate_pilot(budget=job_budget,resident=resident_estimate,timeout=SECONDS,worker=WORKER,
        worker_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),blender_threads=2,
        cycles_allocation_log=True,bank_capability=None)
    authorize_metadata_reference(hold,ORACLE)
    return hold


def finalize_result(result, *, process_exit_retirement=False):
    """Separate numeric observations from required native process retirement.

    Original-depth retains its TiledCapture until actual process exit. The parent
    must positively wait/reap that child and prove its owned tree empty before
    credit or the current arm. Other roles retain their in-process contract.
    """
    clean=not result['cleanup_errors']
    observed=bool(result['complete']and not result['errors']and clean)
    result['cleanup']=dict(complete=clean,remaining_owned_resources=0 if clean else None,
        errors=list(result['cleanup_errors']))
    result['complete']=observed;result['experiment_complete']=observed
    if process_exit_retirement:
        result.update(complete=False,numeric_observation_complete=observed,
            worker_retirement_required=True)
        result['cleanup'].update(complete=False,remaining_owned_resources=None,pendingProcessExit=True)
    return result


def parse(argv):
    parser=argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--source-ref',required=True)
    selection=parser.add_mutually_exclusive_group()
    selection.add_argument('--keeper14',action='store_true',help='Separately released ordinary six-film diagnostic')
    selection.add_argument('--depth-arm',choices=('original','current'),
        help='One of two separately supervised original-depth processes')
    selection.add_argument('--phase1-team', help='Exact retained-owner phase 1 TEAM film')
    selection.add_argument('--phase2-coverage', help='Exact affected walking frame 2 film')
    for name in ('out','scratch','start-token'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args(argv)
    need(re.fullmatch('[0-9a-f]{40}',args.source_ref) is not None,'Immutable source commit required')
    return args


def owned_capture_scratch(out):
    """Keep the frozen constructor's native scratch boundary unchanged."""
    from action_export import NATIVE,validate_scratch
    need(re.fullmatch(r'actor_same_film_[0-9]{8}T[0-9]{6}Z',out.parent.name)is not None,
        'Exact supervised same-film run identity required for native scratch')
    parent=NATIVE/'fast_pilot_scratch'/out.parent.name
    need(not parent.exists(),'Preserve prior native scratch; fresh run identity required')
    native=validate_scratch(parent/'scratch',out)
    need(native.drive.casefold()==out.drive.casefold(),'Native scratch must share the admitted output volume')
    return native


def preload_film_helpers():
    """Authenticate these exact lazy dependencies before the constructor seal."""
    import catalogue_repeat_probe,pool_readback
    return (catalogue_repeat_probe.__name__,pool_readback.__name__)


def array_stats(np, array):
    need(array.dtype==np.float32 and array.flags.c_contiguous and np.isfinite(array).all(),'Exact finite F32 field required')
    return dict(shape=list(array.shape),bytes=array.nbytes,sha256=hashlib.sha256(memoryview(array).cast('B')).hexdigest(),
        minimum=float(array.min()),maximum=float(array.max()),mean=float(array.mean(dtype=np.float64)))


def compare_array(np, left, right):
    need(left.dtype==right.dtype and left.shape==right.shape,'Same-field layout required')
    bits=values=0;maximum=0.
    a,b=left.reshape(-1),right.reshape(-1)
    for offset in range(0,a.size,65536):
        x,y=a[offset:offset+65536],b[offset:offset+65536]
        bits+=int(np.count_nonzero(x.view('u'+str(x.dtype.itemsize))!=y.view('u'+str(y.dtype.itemsize))))
        values+=int(np.count_nonzero(x!=y))
        maximum=max(maximum,float(np.max(np.abs(x.astype(np.float64)-y.astype(np.float64)))))
    return dict(elements=a.size,bit_changes=bits,numeric_changes=values,maximum_absolute_difference=maximum)


def witness_comparison(first, last):
    """Cache residency is observed, never mislabelled full input identity."""
    from catalogue_repeat_probe import StagedInputWitness
    left,right=json.loads(first.raw),json.loads(last.raw)
    changes=first.compare(last)
    cache=[]
    for value in (left,right):
        cache.append([row.pop('has_data') for row in value.get('film_target_images',[])])
    stable=StagedInputWitness(left,dict(first.populations),max_bytes=first.max_bytes).compare(
        StagedInputWitness(right,dict(last.populations),max_bytes=last.max_bytes))
    need(stable['observed_equal'],'Camera/object/material/UV/coordinate/ray/sampler inputs changed')
    return dict(passive=changes,required_inputs_equal=True,cache_has_data_before=cache[0],cache_has_data_after=cache[1],
        cache_state_equal=cache[0]==cache[1],full_evaluated_identity_proven=False)


class SameFilm:
    """Observer of one existing arm; never calls staging between its3jobs."""
    NAMES=('rgba','aid','weight','team')

    def __init__(self,cap,np,out,plan,boxes,*,witness,stock,manager,guard,check,encode,quantize):
        self.cap,self.np,self.out,self.plan,self.boxes=cap,np,Path(out),plan,boxes
        self.witness,self.stock,self.manager,self.guard,self.check=witness,stock,manager,guard,check
        self.encode,self.quantize=encode,quantize
        self.before_a=None;self.active=None;self.completed=False
        self.result=dict(complete=False,jobs=[],witnesses=[],input_comparisons=[],target={},comparisons={},
            fixed_entry=ENTRY,actual_bpy_jobs=0,stage_calls=1,full_evaluated_identity_proven=False)
        full_group=(getattr(cap,'max_contexts',None)==30 and cap.full_source is True and type(cap.phase)is int and cap.phase==0
            and tuple(row[0]for row in plan.placements)==tuple(key+'__face_5'for key in cap.render_keys[44:])
            and len(plan.placements)==30 and (plan.width,plan.height)==(1536,326))
        need(any(row[0]==ENTRY for row in plan.placements) and (1<=len(plan.placements)<=8 or full_group)
            and plan.width*plan.height<=2**20,'Exactly one existing bounded target film required')
        self.full_group=full_group
        # One compressedA/Bpair + one stockEXR transient, logs, witnesses and report.
        need(84*plan.width*plan.height+32*2**20<=OUTPUT_BUDGET,'Same-film worst-case output forecast exceeds96MiB')

    def observe(self,label):
        value=self.witness();pin=save(self.out/('INPUT_'+label+'.json'),json.loads(value.raw),
            max_bytes=4*2**20 if self.full_group else REPORT_RESERVE)
        self.result['witnesses'].append(dict(label=label,pin=pin,receipt=value.record(),
            intentional_engine_flags={key:getattr(self.cap.s.render,key) for key in
                ('engine','use_compositing','use_sequencer','use_persistent_data')}))
        return value

    def begin(self,label):
        self.check('before_'+label)
        nonce=str(os.getpid())+'-'+str(time.time_ns())
        self.result['jobs'].append(dict(label=label,nonce=nonce))
        print('CAT_CATALOGUE_FILM_BEGIN '+nonce,file=sys.stderr,flush=True)

    def end(self):
        print('CAT_CATALOGUE_FILM_END '+self.result['jobs'][-1]['nonce'],file=sys.stderr,flush=True)
        self.result['actual_bpy_jobs']+=1

    def stage(self,name,**metadata):
        if name=='pre_render':
            need(self.before_a is None,'Only one staging/render-arm dispatch allowed')
            self.before_a=self.observe('A_before');self.begin('A')
        if name=='after_field_read':self.end()

    def target(self,label,fields):
        np=self.np;entry,px,py=next(row for row in self.plan.placements if row[0]==ENTRY)
        left,top,w,h=self.boxes[entry]
        rgba=fields.rgba[py:py+h,px:px+w];alpha=rgba[:,:,3]
        aid,weight,raw_team=(value[py:py+h,px:px+w]for value in fields[1:])
        covered=alpha>0;need(covered.any()and np.all(weight[covered]>0),'Target native coverage required')
        depth=np.divide(aid,weight,out=np.full_like(alpha,np.inf),where=weight>0)
        eligible=np.divide(raw_team,weight,out=np.zeros_like(alpha),where=weight>0)
        team=np.clip(eligible,0,1)*alpha
        packet,info=self.encode(rgba,depth,team,(left,top));path=self.out/('TARGET_'+label+'.cly')
        with path.open('xb') as stream:stream.write(packet)
        opaque=alpha==1
        raw={}
        for name,value in (('aid',aid),('weight',weight),('team',raw_team)):
            raw[name]=dict(minimum=float(value[covered].min()),maximum=float(value[covered].max()),
                covered_mean=float(value[covered].mean(dtype=np.float64)),
                opaque_mean=float(value[opaque].mean(dtype=np.float64))if opaque.any()else None)
        self.result['target'][label]=dict(packet=dict(path=str(path),bytes=len(packet),sha256=hashlib.sha256(packet).hexdigest()),
            info=info,covered=int(covered.sum()),opaque=int(opaque.sum()),raw=raw,
            normalized_opaque_team_mean=float(team[opaque].mean(dtype=np.float64))if opaque.any()else None)
        channels=np.concatenate((rgba,team[:,:,None]),axis=2).astype(np.float16)
        codes=np.full(alpha.shape,65535,np.uint16);codes[covered]=self.quantize(depth[covered])
        return channels,codes

    def __call__(self,first):
        need(self.before_a is not None and not self.completed,'One stock observer required')
        np=self.np;after_a=self.observe('A_after')
        self.result['input_comparisons'].append(witness_comparison(self.before_a,after_a))
        self.result['fields_A']={name:array_stats(np,value)for name,value in zip(self.NAMES,first)}
        a_target=self.target('A',first)
        self.check('before_direct_entry')
        with self.manager() as direct:
            self.active=direct;before_b=self.observe('B_before')
            self.result['input_comparisons'].append(witness_comparison(after_a,before_b));self.begin('B')
            second,job=direct.render('pbr2x',(self.plan.width,self.plan.height));self.end()
            need(type(job)is dict and job.get('sequence')==1 and job.get('render_calls')==job.get('finish_calls')==1
                and job.get('errors')==[] and job.get('diagnostic_compositor')is False,'One actual default direct render/finish required')
            self.result['jobs'][-1]['direct_receipt']=job
            after_b=self.observe('B_after');self.result['input_comparisons'].append(witness_comparison(before_b,after_b))
            self.result['fields_B']={name:array_stats(np,value)for name,value in zip(self.NAMES,second)}
            self.result['comparisons']['A_B_raw']={name:compare_array(np,a,b)for name,a,b in zip(self.NAMES,first,second)}
            b_target=self.target('B',second)
            self.result['comparisons']['A_B_encoded_target']=[compare_array(np,a,b)for a,b in zip(a_target,b_target)]
            archive=self.out/'FILM_A_B.npz'
            with archive.open('xb')as stream:
                np.savez_compressed(stream,**{label+'_'+name:value for label,fields in(('A',first),('B',second))
                    for name,value in zip(self.NAMES,fields)})
            self.result['archive']=dict(path=str(archive),bytes=archive.stat().st_size,
                sha256=file_sha(archive))
            del second
        self.result['direct_scope']=direct.record
        self.active=None
        before_a2=self.observe('A2_before');self.result['input_comparisons'].append(witness_comparison(after_b,before_a2))
        self.begin('A2');third=self.stock();self.end()
        after_a2=self.observe('A2_after');self.result['input_comparisons'].append(witness_comparison(before_a2,after_a2))
        self.result['fields_A2']={name:array_stats(np,value)for name,value in zip(self.NAMES,third)}
        self.result['comparisons']['A_A2_raw']={name:compare_array(np,a,b)for name,a,b in zip(self.NAMES,first,third)}
        c_target=self.target('A2',third)
        self.result['comparisons']['A_A2_encoded_target']=[compare_array(np,a,b)for a,b in zip(a_target,c_target)]
        self.result['comparisons']['B_A2_encoded_target']=[compare_array(np,a,b)for a,b in zip(b_target,c_target)]
        with np.load(self.out/'FILM_A_B.npz',allow_pickle=False)as archive:
            self.result['comparisons']['B_A2_raw']={}
            for name,value in zip(self.NAMES,third):
                retained=archive['B_'+name]
                need(array_stats(np,retained)==self.result['fields_B'][name],'RetainedBfield changed')
                self.result['comparisons']['B_A2_raw'][name]=compare_array(np,retained,value)
                del retained
        del third,a_target,b_target,c_target
        need(self.result['actual_bpy_jobs']==3,'Exactly three actual render jobs required')
        self.completed=True;self.result['complete']=True


def run_film(cap,np,bpy,cycles,out,*,check,guard,stage,gpu_check,report):
    from actor_film_witness import film_witness
    from hybrid_probe import shader_signature
    from persistent_join import fields as mesh_fields
    from native_scale_probe import PixelScale
    from pool_readback import DirectPoolReadback
    from native_packet import encode,quantize_depth_mm
    from original_group_layout import OriginalGroupLayout
    cap.restore_single();camera=PixelScale(cap);camera.set(2)
    control=None;saved=None;original_stage=cap.stage
    try:
        plan,boxes,offsets,layout=OriginalGroupLayout(cap).replay(full_group=True)
        group=[entry for entry,_,_ in plan.placements]
        need(cap.max_contexts==30 and len(group)==30 and len(set(group))==30
            and tuple(group)==tuple(key+'__face_5' for key in cap.render_keys[44:])
            and tuple(offsets.values())==tuple(range(0,3000,100))
            and offsets[ENTRY]==2100 and (plan.width,plan.height)==(1536,326),
            'Exact original third30-case phase0/facing5/1536x326 film required')
        report['original_layout_replay']=layout
        report['offset_diagnostic']=dict(mode='original-full-group-default-dense-offsets',offsets=offsets,
            clip_end=3400,default_render_arm_offsets=True,current_xy_and_film_unchanged=False,
            original_raster_reproduced=False,diagnostic_target_offset=2100)
        report['qualification_scope']=dict(QUALIFICATION_SCOPE)
        report['film_topology']=dict(selection='All original third-group participants at replayed original placements',
            whole_phase_cache_history_reproduced=False,original_group_index=2,original_group_cases=30,
            full_group_participation=True,placements=[list(row)for row in plan.placements],
            before_staging=cap.stats(),material_cache_before=len(cap.tile_mats),
            geometry_cache_before=len(cap.tile_geometry))
        cap._stage_pool(group);saved=cap._field_layout()
        report['film_topology'].update(after_staging=cap.stats(),material_cache_staged=len(cap.tile_mats),
            geometry_cache_staged=len(cap.tile_geometry))
        def stock():
            check('before_stock_repeat')
            need(cap.s.render.engine=='CYCLES','Stock engine must restore before A2')
            with bpy.context.temp_override(scene=cap.s,view_layer=cap.s.view_layers[0]):
                bpy.context.view_layer.update();bpy.ops.render.render(scene=cap.s.name,layer=cap.s.view_layers[0].name,write_still=False)
            return cap.reader.read_native({name:cap._owned_field(name)for name in('rgba','zaid','weight','team')},(plan.width,plan.height))
        control=SameFilm(cap,np,out,plan,boxes,
            witness=lambda:film_witness(cap,plan,boxes,np=np,fields_fn=mesh_fields,shader_fn=shader_signature,max_bytes=4*2**20),
            stock=stock,manager=lambda:DirectPoolReadback(cap,'pbr2x',guard),guard=guard,check=check,
            encode=encode,quantize=quantize_depth_mm)
        report['control']=control.result  # Retain diagnostics even if any arm/guard raises.
        def observed(name,**metadata):
            stage(name,**metadata)
            if name=='pre_render':
                entry_wait={};control.result['gpu_entry_wait']=entry_wait
                control.result['fresh_gpu_entry']=wait_gpu_entry(check,gpu_check,entry_wait)
            control.stage(name,**metadata)
        cap.stage=observed
        with bpy.context.temp_override(scene=cap.s,view_layer=cap.s.view_layers[0]):
            records,arm=cap._render_arm(plan,boxes,'pbr2x',{entry:i for i,entry in enumerate(group)},field_observer=control)
        del records
        # Reuse the existing public engine-switch/free scope to release stockA2
        # persistent data. This creates no fourth render job or manual session.
        control.result.update(original_group_index=2,full_group_participation=True,arm=arm,
            scheduled_arms=1,actual_render_calls=3)
        return control.result
    finally:
        cap.stage=original_stage
        try:
            if control is not None and control.active is not None:control.active.close()
            if cap.s.render.engine=='CYCLES':
                with DirectPoolReadback(cap,'pbr2x',guard) as release:pass
                if control is not None:control.result['stock_release_scope']=release.record
            from cycles_readback import registered_engine,ENGINE_ID
            need(registered_engine(bpy,ENGINE_ID)is None,'Readback class remains; preserve capture')
            if control is not None:control.result['stock_final_release']=True
        finally:
            if saved is not None:cap._field_layout(saved)
            cap.restore_single();camera.restore()


def main(argv=None):
    args=parse(argv if argv is not None else sys.argv[sys.argv.index('--')+1:])
    authority_args = dict(keeper14=args.keeper14, depth_arm=args.depth_arm, phase1_team=args.phase1_team)
    if args.phase2_coverage is not None:
        authority_args['phase2_coverage'] = args.phase2_coverage
    authorize(**authority_args)
    from material_probe import await_start
    await_start(args.start_token);authority=authorize(**authority_args)
    coverage = args.phase2_coverage is not None
    film_history = args.phase2_coverage == 'phase2-coverage-film-history'
    warm_prefix = film_history or args.phase2_coverage == 'phase2-coverage-warm-prefix'
    single_film = authority['qualificationScope'] if args.phase1_team is not None or coverage else None
    original_film = single_film is not None and single_film['arm'] == 'original'
    process_exit_retirement = args.depth_arm == 'original' or original_film
    idle=idle_gpu_proof(authority,args.start_token,depth_arm=args.depth_arm)
    job_budget,resident_estimate=memory_budget(authority,keeper14=args.keeper14,depth_arm=args.depth_arm)
    began=time.monotonic()
    if argv is None:
        split=sys.argv.index('--')
        need(sys.argv[1:split]==['--background','--factory-startup','-t','2','--python-exit-code','1',
            '--debug-cycles','--verbose','3','--python',str(Path(__file__).resolve())],
            'Exact factory-startup/CLI2/native device log3 command required')
    from pressure_gate import PressureGate
    gate=PressureGate.from_start(args.start_token)
    from catalogue_thread_role import Cpu1ToGpu2Role
    role=Cpu1ToGpu2Role.from_start_token(args.start_token,max_job_bytes=job_budget)
    need(role.check_runtime()['job_limit_bytes']==job_budget,'Exact selected assigned Job required')
    from shield_frozen_render import validate_output,DeviceScope
    from output_census import FreshOutputCensus,OutputLimits
    from hybrid_batch_probe import pin_sources,source_paths,current_memory_sampler,StageLog
    from action_export import ExecutedHelperWitness,catalog_action,sha,CleanupProgress
    from execution_inputs import ExecutionInputs
    from git_batch_reader import GitBatchReader
    from metadata_option import MetadataOption
    out,scratch=validate_output(args.out,args.scratch)
    need(out==args.start_token.resolve().parent/'numeric'and scratch==args.start_token.resolve().parent/'scratch',
        'Fixed supervised numeric/scratch siblings required')
    native_scratch=owned_capture_scratch(out)
    out.mkdir(parents=True,exist_ok=True);scratch.mkdir(parents=True,exist_ok=True)
    native_scratch.mkdir(parents=True,exist_ok=False)
    own=[FAST/name for name in('actor_same_film_probe.py','original_group_layout.py','actor_film_witness.py','action_export.py','action_export_readback.py',
        'catalogue_repeat_probe.py','catalogue_transport_control.py','persistent_join.py','occluder_join.py',
        'image_residency.py','metadata_family_fallback.py','cycles_readback.py','pressure_gate.py','adaptive_memory.py','work_envelope.py','resource_safety.py')]
    if args.keeper14:
        own.extend(FAST/name for name in ('keeper14_control.py','camera_geometry_keeper.py','original_facing_group.py','raw_float_mode.py','ordinary_profiles.py'))
    if args.depth_arm is not None:
        own.extend(FAST/name for name in ('original_depth14_control.py','original_facing_group.py','raw_float_mode.py','ordinary_profiles.py'))
    if single_film is not None:
        own.extend(FAST/name for name in ('phase1_film_control.py', 'phase1_original_observer.py',
            'phase1_team_observer.py', 'original_depth14_control.py', 'original_facing_group.py',
            'ordinary_profiles.py'))
    if coverage:
        own.append(FAST/'phase2_coverage.py')
    if warm_prefix:
        own.extend(FAST/name for name in ('phase2_warm_prefix.py', 'action_readback.py'))
    if idle is not None:own.append(FAST/'gpu_process_priority.py')  # Depth roles already pin ordinary_profiles.
    pins=pin_sources(args.source_ref,paths=source_paths()+own);executed=ExecutedHelperWitness(pins)
    execution=ExecutionInputs(ROOT,args.source_ref,ACTION,committed_reader=GitBatchReader)
    metadata=MetadataOption(ORACLE,work_root=ROOT/'_work')
    need(CACHE.is_file()and CACHE.stat().st_size==3157905 and sha(CACHE)==CACHE_SHA,'Fixed current prepared cache required')
    result=dict(complete=False,errors=[],cleanup_errors=[],quality_equivalence_verified=False,phase_credit=False,
        complete_bank=False,installed=False,full_evaluated_identity_proven=False,
        capture_scratch=dict(path=str(native_scratch),compatibility_root=str(native_scratch.parent),
            cli_scratch=str(scratch),same_output_census=True))
    if idle is not None:result['gpu_scheduling']=idle.record
    if 'ordinaryMemoryPreset' in authority:
        result['ordinary_memory_preset']=authority['ordinaryMemoryPreset']
        result['memory_budget']=dict(jobBytes=job_budget,residentEstimateBytes=resident_estimate)
    if args.keeper14:result['keeper14_reference']=dict(authority['keeper14Reference'])
    if args.depth_arm is not None:
        result.update(depth_arm=args.depth_arm,original_depth14_reference=dict(authority['originalDepth14Reference']))
    if single_film is not None:
        result['phase2_coverage_scope' if coverage else 'phase1_team_scope'] = single_film
    cap=images=boundary=devices=stage=target_getters=None;constructing=False;yielded=False;gpu_deferred=False
    progress=CleanupProgress(out/'CLEANUP.progress.jsonl')
    def check(where):
        need(time.monotonic()-began<SECONDS,'Same-film deadline reached')
        need(not(args.start_token.parent/'STOP').exists(),'STOP requested')
        need(authorize(**authority_args)==authority,'Same-film authority changed')
        role.check_runtime()
        gate.poll(where)
        if idle is not None:idle.readback(where)
        return True
    def verify_sources(where):
        execution.verify(where)
        loaded=[Path(m.__file__).resolve()for m in tuple(sys.modules.values())if isinstance(getattr(m,'__file__',None),str)
            and Path(m.__file__).resolve().is_relative_to(ROOT)and Path(m.__file__).suffix=='.py']
        actual=pin_sources(args.source_ref,paths=[ROOT/p for p in pins]+loaded)
        return executed.verify(where,actual)
    try:
        check('before_assets')
        import bpy,numpy as np,cycles
        from cycles_readback import official_signature
        result['official_signature']=official_signature(bpy,cycles)
        from hybrid_batch import create_capture,staged
        if args.keeper14:
            from keeper14_control import create_capture
        elif args.depth_arm=='current' or single_film is not None:
            from original_depth14_control import create_current_capture as create_capture
        from assembly_probe import freeze_snapshot_boundary,clear_owned_snapshot
        from source_refs import load_prepared
        from view_probe import validated_preparation_hit
        from native_packet import encode
        from image_residency import ImageResidency
        from actor_film_witness import film_witness,coordinate_receipt
        from persistent_join import fields
        from hybrid_probe import shader_signature
        result['preloaded_film_helpers']=preload_film_helpers()
        sample,startup=current_memory_sampler(max_job_bytes=job_budget);need(startup['currentJob']['jobMemoryLimit']==job_budget,'Actual Job differs')
        from gpu_safety_probe import allocation_unit
        unit=allocation_unit(out);limits=OutputLimits(768,OUTPUT_BUDGET,LOG_BUDGET,True)
        census=FreshOutputCensus(out,scratch,unit,limits)
        census.roots+=(str(native_scratch.parent),)  # Include native fields AND sibling frozen failure evidence.
        base_check=check
        def bounded(where):base_check(where);census.check(reserve=REPORT_RESERVE)
        check=bounded
        logger_options={} if not (args.keeper14 or args.depth_arm is not None or single_film is not None) else dict(max_pixels=2**21)
        stage=StageLog(out/'STAGES.jsonl',sample,max_rows=512,**logger_options)
        identity=lambda:(bpy.data.filepath,tuple((s.name,s.as_pointer())for s in bpy.data.scenes))
        def cached_only(path,root,loadout,**kwargs):
            def refuse():raise RuntimeError('Same-film requires existing verified prepared HIT')
            return load_prepared(path,root,loadout,discovery_context_factory=kwargs.get('discovery_context_factory',refuse))
        prepared,preparation=validated_preparation_hit(cached_only,CACHE,ROOT,sys.modules['loadout'],identity)
        result['prepared_cache']=preparation
        spec=importlib.util.spec_from_file_location('samefilm_frozen_reference',FAST.parent/'cataphract-low-memory-pilot-20261029/reference.py')
        reference=importlib.util.module_from_spec(spec);spec.loader.exec_module(reference)
        reference.committed_reader=GitBatchReader
        item=catalog_action(json.loads((FROZEN/'inputs.json').read_bytes()),ACTION)
        need(item['frames'][0]==0,'Exact sourceframe0 required')
        if single_film is not None:
            frame = single_film['sourceFrame']
            need(frame == (2 if coverage else 1) and item['frames'][frame] == frame,
                 'Exact natural source frame required')
            from phase1_film_control import preload_phase1_helpers, run_original as run_phase1_original, run_current as run_phase1_current
            result['preloaded_phase1_helpers'] = preload_phase1_helpers()
            if coverage:
                from phase2_coverage import capture_current as capture_phase2, run_observation
                from pool_readback import DirectPoolReadback
            if warm_prefix:
                from phase2_warm_prefix import run_warm_prefix
                need(tuple(item['frames'][:3]) == (0, 1, 2), 'Exact three approved source frames required')
        recipe=dict(producer_commit='826179ba507e59334417179da7214797dd2d8a75',
            recipe_sha256={p.name:sha(p)for p in FROZEN.glob('*.py')},input_catalog_sha256=sha(FROZEN/'inputs.json'),action=item)
        if 'originalDepth14Arm' in authority:
            # Detached actual recipe for a later closed-run comparison only.
            # It never authorizes another process or supplies quality credit.
            result['closed_arm_inputs']=dict(schema='cat-depth14-closed-arm-inputs/1',
                arm=args.depth_arm,recipe=recipe,qualification=authority['qualificationScope'],
                films=authority['sameFilmScope'])
        reference.frozen_sources(recipe)
        metadata.activate(sys.modules['loadout'].n,staged.efficient.speed_capture.cache.Images,
            decoder=(bpy.app.version_string,bpy.app.build_hash.hex()),identity=identity,
            native_path=ROOT/'art/cataphract/review/relaxed_idle_r109/native.py',image_path=FROZEN/'image_reuse.py')
        from metadata_family_fallback import TargetOriginalGetters
        target_getters=TargetOriginalGetters(metadata.scope)
        result['fixed_metadata_family']='Red_Chi_Rho_sign.png*'
        devices=DeviceScope(bpy,tiny=False);selection=devices.apply();active=[d for d in selection['devices']if d['use']]
        need(len(active)==1 and active[0]['type']=='OPTIX'and active[0]['name']=='NVIDIA GeForce RTX 3080 Ti','One fixed OptiX3080Ti required')
        result['gpu_selection']=selection
        if args.depth_arm!='original':verify_sources('before-construction')
        check('before_constructor');constructing=True
        from catalogue_slice_probe import gpu_entry_check,parse_native_log,parse_native_sequence
        if original_film:
            constructing = False
            run_phase1_original(item, native_scratch, prepared, np, bpy, out, single_film,
                check=check, verify_sources=verify_sources, reference=reference, recipe=recipe,
                gpu_check=gpu_entry_check, report=result, target_getters=target_getters,
                wait_gpu_entry=wait_gpu_entry, coverage=coverage)
            need(result['target_original_getters']['method_restored'] is True
                 and target_getters.closed is True, 'Original phase 1 metadata restoration required')
            target_getters = None
        elif args.depth_arm=='original':
            constructing=False
            from original_depth14_control import run_original
            original=run_original(item,prepared,native_scratch,np,bpy,cycles,out,
                check=check,verify_sources=verify_sources,reference=reference,recipe=recipe,
                metadata=metadata,progress=progress,stage=stage,gpu_check=gpu_entry_check,
                report=result,target_getters=target_getters,**({} if idle is None else dict(idle_proof=idle)))
            need(type(original)is dict and original.get('numeric_observation_complete')is True
                and original.get('worker_retirement_required')is True
                and type(original.get('actual_bpy_jobs'))is int and original['actual_bpy_jobs']==2
                and type(original.get('jobs'))is list and len(original['jobs'])==2
                and [row.get('label')for row in original['jobs']]==['O','O2'],
                'Two original numeric observations require real process retirement')
            result.update(original)
            result['complete']=True  # Internal observation only; finalizer publishes pending retirement.
            getter_receipt=result.get('target_original_getters',{})
            need(getter_receipt.get('closed')is True and getter_receipt.get('method_restored')is True
                and target_getters.closed is True,'Original arm must retain actual source-key getter closure evidence')
            target_getters=None
        else:
            cap=create_capture(item,native_scratch,full_inventory=True,prepared=prepared,encoder=encode,max_contexts=30,
                stage=lambda name,**kw:(check(name),stage(name,**kw)))
            constructing=False;boundary=freeze_snapshot_boundary(cap,objects=bpy.data.objects,meshes=bpy.data.meshes,main_identity=identity)
            images=ImageResidency(lambda:bpy.data.images,lambda:cap.images.keys,lambda:bpy.context.scene,
                materials_getter=lambda:bpy.data.materials,main_identity=identity,max_trees=4096)
            result['image_before']=images.begin_bookend()
            need(not result['image_before']['unknown_graphs']and result['image_before']['graph_inventory']['inventory_complete'],
                'Complete initial4096 image graph required before native jobs')
            verify_sources('after-construction')
            def image_guard():
                try:image=images.finish_bookend()
                finally:
                    if images.last_report is not None:
                        result['image_after']=images.last_report
                        if images.last_report.get('preserved')is not True:progress.persist_bookend('readback',images.last_report)
                need(image['preserved']is True,'Original4096 image/node/payload guard failed')
                return image
            def guard():
                with gate.cleanup():
                    check('source_guard');source=cap.verify();reference.frozen_sources(recipe)
                    witness=verify_sources('before-close')
                    image=image_guard()
                    return dict(source=source,image=image,executed_source=witness)
            check('before_snapshot');cap.snapshot(0 if single_film is None or warm_prefix else single_film['sourceFrame'])
            result['snapshot_coordinate_observation']=coordinate_receipt(cap)
            entry_guard=guard()
            selected_run=run_film
            if args.keeper14:
                from keeper14_control import run_film as selected_run
            if args.depth_arm=='current':
                from original_depth14_control import run_current as selected_run
            if warm_prefix:
                entry = dict(source_guard=entry_guard['source'], image_bookend=result['image_before'],
                    execution_inputs=execution.receipt(), source_ref=args.source_ref,
                    action=execution.action, main_identity=identity())
                run_warm_prefix(cap,np,bpy,single_film,guard,entry,check,gpu_entry_check,result,
                                wait_gpu_entry=wait_gpu_entry)
            elif coverage:
                with DirectPoolReadback(cap, 'pbr2x', guard) as owner:
                    run_observation(cap,np,single_film,capture_phase2,check,gpu_entry_check,result,
                                    wait_gpu_entry=wait_gpu_entry)
                need(owner.closed is True and owner.calls == 1, 'One retired direct frame-2 film required')
                result['phase2_readback_owner'] = owner.record
            elif single_film is not None:
                run_phase1_current(cap, np, out, single_film, check=check, guard=guard,
                                   gpu_check=gpu_entry_check, report=result, wait_gpu_entry=wait_gpu_entry)
            else:
                result.update(selected_run(cap,np,bpy,cycles,out,check=check,guard=guard,stage=stage,gpu_check=gpu_entry_check,report=result,**({} if idle is None else dict(idle_proof=idle))))
        with(out.parent/'stderr.log').open('rb')as stream:raw=stream.read(LOG_BUDGET+1)
        need(len(raw)<=LOG_BUDGET,'Bounded native log required')
        if args.depth_arm is not None:
            expected_labels=('O','O2') if args.depth_arm=='original' else ('C','C2')
            need(tuple(row['label'] for row in result['jobs'])==expected_labels,
                'Exact depth arm native proof pair required')
        if warm_prefix:
            need(len(result['jobs']) == single_film['renderJobs'], 'Exact number of native films required')
            result['native_sampling'] = parse_native_sequence(raw, active[0]['id'],
                tuple(row['nonce'] for row in result['jobs']),
                expected_count=single_film['renderJobs'] if film_history else None)
        else:
            if single_film is not None:
                need(len(result['jobs']) == 1, 'Exactly one native film required')
            result['native_sampling']=[parse_native_log(raw,active[0]['id'],row['nonce'],**(
                {'prior_nonce':result['jobs'][0]['nonce']} if args.depth_arm is not None and index==1 else {}))
                for index,row in enumerate(result['jobs'])]
        result['complete']=True
    except BaseException as error:
        from pressure_gate import CooperativeMemoryYield
        yielded=isinstance(error,CooperativeMemoryYield)
        gpu_deferred=record_gpu_entry_deferral(error,result)
        if not gpu_deferred:
            result['errors'].append(repr(error));result['traceback']=traceback.format_exc()[-12000:]
    finally:
        with gate.cleanup():
            if cap is not None:
                try:
                    # Same pre-delete source/image checks even on partial controls.
                    cap.verify();execution.verify('before_probe_close');reference.frozen_sources(recipe)
                    if images is not None:image_guard()
                    from cycles_readback import registered_engine,ENGINE_ID
                    need(registered_engine(bpy,ENGINE_ID)is None and cap.render_backend is None,'Capture preserved while readback remains unresolved')
                    result['pool_cleanup']=cap.close()
                    result['snapshot_cleanup']=clear_owned_snapshot(cap,boundary,objects=bpy.data.objects,meshes=bpy.data.meshes,main_identity=identity)
                except BaseException as error:result['cleanup_errors'].append('capture: '+repr(error))
            elif constructing:result['cleanup_errors'].append('partial constructor owner unavailable; no cleanup proof')
            if target_getters is not None:
                try:
                    prior=result.get('target_original_getters',{})
                    if args.depth_arm=='original' and target_getters.closed:
                        need(prior.get('closed')is True and prior.get('method_restored')is True,
                            'Original getter closed without its actual source-key evidence')
                    else:result['target_original_getters']=target_getters.close(cache_keys=cap.images.keys if cap is not None else {})
                except BaseException as error:result['cleanup_errors'].append('target metadata: '+repr(error))
            try:metadata.finish();result['metadata']=metadata.report()
            except BaseException as error:result['cleanup_errors'].append('metadata: '+repr(error))
            if devices is not None:
                try:result['devices_closed']=devices.close()
                except BaseException as error:result['cleanup_errors'].append('device: '+repr(error))
            try:result['final_source']=verify_sources('final-close');result['source_files']=pins
            except BaseException as error:result['cleanup_errors'].append('source: '+repr(error))
            if stage is not None:stage.close()
            progress.close();result['cleanup_progress']=progress.report()
            if progress.errors:result['cleanup_errors'].append('cleanup evidence: '+repr(progress.errors))
        result.update(source_ref=args.source_ref,yielded_for_memory=yielded,gpu_deferred=gpu_deferred,phase_credit=False)
        finalize_result(result,process_exit_retirement=process_exit_retirement)
        save(out/'ACTOR_SAME_FILM.json',result)
        if not process_exit_retirement:acknowledge_result(gate,result)
    success=(result['experiment_complete'] if process_exit_retirement else
        result['complete']or yielded and not result['cleanup_errors']
        or gpu_deferred and not result['errors']and not result['cleanup_errors'])
    need(success,'Same-film diagnostic incomplete')


if __name__=='__main__':main()
