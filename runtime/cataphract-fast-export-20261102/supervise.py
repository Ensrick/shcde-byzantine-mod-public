"""One pilot, a capped owned process tree, and a pre-asset START handshake.

The worker must wait for --start-token before importing/loading source assets.
The Job commit cap includes descendants, not GPU/driver memory. Parent working
set/private counters and whole-Job commit are reported separately. Bank writers
are refused by default; only the exact optional finite-bank capability opts in.
Physical admission may use an explicit measured resident estimate; without it,
the hard commit cap remains the conservative physical estimate.
No installer, desktop control, foreign-process termination, or retries.
"""
import argparse
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import threading
import uuid
from dataclasses import asdict
from datetime import datetime, timezone


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import resource_safety
assert Path(resource_safety.__file__).resolve() == HERE / 'resource_safety.py'
ROOT = HERE.parents[1]
WORK = ROOT / '_work/cataphract-fast-export-20261102'
SPEED = HERE.parent / 'cataphract-export-speed-20261029'
sys.path.insert(0, str(SPEED))
import profile_run as support
from system_probe import ExtendedLimit, MemoryProbe

assert Path(support.__file__).resolve() == SPEED / 'profile_run.py'
spec = support.importlib.util.spec_from_file_location('cat_fast_supervisor_legacy', support.LEGACY)
legacy = support.importlib.util.module_from_spec(spec)
spec.loader.exec_module(legacy)
GIB, AFFINITY, JOB_FLAGS = 2**30, 20480, 0x2230  # memory, affinity, priority, kill-on-close
CYCLES_ALLOCATION_LOG_ARGS = ('--debug-cycles', '--verbose', '3')
ACCOUNTING_PATH = Path(__file__).resolve().with_name('prestart_accounting.py')
MAX_ACCOUNTING_AGE_SECONDS = 1.
MAX_ACCOUNTING_SOURCE_BYTES = 256*1024
MAX_WORKER_SOURCE_BYTES = 256*1024
ADAPTIVE_POLICY_PATH = HERE / 'adaptive_memory.py'
PRESSURE_GATE_PATH = HERE / 'pressure_gate.py'
JOB_PRIVATE_PATH = HERE / 'job_private_commit.py'
GPU_PRIORITY_PATH = HERE / 'gpu_process_priority.py'
ADAPTIVE_WORKER = 'runtime/cataphract-fast-export-20261102/adaptive_control_probe.py'
ADAPTIVE_BOOTSTRAP_BYTES = 64*2**20
ADAPTIVE_CLEANUP_GRACE_SECONDS = 3.
ADAPTIVE_EXPORT_WORKER = 'runtime/cataphract-fast-export-20261102/action_export.py'
ADAPTIVE_EXPORT_BOOTSTRAP_BYTES = 256*2**20
ADAPTIVE_EXPORT_CLEANUP_GRACE_SECONDS = 60.
ADAPTIVE_SAME_FILM_WORKER = 'runtime/cataphract-fast-export-20261102/actor_same_film_probe.py'


def source_pin(path):
    relative = path.relative_to(ROOT).as_posix()
    ref = subprocess.check_output(['git', '-C', str(ROOT), 'log', '-1', '--format=%H', '--', relative],
                                  text=True, timeout=10).strip()
    canonical = subprocess.check_output(['git', '-C', str(ROOT), 'show', ref+':'+relative], timeout=10)
    raw = path.read_bytes()
    if raw.replace(b'\r\n', b'\n') != canonical:
        raise RuntimeError('Uncommitted pilot source: '+relative)
    return dict(path=str(path), source_ref=ref, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


class CappedJobLimits:
    """Exact shared native limit application; callers own admission/hold gates."""
    def _configure_limits(self, budget, affinity):
        try:
            limits = ExtendedLimit()
            limits.BasicLimitInformation.LimitFlags = JOB_FLAGS
            limits.BasicLimitInformation.Affinity = affinity
            limits.BasicLimitInformation.PriorityClass = subprocess.BELOW_NORMAL_PRIORITY_CLASS
            limits.JobMemoryLimit = budget
            if not self.api.SetInformationJobObject(self.handle, 9, C.byref(limits), C.sizeof(limits)):
                raise OSError(C.get_last_error(), 'Configure hard whole-pilot Job commit limit')
            self.api.QueryInformationJobObject.argtypes = [W.HANDLE, C.c_int, C.c_void_p, W.DWORD, C.POINTER(W.DWORD)]
            self.api.QueryInformationJobObject.restype = W.BOOL
            value = self.usage()
            if (value['limitBytes'] != budget or value['flags'] != JOB_FLAGS or value['affinity'] != affinity
                    or value['priorityClass'] != subprocess.BELOW_NORMAL_PRIORITY_CLASS):
                raise RuntimeError('Owned Job limit readback differs')
        except BaseException:
            self.close()
            raise

    def usage(self):
        handle = self.handle
        if not handle:
            raise RuntimeError('Owned Job is already closed; refusing NULL/current-Job query')
        value, returned = ExtendedLimit(), W.DWORD()
        if not self.api.QueryInformationJobObject(handle, 9, C.byref(value), C.sizeof(value), C.byref(returned)):
            raise OSError(C.get_last_error(), 'Read owned pilot Job accounting')
        if returned.value != C.sizeof(value):
            raise RuntimeError('Unexpected owned Job accounting layout')
        return dict(limitBytes=int(value.JobMemoryLimit), flags=int(value.BasicLimitInformation.LimitFlags),
                    affinity=int(value.BasicLimitInformation.Affinity), peakJobCommitBytes=int(value.PeakJobMemoryUsed),
                    priorityClass=int(value.BasicLimitInformation.PriorityClass))


class CappedJob(CappedJobLimits, support.OwnedJob):
    def __init__(self, budget, *, pilot=None):
        raw_a0 = getattr(pilot,'raw_a0_authority',None) if type(pilot) is PilotSupervisor else None
        authority = resource_safety.load_work_envelope(resource_safety.require_released_hold(raw_a0))
        verified = False
        if pilot is not None:
            if (type(pilot) is not PilotSupervisor or pilot.budget != budget or pilot.job_factory is not CappedJob
                    or pilot._job_creation_scope is None):
                raise ValueError('Only the exact current supervisor may scope a native Job')
            pilot._job_creation_scope = None  # Consume the one attempt opened only inside run_pilot.
            pilot.validate_work_envelope()  # Fresh actual worker bytes, caps and role checks before native construction.
            verified = True
        authority.validate_native_job(budget, pilot_verified=verified)
        if raw_a0 is not None:raw_a0.consume('inner-job')
        super().__init__()
        self._configure_limits(budget, AFFINITY)


class PilotSupervisor:
    def __init__(self, run_root, worker, worker_args=(), *, job_gib=6., resident_gib=None, timeout=600.,
                 blender_threads=2, cycles_allocation_log=False, probe=None, windows=None, job_factory=CappedJob, spawn=subprocess.Popen,
                 clock=time.perf_counter, sleep=time.sleep, pin=source_pin, bank_capability=None,
                 physical_prestart_credit=False, prestart_reader=None, adaptive_memory=False, raw_guardian=None,
                 raw_a0_authority=None, ordinary_guardian=None):
        resource_safety.require_released_hold(raw_a0_authority)
        self.raw_a0_authority=self._raw_a0_selection=raw_a0_authority
        if type(adaptive_memory) is not bool:
            raise ValueError('adaptive_memory must be an exact boolean')
        self.adaptive_memory = adaptive_memory
        self._adaptive_policy = self._adaptive_module = self._pressure_protocol = None
        self._gpu_module = self._gpu_source_identity = self._gpu_process = None
        self._gpu_selection_checked = False
        self._gpu_record = None
        self._gpu_ordinary_binding = None
        self._adaptive_child = self._adaptive_job = None
        self._adaptive_started = False
        self._adaptive_request = self._adaptive_requested_at = self._adaptive_decision = None
        self._adaptive_request_cause = self._adaptive_last_host = self._adaptive_start_hash = None
        self._adaptive_last_sample = None
        self._adaptive_private_sampler = self._adaptive_last_current_private = None
        self._adaptive_max_current_private = 0
        self._adaptive_postexit_counter_error = None
        self._adaptive_last_observation = self._adaptive_last_job_usage = None
        self._adaptive_source_identity = None
        self._raw_initial_request = None
        self._raw_admission_request = None
        if adaptive_memory:
            self._adaptive_session = uuid.uuid4().hex
            self._pause_event, self._pause_lock = threading.Event(), threading.Lock()
            self._pause_reason = None
        self.policy = resource_safety.DesktopReservePolicy()
        self._first_memory_telemetry_failure = None
        self.watchdog = None
        self._job_creation_scope = None
        if type(blender_threads) is not int or blender_threads not in (1, 2):
            raise ValueError('blender_threads must be the integer1 or2')
        self.blender_threads = blender_threads
        if type(cycles_allocation_log) is not bool:
            raise ValueError('cycles_allocation_log must be a boolean')
        self.cycles_allocation_log = cycles_allocation_log
        if type(physical_prestart_credit) is not bool or (prestart_reader is not None and not callable(prestart_reader)):
            raise ValueError('Owned preSTART physical credit requires an explicit boolean and optional callable reader')
        self.physical_prestart_credit, self.prestart_reader = physical_prestart_credit, prestart_reader
        self._accounting_source_pin = None
        self.run, self.worker = Path(run_root).resolve(), Path(worker).resolve()
        if (not self.run.is_relative_to(WORK.resolve()) or self.run == WORK.resolve() or
                not self.worker.is_relative_to(HERE) or not self.worker.is_file() or
                self.worker == Path(__file__).resolve() or self.worker.suffix != '.py'):
            raise ValueError('Unique owned pilot run and fast-export worker script required')
        if any(str(arg).startswith(('--start-token', '--producer', '--cycles-allocation-log', '--resident-gib', '--blender-threads',
                                    '--prestart-physical-credit', '--worker-runtime', '--runtime', '--executable', '--adaptive-memory')) or
               (bank_capability is None and str(arg).startswith('--bank')) for arg in worker_args):
            raise ValueError('Supervisor owns START, admission and logging; production bank arguments are forbidden')
        if self.worker==(HERE/'action_export.py').resolve() and bank_capability is None:
            raise ValueError('The finite bank worker requires its explicit reviewed capability')
        if type(job_gib) not in (int, float) or not math.isfinite(job_gib) or job_gib <= 0:
            raise ValueError('A finite positive whole-job commit budget is required')
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or not 0 < timeout <= 600:
            raise ValueError('Pilot timeout must be positive and at most600 seconds')
        self.budget, self.timeout, self.args = int(job_gib * GIB), timeout, list(worker_args)
        if self.budget < 1:
            raise ValueError('Whole-job commit budget must contain at least one byte')
        self.resident, self.resident_explicit = self.budget, resident_gib is not None
        if self.resident_explicit:
            try:
                estimate = resident_gib * GIB if type(resident_gib) in (int, float) else 0
                valid = math.isfinite(estimate) and estimate >= 1
            except OverflowError:
                valid = False
            if not valid:
                raise ValueError('Resident admission estimate must be finite, positive and contain at least one byte')
            self.resident = int(estimate)
        self.probe, self.windows, self.job_factory, self.spawn = probe, windows, job_factory, spawn
        self.clock, self.sleep, self.pin = clock, sleep, pin
        self.bank_capability=bank_capability
        self.raw_guardian=raw_guardian
        self.ordinary_guardian=ordinary_guardian
        if ordinary_guardian is not None:
            from ordinary_resident_lease import OrdinaryResidentLease
            if type(ordinary_guardian)is not OrdinaryResidentLease or raw_guardian is not None or raw_a0_authority is not None:
                raise ValueError('Only one exact ordinary or raw retained owner may be selected')
        if raw_a0_authority is not None:
            if (raw_a0_authority.role!='controller' or bank_capability is None
                    or getattr(bank_capability,'raw_a0_authority',None) is not raw_a0_authority
                    or raw_guardian is None or getattr(raw_guardian.safety,'authority',None) is not raw_a0_authority):
                raise ValueError('One exact controller authority must flow through capability, pilot and guardian')
        self.validate_work_envelope()
        if bank_capability is not None:
            from action_pilot import FiniteBankCapability
            if type(bank_capability) is not FiniteBankCapability:
                raise ValueError('Only the reviewed finite bank capability is permitted')
            bank_capability.validate(self.run,self.worker,self.args,self.budget,self.timeout)
        if raw_guardian is not None:
            from raw_float_owner_lease import RawGuardianLease
            if type(raw_guardian) is not RawGuardianLease or self._raw_initial_request != (4*GIB,6*GIB):
                raise ValueError('Only the exact default-off raw role may bind a retained outer guardian')
            raw_guardian.bind_pilot(self)
        elif self._raw_initial_request is not None:
            raise ValueError('Reviewed raw owned scope requires its synchronous guardian lease')
        if ordinary_guardian is not None:
            ordinary_guardian.bind_pilot(self)

    def _validate_memory(self, sample, now, callsite):
        """Keep the first failed policy inputs without changing its decision.

        Callers evaluate their existing clock exactly once at the original
        validation boundary. This helper never queries time/OS telemetry,
        retries a sample, adds progress credit, or changes freshness limits.
        Only fields consumed by DesktopReservePolicy.validate are copied;
        invalid/nonfinite/oversized values are represented as omitted scalars
        so this bounded observation remains strict-JSON serializable. Failure
        capture is best effort and can never replace the original exception.
        """
        try:
            return self.policy.validate(sample, now)
        except BaseException as original:
            try:
                if self._first_memory_telemetry_failure is None:
                    result = dict(schema='cat-first-memory-telemetry-failure/1',
                        callsite=callsite[:64] if type(callsite) is str else '<invalid-callsite>',
                        captureFailed=True,
                        maximumSampleAgeSeconds=resource_safety.MAX_SAMPLE_AGE,
                        maximumQuerySeconds=resource_safety.MAX_QUERY_SECONDS,
                        noNewTelemetryOrClockQuery=True)
                    self._first_memory_telemetry_failure = result
                    def scalar(value):
                        if value is None or type(value) is bool:
                            return value
                        if type(value) is int and abs(value) <= 2**128:
                            return value
                        if type(value) is float and math.isfinite(value):
                            return value
                        if type(value) is str:
                            return value[:128]
                        return None
                    keys = ('schema', 'processId', 'monotonicSeconds', 'querySeconds',
                        'totalPhysical', 'availablePhysical', 'processAvailableCommit',
                        'processCommitLimit', 'systemAvailableCommit', 'systemCommitTotal',
                        'systemCommitLimit', 'scopeProcessCount')
                    fields = {key: scalar(sample.get(key)) for key in keys} if type(sample) is dict else {}
                    measured = fields.get('monotonicSeconds')
                    checked_now = scalar(now)
                    age = (checked_now-measured if type(checked_now) in (int, float)
                           and type(measured) in (int, float) else None)
                    result.update(sampleFields=fields, validationNow=checked_now,
                        sampleAgeSeconds=scalar(age), querySeconds=fields.get('querySeconds'),
                        sampleFieldsScope='DesktopReservePolicy.validate consumed fields',
                        exceptionType=type(original).__name__[:64],
                        exceptionMessage=str(original)[:256], captureFailed=False)
            except BaseException:
                pass  # The policy's original exception and traceback remain primary.
            raise

    def validate_work_envelope(self):
        """Fresh authority and bounded current worker bytes before native work."""
        if self.raw_a0_authority is not self._raw_a0_selection:
            raise ValueError('A0 pilot authority cannot change')
        if self.raw_a0_authority is not None and (self.bank_capability is None
                or self.bank_capability.raw_a0_authority is not self.raw_a0_authority):
            raise ValueError('A0 capability and pilot authority must remain identical')
        hold = resource_safety.require_released_hold(self.raw_a0_authority)
        authority = resource_safety.load_work_envelope(hold)
        if hold['workEnvelope'].get('schema') == 'cat-adaptive-export-phase-work-envelope/1' and not self.adaptive_memory:
            raise ValueError('The cooperative export role requires explicit adaptive memory supervision')
        if hold['workEnvelope'].get('schema') == 'cat-adaptive-same-film-control-work-envelope/1' and not self.adaptive_memory:
            raise ValueError('The same-film control role requires explicit adaptive memory supervision')
        runtime = authority.worker_runtime
        if type(runtime) is not str or runtime not in ('blender', 'python'):
            raise ValueError('Fixed reviewed worker runtime required')
        if hasattr(self, 'worker_runtime') and self.worker_runtime != runtime:
            raise ValueError('Reviewed worker runtime changed during pilot')
        with self.worker.open('rb') as stream:
            raw = stream.read(MAX_WORKER_SOURCE_BYTES+1)
        if not 0 < len(raw) <= MAX_WORKER_SOURCE_BYTES:
            raise ValueError('Bounded nonempty worker source required for work envelope')
        authority.validate_pilot(self.worker.relative_to(ROOT).as_posix(), hashlib.sha256(raw).hexdigest(),
            budget=self.budget, resident=self.resident, timeout=self.timeout, blender_threads=self.blender_threads,
            bank_capability=self.bank_capability, cycles_allocation_log=self.cycles_allocation_log,
            physical_prestart_credit=self.physical_prestart_credit, worker_runtime=runtime)
        if self.adaptive_memory:
            self._validate_adaptive_authority(hold, authority, hashlib.sha256(raw).hexdigest())
        self._validate_gpu_scheduling(hold, authority)
        self.worker_runtime = runtime
        return hold['workEnvelope']

    def _validate_gpu_scheduling(self, hold, authority):
        """Optional explicit child-only GPU process scheduling, never a VRAM cap."""
        value = hold.get('gpuScheduling')
        if value is None:
            if self._gpu_source_identity is not None:
                raise ValueError('Required GPU scheduling cannot disappear during a session')
            self._gpu_selection_checked = True
            return
        if self._gpu_selection_checked and self._gpu_source_identity is None:
            raise ValueError('GPU scheduling cannot activate after the session selected OFF')
        if (type(value) is not dict or set(value) != {'schema', 'priorityClass', 'helperSha256'}
                or value.get('schema') != 'cat-owned-gpu-scheduling/1'
                or type(value.get('priorityClass')) is not int or value['priorityClass'] not in (0, 1)
                or not authority.profile.gpu_scope or authority.worker_runtime != 'blender'):
            raise ValueError('Exact owned GPU scheduling for a scoped Blender role required')
        if value['priorityClass'] == 0:
            from ordinary_resident_lease import OrdinaryResidentLease
            guardian = getattr(self, 'ordinary_guardian', None)
            if (type(guardian) is not OrdinaryResidentLease
                    or self.raw_guardian is not None or self.raw_a0_authority is not None
                    or guardian.gpu_scheduling_selection() != value):
                raise ValueError('Idle GPU scheduling requires the exact matching ordinary scope and lease')
            binding = getattr(self, '_gpu_ordinary_binding', None)
            if binding is not None and (binding[0] is not guardian or binding[1] != guardian.descriptor['scope']):
                raise ValueError('Ordinary Idle lease or frozen scope changed')
        expected = value['helperSha256']
        if type(expected) is not str or len(expected) != 64 or any(c not in '0123456789abcdef' for c in expected):
            raise ValueError('Exact GPU scheduling helper SHA required')
        with GPU_PRIORITY_PATH.open('rb') as stream:
            raw = stream.read(MAX_WORKER_SOURCE_BYTES+1)
        if not 0 < len(raw) <= MAX_WORKER_SOURCE_BYTES or hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError('GPU scheduling helper bytes differ from authority')
        identity = (value['schema'], value['priorityClass'], expected)
        if self._gpu_source_identity is not None and self._gpu_source_identity != identity:
            raise ValueError('GPU scheduling authority cannot change during a session')
        if self._gpu_module is None:
            name = 'cat_owned_gpu_priority_' + expected
            module = support.importlib.util.module_from_spec(
                support.importlib.util.spec_from_file_location(name, GPU_PRIORITY_PATH))
            exec(compile(raw, str(GPU_PRIORITY_PATH), 'exec'), module.__dict__)
            self._gpu_module, self._gpu_source_identity = module, identity
            if value['priorityClass'] == 0:
                self._gpu_ordinary_binding = (guardian, dict(guardian.descriptor['scope']))
            self._gpu_selection_checked = True
            self._gpu_record = dict(requiredPriorityClass=value['priorityClass'], helperSha256=expected,
                beforeStartSet=None, lastReadback=None, verifiedReadbacks=0, postExitQueryError=None,
                scope='Owned child GPU process scheduling only; no VRAM or desktop-latency guarantee')

    def _start_gpu_scheduling(self, child, job):
        if self._gpu_module is None: return
        self._gpu_process = self._gpu_module.GpuProcessPriority(int(child._handle), child.pid, int(job.handle))
        required = self._gpu_source_identity[1]
        proof = self._gpu_process.set_idle() if required == 0 else self._gpu_process.set_below_normal()
        if type(proof) is not dict or type(proof.get('priority_class')) is not int or proof['priority_class'] != required:
            raise RuntimeError('Owned GPU process priority set/readback failed')
        self._gpu_record.update(beforeStartSet=proof, lastReadback=proof)

    def _check_gpu_scheduling(self, child):
        if self._gpu_process is None or child.poll() is not None: return
        try:
            proof = self._gpu_process.query()
        except Exception as error:
            if child.poll() is not None:
                self._gpu_record['postExitQueryError'] = repr(error)
                return
            raise
        if (type(proof) is not dict or type(proof.get('priority_class')) is not int
                or proof['priority_class'] != self._gpu_source_identity[1]):
            raise RuntimeError('Owned GPU process priority changed or is unsupported')
        self._gpu_record['lastReadback'] = proof
        self._gpu_record['verifiedReadbacks'] += 1

    def ordinary_gpu_scheduling_proof(self):
        """Fresh selected-only readback for the ordinary READY/START chain.

        The same retained child and inner Job are queried; serialized handles
        are evidence, never authority for another process. The lease rechecks
        the paired immutable scope/HOLD/helper selection before each proof.
        Default and legacy BelowNormal sessions return None without querying.
        """
        if self._gpu_source_identity is None or self._gpu_source_identity[1] != 0:
            return None
        from ordinary_resident_lease import OrdinaryResidentLease
        guardian = getattr(self, 'ordinary_guardian', None)
        binding = getattr(self, '_gpu_ordinary_binding', None)
        if (type(guardian) is not OrdinaryResidentLease or binding is None
                or binding[0] is not guardian or binding[1] != guardian.descriptor['scope']
                or self.raw_guardian is not None or self.raw_a0_authority is not None):
            raise ValueError('Selected Idle scheduling lost its exact ordinary lease')
        selection = guardian.gpu_scheduling_selection()
        if (type(selection) is not dict or set(selection) != {'schema', 'priorityClass', 'helperSha256'}
                or (selection['schema'], selection['priorityClass'], selection['helperSha256']) != self._gpu_source_identity
                or type(selection['priorityClass']) is not int):
            raise ValueError('Ordinary Idle scheduling authority changed')
        child = getattr(self, '_gpu_child', None)
        owned = self._gpu_process
        if (child is None or child.poll() is not None or owned is None
                or owned.process != int(child._handle) or owned.pid != child.pid):
            raise ValueError('One live retained ordinary renderer is required for Idle proof')
        self._check_gpu_scheduling(child)
        if child.poll() is not None:
            raise ValueError('Exited ordinary renderer grants no Idle START proof')
        last = self._gpu_record['lastReadback']
        identity = last.get('identity') if type(last) is dict else None
        if (type(identity) is not dict or set(identity) != {'pid', 'creation_filetime', 'live'}
                or type(identity['pid']) is not int or identity['pid'] != child.pid
                or type(identity['creation_filetime']) is not int or identity['creation_filetime'] <= 0
                or identity['live'] is not True or identity != owned.identity
                or type(last.get('pid')) is not int or last['pid'] != child.pid
                or type(last.get('process_handle')) is not int or last['process_handle'] != owned.process
                or type(last.get('job_handle')) is not int or last['job_handle'] != owned.job):
            raise ValueError('Ordinary Idle proof belongs to a different child or Job')
        measured = self.clock()
        if type(measured) not in (int, float) or not math.isfinite(measured):
            raise ValueError('Finite monotonic ordinary Idle proof time required')
        proof = dict(last, identity=dict(identity), measuredAt=measured,
                     scope=dict(binding[1]))
        return dict(selection=dict(selection), proof=proof)

    def _validate_adaptive_authority(self, hold, authority, worker_sha256):
        """Only fixed reviewed adaptive controls or typed cooperative export."""
        worker = self.worker.relative_to(ROOT).as_posix()
        tiny = (authority.profile.schema == 'cat-adaptive-cpu-work-envelope/1'
            and set(authority.workers) == {ADAPTIVE_WORKER} and worker == ADAPTIVE_WORKER
            and self.budget == 128*2**20 and self.resident == ADAPTIVE_BOOTSTRAP_BYTES
            and self.timeout == 30 and self.blender_threads == 1 and authority.worker_runtime == 'python'
            and not self.cycles_allocation_log and self.bank_capability is None)
        original_groups=hold.get('originalFacingGroups',False) if authority.profile.schema=='cat-adaptive-export-phase-work-envelope/1' else False
        if type(original_groups)is not bool:
            raise ValueError('Exact original-facing-groups authority boolean required')
        export = (authority.profile.schema == 'cat-adaptive-export-phase-work-envelope/1'
            and set(authority.workers) == {ADAPTIVE_EXPORT_WORKER} and worker == ADAPTIVE_EXPORT_WORKER
            and self.budget == 6*GIB and self.resident == (4 if original_groups else 3)*GIB and self.timeout == 300
            and self.blender_threads == 2 and authority.worker_runtime == 'blender' and self.cycles_allocation_log)
        film_resident, film_scope, film_budget = 3*GIB, 'legacy-absent', 6*GIB
        guardian=getattr(self,'ordinary_guardian',None)
        diagnostic=guardian is not None and guardian.profile.diagnostic
        if 'ordinaryDiagnosticOwner' in hold and not diagnostic:
            raise ValueError('Named ordinary diagnostic requires its retained parent lease')
        if authority.profile.schema == 'cat-adaptive-same-film-control-work-envelope/1' and 'sameFilmScope' in hold:
            scope = hold['sameFilmScope']
            film_resident = None
            if (type(scope) is dict and all(type(scope.get(key)) is int for key in
                    ('phase', 'maximumContexts', 'renderJobs', 'samples', 'scale'))
                    and scope.get('maximumContexts') in (8, 30)
                    and scope == dict(action='lance_walk', phase=0, target='shield_20__face_5',
                        maximumContexts=scope['maximumContexts'], renderJobs=3, labels=['A', 'B', 'A2'], samples=64, scale=2)):
                film_scope = scope['maximumContexts']
                film_resident = (3 if film_scope == 8 else 4)*GIB
        if diagnostic:
            guardian.profile.validate_hold(hold,guardian.scope,ROOT)
            film_resident=guardian.profile.resident_bytes
            film_budget=guardian.profile.limits['innerJobBytes']
            film_scope=('ordinary-diagnostic',guardian.profile.name,guardian.arm)
        same_film = (authority.profile.schema == 'cat-adaptive-same-film-control-work-envelope/1'
            and set(authority.workers) == {ADAPTIVE_SAME_FILM_WORKER} and worker == ADAPTIVE_SAME_FILM_WORKER
            and self.budget == film_budget and self.resident == film_resident and self.timeout == 300
            and self.blender_threads == 2 and authority.worker_runtime == 'blender' and self.cycles_allocation_log
            and self.bank_capability is None and 'residentWindow' not in hold
            and hold.get('cyclesConcurrentStatesFactor') == '0.25')
        contract = None
        if same_film and diagnostic:
            paths=guardian.profile.arm_paths(guardian.scope['paths'],guardian.arm)
            if tuple(self.args)!=guardian.profile.worker_args(paths,guardian.scope['sourceRef'],guardian.arm):
                raise ValueError('Exact named diagnostic arm/source/out/scratch selector required')
            contract=('ordinary-diagnostic',tuple(self.args),'0.25',film_scope,film_resident,guardian.worker_deadline)
        elif same_film:
            if (len(self.args) != 6 or any(type(arg) is not str or not arg for arg in self.args)
                    or set(self.args[::2]) != {'--source-ref', '--out', '--scratch'}):
                raise ValueError('Exact same-film source/out/scratch arguments required')
            arguments = dict(zip(self.args[::2], self.args[1::2]))
            reference = arguments['--source-ref']
            if len(reference) != 40 or any(character not in '0123456789abcdef' for character in reference):
                raise ValueError('Exact same-film committed source reference required')
            contract = ('same-film-control', tuple(self.args), '0.25', film_scope, film_resident)
        if export:
            from action_pilot import FiniteBankCapability,ResidentWindow
            cap = self.bank_capability
            window=getattr(cap,'resident_window',None)
            selected_groups=getattr(cap,'original_facing_groups',False)
            if (type(selected_groups)is not bool or selected_groups!=original_groups
                    or self.args.count('--original-facing-groups')!=(1 if original_groups else 0)):
                raise ValueError('Exact original-facing-groups capability and worker flag required')
            if original_groups and (type(window)is not ResidentWindow or getattr(cap,'action',None)!='lance_walk'
                    or getattr(cap,'action_readback',None)is not True or self.args.count('--action-readback')!=1):
                raise ValueError('Original groups require resident lance_walk action readback')
            if (type(cap) is not FiniteBankCapability or getattr(cap, 'cooperative_memory', None) is not True
                    or type(getattr(cap, 'maximum', None)) is not int
                    or tuple(self.args) != cap.args or '--cooperative-memory' not in self.args):
                raise ValueError('Exact typed cooperative single-phase capability required')
            ceiling=None
            if window is None:
                if cap.maximum!=1 or '--resident-phase-commits'in self.args or 'residentWindow'in hold:
                    raise ValueError('Ordinary cooperative export requires one phase and no resident authority')
            else:
                if (type(window)is not ResidentWindow or window.action!=cap.action or window.max_phases!=cap.maximum
                        or self.args.count('--resident-phase-commits')!=1
                        or self.args[self.args.index('--max-phases')+1]!=str(cap.maximum)):
                    raise ValueError('Exact typed resident capability/worker window required')
                ceiling=window.authorize(hold)
            # Full validate() remains at the pristine pre-START boundaries. Its
            # output/bank immutability rules cannot be applied after valid writes.
            contract = (id(cap), cap.args, cap.maximum, cap.cooperative_memory,
                        str(cap.closed_checkpoint_proof), original_groups)
            if window is not None:contract+=(window.action,window.max_phases,ceiling.max_phases)
        if not (tiny or export or same_film) or self.physical_prestart_credit:
            raise ValueError('Adaptive memory requires an exact reviewed finite role')
        raw_spec=getattr(self.bank_capability,'raw_float_witness_spec',None) if export else None
        raw_flag='--raw-float-witness-spec'
        raw_contract=None;raw_request=None
        if hold.get('rawFloatWitness') is not None or raw_flag in self.args or raw_spec is not None:
            if (not export or not original_groups or raw_spec is None or cap.maximum!=1
                    or self.args.count(raw_flag)!=1
                    or self.args[self.args.index(raw_flag)+1]!=str(raw_spec)):
                raise ValueError('Exact default-off raw witness capability/CLI/authority required')
            from raw_float_mode import authorize_spec
            safety=resource_safety
            if self.raw_a0_authority is not None:
                from raw_a0_authority import BoundA0Safety
                safety=BoundA0Safety(resource_safety,self.raw_a0_authority)
            _,_,raw_hold_sha,raw_pin=authorize_spec(raw_spec,safety,cap.source_ref)
            raw_contract=(raw_pin['path'],raw_pin['sha256'],raw_hold_sha)
            if self.raw_a0_authority is not None:raw_contract+=(self.raw_a0_authority.authority_pin['sha256'],)
            raw_request=(4*GIB,6*GIB)
        contract=(contract,raw_contract)
        self._raw_initial_request=raw_request
        self._adaptive_export = export
        self._adaptive_same_film = same_film
        self._adaptive_bootstrap_bytes = ADAPTIVE_EXPORT_BOOTSTRAP_BYTES if export or same_film else ADAPTIVE_BOOTSTRAP_BYTES
        self._adaptive_cleanup_grace = ADAPTIVE_EXPORT_CLEANUP_GRACE_SECONDS if export or same_film else ADAPTIVE_CLEANUP_GRACE_SECONDS
        value = hold.get('adaptiveMemory')
        if (type(value) is not dict or set(value) != {'enabled', 'policySha256', 'pressureGateSha256'}
                or value.get('enabled') is not True):
            raise ValueError('Explicit pinned adaptiveMemory authority required')
        sources = []
        for path, key in ((ADAPTIVE_POLICY_PATH, 'policySha256'), (PRESSURE_GATE_PATH, 'pressureGateSha256')):
            expected = value[key]
            if type(expected) is not str or len(expected) != 64 or any(c not in '0123456789abcdef' for c in expected):
                raise ValueError('Exact adaptive helper SHA required')
            with path.open('rb') as stream:
                raw = stream.read(MAX_WORKER_SOURCE_BYTES+1)
            if not 0 < len(raw) <= MAX_WORKER_SOURCE_BYTES or hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError('Adaptive helper bytes changed: '+path.name)
            sources.append((path, raw))
        with JOB_PRIVATE_PATH.open('rb') as stream:
            private_source = stream.read(MAX_WORKER_SOURCE_BYTES+1)
        if not 0 < len(private_source) <= MAX_WORKER_SOURCE_BYTES:
            raise ValueError('Bounded current-private helper source required')
        sources.append((JOB_PRIVATE_PATH, private_source))
        identity = (worker_sha256, value['policySha256'], value['pressureGateSha256'], export, contract,
                    hashlib.sha256(private_source).hexdigest())
        if self._adaptive_source_identity is not None and identity != self._adaptive_source_identity:
            raise ValueError('Adaptive worker and helper identities cannot change during a session')
        if self._adaptive_policy is None:
            modules = []
            for path, raw in sources:
                name = 'cat_adaptive_'+path.stem+'_'+hashlib.sha256(raw).hexdigest()
                module = sys.modules.get(name)
                if module is None:
                    module = support.importlib.util.module_from_spec(support.importlib.util.spec_from_file_location(name, path))
                    sys.modules[name] = module
                    try:
                        exec(compile(raw, str(path), 'exec'), module.__dict__)
                    except BaseException:
                        sys.modules.pop(name, None)
                        raise
                modules.append(module)
            self._adaptive_module, self._pressure_protocol, self._job_private_module = modules
            self._adaptive_policy = self._adaptive_module.AdaptiveMemoryPolicy()
            self._adaptive_source_identity = identity

    def request_cooperative_pause(self, reason):
        """An explicit test/control request can only yield; it never grants memory."""
        if (not self.adaptive_memory or type(reason) is not str or not 0 < len(reason) <= 512
                or not reason.isprintable()):
            raise ValueError('A bounded adaptive pause reason is required')
        with self._pause_lock:
            if not self._pause_event.is_set():
                self._pause_reason = reason
                self._pause_event.set()

    def _request_memory_release(self, reason, cause):
        if self._adaptive_request is not None:
            return
        value = dict(schema='cat-memory-pressure-request/1', session=self._adaptive_session,
                     sequence=1, reason=reason)
        target, pending = self.run/'MEMORY_PRESSURE.json', self.run/'.MEMORY_PRESSURE.tmp'
        if target.exists() or pending.exists():
            raise RuntimeError('Retain unexpected existing pressure protocol evidence')
        with pending.open('xb') as stream:
            stream.write(json.dumps(value, separators=(',', ':')).encode())
            stream.flush(); os.fsync(stream.fileno())
        pending.rename(target)  # Windows atomic publication refuses an existing target.
        self._adaptive_request, self._adaptive_requested_at = value, self.clock()
        self._adaptive_request_cause = cause

    def _adaptive_reason(self, sample, admission):
        # Existing preSTART guards deliberately inspect one sample twice. Obtain
        # a genuinely new sample for the adaptive policy; never relax its reuse gate.
        if admission and self._adaptive_last_sample is not None and sample == self._adaptive_last_sample:
            sample = self.probe.snapshot()
            self._validate_memory(sample, self.clock(), 'adaptive-repeated-prestart-host')
        own_ws, current_private, usage = 0, 0, None
        if self._adaptive_job is not None:
            usage = self._adaptive_job.usage()
            if usage['limitBytes'] != self.budget:
                raise RuntimeError('Adaptive owned Job limit changed')
        if self._adaptive_child is not None:
            if self._adaptive_child.poll() is not None: return None
            if self._adaptive_private_sampler is None:
                self._adaptive_private_sampler = self._job_private_module.JobPrivateCommitSampler(
                    int(self._adaptive_job.handle), self._adaptive_child.pid, clock=self.clock)
            try:
                private_sample = self._adaptive_private_sampler.sample()
            except Exception as error:
                if self._adaptive_child.poll() is not None:
                    self._adaptive_postexit_counter_error = repr(error)
                    return None  # No sample credit; ordinary exit and parent proof remain mandatory.
                raise
            if (private_sample.get('schema') != 'cat-job-private-commit-sum/1'
                    or private_sample.get('accounting') != 'job-member-current-private-sum'):
                raise RuntimeError('Unsupported current-private counter contract')
            current_private = private_sample['private_commit_bytes']
            self._adaptive_last_current_private = private_sample
            self._adaptive_max_current_private = max(self._adaptive_max_current_private, current_private)
        if self._adaptive_started:
            counters = self.windows.counters(self._adaptive_child)
            if counters is None and self._adaptive_child.poll() is not None:
                return None
            if counters is None or type(counters.get('ws')) is not int or counters['ws'] < 0:
                raise RuntimeError('Current owned working set unavailable')
            own_ws = counters['ws']
        measured = self.clock()
        # Decide from host telemetry sampled after control/conflict and owned reads.
        # Keep the owned timestamp above: this query cannot refresh its age.
        sample = self.probe.snapshot()
        self._validate_memory(sample, self.clock(), 'adaptive-fresh-host-after-owned')
        if sample['scopeProcessCount'] < 100: return 'host-scope-lost'
        module = self._adaptive_module
        observation = module.MemoryObservation.from_probe(sample, own_working_set_bytes=own_ws,
            observed_job_commit_bytes=current_private, commit_accounting='job-member-current-private-sum',
            owned_monotonic_seconds=measured, job_limit_bytes=self.budget)
        forecast=self.admission_forecast()
        if admission and self._raw_initial_request is not None:
            if forecast != (4*GIB,6*GIB) or self.budget != 6*GIB:
                raise RuntimeError('Exact raw total Job budget and unchanged host reservation required')
            request = module.TotalJobBudgetRequest(forecast[0],forecast[1],self.budget)
            self._raw_admission_request = dict(accounting='total-job-budget',**asdict(request))
        else:
            request = module.BoundedMemoryRequest(forecast[0] if admission else self._adaptive_bootstrap_bytes,
                                                 forecast[1] if admission else 0)
        self._adaptive_last_observation = asdict(observation)
        self._adaptive_last_job_usage = dict(usage) if usage is not None else None
        decision = self._adaptive_policy.decide(observation, request, self.clock())
        self._adaptive_last_host = sample['monotonicSeconds']
        self._adaptive_last_sample = dict(sample)
        self._adaptive_decision = asdict(decision)
        self.last_reserves = dict(adaptiveMemory=True, physicalPauseBytes=4*GIB,
                                 physicalResumeBytes=11*GIB//2, physicalCriticalBytes=2*GIB)
        if decision.fatal:
            return 'adaptive-critical: '+decision.reason
        if admission:
            return None if decision.allowed else 'adaptive-admission-deferred: '+decision.reason
        if decision.mode in (module.MemoryMode.QUIESCE, module.MemoryMode.WAIT):
            self._request_memory_release(decision.reason, 'memory-policy')
        elif self._pause_event.is_set():
            self._request_memory_release(self._pause_reason, 'controlled-test')
        if self._adaptive_requested_at is not None and self.clock()-self._adaptive_requested_at >= self._adaptive_cleanup_grace:
            return 'adaptive-cleanup-grace-expired'
        return None

    def _adaptive_finish(self, record):
        """A worker cleanup ACK is not resource retirement; Job/exit gates follow it."""
        record['adaptiveMemory'] = dict(schema='cat-adaptive-supervision/1', session=self._adaptive_session,
            request=self._adaptive_request, requestCause=self._adaptive_request_cause,
            lastDecision=self._adaptive_decision, cleanupGraceSeconds=self._adaptive_cleanup_grace,
            lastObservation=self._adaptive_last_observation, lastJobUsage=self._adaptive_last_job_usage,
            commitAccounting='job-member-current-private-sum', physicalCreditBeforeSTARTBytes=0,
            lastCurrentPrivateSample=self._adaptive_last_current_private,
            maximumObservedCurrentPrivateBytes=self._adaptive_max_current_private,
            postExitCounterError=self._adaptive_postexit_counter_error)
        if self._raw_admission_request is not None:
            record['adaptiveMemory']['rawAdmissionRequest'] = self._raw_admission_request
        ack_path = self.run/'MEMORY_QUIESCED.json'
        def terminal_guard():
            now = self.clock()
            if type(now) not in (int, float) or not math.isfinite(now):
                raise RuntimeError('Invalid adaptive completion clock')
            reason = ('owned-stop' if (self.run/'STOP').exists() else 'pilot-timeout'
                      if now >= self.deadline else self.watchdog.reason if self.watchdog is not None else None)
            if reason:
                record.update(state='STOPPED_BY_GUARD', reason=reason)
            return reason
        def retirement_guard():
            if self._pressure_protocol._read(self.run/'START')[1] != self._adaptive_start_hash:
                raise RuntimeError('Adaptive START changed')
            job = record.get('finalJob', {})
            if (record.get('ownedJobCloseCompleted') is not True or self._adaptive_child.poll() is None
                    or job.get('limitBytes') != self.budget or job.get('flags') != JOB_FLAGS
                    or job.get('affinity') != AFFINITY or job.get('priorityClass') != subprocess.BELOW_NORMAL_PRIORITY_CLASS):
                raise RuntimeError('Adaptive physical retirement is not verified')
        if self._adaptive_request is None:
            if self._adaptive_same_film:
                try:
                    (self.run/'.MEMORY_QUIESCED.tmp').lstat()
                except FileNotFoundError:
                    pass
                else:
                    raise RuntimeError('Retain incomplete adaptive acknowledgment evidence')
            if ack_path.exists():
                raise RuntimeError('Unrequested adaptive cleanup acknowledgment')
            if (self._adaptive_export or self._adaptive_same_film) and not (record['error'] or record['reason'] or record['cleanupErrors']):
                if terminal_guard(): return
                self.validate_work_envelope()
                retirement_guard()
                terminal_guard()
            return
        if record['error'] or record['reason'] or record['cleanupErrors'] or record.get('exitCode') != 0:
            return
        if terminal_guard(): return
        self.validate_work_envelope()
        if self._adaptive_export or self._adaptive_same_film:
            try:
                (self.run/'.MEMORY_QUIESCED.tmp').lstat()
            except FileNotFoundError:
                pass
            else:
                raise RuntimeError('Retain incomplete adaptive acknowledgment evidence')
            try:
                ack_path.lstat()
            except FileNotFoundError:
                if self._adaptive_same_film:
                    raise RuntimeError('Same-film cleanup acknowledgment missing')
                # A request can arrive while normal cleanup is already running.
                # Exit/Job retirement alone cannot credit a phase or fake an ACK.
                retirement_guard()
                if terminal_guard(): return
                record['adaptiveMemory'].update(processExited=True, ownedJobClosed=True,
                    acknowledgmentPresent=False, parentCompletionProofRequired=True)
                record.update(state='UNACKNOWLEDGED_PAUSE_REQUIRES_COMPLETION_PROOF',
                    reason='parent-natural-completion-proof-required', parentCompletionProofRequired=True)
                return
        ack, digest = self._pressure_protocol._read(ack_path)
        keys = {'schema','status','session','sequence','pid','boundary','cleanup_report','checkpoint',
                'proof_sha256','parent_must_verify_exit'}
        cleanup, checkpoint = ack.get('cleanup_report'), ack.get('checkpoint')
        if (set(ack) != keys or ack.get('schema') != 'cat-memory-quiesced/1' or ack.get('status') != 'CLEANED_UP'
                or ack.get('session') != self._adaptive_session or type(ack.get('sequence')) is not int
                or ack['sequence'] != self._adaptive_request['sequence'] or type(ack.get('pid')) is not int
                or ack['pid'] != record.get('pid') or ack.get('parent_must_verify_exit') is not True
                or type(ack.get('boundary')) is not str or not 0 < len(ack['boundary']) <= 120
                or not ack['boundary'].isprintable() or type(cleanup) is not dict
                or cleanup.get('complete') is not True or type(cleanup.get('remaining_owned_resources')) is not int
                or cleanup['remaining_owned_resources'] != 0 or cleanup.get('errors') != []
                or self._adaptive_same_film and checkpoint is not None
                or checkpoint is not None and type(checkpoint) is not dict):
            raise RuntimeError('Invalid or foreign adaptive cleanup acknowledgment')
        raw = json.dumps(dict(cleanup_report=cleanup, checkpoint=checkpoint), allow_nan=False,
                         separators=(',', ':')).encode()
        if len(raw) > 4096 or hashlib.sha256(raw).hexdigest() != ack.get('proof_sha256'):
            raise RuntimeError('Adaptive cleanup proof changed')
        retirement_guard()
        record['adaptiveMemory'].update(acknowledgment=ack, acknowledgmentSha256=digest,
                                       processExited=True, ownedJobClosed=True)
        if terminal_guard(): return
        record.update(state='YIELDED_FOR_MEMORY', reason='adaptive-memory-yield', adaptiveYielded=True)

    def create_job(self):
        """Bind production native construction to this exact validated pilot."""
        if self.job_factory is CappedJob:
            return self.job_factory(self.budget, pilot=self)
        return self.job_factory(self.budget)  # Explicit injected fake/native boundary retains its existing API.

    def reason(self, sample, owned=None, admission=False, physical_credit=0, *, fresh_runtime_decision=False):
        if (type(physical_credit) is not int or not 0 <= physical_credit <= self.resident
                or physical_credit and (owned is None or not admission or not self.physical_prestart_credit)):
            raise ValueError('Only bounded owned preSTART physical credit is permitted')
        # Only the actual runtime loop opts in, after validating/logging its
        # original row. Default/direct callers keep the original observation.
        if (type(fresh_runtime_decision) is not bool or fresh_runtime_decision and
                (admission or (self.raw_guardian is None and getattr(self,'ordinary_guardian',None) is None) or not self._adaptive_started)):
            raise ValueError('Fresh decision telemetry requires a validated active raw runtime loop')
        self.validate_work_envelope()
        if self.watchdog is not None and self.watchdog.check(): return self.watchdog.reason
        if (self.run / 'STOP').exists(): return 'owned-stop'
        if self.clock() >= self.deadline: return 'pilot-timeout'
        if fresh_runtime_decision:
            # Source/authority housekeeping may age the already-valid logged
            # row. Read new counters, never alter its timestamp or retry an
            # exception; the same age/query/reserve policy validates this row.
            sample = self.probe.snapshot()
        self._validate_memory(sample, self.clock(), 'reason-host-after-envelope')
        if sample['scopeProcessCount'] < 100: return 'host-scope-lost'
        if legacy.conflicts(self.windows.processes(), owned): return 'game-or-other-renderer'
        if self._gpu_process is not None:
            self._check_gpu_scheduling(self._gpu_child)
        if self.adaptive_memory:
            return self._adaptive_reason(sample, admission)
        reason, self.last_reserves = self.policy.reason(sample, self.clock(), resident=self.resident,
            budget=self.budget, admission=admission, physical_credit=physical_credit)
        return reason

    def prestart_admission(self, child, job, token):
        """Fresh private-resident credit only; unsupported proof keeps old checks."""
        decision = dict(enabled=self.physical_prestart_credit, physicalCreditBytes=0, commitCreditBytes=0,
            commitCreditReason='Current charged Job commit is unqualified after unsuspended pre-assignment startup')
        if not self.physical_prestart_credit:
            decision['fallbackReason'] = 'explicit-opt-in-disabled'
            decision['hostSample'] = self.probe.snapshot()
            self.prestart_requirements(decision)
            return decision
        proof = None
        try:
            reader = self.prestart_reader
            if reader is None:
                # Read the pinned source directly, without a stale bytecode cache.
                expected = self._accounting_source_pin
                if (type(expected) is not dict or type(expected.get('bytes')) is not int
                        or not 0 < expected['bytes'] <= MAX_ACCOUNTING_SOURCE_BYTES):
                    raise RuntimeError('Bounded initial accounting source pin required')
                with ACCOUNTING_PATH.open('rb') as stream:
                    raw = stream.read(expected['bytes']+1)
                if len(raw) != expected['bytes'] or hashlib.sha256(raw).hexdigest() != expected.get('sha256'):
                    raise RuntimeError('Accounting helper bytes changed before their pinned compilation')
                module = support.importlib.util.module_from_spec(
                    support.importlib.util.spec_from_file_location('cat_owned_prestart_accounting', ACCOUNTING_PATH))
                exec(compile(raw, str(ACCOUNTING_PATH), 'exec'), module.__dict__)
                reader = module.read_owned_prestart
            proof = reader(child, job, token, budget=self.budget, flags=JOB_FLAGS, affinity=AFFINITY, clock=self.clock)
            decision['proof'] = proof
        except Exception as error:
            decision['fallbackReason'] = repr(error)
        # Sample host availability after the owned read, then enforce freshness
        # at the actual decision boundary. A failed host query is never retried.
        decision['hostSample'] = self.probe.snapshot()
        self.prestart_requirements(decision)
        if proof is None:
            return decision
        try:
            if type(proof) is not dict or proof.get('schema') != 'cat-owned-prestart-memory/1' or proof.get('complete') is not True:
                raise RuntimeError('Owned preSTART counter unavailable: '+str(proof.get('reason') if type(proof) is dict else 'invalid proof'))
            measured = proof.get('physical_private_resident_bytes')
            measured_at = proof.get('sampled_monotonic')
            if (type(proof.get('pid')) is not int or proof.get('pid') != child.pid
                    or type(proof.get('process_handle')) is not int or proof.get('process_handle') != int(child._handle)
                    or type(proof.get('job_handle')) is not int
                    or proof.get('job_handle') != int(job.handle)
                    or type(proof.get('commit_credit_bytes')) is not int or proof.get('commit_credit_bytes') != 0
                    or type(measured) is not int or not 0 <= measured <= self.resident
                    or type(measured_at) not in (int, float) or not math.isfinite(measured_at)
                    or not 0 <= self.clock()-measured_at <= MAX_ACCOUNTING_AGE_SECONDS
                    or child.poll() is not None or token.exists() or token.with_name(token.name+'.pending').exists()):
                raise RuntimeError('Owned current counter identity, freshness, estimate or preSTART boundary differs')
            decision.update(physicalCreditBytes=measured,
                physicalRequirementBytes=decision['physicalRequirementBytes']-measured, fallbackReason=None)
        except Exception as error:
            decision['fallbackReason'] = repr(error)
        return decision

    def admission_forecast(self):
        # Raw tuple: resident target and full HOST commit reservation. Its Job
        # charge is an explicit total ceiling at admission, not new growth.
        # Ordinary bootstrap stays incremental; no resident/private/peak credit.
        return self._raw_initial_request or (self._adaptive_bootstrap_bytes,self._adaptive_bootstrap_bytes)

    def prestart_requirements(self, decision):
        reserves = self._validate_memory(decision['hostSample'], self.clock(), 'prestart-host-after-accounting')
        if self.adaptive_memory:
            decision.update(adaptiveMemory=True, physicalCreditBytes=0,
                            physicalRequirementBytes=self.admission_forecast()[0]+4*GIB+GIB//4,
                            commitRequirementBytes=self.admission_forecast()[1]+4*GIB+GIB//4)
            return
        decision.update(reserves, physicalRequirementBytes=self.resident+reserves['physicalReserveBytes'],
                        commitRequirementBytes=self.budget+reserves['commitReserveBytes'])

    def run_pilot(self):
        authority = self.validate_work_envelope()
        self.run.mkdir(parents=True, exist_ok=False)
        record = dict(schema='cat-fast-pilot-supervision/1', state='STARTING', reason=None, error=None,
                      hardJobCommitLimitBytes=self.budget, affinity=AFFINITY, timeoutSeconds=self.timeout,
                      blenderThreads=self.blender_threads,
                      workerRuntime=self.worker_runtime,
                      admissionResidentEstimateBytes=self.resident, residentEstimateExplicit=self.resident_explicit,
                      physicalPrestartCreditEnabled=self.physical_prestart_credit,
                      reserveBytes=8*GIB, sampleIntervalSeconds=.1, startedTokenIssued=False,
                      reservePolicy='physical=max(8GiB,ceil(totalPhysical/4)); commit=max(8GiB,ceil(systemCommitLimit/5))',
                      maximumTelemetryAgeSeconds=resource_safety.MAX_SAMPLE_AGE,
                      maximumTelemetryQuerySeconds=resource_safety.MAX_QUERY_SECONDS,
                      maximumProgressGapSeconds=resource_safety.MAX_PROGRESS_GAP,
                      counterScope='Worker parent WS/private; whole owned Job peak commit separately; GPU not capped',
                      installed=False, bankWriter=self.bank_capability is not None)
        if self.adaptive_memory:
            record.update(adaptiveYielded=False, reserveBytes=4*GIB,
                          reservePolicy='Exact finite adaptive role: pinned incremental policy; no static8GiB floor')
        record['workEnvelope'] = authority
        child, job, samples, outputs = None, None, None, []
        cancellation, last_job, fatal = None, None, None
        began = self.clock(); self.deadline = began+self.timeout
        guardian=getattr(self,'ordinary_guardian',None)
        if guardian is not None and guardian.profile.diagnostic:
            # The second arm receives the same original absolute deadline. Its
            #300s envelope is a ceiling, never a fresh300s allowance.
            self.deadline=min(self.deadline,guardian.worker_deadline)
            record['ordinaryAggregateWorkerDeadline']=guardian.worker_deadline
        try:
            if self.bank_capability is not None:
                record['bankCapability']=self.bank_capability.validate(self.run,self.worker,self.args,self.budget,self.timeout)
            record['sources'] = [self.pin(path) for path in (Path(__file__).resolve(), self.worker, Path(resource_safety.__file__).resolve(),
                                  Path(resource_safety.__file__).resolve().with_name('work_envelope.py'),
                                  SPEED/'profile_run.py', SPEED/'system_probe.py', support.LEGACY)]
            if self.physical_prestart_credit:
                record['sources'].append(self.pin(ACCOUNTING_PATH))
                self._accounting_source_pin = record['sources'][-1]
            if self.adaptive_memory:
                record['sources'].extend(self.pin(path) for path in (ADAPTIVE_POLICY_PATH, PRESSURE_GATE_PATH, JOB_PRIVATE_PATH))
            if self._gpu_module is not None:
                record['sources'].append(self.pin(GPU_PRIORITY_PATH))
                record['gpuScheduling'] = self._gpu_record
            log_args = list(CYCLES_ALLOCATION_LOG_ARGS) if self.cycles_allocation_log else []
            record['cyclesAllocationLog'] = dict(enabled=self.cycles_allocation_log, blenderArguments=log_args,
                                                supervisorSource=record['sources'][0])
            self.probe = self.probe or MemoryProbe()
            self.windows = self.windows or legacy.Windows()
            record['startup'] = self.probe.startup
            topology = self.probe.startup['cpuTopology']['twoPhysicalCoreTrialMask']
            if topology['physicalCoreCount'] != 2 or not topology['allLogicalProcessorsPresent']:
                raise RuntimeError('Mask20480 does not identify exactly two available physical cores')
            flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS
            parent_job = self.probe.startup['currentJob']
            if parent_job['inAnyJob']:
                if self.raw_guardian is not None:
                    # Raw-only exact owner keeps the renderer in its independent
                    # guardian's Job as well as this existing nested inner Job.
                    # No breakaway and no duplicated/inherited Job handle.
                    if self.raw_guardian.permit_nested_parent() is not True:
                        raise RuntimeError('Retained raw guardian refused nested ownership')
                elif getattr(self,'ordinary_guardian',None) is not None:
                    if self.ordinary_guardian.permit_nested_parent() is not True:
                        raise RuntimeError('Retained ordinary guardian refused nested ownership')
                else:
                    if not parent_job.get('memoryLimitsKnown') or not parent_job.get('limitFlags', 0) & 0x800:
                        raise RuntimeError('Parent Job cannot explicitly release this new worker into its capped Job')
                    flags |= subprocess.CREATE_BREAKAWAY_FROM_JOB
            elif self.raw_guardian is not None:
                raise RuntimeError('Raw owned renderer requires an existing independent parent Job')
            elif getattr(self,'ordinary_guardian',None) is not None:
                raise RuntimeError('Ordinary owned renderer requires its existing independent parent Job')
            initial = self.probe.snapshot(); record['initialMemory'] = initial
            reserves = self._validate_memory(initial, self.clock(), 'initial-host')
            if self.adaptive_memory:
                record.update(admissionPhysicalRequirementBytes=self.admission_forecast()[0]+4*GIB+GIB//4,
                              admissionCommitRequirementBytes=self.admission_forecast()[1]+4*GIB+GIB//4)
            else:
                record.update(reserves, admissionPhysicalRequirementBytes=self.resident+reserves['physicalReserveBytes'],
                              admissionCommitRequirementBytes=self.budget+reserves['commitReserveBytes'])
            record['reason'] = self.reason(initial, admission=True)
            if record['reason']: return record
            token = self.run/'START'
            if self.worker_runtime == 'python':
                command = [sys.executable, '-I', '-B', str(self.worker), *self.args, '--start-token', str(token)]
            else:
                command = [str(support.BLENDER), '--background', '--factory-startup', '-t', str(self.blender_threads),
                           '--python-exit-code', '1', *log_args, '--python', str(self.worker), '--',
                           *self.args, '--start-token', str(token)]
            record['argv'] = command
            environment = dict(os.environ, PYTHONHASHSEED='0', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS=str(self.blender_threads),
                               DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false', DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
            self._job_creation_scope = object()
            try:
                job = self.create_job()  # Configure before Popen; membership precedes START.
                if self.adaptive_memory: self._adaptive_job = job
            finally:
                self._job_creation_scope = None
            cancellation = resource_safety.OwnedJobCancellation(job.close)
            record['jobBeforeLaunch'] = last_job = job.usage()
            record['reason'] = self.reason(self.probe.snapshot(), admission=True)
            if record['reason']: return record
            for name in ('stdout.log', 'stderr.log'): outputs.append((self.run/name).open('xb'))
            if self.bank_capability is not None:
                record['bankCapabilityBeforeLaunch']=self.bank_capability.validate(self.run,self.worker,self.args,self.budget,self.timeout)
            child = self.spawn(command, cwd=ROOT, env=environment, stdin=subprocess.DEVNULL,
                               stdout=outputs[0], stderr=outputs[1],
                               creationflags=flags)
            if self.adaptive_memory: self._adaptive_child = child
            record['pid'] = child.pid
            job.assign(child)
            self.watchdog = resource_safety.ProgressWatchdog(cancellation, self.deadline, clock=self.clock)
            self.watchdog.start()
            if not self.windows.k.SetProcessAffinityMask(int(child._handle), AFFINITY):
                raise RuntimeError('Owned pilot affinity failed')
            self._gpu_child = child
            self._start_gpu_scheduling(child, job)
            if self.raw_guardian is not None:self.raw_guardian.before_start(child,job)
            if getattr(self,'ordinary_guardian',None) is not None:self.ordinary_guardian.before_start(child,job)
            record['jobBeforeStart'] = last_job = job.usage()
            record['preStartAdmission'] = self.prestart_admission(child, job, token)
            if self.raw_guardian is not None:
                record['rawGuardianPreStartReason'] = dict(entered=True, returned=False)
            record['reason'] = self.reason(record['preStartAdmission']['hostSample'], child.pid, admission=True,
                physical_credit=record['preStartAdmission']['physicalCreditBytes'])
            if self.raw_guardian is not None:
                record['rawGuardianPreStartReason'].update(returned=True, reason=record['reason'])
            if record['reason']: return record
            if self.raw_guardian is not None:
                record['rawGuardianValidationMilestone'] = dict(entered=True, returned=False)
                milestone = self.raw_guardian.completed_prestart_validation()
                record['rawGuardianValidationMilestone'].update(returned=True, **milestone)
            if getattr(self,'ordinary_guardian',None) is not None:
                self.ordinary_guardian.completed_prestart_validation()
                record['ordinaryGuardianValidationCompleted']=True
            if self.bank_capability is not None:
                record['bankCapabilityBeforeStart']=self.bank_capability.validate(self.run,self.worker,self.args,self.budget,self.timeout)
            # Capability/file checks may themselves consume the telemetry lease.
            final_host = self.probe.snapshot() if self.adaptive_memory else record['preStartAdmission']['hostSample']
            if self.adaptive_memory: record['preStartAfterCapabilityHostSample'] = final_host
            record['reason'] = self.reason(final_host, child.pid, admission=True,
                physical_credit=0 if self.adaptive_memory else record['preStartAdmission']['physicalCreditBytes'])
            if record['reason']: return record
            if self.watchdog.heartbeat():
                record['reason'] = self.watchdog.reason; return record
            payload = dict(schema='cat-fast-pilot-start/1', pid=child.pid, supervisorPid=os.getpid(),
                           jobCommitLimitBytes=self.budget, affinity=AFFINITY, blenderThreads=self.blender_threads,
                           issuedUtc=datetime.now(timezone.utc).isoformat())
            if self.worker_runtime == 'python':
                payload['workerRuntime'] = 'python'
            if self.adaptive_memory:
                payload['adaptiveMemory'] = dict(schema='cat-adaptive-start/1', session=self._adaptive_session)
            if self.bank_capability is not None:
                payload['bankCapabilitySha256']=record['bankCapabilityBeforeStart']['sha256']
            pending = self.run/'START.pending'
            if self.raw_a0_authority is not None:self.raw_a0_authority.consume('START')
            if getattr(self,'ordinary_guardian',None) is not None:self.ordinary_guardian.authorize_start()
            if getattr(self, '_gpu_source_identity', None) is not None and self._gpu_source_identity[1] == 0:
                selected = self.ordinary_gpu_scheduling_proof()
                payload['gpuScheduling'] = selected['selection']
                payload['gpuSchedulingProof'] = selected['proof']
            with pending.open('x', encoding='utf-8') as start:
                json.dump(payload, start); start.flush(); os.fsync(start.fileno())
            # Windows rename publishes complete contents and refuses an existing destination.
            pending.rename(token)
            if self.adaptive_memory:
                self._adaptive_start_hash = hashlib.sha256(token.read_bytes()).hexdigest()
                self._adaptive_started = True
            record['startToken'] = payload
            record.update(startedTokenIssued=True, state='RUNNING_OWNED_PILOT')
            support.save(self.run/'SUPERVISION.json', record)
            samples = (self.run/'samples.jsonl').open('x', encoding='utf-8')
            while child.poll() is None:
                if self.raw_guardian is not None:self.raw_guardian.pulse('supervision')
                if getattr(self,'ordinary_guardian',None) is not None:self.ordinary_guardian.pulse('supervision')
                tick = self.clock(); memory = self.probe.snapshot(); counters = self.windows.counters(child)
                usage = last_job = job.usage()
                if self.adaptive_memory and counters is None and child.poll() is not None:
                    break
                if counters is None: raise RuntimeError('Owned process telemetry unavailable')
                self._validate_memory(memory, self.clock(), 'runtime-loop-host-after-counters')
                for key in ('availablePhysical', 'processAvailableCommit', 'systemAvailableCommit'):
                    record['minimum_'+key] = min(record.get('minimum_'+key, memory[key]), memory[key])
                for key in ('peak_ws', 'private', 'peak_commit'):
                    record['maximumObservedParent_'+key] = max(record.get('maximumObservedParent_'+key, 0), counters[key])
                samples.write(json.dumps(dict(seconds=tick-began, memory=memory, parent=counters, job=usage))+'\n'); samples.flush()
                if self.raw_guardian is not None and self._adaptive_started:
                    record['reason'] = self.reason(memory, child.pid, fresh_runtime_decision=True)
                elif getattr(self,'ordinary_guardian',None) is not None and self._adaptive_started:
                    record['reason'] = self.reason(memory, child.pid, fresh_runtime_decision=True)
                else:
                    record['reason'] = self.reason(memory, child.pid)
                if record['reason']: break
                if self.watchdog.heartbeat():
                    record['reason'] = self.watchdog.reason; break
                self.sleep(max(0., .1-(self.clock()-tick)))
        except BaseException as error:
            record['error'] = repr(error)
            try:
                if self._first_memory_telemetry_failure is not None:
                    record['firstMemoryTelemetryFailure'] = self._first_memory_telemetry_failure
            except BaseException:
                pass  # Diagnostic transfer must not replace the current failure.
            if not isinstance(error, Exception): fatal = error
        finally:
            cleanup = []
            # Kill-on-close precedes every potentially failing/blocking log close
            # and receipt write. Never query native telemetry during teardown.
            if cancellation is not None:
                cancellation.close()
            if self.watchdog is not None:
                try:
                    if not self.watchdog.stop(): cleanup.append('owned watchdog did not stop within .25 seconds')
                except BaseException as error:
                    cleanup.append('watchdog stop: '+repr(error))
                    if not isinstance(error, Exception) and fatal is None: fatal = error
                record['watchdogReason'] = self.watchdog.reason
                if self.watchdog.reason: record['reason'] = self.watchdog.reason
            if cancellation is not None:
                record['ownedJobCloseCompleted'] = cancellation.completed
                if not cancellation.completed: cleanup.append('owned Job close remains pending')
                if cancellation.error: cleanup.append('owned Job close: '+cancellation.error)
                if cancellation.fatal is not None and fatal is None: fatal = cancellation.fatal
            if last_job is not None:
                record['finalJob'] = last_job
                record['finalJobObservation'] = 'last successful read before owned close; not post-exit accounting'
            if child is not None:
                try:
                    if child.poll() is None: child.terminate()
                    record['exitCode'] = child.wait(timeout=10)
                except BaseException as error: cleanup.append(repr(error))
            for output in ([samples] if samples is not None else [])+outputs:
                try: output.close()
                except BaseException as error:
                    cleanup.append('log close: '+repr(error))
                    if not isinstance(error, Exception) and fatal is None: fatal = error
            record.update(cleanupErrors=cleanup, seconds=self.clock()-began)
            record['state'] = ('FAILED' if record['error'] or cleanup else 'STOPPED_BY_GUARD' if record['reason'] else
                               'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED' if record.get('exitCode') == 0 else 'NATIVE_FAILED')
            if self.adaptive_memory:
                try: self._adaptive_finish(record)
                except BaseException as error:
                    record['error'] = record['error'] or 'adaptive acknowledgment: '+repr(error)
                    record['state'] = 'FAILED'
                    if not isinstance(error, Exception) and fatal is None: fatal = error
            support.save(self.run/'SUPERVISION.json', record)
        if fatal is not None: raise fatal
        return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-root', required=True, type=Path)
    parser.add_argument('--worker', required=True, type=Path)
    parser.add_argument('--job-gib', type=float, default=6.)
    parser.add_argument('--resident-gib', type=float, default=None,
                        help='Measured resident estimate for physical admission only; defaults to the hard Job cap.')
    parser.add_argument('--timeout', type=float, default=600.)
    parser.add_argument('--blender-threads', type=int, choices=(1, 2), default=2,
                        help='Global Blender task-scheduler thread count; defaults to2.')
    parser.add_argument('--cycles-allocation-log', action='store_true',
                        help='Opt in to logging-only Cycles named allocation diagnostics (verbosity3).')
    parser.add_argument('--prestart-physical-credit', action='store_true',
                        help='Opt in to qualified current owned private-resident credit after spawn; commit guards stay full.')
    parser.add_argument('--adaptive-memory', action='store_true',
                        help='Exact pinned finite adaptive role; cooperative cleanup precedes process retirement.')
    parser.add_argument('worker_args', nargs=argparse.REMAINDER)
    args = parser.parse_args(); rest = args.worker_args
    resource_safety.require_released_hold()
    result = PilotSupervisor(args.run_root, args.worker, rest[1:] if rest[:1] == ['--'] else rest,
                             job_gib=args.job_gib, resident_gib=args.resident_gib, timeout=args.timeout,
                             blender_threads=args.blender_threads,
                             cycles_allocation_log=args.cycles_allocation_log,
                             physical_prestart_credit=args.prestart_physical_credit,
                             adaptive_memory=args.adaptive_memory).run_pilot()
    print(json.dumps(dict(state=result['state'], reason=result['reason'], run=str(args.run_root))))
    return 0 if result['state'] in ('EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED', 'YIELDED_FOR_MEMORY') else 1


if __name__ == '__main__':
    raise SystemExit(main())
