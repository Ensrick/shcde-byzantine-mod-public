"""Actual tiny-controller flow with explicit fake process/Job/native boundaries.

No Windows API, worker process, sleeping thread, GPU or asset is launched.
Production policy/check/cancel and native Job-limit ctypes marshalling are real.
"""
import ctypes as C
import json
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch

import native_safety_qualification as subject


class Handle(int):
    def Close(self):
        self.closed = True


class Function:
    def __init__(self, method): self.method = method
    def __call__(self, *args): return self.method(*args)


class Boundary:
    def __init__(self, root, case):
        self.root, self.case, self.now = root, case, 100.
        self.child = types.SimpleNamespace(pid=1234, _handle=Handle(4567), returncode=None)
        self.child.poll, self.child.wait = self.poll, self.wait
        self.closed = self.assigned = self.native_fault = self.bad_member = False
        self.close_count, self.spawn_count, self.sample_count = 0, 0, 0
        self.warmup_count = 0
        self.leaf_code, self.bad_sample_at, self.bad_close = None, None, False
        self.low_memory_at = None
        self.handle_count = 10
        self.forced_exit_code = 137
        self.startup = dict(currentJob=dict(inAnyJob=True, memoryLimitsKnown=True, limitFlags=0x2000), cpuTopology=dict(cores=[dict(coreIndex=0,
            groups=[dict(group=0, mask=subject.AFFINITY)])]))
        self.api = types.SimpleNamespace(GetCurrentProcess=lambda: 777, CloseHandle=lambda handle: True)

    def snapshot(self):
        self.sample_count += 1
        value = dict(schema='cat-native-memory-probe/1', monotonicSeconds=self.now, querySeconds=0.,
            totalPhysical=32*subject.safety.GIB, availablePhysical=24*subject.safety.GIB,
            processCommitLimit=100*subject.safety.GIB, processAvailableCommit=40*subject.safety.GIB,
            systemCommitLimit=40*subject.safety.GIB, systemAvailableCommit=30*subject.safety.GIB,
            systemCommitTotal=10*subject.safety.GIB, scopeProcessCount=400)
        if self.bad_sample_at and self.sample_count >= self.bad_sample_at:
            value['monotonicSeconds'] -= 2.
        if self.low_memory_at and self.sample_count >= self.low_memory_at:
            value['availablePhysical'] = 8*subject.safety.GIB-1
        return value

    def prepare_controller(self):
        return dict(priorityClass=subject.subprocess.BELOW_NORMAL_PRIORITY_CLASS, controllerPid=subject.os.getpid())

    def handles(self): return self.handle_count
    def member(self, handle, job): return handle != 777
    def require(self, value, message):
        if not value: raise RuntimeError(message)
        return value

    def opened_descendant(self, pid, job):
        assert self.assigned and pid == 2345 and job == 8888
        if self.bad_member: raise RuntimeError('descendant outside exact Job')
        return 6789

    def exited(self, handle, milliseconds=0):
        assert handle in (4567, 6789)
        return self.child.returncode if handle == 4567 else self.leaf_code

    def job(self):
        boundary = self
        class Job:
            handle = 8888
            def usage(self):
                if boundary.closed: raise RuntimeError('Job already closed')
                return dict(limitBytes=subject.CAP, affinity=subject.AFFINITY,
                    flags=subject.production.JOB_FLAGS, priorityClass=subject.subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            def assign(self, child):
                assert not (boundary.root/'START.json').exists()
                if boundary.native_fault: raise RuntimeError('assignment failed')
                boundary.assigned = True
            def close(self):
                boundary.close_count += 1
                boundary.closed = True
                if boundary.bad_close: raise OSError('injected close failure')
                if boundary.child.returncode is None:
                    boundary.child.returncode = boundary.leaf_code = boundary.forced_exit_code
        return Job()

    def spawn(self, command, **kwargs):
        if command == [subject.sys.executable, '-I', '-S', '-B', '-c', 'pass']:
            self.warmup_count += 1
            return types.SimpleNamespace(pid=9876, _handle=Handle(9877),
                wait=lambda timeout: 0, poll=lambda: 0)
        self.spawn_count += 1
        assert command[1:4] == ['-I', '-S', '-B']
        assert command[4] == str(subject.HERE/'native_safety_worker.py')
        assert not (self.root/'START.json').exists()
        return self.child

    def publish(self, path, value):
        subject.worker_publish_original(path, value)
        if path.name == 'START.json':
            assert self.assigned
            source = subject.file_pin(subject.HERE/'native_safety_worker.py')['sha256']
            nonce = value['nonce']
            subject.worker_publish_original(self.root/'LEAF_READY.json', dict(nonce=nonce, pid=2345,
                parentPid=1234, sourceSha256=source, touchedBytes=subject.worker.TOUCH_BYTES))
            subject.worker_publish_original(self.root/'READY.json', dict(nonce=nonce, pid=1234,
                supervisorPid=subject.os.getpid(), leafPid=2345, sourceSha256=source, touchedBytes=1024*1024))
        elif path.name == 'EXIT_REQUEST.json':
            subject.worker_publish_original(self.root/'NATURAL_EXIT_PARENT.json',
                dict(nonce=value['nonce'], pid=1234, kind='parent'))
            subject.worker_publish_original(self.root/'NATURAL_EXIT_LEAF.json',
                dict(nonce=value['nonce'], pid=2345, kind='leaf'))

    def poll(self):
        if self.case == 'natural' and (self.root/'EXIT_REQUEST.json').exists():
            self.child.returncode = self.leaf_code = 0
        return self.child.returncode

    def wait(self, timeout):
        assert timeout <= .75
        if self.child.returncode is None: raise TimeoutError('still alive')
        return self.child.returncode

    def sleep(self, seconds):
        self.now += seconds
        self.watchdog.check()


subject.worker_publish_original = subject.worker.publish


class ControllerTests(unittest.TestCase):
    def run_case(self, case='natural', change=None):
        temporary = tempfile.TemporaryDirectory(prefix='tiny-safety-source-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)/case
        root.mkdir()
        boundary = Boundary(root, case)
        if change: change(boundary)
        pins = [subject.file_pin(path) for path in subject.SOURCE_PATHS]
        hold = subject.active_hold_pin()
        case_runner = subject.TinyQualificationCase(root, case, pins, hold, probe=boundary, proof=boundary,
            job_factory=boundary.job, spawn=boundary.spawn, clock=lambda: boundary.now, sleep=boundary.sleep)
        original = subject.safety.ProgressWatchdog.__init__
        def initialize(watchdog, *args, **kwargs):
            original(watchdog, *args, **kwargs)
            boundary.watchdog = watchdog
        with patch.object(subject.safety.ProgressWatchdog, '__init__', initialize), \
                patch.object(subject.safety.ProgressWatchdog, 'start', lambda self: None), \
                patch.object(subject.worker, 'publish', boundary.publish):
            result = case_runner.run()
        return result, boundary

    def test_all_three_actual_controller_cases_and_single_close(self):
        for case in subject.CASES:
            with self.subTest(case=case):
                result, boundary = self.run_case(case)
                self.assertEqual(result['state'], 'QUALIFIED_TINY_CASE', result)
                self.assertEqual(result['watchdogReason'], subject.EXPECTED[case])
                self.assertEqual(boundary.close_count, 1)
                self.assertTrue(result['childProcessHandleClosed'])
                self.assertTrue(result['descendantProcessHandleClosed'])
                self.assertTrue(result['watchdogStopped'])
                self.assertTrue(result['unrelatedControllerSurvived'])
                self.assertFalse(result['processFallbackTerminationUsed'])
                self.assertEqual(result['touchedBytes'], 1024*1024)
                stages = [value['stage'] for value in result['handleStages']]
                self.assertEqual(stages[0], 'setup-initial')
                self.assertGreater(stages.index('baseline'), stages.index('first-snapshot-complete'))
                self.assertEqual(len(result['runtimeWarmup']['cycles']), 2)
                self.assertTrue(result['runtimeWarmup']['stable'])
                self.assertLess(stages.index('probe-constructed'), stages.index('first-snapshot-complete'))
                self.assertLess(stages.index('watchdog-constructed'), stages.index('watchdog-started'))
                self.assertIn('nonce-created', stages)
                self.assertLess(stages.index('job-close-attempt-complete'), stages.index('watchdog-stop-complete'))
                self.assertEqual(stages[-1], 'closed-observer-roots-released')
                self.assertTrue(result['closedObserverRootsReleased'])

    def test_one_time_runtime_setup_precedes_strict_case_baseline(self):
        def lazy_runtime(boundary):
            boundary.handles = lambda: 20 if boundary.warmup_count else 10
        result, boundary = self.run_case(change=lazy_runtime)
        self.assertEqual(result['state'], 'QUALIFIED_TINY_CASE', result)
        self.assertEqual(boundary.warmup_count, 2)
        self.assertEqual(result['runtimeWarmup']['setupHandleDelta'], 10)
        self.assertEqual(result['handlesBefore'], 20)
        self.assertEqual(result['handlesAfter'], 20)

    def test_warmup_growth_refuses_before_test_job_or_worker(self):
        def growing_runtime(boundary):
            boundary.handles = lambda: 10+boundary.warmup_count
        result, boundary = self.run_case(change=growing_runtime)
        self.assertEqual(result['state'], 'FAILED')
        self.assertEqual(boundary.warmup_count, 2)
        self.assertIn('did not stabilize', str(result['errors']))
        self.assertEqual(boundary.spawn_count, 0)
        self.assertEqual(boundary.close_count, 0)
        self.assertNotIn('startIssued', result)

    def test_missing_outer_job_refuses_before_any_warmup(self):
        def no_outer(boundary):
            boundary.startup['currentJob'] = dict(inAnyJob=False)
        result, boundary = self.run_case(change=no_outer)
        self.assertEqual(result['state'], 'FAILED')
        self.assertIn('outer kill-on-close Job', str(result['errors']))
        self.assertEqual(boundary.warmup_count, 0)
        self.assertEqual(boundary.spawn_count, 0)

    def test_persistent_handle_growth_still_fails_after_closed_observers_release(self):
        def persistent_growth(boundary):
            calls = []
            def count():
                calls.append(True)
                return 26 if boundary.assigned else 10
            boundary.handles = count
        result, boundary = self.run_case(change=persistent_growth)
        self.assertEqual(result['state'], 'FAILED')
        self.assertEqual(result['handlesBefore'], 10)
        self.assertEqual(result['handlesAfterExplicitClose'], 26)
        self.assertEqual(result['handlesAfter'], 26)
        self.assertTrue(result['closedObserverRootsReleased'])
        self.assertIn('leaked handles', str(result['cleanupErrors']))
        self.assertEqual(boundary.close_count, 1)

    def test_job_cancel_zero_exit_codes_need_live_before_close_and_no_natural_ack(self):
        for case in ('stale', 'deadline'):
            result, _ = self.run_case(case, lambda b: setattr(b, 'forced_exit_code', 0))
            self.assertEqual(result['state'], 'QUALIFIED_TINY_CASE', result)
            self.assertIsNone(result['beforeOwnedJobClose']['childExitCode'])
            self.assertIsNone(result['beforeOwnedJobClose']['descendantExitCode'])
            self.assertEqual(result['beforeOwnedJobClose']['naturalProtocolFiles'], [])
            self.assertEqual(result['childExitAfterClose'], 0)
            self.assertEqual(result['descendantExitAfterClose'], 0)

    def test_preclose_observation_failure_still_closes_job_and_fails(self):
        def failed_observation(boundary):
            original = boundary.exited
            def exited(handle, milliseconds=0):
                if handle == 4567: raise RuntimeError('injected preclose query failure')
                return original(handle, milliseconds)
            boundary.exited = exited
        result, boundary = self.run_case('stale', failed_observation)
        self.assertEqual(result['state'], 'FAILED')
        self.assertEqual(boundary.close_count, 1)
        self.assertTrue(result['ownedJobCloseCompleted'])
        self.assertIn('injected preclose', str(result['errors']))

    def test_already_exited_child_cannot_prove_job_cancellation(self):
        def already_exited(boundary):
            original = boundary.exited
            boundary.exited = lambda handle, milliseconds=0: 0 if handle == 4567 else original(handle, milliseconds)
        result, boundary = self.run_case('stale', already_exited)
        self.assertEqual(result['state'], 'FAILED')
        self.assertIn('live-before-close', str(result['cleanupErrors']))
        self.assertEqual(boundary.close_count, 1)

    def test_stale_admission_refuses_before_spawn(self):
        result, boundary = self.run_case(change=lambda b: setattr(b, 'bad_sample_at', 1))
        self.assertEqual(result['state'], 'FAILED')
        self.assertEqual(boundary.spawn_count, 0)
        self.assertIn('stale-or-slow', str(result['errors']))
        self.assertEqual(result['lastMemoryDecision']['decisionAgeSeconds'], 2.)
        self.assertEqual(result['lastMemoryDecision']['decisionNow'], 100.)
        self.assertEqual(result['lastMemoryDecision']['memory']['monotonicSeconds'], 98.)
        self.assertIn('implementation', result['clockInfo']['perf_counter'])

    def test_stale_running_telemetry_closes_owned_job(self):
        result, boundary = self.run_case('stale', lambda b: setattr(b, 'bad_sample_at', 6))
        self.assertEqual(result['state'], 'FAILED')
        self.assertEqual(boundary.close_count, 1)
        self.assertTrue(result['ownedJobCloseCompleted'])

    def test_low_reserve_running_sample_cancels_without_pressure(self):
        result, boundary = self.run_case('stale', lambda b: setattr(b, 'low_memory_at', 6))
        self.assertEqual(result['state'], 'FAILED')
        self.assertIn('memory-reserve', str(result['errors']))
        self.assertEqual(boundary.close_count, 1)
        self.assertTrue(result['ownedJobCloseCompleted'])

    def test_assignment_failure_has_no_start(self):
        result, boundary = self.run_case(change=lambda b: setattr(b, 'native_fault', True))
        self.assertEqual(result['state'], 'FAILED')
        self.assertNotIn('startIssued', result)
        self.assertEqual(boundary.close_count, 1)

    def test_native_close_failure_cannot_be_masked_by_terminate(self):
        result, boundary = self.run_case('stale', lambda b: setattr(b, 'bad_close', True))
        self.assertEqual(result['state'], 'FAILED')
        self.assertIn('injected close failure', str(result['cleanupErrors']))
        self.assertNotIn('terminate', vars(boundary.child))
        self.assertEqual(boundary.close_count, 1)

    def test_foreign_descendant_readiness_cannot_pass(self):
        result, boundary = self.run_case('stale', lambda b: setattr(b, 'bad_member', True))
        self.assertEqual(result['state'], 'FAILED')
        self.assertNotIn('descendantMemberBeforeClose', result)
        self.assertEqual(boundary.close_count, 1)


class SourceContractTests(unittest.TestCase):
    def test_actual_leaf_ack_requires_matching_natural_exit_request(self):
        for case, valid in (('natural', True), ('natural', False), ('stale', True)):
            with self.subTest(case=case, valid=valid), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)/case
                root.mkdir()
                helper = object.__new__(subject.worker.TinyWorker)
                helper.root, helper.source, helper.deadline = root, 'fake-pinned-source', 0.
                helper.args = types.SimpleNamespace(mode='leaf', parent_pid=1234, nonce='a'*32)
                helper.touch = lambda: None  # No payload allocation or native process in this control.
                if case == 'natural':
                    subject.worker_publish_original(root/'EXIT_REQUEST.json', dict(nonce='a'*32,
                        kind='natural-exit', childPid=1234, leafPid=2345 if valid else 9999))
                with patch.object(subject.worker.os, 'getpid', lambda: 2345), \
                        patch.object(subject.worker.os, 'getppid', lambda: 1234):
                    if valid:
                        self.assertEqual(helper.run(), 0)
                    else:
                        with self.assertRaisesRegex(RuntimeError, 'exit request identity'):
                            helper.run()
                ack = root/'NATURAL_EXIT_LEAF.json'
                self.assertEqual(ack.exists(), case == 'natural' and valid)
                if ack.exists():
                    self.assertEqual(subject.read_small(ack), dict(nonce='a'*32, pid=2345, kind='leaf'))

    def clock_module(self, name):
        """Compile actual source against explicit coarse-monotonic/QPC clocks."""
        original = subject.HERE/name
        source = Path(os.environ['CAT_TINY_CLOCK_BASELINE'])/name if os.environ.get('CAT_TINY_CLOCK_BASELINE') else original
        clock = types.SimpleNamespace(monotonic=lambda: 100., perf_counter=lambda: 100.05,
            sleep=lambda seconds: None, get_clock_info=subject.time.get_clock_info)
        namespace = dict(__file__=str(original), __name__='cat_clock_source_control')
        with patch.dict('sys.modules', {'time': clock}):
            exec(compile(source.read_bytes(), str(original), 'exec'), namespace)
        return types.SimpleNamespace(**namespace)

    def clock_sample(self):
        value = Boundary(Path('natural'), 'natural').snapshot()
        value.update(monotonicSeconds=100.02, querySeconds=.001)
        return value

    def test_actual_qualification_default_clock_uses_probe_qpc_domain(self):
        module = self.clock_module('native_safety_qualification.py')
        probe = types.SimpleNamespace(snapshot=self.clock_sample)
        case = module.TinyQualificationCase(Path('natural'), 'natural', [], {}, probe=probe)
        self.assertEqual(case.sample()['memory']['monotonicSeconds'], 100.02)

    def test_actual_production_default_clock_uses_probe_qpc_domain(self):
        module = self.clock_module('supervise.py')
        from test_supervise import SourceTestEnvelope
        worker = module.HERE/'native_safety_worker.py'
        hold = dict(schema='cat-export-resource-safety-hold/1', active=False,
            workEnvelope=dict(schema='cat-source-test-work-envelope/1', maxJobBytes=16*subject.production.GIB,
                maxResidentBytes=16*subject.production.GIB, maxTimeoutSeconds=600,
                allowedWorkers={worker.relative_to(module.ROOT).as_posix(): subject.file_pin(worker)['sha256']}))
        def released(authority=None):
            self.assertIsNone(authority, 'The ordinary clock fixture must not supply RawA0 authority')
            return hold
        with patch.object(module.resource_safety, 'require_released_hold', released), \
                patch.object(module.resource_safety, 'load_work_envelope', SourceTestEnvelope):
            pilot = module.PilotSupervisor(module.WORK/'clock_source_control', module.HERE/'native_safety_worker.py',
                windows=types.SimpleNamespace(processes=lambda: []))
            pilot.deadline = 200.
            self.assertIsNone(pilot.reason(self.clock_sample()))

    def test_fixed_qualification_ctor_has_no_budget_or_hold_override(self):
        with patch.object(subject.production.support.OwnedJob, '__init__') as native:
            with self.assertRaises(TypeError): subject.QualificationJob(subject.CAP+1)
            with self.assertRaises(TypeError): subject.QualificationJob(release_hold=True)
        native.assert_not_called()
        self.assertEqual(subject.CAP, 128*1024*1024)
        self.assertEqual(subject.worker.TOUCH_BYTES*2, 1024*1024)
        self.assertEqual(subject.AFFINITY.bit_count(), 1)

    def test_heavy_capped_job_still_refuses_active_hold_before_native(self):
        with patch.object(subject.production.support.OwnedJob, '__init__') as native:
            with self.assertRaises(subject.safety.ResourceSafetyError):
                subject.production.CappedJob(subject.CAP)
        native.assert_not_called()

    def test_malformed_released_or_changed_hold_is_not_qualification_authority(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'hold.json'
            with patch.object(subject.safety, 'HOLD_PATH', path):
                for raw in ('{}', '[]', '{"schema":"cat-export-resource-safety-hold/1","active":false}',
                    '{"schema":"cat-export-resource-safety-hold/1","active":true,"active":true}'):
                    path.write_text(raw)
                    with self.assertRaises((ValueError, subject.safety.ResourceSafetyError)):
                        subject.active_hold_pin()

    def test_shared_native_limit_configuration_and_readback(self):
        state = types.SimpleNamespace(limits=None, closed=False)
        def configure(handle, kind, pointer, length):
            self.assertEqual((handle, kind, length), (12, 9, C.sizeof(subject.production.ExtendedLimit)))
            state.limits = subject.production.ExtendedLimit.from_buffer_copy(C.string_at(pointer, length))
            return True
        def query(handle, kind, pointer, length, returned):
            C.memmove(pointer, C.byref(state.limits), length)
            returned._obj.value = length
            return True
        api = types.SimpleNamespace(SetInformationJobObject=Function(configure), QueryInformationJobObject=Function(query))
        def initialize(job): job.api, job.handle = api, 12
        with patch.object(subject.production.support.OwnedJob, '__init__', initialize):
            job = subject.QualificationJob()
            result = job.usage()
        self.assertEqual(result['limitBytes'], subject.CAP)
        self.assertEqual(result['affinity'], subject.AFFINITY)
        self.assertEqual(result['flags'], 0x2230)
        self.assertEqual(result['priorityClass'], subject.subprocess.BELOW_NORMAL_PRIORITY_CLASS)

    def test_source_drift_is_refused_and_extra_cli_flags_rejected(self):
        pins = [subject.file_pin(path) for path in subject.SOURCE_PATHS]
        pins[0]['sha256'] = '0'*64
        with self.assertRaisesRegex(RuntimeError, 'bookend'):
            subject.source_bookend(pins)
        with patch.object(subject, 'run_suite') as native:
            with self.assertRaises(SystemExit): subject.main(['--run-root', 'unused', '--budget', '999'])
        native.assert_not_called()

    def test_suite_cannot_accept_drift_after_committed_source_pin(self):
        with tempfile.TemporaryDirectory(prefix='tiny-safety-pin-source-') as directory:
            root = Path(directory)/'tiny_native_safety_source_drift'
            def old_committed_pin(path):
                pin = subject.file_pin(path)
                pin.update(source_ref='a'*40, sha256='0'*64)
                return pin
            with patch.object(subject, 'WORK', Path(directory)), \
                    patch.object(subject.production, 'source_pin', old_committed_pin), \
                    patch.object(subject.subprocess, 'Popen') as native:
                result = subject.run_suite(root)
            self.assertEqual(result['state'], 'FAILED')
            self.assertIn('bookend differs', str(result['errors']))
            native.assert_not_called()
            self.assertFalse((Path(directory)/'TINY_NATIVE_SAFETY_ACTIVE.lock').exists())


if __name__ == '__main__':
    unittest.main()
