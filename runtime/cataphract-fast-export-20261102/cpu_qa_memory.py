"""Explicit bounded CPU QA reserves; no allocation, Job, worker or HOLD writes.

The controller injects this policy into the existing exact PilotSupervisor.
Only the fixed composition QA role may select it. Actor sources and closed
proof verification remain unchanged. An admission wait never grants START.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import resource_safety
from work_envelope import WorkEnvelope

ROOT=next(path for path in Path(__file__).resolve().parents
          if (path/'runtime/cataphract-fast-export-20261102/resource_safety.py').is_file())
FAST=ROOT/'runtime/cataphract-fast-export-20261102'
assert Path(resource_safety.__file__).resolve()==FAST/'resource_safety.py'
GIB=2**30
JOB_BYTES=RESIDENT_BYTES=GIB//2
RUNTIME_RESERVE_BYTES=4*GIB
ADMISSION_RESERVE_BYTES=11*GIB//2+JOB_BYTES+GIB//4
STABLE_SECONDS=2.
WORKER='runtime/cataphract-fast-export-20261102/composition_quality_probe.py'
WORKER_SHA256='61f1e87c847a881bd51db886238a656c88e635005f00382044a909e4d31c551f'
SCHEMA='cat-bounded-cpu-qa-memory/1'


def need(value,message):
    if not value:raise resource_safety.ResourceSafetyError(message)


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)


class CpuQaMemoryPolicy(resource_safety.DesktopReservePolicy):
    """The ordinary supervisor cancels on a returned runtime reason; no ACK."""
    def __init__(self,hold):
        self._hold=deepcopy(hold)
        self._identity=canonical(hold)
        self._stable_since=self._last_observed=self._last_admission_now=None
        self._last_sample=self._last_now=self._last_decision=None
        self._ready=False
        self._renew()

    @property
    def last_decision(self):
        return deepcopy(self._last_decision)

    def _renew(self):
        hold=resource_safety.require_released_hold()
        need(canonical(hold)==self._identity,'CPU QA authority changed')
        value=hold.get('cpuQaMemory')
        need(type(value)is dict and set(value)=={'schema','enabled','policySha256'}
             and value.get('schema')==SCHEMA and value.get('enabled')is True,
             'Exact explicit CPU QA memory authority required')
        path=Path(__file__).resolve()
        with path.open('rb')as stream:raw=stream.read(256*1024+1)
        need(0<len(raw)<=256*1024 and type(value.get('policySha256'))is str
             and hashlib.sha256(raw).hexdigest()==value['policySha256'],
             'CPU QA memory policy bytes changed')
        authority=WorkEnvelope.from_hold(hold)
        record=hold['workEnvelope']
        need(record.get('stage')=='actor-composition-qa'
             and record.get('schema')=='cat-actor-composition-qa/1'
             and type(record.get('maxJobBytes'))is int and record['maxJobBytes']==JOB_BYTES
             and type(record.get('maxResidentBytes'))is int and record['maxResidentBytes']==RESIDENT_BYTES
             and type(record.get('maxTimeoutSeconds'))in(int,float) and record['maxTimeoutSeconds']==75
             and type(record.get('blenderThreads'))is int and record['blenderThreads']==1
             and record.get('allowedWorkers')==[dict(path=WORKER,sha256=WORKER_SHA256)]
             and authority.worker_runtime=='python' and not authority.profile.gpu_scope,
             'CPU QA memory policy requires the exact512MiB CPU1 75s composition role')
        need(hold.get('actualPhase0BankDiagnostic')is True
             and type(hold.get('ordinaryBaselineDiagnostic',False))is bool
             and hold.get('ordinaryBaselineDiagnostic',False)is False
             and 'gpuScheduling'not in hold and 'adaptiveMemory'not in hold,
             'CPU QA policy requires actual phase0 mode without GPU or cooperative memory authority')
        with (ROOT/WORKER).open('rb')as stream:worker=stream.read(256*1024+1)
        need(0<len(worker)<=256*1024 and hashlib.sha256(worker).hexdigest()==WORKER_SHA256,
             'Fixed composition QA worker bytes changed')
        authority.validate_pilot(WORKER,WORKER_SHA256,budget=JOB_BYTES,resident=RESIDENT_BYTES,
            timeout=75,blender_threads=1,cycles_allocation_log=False,worker_runtime='python')

    def validate(self,sample,now):
        self._renew()
        super().validate(sample,now)
        need(sample['scopeProcessCount']>=100,'CPU QA whole-host scope lost')
        return dict(physicalReserveBytes=RUNTIME_RESERVE_BYTES,commitReserveBytes=RUNTIME_RESERVE_BYTES)

    def reason(self,sample,now,*,resident=0,budget=0,admission=False,physical_credit=0):
        need(type(admission)is bool and type(resident)is int and resident==RESIDENT_BYTES
             and type(budget)is int and budget==JOB_BYTES
             and type(physical_credit)is int and physical_credit==0,
             'CPU QA exact bounded request without memory credit required')
        reserves=self.validate(sample,now)
        need(self._last_now is None or now>=self._last_now,'CPU QA decision clock regressed')
        self._last_now=now
        commit=min(sample['processAvailableCommit'],sample['systemAvailableCommit'])
        reason=None
        if admission:
            observed=sample['monotonicSeconds']
            need(self._last_observed is None or observed>=self._last_observed,
                 'CPU QA admission observation regressed')
            fresh=self._last_observed is None or observed>self._last_observed
            if not fresh:
                need(sample==self._last_sample,'CPU QA reused observation changed')
            if (self._last_admission_now is not None and now-self._last_admission_now>1.
                    or self._last_observed is not None and observed-self._last_observed>1.):
                self._stable_since=None;self._ready=False
            fits=sample['availablePhysical']>=ADMISSION_RESERVE_BYTES and commit>=ADMISSION_RESERVE_BYTES
            if not fits:
                self._stable_since=None;self._ready=False
                reason='cpu-qa-insufficient-headroom'
            elif fresh:
                if self._stable_since is None:self._stable_since=now
                self._ready=now-self._stable_since>=STABLE_SECONDS
            if fits and not self._ready:reason='cpu-qa-admission-stability'
            if fresh:
                self._last_observed=observed;self._last_admission_now=now;self._last_sample=deepcopy(sample)
        elif sample['availablePhysical']<RUNTIME_RESERVE_BYTES or commit<RUNTIME_RESERVE_BYTES:
            self._stable_since=None;self._ready=False
            reason='cpu-qa-memory-reserve'
        self._last_decision=dict(schema=SCHEMA,admission=admission,allowed=reason is None,reason=reason,
            observedMonotonicSeconds=sample['monotonicSeconds'],checkedMonotonicSeconds=now,
            availablePhysicalBytes=sample['availablePhysical'],availableCommitBytes=commit,
            requiredBytes=ADMISSION_RESERVE_BYTES if admission else RUNTIME_RESERVE_BYTES,
            stableSeconds=0. if self._stable_since is None else max(0.,now-self._stable_since),
            ready=self._ready,commitCreditBytes=0,physicalCreditBytes=0)
        return reason,reserves
