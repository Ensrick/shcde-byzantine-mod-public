"""Actual finite single-action export qualification with cooperative retirement.

By default each attempt requests one complete phase. An explicit typed resident
ceiling permits a bounded same-action window in one worker, with a smaller
actual request after a closed-prefix yield. Full-unit routing is pending. The
shared checkpoint owner authenticates bank bytes; this controller never repairs
locks, changes art settings, or releases the desktop-safety HOLD.
"""
import argparse
from contextlib import nullcontext
from copy import deepcopy
import hashlib
import json
import math
import os
from pathlib import Path
import re
import threading
import time

from adaptive_memory import AdaptiveMemoryPolicy, BoundedMemoryRequest, MemoryObservation

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
WORK=ROOT/'_work/cataphract-fast-export-20261102'
GIB=2**30
JOB_BYTES=6*GIB
RESIDENT_BYTES=3*GIB
BOOTSTRAP_BYTES=256*2**20
ATTEMPT_PHASES=1
WORKER_SECONDS=300.
SOURCES=('adaptive_export_queue.py','action_pilot.py','action_export.py','phase_export.py',
    'supervise.py','resource_safety.py','work_envelope.py','adaptive_memory.py','pressure_gate.py')
METADATA_SOURCES=('metadata_option.py','native_image_metadata.py','image_headers.py')
ORIGINAL_GROUP_SOURCES=('original_facing_group.py','hybrid_batch.py')


class AdaptiveExportQueueError(RuntimeError): pass


def need(value,message):
    if not value: raise AdaptiveExportQueueError(message)


def _sha(path):
    path=Path(path);before=path.stat()
    need(0<before.st_size<=256*1024,'Bounded nonempty controller source/lock required')
    with path.open('rb') as stream:raw=stream.read(256*1024+1)
    after=path.stat()
    need((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)==
         (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns) and len(raw)==before.st_size,
         'Controller source/lock changed during hashing')
    return hashlib.sha256(raw).hexdigest()


def _save(path,value,*,exclusive=False):
    raw=json.dumps(value,allow_nan=False,indent=2).encode()+b'\n'
    need(len(raw)<=2**20,'Bounded queue record exceeds1MiB')
    if exclusive:
        with path.open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    else:
        temporary=path.with_name(path.name+'.new')
        with temporary.open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
        os.replace(temporary,path)


def production_authority():
    import resource_safety
    hold=resource_safety.require_released_hold()
    envelope=resource_safety.load_work_envelope(hold)
    need(envelope.profile.schema=='cat-adaptive-export-phase-work-envelope/1',
         'Exact separately authorized adaptive export role required')
    original_groups=hold.get('originalFacingGroups',False)
    need(type(original_groups)is bool,'Exact original-facing-groups authority boolean required')
    envelope.validate_pilot('runtime/cataphract-fast-export-20261102/action_export.py',_sha(HERE/'action_export.py'),
        budget=JOB_BYTES,resident=(4*GIB if original_groups else RESIDENT_BYTES),timeout=WORKER_SECONDS,blender_threads=2,
        cycles_allocation_log=True,worker_runtime='blender')
    expected={key:_sha(HERE/name) for key,name in (
        ('policySha256','adaptive_memory.py'),('pressureGateSha256','pressure_gate.py'))}
    adaptive=hold.get('adaptiveMemory')
    need(type(adaptive) is dict and set(adaptive)=={'enabled',*expected} and adaptive['enabled'] is True
         and all(adaptive[key]==value for key,value in expected.items()),'Exact adaptive policy/protocol authority required')
    result=dict(workEnvelope=hold['workEnvelope'],adaptiveMemory=adaptive)
    for key in ('metadataOracle','metadataResult','residentWindow','gpuScheduling','originalFacingGroups'):
        if key in hold:result[key]=hold[key]
    return result


class _StopRelay:
    """Forward only this queue's STOP/deadline into its active owned run."""
    def __init__(self,owner,target):
        self.owner,self.target=owner,target
        self.done,self.thread,self.error=threading.Event(),None,None
    def __enter__(self):
        def relay():
            try:
                while not self.done.wait(.1):
                    if self.owner.stop.exists() or self.owner.clock()>=self.owner.deadline:
                        if self.target.exists():
                            self.owner._check_lock()
                            value=self.target.lstat()
                            need(self.target.resolve()==self.target and not self.target.is_symlink()
                                 and not getattr(value,'st_file_attributes',0)&0x400,
                                 'Refuse forwarding STOP through a replaced attempt directory')
                            try:
                                with (self.target/'STOP').open('x',encoding='utf-8') as stream:
                                    stream.write('Owned queue STOP/deadline\n')
                            except FileExistsError:pass
                            return
            except BaseException as error:self.error=error
        self.thread=threading.Thread(target=relay,name='owned-export-stop-relay',daemon=True)
        self.thread.start();return self
    def __exit__(self,*unused):
        self.done.set();self.thread.join(timeout=1)
        need(not self.thread.is_alive(),'Owned STOP relay did not close')
        if self.error is not None:raise AdaptiveExportQueueError('Owned STOP relay failed') from self.error


class AdaptiveExportQueue:
    """Durable target prefix and short-lived attempts are separate concepts.

    Default adapters are the production supervisor and shared proof authority.
    Optional injected adapters exist for bounded source tests and Root-owned
    controlled-pause qualification; they grant no native launch authority.
    """
    def __init__(self,run_root,*,bank,scratch_root,cache,dll,build_manifest,python,source_ref,action,target_phases,
                 closed_checkpoint_proof=None,max_attempts=8,max_wait_seconds=60.,deadline_seconds=700.,
                 poll_seconds=.25,action_readback=False,metadata_oracle=None,resident_window=None,original_facing_groups=False,
                 supervisor_factory=None,checkpoint_api=None,
                 capability_factory=None,observe_host=None,authority=None,verify_source=None,
                 attempt_context=None,clock=time.perf_counter,sleep=time.sleep,progress=None):
        from action_pilot import FiniteBankCapability,ResidentWindow,committed
        from action_export import COUNTS
        need(type(source_ref) is str and re.fullmatch('[0-9a-f]{40}',source_ref),'Full committed source reference required')
        need(action in COUNTS and type(target_phases) is int and 1<=target_phases<=COUNTS[action],
             'Finite cumulative phase target within one frozen action required')
        need(type(max_attempts) is int and 1<=max_attempts<=256,'Bounded1..256 attempts required')
        for value,limit,name in ((max_wait_seconds,3600.,'aggregate wait'),(deadline_seconds,86400.,'queue deadline'),
                                (poll_seconds,.5,'poll interval')):
            need(type(value) in (int,float) and math.isfinite(value) and 0<value<=limit,'Invalid '+name)
        need(poll_seconds>=.1,'Polling interval must be at least100ms')
        need(type(action_readback) is bool and (not action_readback or action=='lance_walk'),'Qualified readback action only')
        need(resident_window is None or type(resident_window)is ResidentWindow and resident_window.action==action,
             'Explicit typed resident ceiling for the same action required')
        need(type(original_facing_groups)is bool and (not original_facing_groups or
             (action=='lance_walk' and action_readback and resident_window is not None)),
             'Original groups require explicit resident lance_walk action readback')
        self.run_root=Path(run_root).resolve()
        need(self.run_root.is_relative_to(WORK) and self.run_root!=WORK and not self.run_root.exists(),
             'Fresh owned queue directory below FAST work root required')
        self.paths={key:Path(value).resolve() for key,value in dict(bank=bank,scratch_root=scratch_root,cache=cache,
            dll=dll,build_manifest=build_manifest,python=python).items()}
        self.source_ref,self.action,self.target=source_ref,action,target_phases
        self.max_attempts,self.max_wait_seconds,self.deadline_seconds=max_attempts,max_wait_seconds,deadline_seconds
        self.poll_seconds,self.action_readback=poll_seconds,action_readback
        self.metadata_oracle=Path(metadata_oracle).resolve() if metadata_oracle is not None else None
        self._metadata=None
        self.resident_window=self._resident_selection=resident_window
        self.original_facing_groups=self._original_selection=original_facing_groups
        self._active_resident_window=None
        self._active_requested_phases=ATTEMPT_PHASES
        self.capability_factory=capability_factory or FiniteBankCapability
        self.supervisor_factory,self.checkpoint_api=supervisor_factory,checkpoint_api
        self.observe_host,self.authority,self.verify_source=observe_host,authority or production_authority,verify_source or committed
        self.attempt_context=attempt_context or (lambda supervisor,path:nullcontext())
        self.clock,self.sleep,self.progress=clock,sleep,progress
        self.proof=deepcopy(closed_checkpoint_proof)
        self.done,self.attempts,self.wait_seconds=0,[],0.
        self.reload_resident_bytes=self.reload_commit_bytes=BOOTSTRAP_BYTES
        self.reload_commit_forecast_kind='bounded-bootstrap-increment'
        self.maximum_reported_job_peak_bytes=0
        self.state,self.events,self._probe='READY',[],None
        self._closure_pending=False
        self._last_admission=None
        self.policy=AdaptiveMemoryPolicy()
        self.stop=self.run_root/'STOP'
        self._last_now=None

    def _now(self):
        value=self.clock()
        need(type(value) in (int,float) and math.isfinite(value) and value>=0
             and (self._last_now is None or value>=self._last_now),'Invalid queue clock')
        self._last_now=value;return value

    def _control(self):
        if self.stop.exists():return 'STOPPED'
        if self._now()>=self.deadline:return 'DEADLINE'
        return None

    def _check(self):
        authority=self.authority()
        need(authority==self._authority,'Queue role/authority changed')
        need(self.resident_window==self._resident_selection,'Queue resident ceiling selection changed')
        need(type(self.original_facing_groups)is bool and self.original_facing_groups==self._original_selection,
             'Queue original-facing-groups selection changed')
        declared_groups=authority.get('originalFacingGroups',False)
        need(type(declared_groups)is bool and declared_groups==self.original_facing_groups,
             'Queue original-facing-groups authority changed')
        need(all(_sha(path)==digest for path,digest in self._sources.items()),'Queue execution source changed')
        self._check_lock()

    def _check_lock(self):
        value=self.lock.lstat()
        need((value.st_dev,value.st_ino)==self._lock_identity and value.st_nlink==1
             and not self.lock.is_symlink() and not getattr(value,'st_file_attributes',0)&0x400
             and _sha(self.lock)==self._lock_sha,'Queue ownership lock changed')

    def _check_metadata(self,stage):
        need(self.metadata_oracle==self._metadata_path and
             (self.metadata_oracle is None or self.metadata_oracle.resolve()==self._metadata_path),
             'Queued metadata reference path changed')
        if self._metadata is not None:self._metadata.verify_references(stage)

    def _emit(self,state,**details):
        self.state=state
        need(len(self.events)<2048,'Bounded queue event capacity exceeded')
        self.events.append(dict(state=state,completed_phases=self.done,attempts=len(self.attempts),**details))
        _save(self.run_root/'PROGRESS.json',self.summary())
        if self.progress is not None:self.progress(deepcopy(self.events[-1]))

    def summary(self):
        result=dict(schema='cat-adaptive-export-queue/1',state=self.state,source_ref=self.source_ref,
            action=self.action,target_phases=self.target,completed_phases=self.done,attempt_phase_window=ATTEMPT_PHASES,
            closed_checkpoint_proof=deepcopy(self.proof),attempts=deepcopy(self.attempts),wait_seconds=self.wait_seconds,
            reload_resident_target_bytes=self.reload_resident_bytes,reload_commit_growth_bytes=self.reload_commit_bytes,
            reload_commit_forecast_kind=self.reload_commit_forecast_kind,
            maximum_reported_job_peak_commit_bytes=self.maximum_reported_job_peak_bytes,
            closure_pending=self._closure_pending,
            events=deepcopy(self.events),complete=self.state=='COMPLETE',installed=False,full45minute_qualified=False,
            qualification_only=True,resident_multiphase_worker_pending=True,full17action_routing_pending=True)
        if self._metadata is not None:
            result.update(metadata_oracle=str(self._metadata_path),metadata_reference_files=deepcopy(self._metadata_files))
        if self.resident_window is not None:
            result.update(resident_window_ceiling=self.resident_window.record,resident_phase_commits=True,
                          attempt_phase_window=None if self._active_resident_window is None else self._active_requested_phases)
        if self._last_admission is not None:
            result['last_admission']=deepcopy(self._last_admission)
        if self.original_facing_groups:result['original_facing_groups']=True
        return result

    def _proof_acceptance(self):
        options={} if self.resident_window is None else dict(resident_window=self.resident_window)
        if self.original_facing_groups:options['original_facing_groups']=True
        return options

    def _load(self):
        if self.proof is None:return None
        value=self.checkpoint_api.load(deepcopy(self.proof),bank=self.paths['bank'],action=self.action,
            source_ref=self.source_ref,**self._proof_acceptance())
        need(type(value.done) is int and value.done==self.done,'Last closed phase prefix changed')
        return value

    def _observe(self):
        need(not self._closure_pending,'Idle memory observation requires positively retired owned attempts')
        if self.observe_host is not None:return self.observe_host()
        from supervise import MemoryProbe
        if self._probe is None:self._probe=MemoryProbe()
        sample=self._probe.snapshot()
        return MemoryObservation.from_probe(sample,own_working_set_bytes=0,observed_job_commit_bytes=0,
            owned_monotonic_seconds=self.clock(),job_limit_bytes=JOB_BYTES,commit_accounting='job-member-current-private-sum')

    def _wait(self):
        # Called only before any launch or after _accept proved actual closure.
        self._load();self.policy.request_quiescence()
        began=self._now();end=min(self.deadline,began+self.max_wait_seconds-self.wait_seconds)
        self._emit('WAITING')
        try:
            while True:
                control=self._control()
                if control:self._emit(control);return False
                self._check()
                checked_at=self._now()
                if checked_at>=end:self._emit('WAIT_TIMEOUT');return False
                observation=self._observe()
                need(type(observation) is MemoryObservation and observation.own_working_set_bytes==0
                     and observation.observed_job_commit_bytes==0 and observation.job_limit_bytes==JOB_BYTES,
                     'Waiting requires fresh host telemetry after all owned child memory is retired')
                now=self._now()
                decision=self.policy.decide(observation,BoundedMemoryRequest(self.reload_resident_bytes,self.reload_commit_bytes),
                                            now,quiesced=True)
                self._last_admission=dict(check_verified_monotonic_seconds=checked_at,
                    observed_monotonic_seconds=observation.observed_monotonic_seconds,
                    owned_monotonic_seconds=observation.owned_monotonic_seconds,
                    decision_monotonic_seconds=now,query_seconds=observation.query_seconds,
                    scope_process_count=observation.scope_process_count,
                    available_physical_bytes=observation.available_physical_bytes,
                    process_available_commit_bytes=observation.process_available_commit_bytes,
                    system_available_commit_bytes=observation.system_available_commit_bytes,
                    available_commit_bytes=min(observation.process_available_commit_bytes,observation.system_available_commit_bytes),
                    resident_target_bytes=self.reload_resident_bytes,commit_growth_bytes=self.reload_commit_bytes,
                    job_limit_bytes=observation.job_limit_bytes,mode=decision.mode.value,reason=decision.reason,
                    allowed=decision.allowed,fatal=decision.fatal,physical_growth_bytes=decision.physical_growth_bytes,
                    projected_available_physical_bytes=decision.projected_available_physical_bytes,
                    projected_available_commit_bytes=decision.projected_available_commit_bytes,
                    projected_job_commit_bytes=decision.projected_job_commit_bytes,
                    recovery_remaining_seconds=decision.recovery_remaining_seconds)
                need(not decision.fatal,'Fatal adaptive queue admission: '+decision.reason)
                if self._control():continue
                if now>=end:self._emit('WAIT_TIMEOUT');return False
                if decision.allowed:return True
                self.sleep(min(self.poll_seconds,end-now))
        finally:self.wait_seconds+=self._now()-began

    def _attempt(self):
        from action_pilot import ResidentWindow,WORKER
        from supervise import PilotSupervisor
        self._load();self._check()
        self._check_metadata('before_queue_attempt')
        serial=len(self.attempts)+1
        path=self.run_root/('attempt_'+str(serial).zfill(4))
        metadata={} if self.metadata_oracle is None else dict(metadata_oracle=self.metadata_oracle)
        self._active_requested_phases=(ATTEMPT_PHASES if self.resident_window is None else
            min(self.resident_window.max_phases,self.target-self.done))
        self._active_resident_window=(None if self.resident_window is None else
            ResidentWindow(self.action,self._active_requested_phases))
        resident={} if self._active_resident_window is None else dict(resident_window=self._active_resident_window)
        original={} if not self.original_facing_groups else dict(original_facing_groups=True)
        cap=self.capability_factory(path,bank=self.paths['bank'],out=path/'worker',
            scratch=self.paths['scratch_root']/('attempt_'+str(serial).zfill(4)),cache=self.paths['cache'],
            dll=self.paths['dll'],build_manifest=self.paths['build_manifest'],python=self.paths['python'],
            source_ref=self.source_ref,action=self.action,max_phases=self._active_requested_phases,
            action_readback=self.action_readback,cooperative_memory=True,closed_checkpoint_proof=deepcopy(self.proof),
            **metadata,**resident,**original)
        factory=self.supervisor_factory or PilotSupervisor
        supervisor=factory(path,WORKER,cap.args,job_gib=JOB_BYTES/GIB,resident_gib=4 if self.original_facing_groups else RESIDENT_BYTES/GIB,
            timeout=WORKER_SECONDS,blender_threads=2,cycles_allocation_log=True,adaptive_memory=True,bank_capability=cap)
        row=dict(run=str(path),phase_begin=self.done,state='RUNNING',input_proof=deepcopy(self.proof))
        if self._active_resident_window is not None:
            row.update(requested_phases=self._active_requested_phases,resident_window=self._active_resident_window.record)
        self.attempts.append(row);self._emit('RUNNING',run=str(path))
        self._closure_pending=True
        with _StopRelay(self,path),self.attempt_context(supervisor,path):report=supervisor.run_pilot()
        row.update(state=report.get('state'),reason=report.get('reason'),supervision=str(path/'SUPERVISION.json'))
        return path,report,row

    def _accept(self,path,report,row):
        need(type(report) is dict and report.get('cleanupErrors')==[],
             'Unclean supervision is fatal; closure remains pending')
        control=self._control()
        state,reason=report.get('state'),report.get('reason')
        absent=report.get('pid') is None
        if absent:
            need(state=='STOPPED_BY_GUARD' and type(reason) is str
                 and (reason.startswith('adaptive-admission-deferred:')
                      or control is not None and reason in ('owned-stop','pilot-timeout'))
                 and ('jobBeforeLaunch' not in report or report.get('ownedJobCloseCompleted') is True)
                 and not report.get('error'),'Unspawned admission Job must be positively closed')
        else:
            need(type(report.get('pid')) is int and report['pid']>0 and type(report.get('exitCode')) is int
                 and report.get('ownedJobCloseCompleted') is True,
                 'Positive process exit and actual owned Job closure required before control return or waiting')
        self._closure_pending=False
        need(not report.get('error'),'Failed supervision is fatal; no retry or checkpoint credit')
        if control:self._emit(control);return False
        if absent:
            need(state=='STOPPED_BY_GUARD' and type(reason) is str and reason.startswith('adaptive-admission-deferred:')
                 and ('jobBeforeLaunch' not in report or report.get('ownedJobCloseCompleted') is True),
                 'Only a positively retired memory admission deferral may wait')
            self._load();self._emit('ADMISSION_DEFERRED');return True
        need(report['exitCode']==0,'Nonzero worker exit is fatal; no automatic retry: '
             +repr(dict(state=state,reason=reason,exitCode=report['exitCode'])))
        yielded=state=='YIELDED_FOR_MEMORY'
        if yielded:
            need(report.get('adaptiveYielded') is True and reason=='adaptive-memory-yield',
                 'Verified cooperative cleanup acknowledgment required')
        else:
            need((state=='EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED' and not reason)
                 or (state=='UNACKNOWLEDGED_PAUSE_REQUIRES_COMPLETION_PROOF'
                     and reason=='parent-natural-completion-proof-required'
                     and report.get('parentCompletionProofRequired') is True and report.get('adaptiveYielded') is False),
                 'Fatal supervision; no retry or checkpoint credit: '+repr(dict(state=state,reason=reason)))
        # A stopped/critical attempt supplies a cause, not a reload candidate.
        # Classify it before any source/forecast work can mask that cause.
        self._check()
        self._check_metadata('before_queue_credit')
        self._reload_forecast(report)
        if self.resident_window is not None:return self._accept_resident(path,report,row,yielded)
        if yielded:
            if self.proof is None:
                # Shared authority owns zero-prefix provenance too; never clear
                # a nonempty first bank or reinterpret its early END here.
                self.proof=self.checkpoint_api.mint_yield(path/'CLOSED_ZERO_PREFIX.json',bank=self.paths['bank'],
                    action=self.action,source_ref=self.source_ref,supervision=path/'SUPERVISION.json')
            self._load();self._emit('YIELDED_NO_CREDIT');return True
        proof=self.checkpoint_api.mint(path/'CLOSED_FAST_CHECKPOINT.json',bank=self.paths['bank'],action=self.action,
            source_ref=self.source_ref,supervision=path/'SUPERVISION.json')
        verified=self.checkpoint_api.load(proof,bank=self.paths['bank'],action=self.action,source_ref=self.source_ref)
        need(type(verified.done) is int and verified.done==self.done+ATTEMPT_PHASES and verified.done<=self.target,
             'One verified complete phase per attempt required')
        self.proof,self.done=deepcopy(verified.pin),verified.done
        row['closed_checkpoint_proof']=deepcopy(self.proof)
        self._emit('CHECKPOINTED');return True

    def _accept_resident(self,path,report,row,yielded):
        actual=self._active_resident_window
        original={} if not self.original_facing_groups else dict(original_facing_groups=True)
        need(actual is not None and actual.record==row.get('resident_window')
             and actual.max_phases==self._active_requested_phases==row.get('requested_phases')
             and row.get('phase_begin')==self.done,'Actual resident attempt descriptor changed')
        if yielded:
            adaptive=report.get('adaptiveMemory')
            ack=adaptive.get('acknowledgment') if type(adaptive)is dict else None
            need(type(ack)is dict and 'checkpoint'in ack,'Authenticated resident cleanup checkpoint hint required')
            if ack['checkpoint'] is None:
                if self.proof is None:
                    self.proof=self.checkpoint_api.mint_yield(path/'CLOSED_ZERO_PREFIX.json',bank=self.paths['bank'],
                        action=self.action,source_ref=self.source_ref,supervision=path/'SUPERVISION.json',resident_window=actual,**original)
                self._load();self._emit('YIELDED_NO_CREDIT');return True
        # The ACK pin is only a branch hint. Shared mint owns actual END, CIX,
        # source, capability, provisional rows and ACK equality validation.
        proof=self.checkpoint_api.mint(path/'CLOSED_FAST_CHECKPOINT.json',bank=self.paths['bank'],action=self.action,
            source_ref=self.source_ref,supervision=path/'SUPERVISION.json',resident_window=actual,**original)
        verified=self.checkpoint_api.load(proof,bank=self.paths['bank'],action=self.action,source_ref=self.source_ref,
            **self._proof_acceptance())
        need(type(verified.done)is int and self.done<verified.done<=self.done+actual.max_phases
             and verified.done<=self.target and (yielded or verified.done==self.done+actual.max_phases),
             'Verified resident prefix must match the actual requested window')
        self.proof,self.done=deepcopy(verified.pin),verified.done
        row['closed_checkpoint_proof']=deepcopy(self.proof)
        self._emit('CHECKPOINTED');return True

    def _reload_forecast(self,report):
        # Physical reload uses the full measured WS forecast. The configured
        # admission estimate is not a hard WS limit. Commit reload charges
        # a NEW full configured Job cap from absent ownership, not a measured
        # or clipped historical peak and never a current-memory credit.
        resident=report.get('maximumObservedParent_peak_ws')
        final=report.get('finalJob')
        commit=final.get('peakJobCommitBytes') if type(final) is dict else None
        need(type(resident) is int and 0<resident<=JOB_BYTES,
             'Observed reload peak WS exceeds or lacks the bounded request envelope; review required')
        need(type(commit) is int and 0<commit<=2**64-1,'Invalid reported historical whole-Job peak')
        self.reload_resident_bytes=max(self.reload_resident_bytes,resident)
        self.maximum_reported_job_peak_bytes=max(self.maximum_reported_job_peak_bytes,commit)
        self.reload_commit_bytes=JOB_BYTES
        self.reload_commit_forecast_kind='configured-hard-job-cap-new-allocation'

    def run(self):
        need(self.state=='READY','Queue can run only once')
        self._authority=self.authority()  # Before directory, telemetry or worker construction.
        declared_groups=self._authority.get('originalFacingGroups',False)
        need(type(declared_groups)is bool and declared_groups==self.original_facing_groups,
             'Queue original-facing-groups selection differs from exact authority')
        if self.resident_window is None:
            need('residentWindow'not in self._authority,'Resident HOLD requires explicit queue selection')
        else:
            try:declared=type(self.resident_window).read(self._authority.get('residentWindow'))
            except ValueError as error:
                raise AdaptiveExportQueueError('Invalid typed resident ceiling in HOLD authority') from error
            need(declared==self.resident_window,
                 'Queue resident ceiling differs from exact HOLD authority')
        self._metadata_path=self.metadata_oracle
        names=SOURCES+(METADATA_SOURCES if self.metadata_oracle is not None else ())+(ORIGINAL_GROUP_SOURCES if self.original_facing_groups else ())
        self._sources={HERE/name:_sha(HERE/name) for name in names}
        for path in self._sources:self.verify_source(path,self.source_ref)
        if self.metadata_oracle is not None:
            from metadata_option import MetadataOption
            self._metadata=MetadataOption(self.metadata_oracle,work_root=ROOT/'_work')
            self._metadata_files=self._metadata.report()['reference_files']
            for key,path in (('metadataOracle',self.metadata_oracle),
                             ('metadataResult',self.metadata_oracle.with_name('RESULT.json'))):
                expected=dict(path=str(path),**self._metadata_files[str(path)])
                need(self._authority.get(key)==expected,'Queue metadata reference differs from exact HOLD authority: '+key)
        if self.checkpoint_api is None:
            from action_pilot import ClosedFastCheckpoint
            self.checkpoint_api=ClosedFastCheckpoint
        if self.proof is not None:
            initial=self.checkpoint_api.load(self.proof,bank=self.paths['bank'],action=self.action,source_ref=self.source_ref,
                **self._proof_acceptance())
            need(type(initial.done) is int and 0<=initial.done<=self.target,'Initial closed prefix exceeds target')
            self.proof,self.done=deepcopy(initial.pin),initial.done
            self._reload_forecast(initial.supervision)
        self.run_root.mkdir(parents=True,exist_ok=False)
        self.lock=self.run_root/'QUEUE_LOCK.json'
        _save(self.lock,dict(pid=os.getpid(),source_ref=self.source_ref,bank=str(self.paths['bank'])),exclusive=True)
        self._lock_sha=_sha(self.lock)
        value=self.lock.lstat();self._lock_identity=value.st_dev,value.st_ino
        self.deadline=self._now()+self.deadline_seconds
        try:
            while self.done<self.target and len(self.attempts)<self.max_attempts:
                if not self._wait():break
                control=self._control()
                if control:self._emit(control);break
                path,report,row=self._attempt()
                if not self._accept(path,report,row):break
            else:self._emit('COMPLETE' if self.done==self.target else 'ATTEMPT_LIMIT')
        except BaseException as error:
            self._emit('FAILED',error=repr(error));raise
        finally:
            _save(self.run_root/'RESULT.json',self.summary(),exclusive=True)
            self._check_lock()
            if not self._closure_pending:self.lock.unlink()
        return self.summary()


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('run-root','bank','scratch-root','cache','dll','build-manifest','python'):
        parser.add_argument('--'+name,type=Path,required=True)
    for name in ('source-ref','action'):parser.add_argument('--'+name,required=True)
    parser.add_argument('--target-phases',type=int,required=True)
    parser.add_argument('--closed-checkpoint-proof',type=Path)
    parser.add_argument('--max-attempts',type=int,default=8)
    parser.add_argument('--max-wait-seconds',type=float,default=60.)
    parser.add_argument('--deadline-seconds',type=float,default=700.)
    parser.add_argument('--action-readback',action='store_true')
    parser.add_argument('--metadata-oracle',type=Path)
    parser.add_argument('--resident-max-phases',type=int)
    parser.add_argument('--original-facing-groups',action='store_true')
    args=vars(parser.parse_args(argv));run=args.pop('run_root')
    maximum=args.pop('resident_max_phases')
    if maximum is not None:
        from action_pilot import ResidentWindow
        args['resident_window']=ResidentWindow(args['action'],maximum)
    result=AdaptiveExportQueue(run,progress=lambda event:print(json.dumps(event),flush=True),**args).run()
    print(json.dumps(result),flush=True)
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
