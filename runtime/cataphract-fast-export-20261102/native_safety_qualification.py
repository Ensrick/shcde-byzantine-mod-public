"""Dedicated tiny non-pressure Job qualification while the heavy HOLD stays active.

Fixed natural/stale/deadline cases run serially under ten-second outer process
guardians. Only sleeping Python helpers enter each128MiB Job; together they
touch1MiB. This qualifies the shared native Job methods, reserve policy and
watchdog/cancellation, NOT the complete PilotSupervisor or desktop responsiveness.
No Blender, GPU queries, asset, installer or pressure-test entrypoint exists.
Root must additionally guard this entire invocation with a finite outer Job.
"""
import argparse
import ctypes as C
from ctypes import wintypes as W
import gc
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import supervise as production
import native_safety_worker as worker
assert Path(production.__file__).resolve() == HERE/'supervise.py'
assert Path(worker.__file__).resolve() == HERE/'native_safety_worker.py'

safety = production.resource_safety
ROOT, WORK = production.ROOT, production.WORK
CAP = 128*1024*1024
AFFINITY = 4096  # one logical processor of the already recorded host mask20480
CASE_SECONDS = 10.
CASES = ('natural', 'stale', 'deadline')
EXPECTED = dict(natural=None, stale='supervision-progress-stalled', deadline='pilot-timeout')
SOURCE_PATHS = (Path(__file__).resolve(), Path(worker.__file__).resolve(), HERE/'supervise.py',
    HERE/'resource_safety.py', HERE/'work_envelope.py', production.SPEED/'profile_run.py', production.SPEED/'system_probe.py',
    production.support.LEGACY)


def file_pin(path):
    raw = path.read_bytes()
    return dict(path=str(path), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def active_hold_pin():
    """Qualification requires the active incident; this never releases that hold."""
    path = safety.HOLD_PATH
    with path.open('rb') as stream:
        raw = stream.read(32769)
    if len(raw) > 32768:
        raise safety.ResourceSafetyError('Oversized qualification HOLD')
    value = json.loads(raw, object_pairs_hook=safety._unique_object, parse_constant=safety._invalid_constant)
    if (type(value) is not dict or value.get('schema') != 'cat-export-resource-safety-hold/1'
            or value.get('active') is not True):
        raise safety.ResourceSafetyError('Qualification requires unchanged active heavy HOLD')
    return file_pin(path)


def source_bookend(expected):
    current = [file_pin(path) for path in SOURCE_PATHS]
    if current != expected:
        raise RuntimeError('Qualification source bookend differs')
    return current


def read_small(path):
    return worker.read_small(path)


def validate_output(path):
    path = Path(path).resolve()
    if (not path.is_relative_to(WORK.resolve()) or path.parent != WORK.resolve()
            or not path.name.startswith('tiny_native_safety_') or path.exists()):
        raise ValueError('New direct owned tiny_native_safety_ WORK directory required')
    return path


class QualificationJob(production.CappedJobLimits, production.support.OwnedJob):
    """Fixed qualification-only construction; no caller-supplied budget or mode."""
    def __init__(self):
        active_hold_pin()
        super().__init__()
        self._configure_limits(CAP, AFFINITY)


class ProcessProof:
    """Read-only identity/membership and owned handles; no PID-based termination."""
    def __init__(self):
        self.api = C.WinDLL('kernel32', use_last_error=True)
        definitions = {
            'OpenProcess': ([W.DWORD, W.BOOL, W.DWORD], W.HANDLE),
            'IsProcessInJob': ([W.HANDLE, W.HANDLE, C.POINTER(W.BOOL)], W.BOOL),
            'WaitForSingleObject': ([W.HANDLE, W.DWORD], W.DWORD),
            'GetExitCodeProcess': ([W.HANDLE, C.POINTER(W.DWORD)], W.BOOL),
            'GetCurrentProcess': ([], W.HANDLE),
            'GetProcessAffinityMask': ([W.HANDLE, C.POINTER(C.c_size_t), C.POINTER(C.c_size_t)], W.BOOL),
            'SetProcessAffinityMask': ([W.HANDLE, C.c_size_t], W.BOOL),
            'GetPriorityClass': ([W.HANDLE], W.DWORD),
            'GetProcessHandleCount': ([W.HANDLE, C.POINTER(W.DWORD)], W.BOOL),
            'CloseHandle': ([W.HANDLE], W.BOOL)}
        for name, (args, result) in definitions.items():
            method = getattr(self.api, name)
            method.argtypes, method.restype = args, result

    def require(self, value, message):
        if not value:
            raise OSError(C.get_last_error(), message)
        return value

    def handles(self):
        value = W.DWORD()
        self.require(self.api.GetProcessHandleCount(self.api.GetCurrentProcess(), C.byref(value)), 'Read own handle count')
        return int(value.value)

    def member(self, handle, job):
        result = W.BOOL()
        self.require(self.api.IsProcessInJob(W.HANDLE(int(handle)), job, C.byref(result)), 'Read exact owned Job membership')
        return bool(result.value)

    def prepare_controller(self):
        current = self.api.GetCurrentProcess()
        process, system = C.c_size_t(), C.c_size_t()
        self.require(self.api.GetProcessAffinityMask(current, C.byref(process), C.byref(system)), 'Read own allowed CPUs')
        if AFFINITY & ~process.value:
            raise RuntimeError('Fixed qualification CPU is unavailable')
        self.require(self.api.SetProcessAffinityMask(current, AFFINITY), 'Set only qualification controller affinity')
        return dict(affinityBefore=int(process.value), affinity=AFFINITY,
            priorityClass=int(self.api.GetPriorityClass(current)), controllerPid=os.getpid())

    def opened_descendant(self, pid, job):
        # Receipt identities are checked before this read-only OpenProcess. The
        # exact Job membership is checked before retaining/using its handle.
        handle = self.require(self.api.OpenProcess(0x100000 | 0x1000, False, pid), 'Open reported tiny descendant read-only')
        try:
            if not self.member(handle, job):
                raise RuntimeError('Reported tiny descendant is outside exact owned Job')
            return handle
        except BaseException:
            self.require(self.api.CloseHandle(handle), 'Close rejected read-only process handle')
            raise

    def exited(self, handle, milliseconds=0):
        value = self.api.WaitForSingleObject(W.HANDLE(int(handle)), milliseconds)
        if value == 0x102:
            return None
        if value != 0:
            raise OSError(C.get_last_error(), 'Wait only owned tiny process handle')
        code = W.DWORD()
        self.require(self.api.GetExitCodeProcess(W.HANDLE(int(handle)), C.byref(code)), 'Read owned process exit')
        return int(code.value)


class TinyQualificationCase:
    """Native boundaries are injectable for source tests; CLI fixes all limits."""
    def __init__(self, root, case, pins, hold, *, probe=None, proof=None, job_factory=QualificationJob,
                 spawn=subprocess.Popen, clock=time.perf_counter, sleep=time.sleep):
        if case not in CASES or root.name != case:
            raise ValueError('Fixed tiny qualification case required')
        self.root, self.case, self.pins, self.hold = root, case, pins, hold
        self.probe, self.proof, self.job_factory = probe, proof, job_factory
        self.spawn, self.clock, self.sleep = spawn, clock, sleep
        self.policy = safety.DesktopReservePolicy()

    def handle_checkpoint(self, record, stage, errors=None):
        try:
            value = self.proof.handles()
            record['handleStages'].append(dict(stage=stage, handles=value))
            return value
        except BaseException as error:
            if errors is None:
                raise
            errors.append('Handle checkpoint '+stage+': '+repr(error))

    def sample(self, admission=False):
        value = self.probe.snapshot()
        now = self.clock()  # Same QPC domain as MemoryProbe; read AFTER snapshot.
        measured = value.get('monotonicSeconds')
        self.last_memory_decision = dict(memory=value, decisionNow=now, admission=admission,
            decisionAgeSeconds=now-measured if type(measured) in (int, float) else None)
        reason, reserves = self.policy.reason(value, now, resident=CAP, budget=CAP, admission=admission)
        if value['scopeProcessCount'] < 100:
            raise safety.ResourceSafetyError('host-scope-lost')
        if reason:
            raise safety.ResourceSafetyError(reason)
        self.last_memory_decision['reserves'] = reserves
        return self.last_memory_decision

    def runtime_warmup(self, record):
        """Initialize proven stdlib process caches before the strict baseline."""
        warmup = record['runtimeWarmup'] = dict(cycles=[], handlesBefore=self.proof.handles(),
            scope='two serial empty Python children under Root outer Job; before worker128MiB Job; no assets',
            maximumSecondsPerChild=2., stable=False)
        for index in range(2):
            row = dict(index=index, errors=[], admission=self.sample(admission=True))
            warmup['cycles'].append(row)
            child = None
            began = self.clock()
            try:
                uuid.uuid4()  # The same one-time CNG initialization used by START.
                child = self.spawn([sys.executable, '-I', '-S', '-B', '-c', 'pass'], cwd=ROOT,
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    env=dict(os.environ),
                    creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
                row['pid'] = child.pid
                row['exitCode'] = child.wait(timeout=1.5)
                if row['exitCode'] != 0:
                    raise RuntimeError('Empty stdlib warmup did not naturally exit zero')
            except BaseException as error:
                row['errors'].append(repr(error))
            finally:
                if child is not None:
                    try:
                        if child.poll() is None:
                            child.kill()  # Only the exact created empty warmup.
                            child.wait(timeout=.25)
                            row['forcedCleanup'] = True
                    except BaseException as error:
                        row['errors'].append('Warmup wait: '+repr(error))
                    try:
                        child._handle.Close()
                        row['processHandleClosed'] = True
                    except BaseException as error:
                        row['errors'].append('Warmup handle: '+repr(error))
                child = None
                gc.collect()
                row['seconds'] = self.clock()-began
                row['handlesAfterRelease'] = self.proof.handles()
            if row['errors'] or row['seconds'] >= 2.:
                raise RuntimeError('Bounded stdlib runtime warmup failed: '+repr(row))
        counts = [row['handlesAfterRelease'] for row in warmup['cycles']]
        warmup.update(stable=counts[0] == counts[1], handlesAfter=counts[1],
                      setupHandleDelta=counts[1]-warmup['handlesBefore'])
        if not warmup['stable']:
            raise RuntimeError('Stdlib runtime warmup handle counts did not stabilize')

    def run(self):
        began = self.clock()
        record = dict(schema='cat-tiny-native-safety-case/1', case=self.case, state='FAILED', errors=[],
            capBytes=CAP, touchedBytes=0, affinity=AFFINITY, expectedWatchdogReason=EXPECTED[self.case],
            scope='shared CappedJobLimits+OwnedJob native APIs and production policy/watchdog/cancellation; not PilotSupervisor',
            heavyHoldReleased=False, samplerThreadsCreated=0, processFallbackTerminationUsed=False)
        record['clockInfo'] = dict(python=sys.version, decisionClock=getattr(self.clock, '__name__', repr(self.clock)),
            monotonic=vars(time.get_clock_info('monotonic')), perf_counter=vars(time.get_clock_info('perf_counter')))
        record['handleStages'] = []
        child, descendant, job, cancel, watchdog = None, None, None, None, None
        outputs, cleanup = [], []
        handles_before = None
        exit_files = ('EXIT_REQUEST.json', 'NATURAL_EXIT_PARENT.json', 'NATURAL_EXIT_LEAF.json')
        def close_owned_job():
            try:
                record['beforeOwnedJobClose'] = dict(
                    childHandle=int(child._handle) if child is not None else None,
                    descendantHandle=int(descendant) if descendant is not None else None,
                    childExitCode=self.proof.exited(child._handle) if child is not None else 'not-created',
                    descendantExitCode=self.proof.exited(descendant) if descendant is not None else 'not-created',
                    watchdogReason=watchdog.reason if watchdog is not None else None,
                    naturalProtocolFiles=[name for name in exit_files if (self.root/name).exists()])
            except BaseException as error:
                record['errors'].append('Before owned Job close observation: '+repr(error))
            finally:
                job.close()  # Observation failure must never prevent actual close.
        try:
            source_bookend(self.pins)
            if active_hold_pin() != self.hold:
                raise RuntimeError('Qualification HOLD changed before case')
            self.proof = self.proof or ProcessProof()
            record['controller'] = self.proof.prepare_controller()
            if record['controller']['priorityClass'] != subprocess.BELOW_NORMAL_PRIORITY_CLASS:
                raise RuntimeError('Qualification controller priority differs')
            self.handle_checkpoint(record, 'setup-initial')
            self.probe = self.probe or production.MemoryProbe()
            self.handle_checkpoint(record, 'probe-constructed')
            record['startup'] = self.probe.startup
            topology = production.support.system_probe.affinity_description(AFFINITY, self.probe.startup['cpuTopology']['cores'])
            if topology['physicalCoreCount'] != 1 or not topology['allLogicalProcessorsPresent']:
                raise RuntimeError('Fixed qualification mask does not select one host core')
            record['initial'] = self.sample(admission=True)
            self.handle_checkpoint(record, 'first-snapshot-complete')
            parent_job = self.probe.startup['currentJob']
            if (not parent_job.get('inAnyJob') or not parent_job.get('memoryLimitsKnown')
                    or not parent_job.get('limitFlags', 0) & 0x2000):
                raise RuntimeError('Tiny runtime warmups require Root outer kill-on-close Job')
            self.runtime_warmup(record)
            handles_before = self.handle_checkpoint(record, 'baseline')
            flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS
            if parent_job['inAnyJob']:
                # Nested Jobs are supported on the required64-bit Windows host;
                # no breakaway is requested and the outer guardian still owns us.
                if not parent_job.get('memoryLimitsKnown'):
                    raise RuntimeError('Unknown parent Job limits')
            job = self.job_factory()
            self.handle_checkpoint(record, 'job-constructed')
            cancel = safety.OwnedJobCancellation(close_owned_job)
            self.handle_checkpoint(record, 'cancellation-constructed')
            deadline = self.clock()+(1.5 if self.case == 'deadline' else 7.)
            watchdog = safety.ProgressWatchdog(cancel, deadline, clock=self.clock)
            self.handle_checkpoint(record, 'watchdog-constructed')
            watchdog.start()
            self.handle_checkpoint(record, 'watchdog-started')
            record['jobConfigured'] = job.usage()
            if self.proof.member(self.proof.api.GetCurrentProcess(), job.handle):
                raise RuntimeError('Controller unexpectedly belongs to test Job')
            nonce = uuid.uuid4().hex
            self.handle_checkpoint(record, 'nonce-created')
            worker_pin = next(pin for pin in self.pins if pin['path'] == str(HERE/'native_safety_worker.py'))
            command = [sys.executable, '-I', '-S', '-B', str(HERE/'native_safety_worker.py'),
                '--root', str(self.root), '--mode', 'parent', '--parent-pid', str(os.getpid()),
                '--nonce', nonce, '--source-sha256', worker_pin['sha256']]
            for name in ('stdout.log', 'stderr.log'):
                outputs.append((self.root/name).open('xb'))
            self.handle_checkpoint(record, 'output-files-opened')
            record['beforeSpawn'] = self.sample(admission=True)
            if watchdog.heartbeat():
                raise RuntimeError('Watchdog fired before tiny spawn')
            record['workerSpawnSeconds'] = self.clock()
            child = self.spawn(command, stdin=subprocess.DEVNULL, stdout=outputs[0], stderr=outputs[1],
                cwd=ROOT, env=dict(os.environ, DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',
                    DOTNET_GENERATE_ASPNET_CERTIFICATE='false'), creationflags=flags)
            record['childPid'] = child.pid
            self.handle_checkpoint(record, 'child-spawned')
            job.assign(child)
            self.handle_checkpoint(record, 'child-assigned')
            if not self.proof.member(child._handle, job.handle):
                raise RuntimeError('Tiny child did not enter exact owned Job')
            record['childMemberBeforeStart'] = True
            record['beforeStart'] = self.sample(admission=True)
            if watchdog.heartbeat():
                raise RuntimeError('Watchdog fired before tiny START')
            worker.publish(self.root/'START.json', dict(nonce=nonce, pid=child.pid, supervisorPid=os.getpid()))
            record['startIssued'] = True
            ready = None
            while self.clock()-began < 7.5:
                if ready is None and (self.root/'READY.json').exists():
                    ready = read_small(self.root/'READY.json')
                    leaf = read_small(self.root/'LEAF_READY.json')
                    if (ready.get('nonce') != nonce or ready.get('pid') != child.pid
                            or ready.get('supervisorPid') != os.getpid() or type(ready.get('leafPid')) is not int
                            or ready.get('sourceSha256') != worker_pin['sha256'] or ready.get('touchedBytes') != 1024*1024
                            or leaf != dict(nonce=nonce, pid=ready['leafPid'], parentPid=child.pid,
                                sourceSha256=worker_pin['sha256'], touchedBytes=worker.TOUCH_BYTES)):
                        raise RuntimeError('Tiny readiness identity/source/bounds differs')
                    descendant = self.proof.opened_descendant(ready['leafPid'], job.handle)
                    self.handle_checkpoint(record, 'descendant-handle-opened')
                    record.update(ready=ready, descendantMemberBeforeClose=True, touchedBytes=ready['touchedBytes'])
                    if self.case == 'natural':
                        worker.publish(self.root/'EXIT_REQUEST.json', dict(nonce=nonce, kind='natural-exit',
                            childPid=child.pid, leafPid=ready['leafPid']))
                if child.poll() is not None or watchdog.reason:
                    break
                record['lastSample'] = self.sample()
                if watchdog.reason:
                    break
                try:
                    record['lastJobBeforeClose'] = job.usage()
                except (RuntimeError, OSError):
                    if not watchdog.reason or not cancel.completed:
                        raise
                    break
                # Deliberately stop only heartbeat progress after both tiny
                # helpers are ready; continue fresh reserve reads, never pressure.
                if self.case != 'stale' or ready is None:
                    watchdog.heartbeat()
                self.sleep(.05)
            if ready is None:
                raise RuntimeError('Tiny helpers never reached verified READY')
            record['watchdogReasonBeforeClose'] = watchdog.reason
            record['childExitBeforeClose'] = child.poll()
            record['descendantExitBeforeClose'] = self.proof.exited(descendant)
            if self.case == 'natural':
                if watchdog.reason is not None or child.poll() != 0 or record['descendantExitBeforeClose'] != 0:
                    raise RuntimeError('Natural case did not naturally exit zero')
                acknowledgements = [read_small(self.root/name) for name in exit_files[1:]]
                if acknowledgements != [dict(nonce=nonce, pid=child.pid, kind='parent'),
                        dict(nonce=nonce, pid=ready['leafPid'], kind='leaf')]:
                    raise RuntimeError('Natural exit acknowledgement identity differs')
                record['naturalExitAcknowledgements'] = acknowledgements
            elif (watchdog.reason != EXPECTED[self.case] or not cancel.completed
                    or record['childExitBeforeClose'] is None):
                # OS process teardown can trail successful Job close briefly.
                if watchdog.reason != EXPECTED[self.case] or not cancel.completed:
                    raise RuntimeError('Expected independent watchdog cancellation absent')
            record['scenarioObserved'] = True
        except BaseException as error:
            record['errors'].append(repr(error))
        finally:
            record['lastMemoryDecision'] = getattr(self, 'last_memory_decision', None)
            if cancel is not None:
                cancel.close()  # Actual native close precedes waits/log teardown.
                record['ownedJobCloseAttempted'] = cancel.attempted
                record['ownedJobCloseCompleted'] = cancel.completed
                if cancel.error or not cancel.completed:
                    cleanup.append('Job close: '+str(cancel.error or 'pending'))
            elif job is not None:
                try:
                    job.close()
                except BaseException as error:
                    cleanup.append('Early Job close: '+repr(error))
            if self.proof is not None:
                self.handle_checkpoint(record, 'job-close-attempt-complete', cleanup)
            if watchdog is not None:
                try:
                    record['watchdogStopped'] = watchdog.stop()
                    record['watchdogReason'] = watchdog.reason
                    if not record['watchdogStopped']:
                        cleanup.append('Watchdog thread remains alive')
                except BaseException as error:
                    cleanup.append('Watchdog stop: '+repr(error))
                self.handle_checkpoint(record, 'watchdog-stop-complete', cleanup)
            if child is not None:
                try:
                    # No terminate fallback: only actual Job close may prove
                    # cancellation. The finite outer process guardian owns fault cleanup.
                    record['childExitAfterClose'] = child.wait(timeout=.75)
                except BaseException as error:
                    cleanup.append('Child wait: '+repr(error))
                try:
                    child._handle.Close()
                    record['childProcessHandleClosed'] = True
                except BaseException as error:
                    cleanup.append('Child handle: '+repr(error))
                self.handle_checkpoint(record, 'child-process-handle-close-complete', cleanup)
            if descendant is not None:
                try:
                    record['descendantExitAfterClose'] = self.proof.exited(descendant, 750)
                    if record['descendantExitAfterClose'] is None:
                        cleanup.append('Descendant survived owned Job close')
                except BaseException as error:
                    cleanup.append('Descendant wait: '+repr(error))
                try:
                    self.proof.require(self.proof.api.CloseHandle(descendant), 'Close owned descendant proof handle')
                    record['descendantProcessHandleClosed'] = True
                except BaseException as error:
                    cleanup.append('Descendant handle: '+repr(error))
                self.handle_checkpoint(record, 'descendant-process-handle-close-complete', cleanup)
            for output in outputs:
                try:
                    output.close()
                except BaseException as error:
                    cleanup.append('Output close: '+repr(error))
            record['outputHandlesClosed'] = all(output.closed for output in outputs)
            if self.proof is not None:
                self.handle_checkpoint(record, 'output-file-close-complete', cleanup)
            if self.case != 'natural' and record.get('scenarioObserved'):
                before = record.get('beforeOwnedJobClose', {})
                record['forcedExitObservedSeconds'] = self.clock()-record['workerSpawnSeconds']
                if (before.get('childHandle') is None or before.get('descendantHandle') is None
                        or before.get('childExitCode', 'missing') is not None
                        or before.get('descendantExitCode', 'missing') is not None
                        or before.get('watchdogReason') != EXPECTED[self.case]
                        or before.get('naturalProtocolFiles') != []
                        or any((self.root/name).exists() for name in exit_files)
                        or not 0 <= record['forcedExitObservedSeconds'] < worker.MAX_LIFETIME):
                    cleanup.append('Forced exit lacks live-before-close/no-natural-protocol/before-expiry proof')
            try:
                record['sourcesAfter'] = source_bookend(self.pins)
                record['holdAfter'] = active_hold_pin()
                if record['holdAfter'] != self.hold:
                    raise RuntimeError('Active HOLD changed during case')
                if handles_before is not None:
                    record['handlesAfterExplicitClose'] = self.handle_checkpoint(record, 'source-bookends-complete')
                    final_count = record['handlesAfterExplicitClose']
                    # Python3.12 Windows Lock/Event/Thread/Popen/file wrappers
                    # can retain synchronization handles after native close.
                    # Release only stopped/closed owned observers, then require
                    # the SAME strict no-growth proof; no allowance is credited.
                    if (record.get('watchdogStopped') and record.get('ownedJobCloseCompleted')
                            and cancel is not None and cancel.error is None
                            and record.get('childExitAfterClose') is not None
                            and record.get('descendantExitAfterClose') is not None
                            and record.get('childProcessHandleClosed') and record.get('descendantProcessHandleClosed')
                            and record['outputHandlesClosed']):
                        watchdog = cancel = child = job = None
                        outputs.clear()
                        output = None
                        gc.collect()
                        record['closedObserverRootsReleased'] = True
                        record['retainedObserverRoots'] = ['MemoryProbe', 'ProcessProof']
                        final_count = self.handle_checkpoint(record, 'closed-observer-roots-released')
                    record.update(handlesBefore=handles_before, handlesAfter=final_count)
                    if record['handlesAfter'] > handles_before:
                        raise RuntimeError('Qualification controller leaked handles')
                record['unrelatedControllerSurvived'] = os.getpid() == record.get('controller', {}).get('controllerPid')
            except BaseException as error:
                cleanup.append('Bookend/handle proof: '+repr(error))
            record.update(cleanupErrors=cleanup, seconds=self.clock()-began)
            if record.get('scenarioObserved') and not record['errors'] and not cleanup and record['seconds'] < CASE_SECONDS:
                record['state'] = 'QUALIFIED_TINY_CASE'
            production.support.save(self.root/'CASE.json', record)
        return record


def run_suite(root):
    root = validate_output(root)
    root.mkdir()
    result = dict(schema='cat-tiny-native-safety-qualification/1', state='FAILED', cases=[], errors=[],
        heavyHoldReleased=False, installed=False, guardianSecondsPerCase=CASE_SECONDS,
        maximumJobCommitBytes=CAP, maximumTouchedBytes=1024*1024, serial=True)
    lock = WORK/'TINY_NATIVE_SAFETY_ACTIVE.lock'
    lock_file = None
    pins = hold = None
    try:
        lock_file = lock.open('x', encoding='utf-8')
        lock_file.write(str(os.getpid())); lock_file.flush()
        # Git source pins are outside the per-case native lifetime; each native
        # controller additionally hashes these exact bytes before/after its case.
        committed = [production.source_pin(path) for path in SOURCE_PATHS]
        pins = [{key: pin[key] for key in ('path', 'bytes', 'sha256')} for pin in committed]
        source_bookend(pins)
        hold = active_hold_pin()
        manifest = dict(sources=pins, committed=committed, hold=hold, python=file_pin(Path(sys.executable)))
        production.support.save(root/'INPUTS.json', manifest)
        result['inputs'] = manifest
        for case in CASES:
            source_bookend(pins)
            if active_hold_pin() != hold:
                raise RuntimeError('Active HOLD changed before controller launch')
            case_root = root/case
            case_root.mkdir()
            command = [sys.executable, '-I', '-S', '-B', '-X', 'pycache_prefix='+str(root/'disabled_pycache'),
                str(Path(__file__).resolve()), '--internal-case', case, '--run-root', str(root)]
            with (case_root/'controller.stdout.log').open('xb') as stdout, (case_root/'controller.stderr.log').open('xb') as stderr:
                child = subprocess.Popen(command, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                    env=dict(os.environ), creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
                timed_out = False
                try:
                    child.wait(timeout=CASE_SECONDS-1.)
                except subprocess.TimeoutExpired:
                    timed_out = True
                    child.kill()  # Exact created controller handle; OS then closes its owned Job.
                    child.wait(timeout=.75)
                finally:
                    child._handle.Close()
            if timed_out:
                raise TimeoutError('Finite outer controller guardian expired: '+case)
            path = case_root/'CASE.json'
            if child.returncode != 0 or not path.is_file():
                raise RuntimeError('Tiny controller failed without qualification: '+case)
            report = json.loads(path.read_text(encoding='utf-8'))
            result['cases'].append(report)
            if report['state'] != 'QUALIFIED_TINY_CASE':
                raise RuntimeError('Tiny case did not qualify: '+case)
        result['sourcesAfter'] = source_bookend(pins)
        result['holdAfter'] = active_hold_pin()
        if result['holdAfter'] != hold:
            raise RuntimeError('Qualification active HOLD changed')
        result['state'] = 'QUALIFIED_TINY_JOB_ONLY'
    except BaseException as error:
        result['errors'].append(repr(error))
    finally:
        if lock_file is not None:
            lock_file.close()
            lock.unlink()
        production.support.save(root/'QUALIFICATION.json', result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-root', required=True, type=Path)
    parser.add_argument('--internal-case', choices=CASES, default=None, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.internal_case:
        root = args.run_root.resolve()
        # Internal controller accepts only an already sealed, fixed suite dir.
        if (root.parent != WORK.resolve() or not root.name.startswith('tiny_native_safety_')
                or not (WORK/'TINY_NATIVE_SAFETY_ACTIVE.lock').is_file()):
            raise ValueError('Owned locked tiny qualification suite required')
        manifest = json.loads((root/'INPUTS.json').read_text(encoding='utf-8'))
        result = TinyQualificationCase(root/args.internal_case, args.internal_case,
            manifest['sources'], manifest['hold']).run()
        return 0 if result['state'] == 'QUALIFIED_TINY_CASE' else 1
    result = run_suite(args.run_root)
    print(json.dumps(dict(state=result['state'], errors=result['errors'], run=str(args.run_root))))
    return 0 if result['state'] == 'QUALIFIED_TINY_JOB_ONLY' else 1


if __name__ == '__main__':
    raise SystemExit(main())
