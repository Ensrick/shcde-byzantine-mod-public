"""Ordinary lance-walk retained-parent lease; no Raw/A0 authority.

The independent parent retains the sole anonymous outer Job handle. This lease
opens only a read-only parent process proof. Before asset START, both owners
verify creation/image identity and the parent authenticates renderer membership
through its original Job handle. All callbacks are synchronous and process-lived.
"""
import hashlib
import math
import os
from pathlib import Path
import sys
import time

from raw_float_mode import need, parsed, pin, pinned, publish, read_regular
import owned_run_native as native
from ordinary_profiles import profile_for_scope, RESIDENT2, exact, selected_gpu_scheduling, validate_gpu_scheduling_proof

GIB=2**30
SELECTION=dict(action='lance_walk',maxPhases=2,originalFacingGroups=True,actionReadback=True)
LIMITS=RESIDENT2.limits


def inner_limits(value,limits=LIMITS):
    need(type(value)is dict and value.get('limitBytes')==limits['innerJobBytes'] and value.get('flags')==0x2230
         and value.get('affinity')==0x5000 and value.get('priorityClass')==0x4000,
         'Exact ordinary inner Job limits/affinity/priority required')


def outer_limits(value,limits=LIMITS):
    need(type(value)is dict and value.get('capBytes')==limits['outerJobBytes'] and value.get('processCapBytes')==limits['outerProcessBytes']
         and value.get('flags')==0x2330 and value.get('affinity')==0x5000 and value.get('priority')==0x4000,
         'Exact ordinary outer no-breakaway Job limits required')


def checked_scope(scope,safety):
    hold=safety.require_released_hold();profile=profile_for_scope(scope)
    keys={'schema','sourceRef','selection','limits','owner','paths','sourcePins','executables','committedSourcePaths'}
    selected=selected_gpu_scheduling(hold,scope)
    if selected is not None:keys|={'gpuScheduling','gpuEntryWait'}
    if profile.tight_memory:keys.add('memoryPreset')
    limits=profile.limits
    need(type(scope)is dict and set(scope)==keys
         and scope['schema']==profile.scope_schema and exact(scope['selection'],profile.selection) and exact(scope['limits'],limits),
         'Exact ordinary scope; no unknown role fields')
    need(all(type(scope['limits'][key])is int for key in limits), 'Exact ordinary limit scalar types required')
    if not profile.diagnostic:
        need(type(scope['selection']['maxPhases'])is int and scope['selection']['originalFacingGroups']is True
             and scope['selection']['actionReadback']is True,'Exact ordinary scalar types required')
    ref=scope['sourceRef']
    need(type(ref)is str and len(ref)==40 and all(c in '0123456789abcdef' for c in ref)
         and hold.get('authoritySource')==hold.get('runtimeSourceRef')==hold.get('actorSourceRef')==ref,'Exact ordinary committed source reference')
    if profile.diagnostic:
        profile.validate_hold(hold,scope,Path(__file__).resolve().parents[2])
    else:
        need(all(marker not in hold for marker in ('originalDepth14Arm','ordinaryDiagnosticOwner',
                 'ordinaryMemoryPreset','phase1Team','phase2Coverage','rawFloatWitness','rawFloatOwner'))
             and hold.get('originalFacingGroups')is True and hold.get('actionReadback')is True
             and exact(hold.get('residentWindow'),profile.resident_window)
             and hold.get('cyclesConcurrentStatesFactor')=='0.25','Ordinary selector cannot inherit raw or alternate action policy')
    owner=scope['owner']
    expected_owner={'schema','entry','lease','supervisor','native','sharedHelpers'}
    if profile.diagnostic:expected_owner.add('profile')
    need(type(owner)is dict and set(owner)==expected_owner
         and owner['schema']==profile.owner_schema and hold.get(profile.owner_field)==owner
         and owner['lease']==pin(__file__),'Exact independent ordinary owner source pins')
    for key in expected_owner-{'schema'}:pinned(owner[key],256*1024)
    if profile.diagnostic:
        import ordinary_profiles
        need(owner['profile']==pin(ordinary_profiles.__file__),'Loaded closed profile strategy differs')
    need(type(scope['sourcePins'])is list and 0<len(scope['sourcePins'])<=256
         and sum(row['bytes'] for row in scope['sourcePins'])<=64*1024**2,'Bounded ordinary source closure')
    need(type(scope['committedSourcePaths'])is list and len(scope['committedSourcePaths'])>0
         and len(set(scope['committedSourcePaths']))==len(scope['committedSourcePaths']), 'Exact committed source domain')
    workers=[row for row in scope['sourcePins'] if Path(row['path']).name==Path(profile.worker).name]
    need(len(workers)==1,'One exact ordinary worker source pin required')
    safety.load_work_envelope(hold).validate_pilot(profile.worker,
        workers[0]['sha256'],
        budget=limits['innerJobBytes'],resident=profile.resident_bytes,timeout=300,blender_threads=2,cycles_allocation_log=True,worker_runtime='blender')
    for row in scope['sourcePins']:pinned(row,2*1024*1024)
    policies={}
    for key,name in (('policySha256','adaptive_memory.py'),('pressureGateSha256','pressure_gate.py')):
        rows=[row for row in scope['sourcePins'] if Path(row['path']).name==name]
        need(len(rows)==1,'One exact ordinary adaptive helper source pin required')
        policies[key]=rows[0]['sha256']
    need(hold.get('adaptiveMemory')==dict(enabled=True,**policies)
         and hold['adaptiveMemory']['enabled']is True,'Exact ordinary adaptive policy hashes required')
    helper=pin(sys.modules[pin.__module__].__file__)
    need(helper in scope['sourcePins'],'Shared authenticated file helper must belong to source closure')
    profile_pin=pin(sys.modules[profile_for_scope.__module__].__file__)
    need(profile_pin in scope['sourcePins'],'Loaded closed profile strategy must belong to complete source closure')
    need(type(scope['executables'])is list and len(scope['executables'])==2,'Pinned controller and renderer executable identities required')
    return hold


def process_image(api,handle,expected):
    actual=api.process_image(handle)
    need(actual['identity']==api.identity(handle) and Path(actual['path']).resolve()==Path(expected).resolve(),
         'Retained process executable path/creation identity differs')
    return actual


class OrdinaryResidentLease:
    def __init__(self,descriptor,*,scope,safety,source_check):
        self.scope,self.safety,self.source_check=scope,safety,source_check
        self.profile=profile_for_scope(scope)
        checked_scope(scope,safety);source_check()
        self.path=Path(descriptor).resolve();self.descriptor_pin=pin(self.path,16384)
        d=self.descriptor=parsed(pinned(self.descriptor_pin,16384))
        keys={'schema','nonce','sourceRef','selection','limits','parent','controller','parentImage','controllerImage','scope'}
        if self.profile.diagnostic:keys|={'arm','workerDeadline'}
        need(set(d)==keys
             and d['schema']==self.profile.protocol('parent') and exact(d['selection'],self.profile.selection) and exact(d['limits'],self.profile.limits)
             and d['sourceRef']==scope['sourceRef'] and type(d['nonce'])is str and len(d['nonce'])==32
             and all(c in '0123456789abcdef' for c in d['nonce']) and d['parent']['pid']==os.getppid(),
             'Exact current ordinary parent descriptor')
        self.arm=d['arm'] if self.profile.diagnostic else 'single'
        self.worker_deadline=d['workerDeadline'] if self.profile.diagnostic else None
        need(self.arm in self.profile.arms,'Known immutable workload arm required')
        if self.profile.diagnostic:
            need(type(self.worker_deadline) in (int,float) and math.isfinite(self.worker_deadline)
                 and 0<self.worker_deadline-time.perf_counter()<=300,'One remaining aggregate diagnostic worker deadline')
        need(parsed(pinned(d['scope'],131072))==scope,'Ordinary descriptor must bind exact scope bytes')
        need(scope['owner']['native']==pin(native.__file__), 'Loaded ordinary Native helper differs from owner pin')
        self.api=native.Native();self.parent=self.api.open_proof(d['parent'])
        self._pilot=self._child=None;self.ready=False;self.sequence=0;self.last_pulse=None
        self._validation_attempted=self._start_attempted=False
        try:
            self.identity=self.api.identity(self.api.api.GetCurrentProcess())
            need(self.identity==d['controller'] and self.api.member(self.api.api.GetCurrentProcess(),None),
                 'Exact ordinary controller must already be in retained parent Job')
            need(process_image(self.api,self.parent.handle,d['parentImage']['path'])==d['parentImage']
                 and process_image(self.api,self.api.api.GetCurrentProcess(),d['controllerImage']['path'])==d['controllerImage'],
                 'Parent/controller executable evidence changed')
            need(Path(d['parentImage']['path']).resolve()==Path(sys.executable).resolve()
                 and Path(d['controllerImage']['path']).resolve()==Path(sys.executable).resolve(), 'Ordinary parent/controller interpreter differs')
            self.check()
        except BaseException:
            self.parent.close();raise

    def check(self,deep=True):
        need(self.parent.poll()is None and self.api.identity(self.parent.handle)==self.descriptor['parent'], 'Ordinary parent process retired or changed')
        need(pin(self.path,16384)==self.descriptor_pin,'Ordinary parent descriptor changed')
        need(not (self.path.parent/'STOP').exists(),'Owned ordinary STOP requested')
        if deep:checked_scope(self.scope,self.safety);self.source_check()

    def gpu_scheduling_selection(self):
        # Callable before bind_pilot: Supervisor validates its role in __init__.
        # Each call renews the same scope/HOLD/helper joins, never activation by
        # a mutable controller flag or an inherited process priority.
        return selected_gpu_scheduling(checked_scope(self.scope,self.safety),self.scope)

    def _gpu_proof(self,renderer):
        selected=self.gpu_scheduling_selection()
        if selected is None:return None
        bundle=self._pilot.ordinary_gpu_scheduling_proof()
        return validate_gpu_scheduling_proof(bundle,selected,renderer,self.descriptor['scope'],time.perf_counter())

    def bind_pilot(self,pilot):
        from action_pilot import FiniteBankCapability,ResidentWindow
        import supervise
        self.check();cap=pilot.bank_capability
        if self.profile.diagnostic:
            need(type(pilot)is supervise.PilotSupervisor and self.scope['owner']['supervisor']==pin(supervise.__file__)
                 and self._pilot is None and cap is None and pilot.raw_guardian is None and pilot.raw_a0_authority is None
                 and pilot._raw_initial_request is None and pilot.adaptive_memory is True and pilot.budget==self.profile.limits['innerJobBytes']
                 and pilot.resident==self.profile.resident_bytes and pilot.timeout==300 and pilot.blender_threads==2
                 and pilot.cycles_allocation_log is True,'Exact diagnostic pilot; no bank or Raw capability')
            paths=self.profile.arm_paths(self.scope['paths'],self.arm)
            need(pilot.run==paths['out'].parent and pilot.worker==Path(self.scope['owner']['supervisor']['path']).with_name(Path(self.profile.worker).name)
                 and tuple(pilot.args)==self.profile.worker_args(paths,self.scope['sourceRef'],self.arm),
                 'Exact diagnostic worker, per-arm leaf and argv required')
            self._pilot=pilot;return
        need(type(pilot)is supervise.PilotSupervisor and self.scope['owner']['supervisor']==pin(supervise.__file__)
             and self._pilot is None and type(cap)is FiniteBankCapability and type(cap.resident_window)is ResidentWindow
             and exact(dict(action=cap.action,maxPhases=cap.maximum),self.profile.resident_window)
             and exact(cap.resident_window.record,self.profile.resident_window)
             and cap.copy_manifest is None and cap.closed_checkpoint_proof is None
             and cap.original_facing_groups is True and cap.action_readback is True and cap.cooperative_memory is True
             and cap.raw_a0_authority is None and cap.raw_float_witness_spec is None
             and pilot.raw_guardian is None and pilot.raw_a0_authority is None and pilot._raw_initial_request is None
             and pilot.adaptive_memory is True and pilot.budget==6*GIB and pilot.resident==4*GIB and pilot.timeout==300
             and pilot.blender_threads==2 and pilot.cycles_allocation_log is True and cap.source_ref==self.scope['sourceRef'],
             'One exact ordinary resident pilot; raw/default/unknown scopes refuse')
        expected={key:Path(value).resolve() for key,value in self.scope['paths'].items()}
        need(cap.paths==expected and pilot.run==cap.run==expected['out'].parent
             and pilot.worker==Path(self.scope['owner']['supervisor']['path']).with_name('action_export.py')
             and tuple(pilot.args)==cap.args,'Ordinary lease must bind exact run, worker, paths and argv')
        self._pilot=pilot

    def permit_nested_parent(self):
        need(self._pilot is not None,'Ordinary lease must bind before retained nesting')
        self.check();return True

    def before_start(self,child,job):
        self.check();need(self._pilot is not None and not self.ready and self._child is None,'One ordinary preSTART handshake')
        inner_limits(job.usage(),self.profile.limits)
        identity=self.api.identity(int(child._handle))
        need(identity['pid']==child.pid and self.api.member(int(child._handle),int(job.handle)), 'Exact renderer must be assigned to current inner Job')
        image=process_image(self.api,int(child._handle),self.scope['executables'][1]['path'])
        self._child=identity
        ready=dict(schema=self.profile.protocol('ready'),nonce=self.descriptor['nonce'],descriptor=self.descriptor_pin,
            sourceRef=self.scope['sourceRef'],selection=self.profile.selection,controller=self.identity,renderer=identity,
            rendererImage=image,innerJob=job.usage(),preSTART=True)
        gpu=self._gpu_proof(identity)
        if gpu is not None:ready['gpuScheduling']=gpu
        publish(self.path.parent/'INNER_READY.json',ready);ready_pin=pin(self.path.parent/'INNER_READY.json')
        deadline=time.perf_counter()+2
        while not (self.path.parent/'OUTER_ADMITTED.json').exists():
            self.check(deep=False)
            need(time.perf_counter()<deadline and self._pilot.watchdog.heartbeat()is None,'Ordinary preSTART parent acknowledgement expired')
            time.sleep(.025)
        admitted=parsed(read_regular(self.path.parent/'OUTER_ADMITTED.json',16384));self.check()
        need(admitted['schema']==self.profile.protocol('admitted') and admitted['nonce']==ready['nonce']
             and admitted['ready']==ready_pin and admitted['renderer']==identity and admitted['controller']==self.identity
             and admitted['parent']==self.descriptor['parent'] and admitted['fullMembershipRetained']is True,
             'Exact ordinary independent parent admission required')
        if gpu is not None:
            validate_gpu_scheduling_proof(admitted.get('gpuScheduling'),gpu['selection'],identity,
                self.descriptor['scope'],time.perf_counter())
        else:need('gpuScheduling' not in admitted,'Default ordinary admission cannot activate GPU scheduling')
        outer_limits(admitted['outerJob'],self.profile.limits);self.ready=True;self.pulse('preSTART',force=True)

    def completed_prestart_validation(self):
        need(not self._validation_attempted,'Ordinary validation milestone is one-shot');self._validation_attempted=True
        need(self.ready and self._pilot.ordinary_guardian is self and self._child is not None and not self._pilot._adaptive_started
             and self._pilot.watchdog.check()is None,'Genuine completed ordinary preSTART validation required')
        root=self._pilot.run;previous=self.last_pulse
        need(not any((root/name).exists() for name in ('STOP','START','START.pending')),
             'Stopped or already-started ordinary validation cannot progress')
        need(previous is not None and 0<=time.perf_counter()-previous<=2,'Previous ordinary pulse expired during validation')
        self.pulse('preSTART',force=True)
        need(0<=time.perf_counter()-previous<=2 and not any((root/name).exists() for name in ('STOP','START','START.pending')),
             'Previous ordinary pulse expired during milestone publication')
        need(self._pilot.watchdog.heartbeat()is None,'Ordinary validation exceeded watchdog budget')

    def authorize_start(self):
        need(self._validation_attempted and not self._start_attempted and not self._pilot._adaptive_started,
             'Ordinary final START admission is one-shot after validation')
        self._start_attempted=True;self.check()
        need(not any((self._pilot.run/name).exists() for name in ('STOP','START','START.pending')),
             'Stopped or already-started ordinary owner cannot authorize START')
        self.pulse('preSTART',force=True)
        request=dict(schema=self.profile.protocol('start-request'),nonce=self.descriptor['nonce'],
                     controller=self.identity,renderer=self._child,sequence=self.sequence,measuredAt=time.perf_counter())
        gpu=self._gpu_proof(self._child)
        if gpu is not None:request['gpuScheduling']=gpu
        target=self.path.parent/'START_REQUEST.json';publish(target,request);request_pin=pin(target)
        deadline=time.perf_counter()+2
        while not (self.path.parent/'START_ADMITTED.json').exists():
            self.check(deep=False)
            need(time.perf_counter()<deadline and self._pilot.watchdog.heartbeat()is None,'Final ordinary parent admission expired')
            time.sleep(.025)
        admitted=parsed(read_regular(self.path.parent/'START_ADMITTED.json',16384));self.check(deep=False)
        keys={'schema','nonce','request','parent','controller','renderer','measuredAt','gpu','host','outerJob'}
        if gpu is not None:keys.add('gpuScheduling')
        need(set(admitted)==keys
             and admitted['schema']==self.profile.protocol('start-admitted') and admitted['nonce']==request['nonce']
             and admitted['request']==request_pin and admitted['parent']==self.descriptor['parent']
             and admitted['controller']==self.identity and admitted['renderer']==self._child
             and type(admitted['measuredAt'])in (int,float) and math.isfinite(admitted['measuredAt'])
             and 0<=time.perf_counter()-admitted['measuredAt']<=1
             and admitted['gpu']['freeMiB']>=8192 and admitted['host']['availablePhysical']>=self.profile.limits['startupPhysicalBytes']
             and min(admitted['host']['processAvailableCommit'],admitted['host']['systemAvailableCommit'])>=self.profile.limits['startupCommitBytes'],
             'Exact fresh parent host/GPU admission required immediately before START')
        if gpu is not None:
            validate_gpu_scheduling_proof(admitted.get('gpuScheduling'),gpu['selection'],self._child,
                self.descriptor['scope'],time.perf_counter())
        outer_limits(admitted['outerJob'],self.profile.limits)
        need(self._pilot.watchdog.heartbeat()is None,'Final ordinary START watchdog expired')

    def pulse(self,stage,force=False):
        need(self.ready and stage in ('preSTART','supervision'),'Active ordinary lease pulse required')
        self.check(deep=False);now=time.perf_counter()
        need(math.isfinite(now) and (self.last_pulse is None or now>=self.last_pulse),'Ordinary pulse clock regressed')
        if not force and self.last_pulse is not None and now-self.last_pulse<.25:return
        self.sequence+=1
        value=dict(schema=self.profile.protocol('pulse'),nonce=self.descriptor['nonce'],controller=self.identity,
                   renderer=self._child,sequence=self.sequence,measuredAt=now,stage=stage)
        target=self.path.parent/'INNER_PULSE.json';pending=target.with_name(target.name+'.pending')
        need(not pending.exists(),'Preserve unexpected ordinary pulse temporary')
        publish(pending,value)
        if target.exists():self.api.replace_owned_snapshot(pending,target)
        else:pending.replace(target)
        self.last_pulse=now

    def finish(self,report):
        self.check()
        need(self.ready and report.get('pid')==self._child['pid'] and report.get('ownedJobCloseCompleted')is True
             and report.get('cleanupErrors')==[], 'Ordinary inner owner cleanup must actually finish')
        publish(self.path.parent/'INNER_OWNER_FINISHED.json',dict(schema=self.profile.protocol('finished'),
            nonce=self.descriptor['nonce'],controller=self.identity,renderer=self._child,
            supervision=pin(self._pilot.run/'SUPERVISION.json'),innerCleanupFinished=True))

    def close(self):self.parent.close()
