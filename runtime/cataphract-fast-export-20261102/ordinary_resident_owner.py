"""One ordinary original-facing lance_walk resident2 pilot, retained no-breakaway.

No raw mode, A0 exception or retry is selected. Source/role admission precedes
native construction. The independent outer owner retains its sole Job handle;
the existing Supervisor owns its normal inner Job and close-first finally.
"""
import argparse
import errno
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import time
import uuid

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
ROOT=HERE.parents[1]
WORK=ROOT/'_work/cataphract-fast-export-20261102'
GIB=2**30
from raw_float_mode import need,parsed,pin,pinned,publish,read_regular
from ordinary_resident_lease import OrdinaryResidentLease,SELECTION,LIMITS,checked_scope,process_image,inner_limits,outer_limits
import owned_run_native as native
import resource_safety as safety
from ordinary_profiles import profile_for_scope, profile_for_cli, RESIDENT2, selected_gpu_scheduling, validate_gpu_scheduling_proof
# Shared retained-census/conflict/VRAM helpers only. No raw entry, authority,
# lease, pair controller, selector or one-capture counter is invoked here.
from raw_float_a0_entry import RetainedOuterMembers,observe_host_conflicts,gpu_sample


class OrdinaryConflictClassifier:
    """Extend observed-game names for this ordinary owner only.

    The retained observer still decides ownership from exact live/held process
    proofs. Matching a known game name never authorizes termination or grants an
    owned exemption. Existing legacy classification and every other role remain
    unchanged. Extra patterns mirror the actual host collector's observed games.
    """
    EXTRA_GAME=re.compile(r'^(?:SkyrimSE|Spider-?Man.*|Marvel.*Spider.*)\.exe$',re.IGNORECASE)

    def __init__(self,legacy):self.legacy=legacy

    def conflicts(self,rows,owned=None):
        rows=tuple(rows);existing=set(self.legacy.conflicts(rows,owned))
        return [(pid,name) for pid,name in rows if (pid,name) in existing or
                pid!=owned and self.EXTRA_GAME.fullmatch(name) is not None]


def file_pin_matches(row):
    path=Path(row['path']);before=path.stat();digest=hashlib.sha256()
    need(path.resolve()==path and before.st_size==row['bytes'] and 0<before.st_size<=512*2**20,'Bounded executable pin required')
    with path.open('rb') as stream:
        while block:=stream.read(2**20):digest.update(block)
    after=path.stat()
    need((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns)
         and digest.hexdigest()==row['sha256'],'Executable changed during hash validation')


def host(api,admission=False,owned=(),limits=LIMITS):
    value=api.sample(owned);now=time.perf_counter()
    need(0<=now-value['measuredAt']<=1 and 0<=value['querySeconds']<=.5
         and value['osProcessCount']>=100,'Fresh complete host memory telemetry required')
    physical=limits['startupPhysicalBytes'] if admission else limits['liveFloorBytes']
    commit=limits['startupCommitBytes'] if admission else limits['liveFloorBytes']
    need(value['availablePhysical']>=physical and min(value['processAvailableCommit'],value['systemAvailableCommit'])>=commit,
         'Ordinary outer physical/commit headroom refused')
    return value


def fresh_gpu(startup=False):
    began=time.perf_counter();row=gpu_sample(timeout=1.);ended=time.perf_counter()
    need(0<=ended-began<=1 and row['freeMiB']>=(8192 if startup else 2048),'Stale or insufficient ordinary GPU reserve')
    return dict(row,measuredAt=began,querySeconds=ended-began)


class OrdinaryPulse:
    def __init__(self,api,root,nonce,controller,renderer,now,profile=RESIDENT2):
        self.api,self.root,self.nonce,self.controller,self.renderer=api,root,nonce,controller,renderer
        self.sequence=0;self.progress=self.last=now;self.profile=profile
    def observe(self):
        try:raw=self.api.read_owned_atomic_snapshot(self.root/'INNER_PULSE.json',4096)
        except FileNotFoundError:
            now=time.perf_counter()
            need(self.sequence==0 and self.last<=now and 0<=now-self.progress<=2,'First ordinary pulse expired or vanished')
            return None  # ACK may precede the first child publication; no progress credit.
        row=parsed(raw);now=time.perf_counter()
        need(set(row)=={'schema','nonce','controller','renderer','sequence','measuredAt','stage'}
             and row['schema']==self.profile.protocol('pulse') and row['nonce']==self.nonce
             and row['controller']==self.controller and row['renderer']==self.renderer
             and row['stage']in ('preSTART','supervision') and type(row['sequence'])is int
             and row['sequence']>0 and row['sequence']>=self.sequence and type(row['measuredAt'])in (int,float)
             and math.isfinite(row['measuredAt']) and self.last<=now and 0<=now-row['measuredAt']<=2,
             'Stale, regressed or foreign ordinary pulse')
        if row['sequence']>self.sequence:self.sequence=row['sequence'];self.progress=now
        need(now-self.progress<=2,'Ordinary controller made no authenticated progress')
        self.last=now;return row


def validate_paths(scope,run):
    profile=profile_for_scope(scope)
    if profile.diagnostic:
        return profile.validate_paths(scope['paths'],run,ROOT,WORK,Path(sys.executable).resolve(),fresh=True)
    need(type(scope['paths'])is dict and set(scope['paths'])=={'bank','out','scratch','cache','dll','build_manifest','python'},'Exact ordinary path domain')
    paths={k:Path(v) for k,v in scope['paths'].items()}
    need(run.is_absolute() and run.resolve()==run and run.parent==WORK and not run.exists(),'Fresh ordinary owner root directly below FAST work required')
    need(paths['out']==run/'supervisor/worker' and paths['bank'].parent==ROOT/'_work/cataphract-full-variants-20261028/fast_pilot_banks'
         and paths['scratch'].parent==ROOT/'_work/cataphract-full-variants-20261028/fast_pilot_scratch'
         and not paths['bank'].exists() and not paths['scratch'].exists(),'Fresh contained ordinary bank/scratch/output leaves required')
    need(all(path.is_absolute() and path.resolve()==path for path in paths.values()),'Ordinary paths cannot change resolution')
    need(all(paths[key].drive.upper()=='C:' for key in ('bank','out','scratch')),'Ordinary4KiB allocation accounting requires C: outputs')
    need(paths['python']==Path(sys.executable).resolve(),'Pinned shadow/controller interpreter required')
    return paths


def controller(scope,scope_pin,descriptor):
    from action_pilot import CommittedBlobBatch,FiniteBankCapability,ResidentWindow
    import supervise
    # Reuse the existing immutable batch reader and preserve each live-file check;
    # avoid repeated process-per-file Git reads at the preSTART pulse boundary.
    batch=CommittedBlobBatch(ROOT,[ROOT/value for value in scope['committedSourcePaths']],scope['sourceRef'])
    def check():
        need(parsed(pinned(scope_pin,131072))==scope,'Ordinary scope changed')
        checked_scope(scope,safety)
    lease=OrdinaryResidentLease(descriptor,scope=scope,safety=safety,source_check=check)
    failure=None
    try:
        profile=lease.profile
        paths=profile.arm_paths(scope['paths'],lease.arm)
        if profile.diagnostic:
            pilot=supervise.PilotSupervisor(paths['out'].parent,HERE/Path(profile.worker).name,
                profile.worker_args(paths,scope['sourceRef'],lease.arm),job_gib=profile.limits['innerJobBytes']/GIB,resident_gib=profile.resident_bytes/GIB,
                timeout=300,blender_threads=2,cycles_allocation_log=True,adaptive_memory=True,ordinary_guardian=lease,
                pin=lambda path: batch.verify_source(path,scope['sourceRef']))
        else:
            cap=FiniteBankCapability(paths['out'].parent,**paths,source_ref=scope['sourceRef'],action='lance_walk',max_phases=2,
                action_readback=True,cooperative_memory=True,resident_window=ResidentWindow('lance_walk',2),original_facing_groups=True,
                metadata_oracle=WORK/'image_key_oracle_20261103T064321Z/numeric/ORACLE.json',verify_source=batch.verify_source)
            pilot=supervise.PilotSupervisor(paths['out'].parent,HERE/'action_export.py',cap.args,job_gib=6,resident_gib=4,
                timeout=300,blender_threads=2,cycles_allocation_log=True,bank_capability=cap,adaptive_memory=True,ordinary_guardian=lease)
        report=pilot.run_pilot()
        if report.get('error') or report.get('cleanupErrors') or report.get('exitCode')!=0:
            publish(Path(descriptor).parent/'CONTROLLER_ERROR.json',dict(schema='cat-ordinary-resident-controller-error/1',
                error=str(report.get('error') or report.get('reason') or report.get('state'))[:2048],
                supervision=pin(pilot.run/'SUPERVISION.json')))
            return 1
        lease.finish(report)
        return 0 if report.get('state')in ('EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED','YIELDED_FOR_MEMORY') else 1
    except BaseException as error:
        failure=error;raise
    finally:
        try:lease.close()
        except BaseException as cleanup:
            if failure is None:raise
            failure.add_note('Ordinary lease proof cleanup: '+repr(cleanup))


class OrdinaryResidentOwner:
    def __init__(self,scope_path,scope_sha,run):
        self.scope_pin=pin(Path(scope_path).resolve(),131072)
        need(self.scope_pin['sha256']==scope_sha,'Exact externally pinned ordinary scope required')
        self.scope=parsed(pinned(self.scope_pin,131072));checked_scope(self.scope,safety)
        self.profile=profile_for_scope(self.scope)
        need(self.scope['owner']['entry']==pin(__file__) and self.scope['owner']['native']==pin(native.__file__)
             and self.scope['owner']['sharedHelpers']==pin(HERE/'raw_float_a0_entry.py'),'Loaded ordinary owner/helper bytes differ')
        self.run=Path(run);self.paths=validate_paths(self.scope,self.run)
        need(self.scope['executables'][0]['path']==str(Path(sys.executable).resolve()),'Controller executable pin mismatch')
        import supervise
        need(self.scope['owner']['supervisor']==pin(supervise.__file__),'Loaded ordinary supervisor bytes differ')
        need(os.environ.get('CYCLES_CONCURRENT_STATES_FACTOR')=='0.25','Copied child environment must select exact Cycles factor0.25')
        need(self.scope['executables'][1]['path']==str(supervise.support.BLENDER.resolve()),'Renderer executable pin mismatch')
        for row in self.scope['executables']:file_pin_matches(row)
        self.source_check()

    def _gpu_proof(self,handle,renderer,job):
        """Independent read-only query on the renderer held by our outer Job.

        No PID lookup, setter, inherited priority or serialized handle is used.
        The existing source/HOLD scope is renewed before loading the fixed helper.
        """
        if self.scope.get('gpuScheduling') is None:return None
        selected=selected_gpu_scheduling(checked_scope(self.scope,safety),self.scope)
        rows=[row for row in self.scope['sourcePins'] if Path(row['path']).name=='gpu_process_priority.py']
        row=rows[0];raw=pinned(row,65536)
        module=getattr(self,'_gpu_priority_module',None)
        if module is None:
            module={'__name__':'cat_ordinary_gpu_priority_'+selected['helperSha256'],'__file__':row['path']}
            exec(compile(raw,row['path'],'exec'),module)
            self._gpu_priority_module=module
        observed=module['GpuProcessPriority'](int(handle),renderer['pid'],int(job.handle)).query()
        proof=dict(observed,scope=self.scope_pin,measuredAt=time.perf_counter())
        return validate_gpu_scheduling_proof(dict(selection=selected,proof=proof),selected,renderer,
            self.scope_pin,time.perf_counter())

    def source_check(self):
        need(parsed(pinned(self.scope_pin,131072))==self.scope,'Ordinary scope bytes changed')
        checked_scope(self.scope,safety)

    def allocation(self):
        # Atomic publishers can rename an enumerated pathname before lstat.
        # ENOENT discards the entire census so its destination is counted on a
        # fresh pass. Every other error/cap stays fatal; churn is finite.
        for attempt in range(3):
            try:
                total=2*2**20;entries=0  # Bounded final RESULT/directory reserve.
                for root in getattr(self,'profile',RESIDENT2).allocation_roots(self.run,self.paths,ROOT):
                    if getattr(self,'profile',RESIDENT2).diagnostic:
                        need(root.resolve()==root and not root.is_symlink(),'Diagnostic output root resolution changed')
                    if not root.exists():continue
                    if getattr(self,'profile',RESIDENT2).diagnostic:
                        root_info=root.lstat()
                        need(not getattr(root_info,'st_file_attributes',0)&0x400 and stat.S_ISDIR(root_info.st_mode),
                             'Plain diagnostic allocation root required')
                    for path in root.rglob('*'):
                        info=path.lstat();entries+=1
                        need(entries<=4096 and not getattr(info,'st_file_attributes',0)&0x400
                             and not stat.S_ISLNK(info.st_mode),'Ordinary output census/reparse bound')
                        # Classify the same lstat result; a second lookup can
                        # silently undercharge a file whose old name moved.
                        if stat.S_ISREG(info.st_mode):total+=((info.st_size+4095)//4096)*4096+4096
                        else:total+=4096
                need(total<=getattr(self,'profile',RESIDENT2).output_cap,'Ordinary allocated output exceeded selected role cap');return total
            except FileNotFoundError as error:
                if error.errno!=errno.ENOENT or attempt==2:raise

    def _run_arm(self,api,job,watchdog,members,began,result,arm_name,worker_deadline):
        # A multi-arm diagnostic gets a fresh immutable handshake/output leaf.
        # The outer Job, source policy, 300s worker deadline and360s watchdog do
        # not restart. The previous arm must have positively retired to EMPTY.
        arm_root=self.profile.arm_root(self.run,arm_name)
        if arm_root!=self.run:arm_root.mkdir(parents=True);(arm_root/'temp').mkdir()
        ready=None;arm_setup_began=time.perf_counter()
        if self.profile.diagnostic:self.source_check();host(api,admission=True,limits=self.profile.limits);fresh_gpu(True)
        argv=[str(Path(sys.executable).resolve()),'-I','-B',str(Path(__file__).resolve()),self.profile.cli,
              '--scope',self.scope_pin['path'],'--scope-sha',self.scope_pin['sha256'],'--run-root',str(arm_root),'--inner-descriptor',str(arm_root/'OWNER.json')]
        child=api.spawn_suspended(argv,arm_root,job)
        self._active_child=child
        parent=api.identity(api.api.GetCurrentProcess());image=process_image(api,api.api.GetCurrentProcess(),self.scope['executables'][0]['path'])
        descriptor=dict(schema=self.profile.protocol('parent'),nonce=uuid.uuid4().hex,sourceRef=self.scope['sourceRef'],selection=self.profile.selection,limits=self.profile.limits,
            parent=parent,controller=child.identity,parentImage=image,controllerImage=process_image(api,child.handle,self.scope['executables'][0]['path']),scope=self.scope_pin)
        if self.profile.diagnostic:descriptor.update(arm=arm_name,workerDeadline=worker_deadline)
        publish(arm_root/'OWNER.json',descriptor)
        import supervise
        windows=supervise.legacy.Windows();classifier=OrdinaryConflictClassifier(supervise.legacy)
        pulse=None;next_gpu=next_sources=0;start_admitted=False
        while child.poll()is None:
            tick=time.perf_counter();need((not self.profile.diagnostic or tick<worker_deadline) and tick-began<360 and watchdog.heartbeat()is None,'Ordinary outer deadline/watchdog expired')
            current=members.capture();sample=host(api,owned=current,limits=self.profile.limits)
            for key in ('availablePhysical','processAvailableCommit','systemAvailableCommit'):
                result['minimum_'+key]=min(result.get('minimum_'+key,sample[key]),sample[key])
            need(not (self.run/'STOP').exists() and not (arm_root/'STOP').exists(),'Owned ordinary STOP requested')
            observed={};observe_host_conflicts(windows,classifier,members,observed)
            if observed.get('refusedCount',0)!=0:result['hostConflictRefusal']=observed
            need(observed.get('refusedCount',0)==0,'Game or unrelated renderer appeared')
            outer_limits(job.usage(),self.profile.limits)
            if tick>=next_sources:self.source_check();self.allocation();next_sources=tick+1
            if tick>=next_gpu:
                gpu=fresh_gpu();result['gpuMinimumFreeMiB']=min(result['gpuMinimumFreeMiB'],gpu['freeMiB']);next_gpu=time.perf_counter()+1
            if ready is None and (arm_root/'INNER_READY.json').exists():
                ready=parsed(read_regular(arm_root/'INNER_READY.json',16384))
                current=members.capture()  # Bind from one fresh complete census after setup/source/GPU work.
                need(ready['schema']==self.profile.protocol('ready') and ready['nonce']==descriptor['nonce']
                     and ready['descriptor']==pin(arm_root/'OWNER.json',16384) and ready['sourceRef']==self.scope['sourceRef']
                     and ready['selection']==self.profile.selection and ready['controller']==child.identity and ready['preSTART']is True
                     and members.contains(ready['renderer']),'Exact ordinary renderer must belong to retained outer Job')
                inner_limits(ready['innerJob'],self.profile.limits)
                proof=next(p for p in current if p.identity==ready['renderer'])
                need(api.member(proof.handle,job.handle),'Renderer escaped current outer Job')
                image=process_image(api,proof.handle,self.scope['executables'][1]['path']);need(image==ready['rendererImage'],'Renderer image proof differs')
                scheduling=self._gpu_proof(proof.handle,ready['renderer'],job)
                if scheduling is not None:
                    validate_gpu_scheduling_proof(ready.get('gpuScheduling'),scheduling['selection'],ready['renderer'],
                        self.scope_pin,time.perf_counter())
                else:need('gpuScheduling' not in ready,'Default ordinary renderer cannot activate GPU scheduling')
                fresh_gpu(startup=True);host(api,admission=True,limits=self.profile.limits)
                admitted=dict(schema=self.profile.protocol('admitted'),nonce=descriptor['nonce'],
                    ready=pin(arm_root/'INNER_READY.json'),renderer=ready['renderer'],controller=child.identity,parent=parent,
                    outerJob=job.usage(),fullMembershipRetained=True)
                if scheduling is not None:admitted['gpuScheduling']=self._gpu_proof(proof.handle,ready['renderer'],job)
                publish(arm_root/'OUTER_ADMITTED.json',admitted)
                pulse=OrdinaryPulse(api,arm_root,descriptor['nonce'],child.identity,ready['renderer'],time.perf_counter(),self.profile)
            if pulse is not None:pulse.observe()
            else:need(tick-(arm_setup_began if self.profile.diagnostic else began)<60,'Ordinary bounded preSTART setup expired')
            if ready is not None and not start_admitted and (arm_root/'START_REQUEST.json').exists():
                request=parsed(read_regular(arm_root/'START_REQUEST.json',4096))
                pulse.observe()  # Child publishes pulse before request and waits without advancing it.
                keys={'schema','nonce','controller','renderer','sequence','measuredAt'}
                selected=self.scope.get('gpuScheduling')
                if selected is not None:keys.add('gpuScheduling')
                need(set(request)==keys
                     and request['schema']==self.profile.protocol('start-request') and request['nonce']==descriptor['nonce']
                     and request['controller']==child.identity and request['renderer']==ready['renderer']
                     and type(request['sequence'])is int and request['sequence']>0 and request['sequence']==pulse.sequence
                     and type(request['measuredAt'])in (int,float) and math.isfinite(request['measuredAt'])
                     and 0<=time.perf_counter()-request['measuredAt']<=2,'Exact fresh ordinary final START request required')
                if selected is not None:
                    validate_gpu_scheduling_proof(request.get('gpuScheduling'),selected,ready['renderer'],
                        self.scope_pin,time.perf_counter())
                self.source_check();gpu=fresh_gpu(startup=True);memory=host(api,admission=True,limits=self.profile.limits)
                measured=min(gpu['measuredAt'],memory['measuredAt']);need(0<=time.perf_counter()-measured<=1,'Final ordinary admission samples aged')
                admitted=dict(schema=self.profile.protocol('start-admitted'),
                    nonce=descriptor['nonce'],request=pin(arm_root/'START_REQUEST.json'),parent=parent,controller=child.identity,
                    renderer=ready['renderer'],measuredAt=measured,gpu=gpu,host=memory,outerJob=job.usage())
                if selected is not None:
                    proof=next(p for p in current if p.identity==ready['renderer'])
                    admitted['gpuScheduling']=self._gpu_proof(proof.handle,ready['renderer'],job)
                publish(arm_root/'START_ADMITTED.json',admitted)
                start_admitted=True
            time.sleep(max(0,.1-(time.perf_counter()-tick)))
        if (arm_root/'CONTROLLER_ERROR.json').exists():
            result['controllerError']=parsed(read_regular(arm_root/'CONTROLLER_ERROR.json',4096))
        need(child.wait(0)==0 and ready is not None,'Ordinary controller failed or ended before renderer binding')
        finished=parsed(read_regular(arm_root/'INNER_OWNER_FINISHED.json',16384))
        need(finished['schema']==self.profile.protocol('finished') and finished['nonce']==descriptor['nonce']
             and finished['controller']==child.identity and finished['renderer']==ready['renderer']
             and finished['innerCleanupFinished']is True,'Ordinary inner owner did not finish cleanup')
        report=parsed(pinned(finished['supervision']))
        need(report.get('ownedJobCloseCompleted')is True and report.get('cleanupErrors')==[] and report.get('exitCode')==0,
             'Ordinary actual inner cleanup/output exit failed')
        closure=members.finish(child);self._active_child=None
        if self.profile.diagnostic:
            self.profile.validate_retirement(closure,ready['renderer'])
            closure['rendererIdentity']=ready['renderer']
        return closure

    def run_once(self):
        invocation_began=time.perf_counter()
        self.source_check();api=native.Native()
        process_mask,system_mask=C.c_size_t(),C.c_size_t()
        need(api.api.GetProcessAffinityMask(api.api.GetCurrentProcess(),C.byref(process_mask),C.byref(system_mask))
             and process_mask.value==0x5000 and system_mask.value&0x5000==0x5000,'Root must supply matching exact0x5000 affinity; never widen it')
        host(api,admission=True,limits=self.profile.limits);gpu_start=fresh_gpu(True)
        forecast=self.profile.output_cap if self.profile.diagnostic else GIB
        need(shutil.disk_usage(self.run.parent).free>=100*GIB+forecast,'C100GiB plus selected output forecast required')
        self.run.mkdir();(self.run/'temp').mkdir()
        job=members=watchdog=cancellation=None;self._active_child=None
        closed=False;began=invocation_began if self.profile.diagnostic else time.perf_counter();failure=None
        worker_deadline=began+300
        result=dict(schema=self.profile.protocol('owner-result'),selection=self.profile.selection,limits=self.profile.limits,
                    sourceRef=self.scope['sourceRef'],scope=self.scope_pin,passed=False,gpuStartup=gpu_start,gpuMinimumFreeMiB=gpu_start['freeMiB'])
        if self.profile.diagnostic:result.update(workloadSequence=list(self.profile.arms),arms=[])
        try:
            job=native.OwnedRunJob(api,native.RunLimits(self.profile.limits['outerJobBytes'],self.profile.limits['outerProcessBytes'],2));outer_limits(job.usage(),self.profile.limits)
            cancellation=safety.OwnedJobCancellation(job.close)
            watchdog=safety.ProgressWatchdog(cancellation,began+360,clock=time.perf_counter);watchdog.start()
            for arm_name in self.profile.arms:
                need(not self.profile.diagnostic or time.perf_counter()<worker_deadline,'Aggregate diagnostic worker budget exhausted before next arm')
                members=RetainedOuterMembers(native,api,job,watchdog)
                closure=self._run_arm(api,job,watchdog,members,began,result,arm_name,worker_deadline)
                if self.profile.diagnostic:
                    observed=dict(arm=arm_name,closure=closure,supervision=pin(self.profile.arm_paths(self.paths,arm_name)['out'].parent/'SUPERVISION.json'))
                    if self.profile.split_arm is not None:
                        # The renderer is positively retired and EMPTY here.
                        # Assert the exact produced report before publishing a
                        # reusable detached observation; a reader's path is not proof.
                        observed['actor']=pin(self.profile.arm_paths(self.paths,arm_name)['out']/'ACTOR_SAME_FILM.json',2*1024**2)
                    result['arms'].append(observed)
                else:result['closure']=closure
                members.close();members=None
                # _run_arm returns only after exact handles are terminal/closed
                # and this unchanged original Job supplied a fresh full EMPTY.
            cancellation.close();need(cancellation.completed and cancellation.error is None,'Ordinary outer close failed');closed=True
            self.source_check();self.allocation()
            for row in self.scope['executables']:file_pin_matches(row)
            result.update(passed=True,outputVerificationRequired=True,qualityVerified=False,full45MinuteQualified=False)
        except BaseException as error:
            failure=error;result['failure']=repr(error)
        finally:
            if cancellation is not None:cancellation.close()
            elif job is not None:job.close()
            if watchdog is not None:result['watchdogStopped']=watchdog.stop()
            if cancellation is not None:
                result['outerJobCloseCompleted']=cancellation.completed
                result['outerJobCloseError']=cancellation.error
            if members is not None and not closed:
                try:result['cancelledRetainedRoster']=members.wait_after_original_close()
                except BaseException as error:result['closureFailure']=repr(error)
            if self._active_child is not None:
                try:self._active_child.wait(1500);self._active_child.close()
                except BaseException as error:result['controllerCloseFailure']=repr(error)
            if members is not None:
                try:members.close()
                except BaseException as error:result['memberCloseFailure']=repr(error)
            result['outerJob']=None if job is None else job.record
            result['seconds']=time.perf_counter()-began
            result['passed']=result['passed'] and result.get('outerJobCloseCompleted')is True and result.get('outerJobCloseError')is None and result.get('watchdogStopped')is True and not any(k in result for k in ('closureFailure','controllerCloseFailure','memberCloseFailure'))
            publish(self.run/'RESULT.json',result)
        if failure is not None:raise failure
        return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    choices=parser.add_mutually_exclusive_group(required=True)
    for name in ('resident2','keeper14','original-depth14','original-depth14-tight3',
                 'original-depth14-original-only','original-depth14-current-only'):
        choices.add_argument('--ordinary-'+name,action='store_const',const='--ordinary-'+name,dest='selector')
    parser.add_argument('--scope',type=Path,required=True);parser.add_argument('--scope-sha',required=True)
    parser.add_argument('--run-root',type=Path,required=True)
    parser.add_argument('--inner-descriptor',type=Path,help=argparse.SUPPRESS)
    args=parser.parse_args(argv)
    requested=profile_for_cli(args.selector)
    selected=parsed(read_regular(args.scope.resolve(),131072))
    need(profile_for_scope(selected) is requested,'CLI and scope workload must match exactly')
    if args.inner_descriptor is None:
        result=OrdinaryResidentOwner(args.scope,args.scope_sha,args.run_root).run_once()
        return 0 if result['passed'] else 1
    # Child construction is legal only after the retained parent descriptor exists.
    try:
        deadline=time.perf_counter()+2
        while not args.inner_descriptor.exists():
            need(time.perf_counter()<deadline,'Ordinary parent descriptor publication expired');time.sleep(.025)
        scope=parsed(read_regular(args.scope.resolve(),131072))
        need(pin(args.scope.resolve(),131072)['sha256']==args.scope_sha,'Inner ordinary scope pin differs')
        return controller(scope,pin(args.scope.resolve(),131072),args.inner_descriptor)
    except BaseException as error:
        if not (args.run_root/'CONTROLLER_ERROR.json').exists():
            publish(args.run_root/'CONTROLLER_ERROR.json',dict(schema='cat-ordinary-resident-controller-error/1',error=repr(error)[:2048]))
        raise



if __name__=='__main__':raise SystemExit(main())
