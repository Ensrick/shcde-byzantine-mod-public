"""Real supervisor control flow; fake process/Job/OS boundaries, no native worker."""
import ctypes as C
import importlib.util
import json
import io
import math
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('cat_fast_test_supervisor', HERE/'supervise.py')
subject = importlib.util.module_from_spec(spec)
spec.loader.exec_module(subject)


class SourceTestEnvelope:
    """Explicit fake authority only; production parser never accepts its schema.

    Legacy source controls exercise larger counters/defaults and optional roles.
    All real tiny parser/caps/path/SHA gates are covered in separate controls.
    """
    def __init__(self, hold):
        row = hold.get('workEnvelope', {})
        if (hold.get('active') is not False or row.get('schema') != 'cat-source-test-work-envelope/1'
                or set(row) != {'schema','maxJobBytes','maxResidentBytes','maxTimeoutSeconds','allowedWorkers'}
                or row['maxJobBytes'] != 16*subject.GIB or row['maxResidentBytes'] != 16*subject.GIB
                or row['maxTimeoutSeconds'] != 600 or type(row['allowedWorkers']) is not dict or not row['allowedWorkers']):
            raise ValueError('Complete explicit source-test authority required')
        self.row = row
        self.worker_runtime = 'blender'

    def validate_job(self, budget):
        if type(budget) is not int or not 0 < budget <= self.row['maxJobBytes']:
            raise ValueError('Outside explicit source-test Job authority')
        return True

    def validate_native_job(self, budget, *, pilot_verified=False):
        self.validate_job(budget)
        if type(pilot_verified) is not bool:
            raise ValueError('Explicit source-test native role flag required')
        return True

    def validate_pilot(self, worker, sha256, *, budget, resident, timeout, blender_threads, **roles):
        self.validate_job(budget)
        if (type(resident) is not int or not 0 < resident <= self.row['maxResidentBytes']
                or type(timeout) not in (int,float) or not 0 < timeout <= self.row['maxTimeoutSeconds']
                or type(blender_threads) is not int or blender_threads not in (1,2)
                or self.row['allowedWorkers'].get(worker) != sha256
                or set(roles) != {'bank_capability','cycles_allocation_log','physical_prestart_credit','worker_runtime'}
                or roles['worker_runtime'] != 'blender'
                or type(roles['cycles_allocation_log']) is not bool or type(roles['physical_prestart_credit']) is not bool):
            raise ValueError('Outside explicit source-test pilot authority')
        return True


class Child:
    pid, _handle = 1234, 5678
    def __init__(self): self.code = None; self.terminated = False
    def poll(self): return self.code
    def terminate(self): self.terminated = True; self.code = 0
    def wait(self, timeout):
        assert timeout <= 10 and self.code is not None
        return self.code


class Boundary:
    def __init__(self, root):
        self.root = root; self.child = Child(); self.now = 0.; self.samples = 0
        self.low = None; self.busy = False; self.scope = 400; self.normal = True
        self.assignment_fails = self.affinity_fails = False
        self.events = []; self.spawned = 0; self.closed = False; self.commands = []
        self.startup = {'currentJob': {'inAnyJob': False}, 'cpuTopology': {'twoPhysicalCoreTrialMask': {
            'physicalCoreCount': 2, 'allLogicalProcessorsPresent': True}}}
        self.k = types.SimpleNamespace(SetProcessAffinityMask=self.affinity)

    def snapshot(self):
        self.samples += 1
        sample = dict(schema='cat-native-memory-probe/1', monotonicSeconds=self.now, querySeconds=0.,
                      totalPhysical=32*subject.GIB, availablePhysical=17*subject.GIB,
                      processCommitLimit=40*subject.GIB, processAvailableCommit=30*subject.GIB,
                      systemCommitLimit=40*subject.GIB, systemCommitTotal=10*subject.GIB,
                      systemAvailableCommit=30*subject.GIB, scopeProcessCount=self.scope)
        if self.low and (self.root/'run/START').exists():
            sample[self.low] = 8*subject.GIB-1
            if self.low=='systemAvailableCommit':
                sample['systemCommitTotal']=sample['systemCommitLimit']-sample[self.low]
        return sample

    def processes(self):
        return [(99, 'blender.exe')] if self.busy else [(self.child.pid, 'blender.exe')] if self.spawned else []

    def affinity(self, handle, mask):
        self.events.append('affinity'); assert handle == self.child._handle and mask == 20480
        return not self.affinity_fails

    def counters(self, child):
        assert child is self.child and (self.root/'run/START').exists()
        self.events.append('started')
        return dict(peak_ws=2*subject.GIB, private=3*subject.GIB, peak_commit=3*subject.GIB)

    def job(self, budget):
        self.events.append('configured')
        boundary = self
        class Job:
            handle = 8765
            def usage(self): return dict(limitBytes=budget, flags=subject.JOB_FLAGS,
                                        affinity=20480, peakJobCommitBytes=4*subject.GIB)
            def assign(self, child):
                assert child is boundary.child and not (boundary.root/'run/START').exists()
                boundary.events.append('assigned')
                if boundary.assignment_fails: raise RuntimeError('assignment rejected')
            def close(self):
                boundary.closed = True
                if boundary.child.poll() is None: boundary.child.code = 0
        return Job()

    def spawn(self, command, **kwargs):
        assert self.events == ['configured'] and not (self.root/'run/START').exists()
        flags = subject.subprocess.CREATE_NO_WINDOW | subject.subprocess.BELOW_NORMAL_PRIORITY_CLASS
        if self.startup['currentJob']['inAnyJob']: flags |= subject.subprocess.CREATE_BREAKAWAY_FROM_JOB
        assert kwargs['creationflags'] == flags
        assert kwargs['env']['DOTNET_ADD_GLOBAL_TOOLS_TO_PATH'] == 'false'
        assert kwargs['env']['DOTNET_GENERATE_ASPNET_CERTIFICATE'] == 'false'
        assert command[-2:] == ['--start-token', str(self.root/'run/START')]
        self.commands.append(list(command))
        self.spawned += 1
        return self.child

    def sleep(self, seconds):
        assert 0 <= seconds <= .1
        self.now += max(seconds, .001)
        if self.normal: self.child.code = 0

    def supervisor(self, **changes):
        worker = self.root/'worker.py'; worker.write_text('# mock worker boundary\n')
        # Renew only this named fake authority for nested legacy test roots.
        hold_path = subject.resource_safety.HOLD_PATH
        hold = json.loads(hold_path.read_text())
        if hold.get('active') is False and hold.get('workEnvelope',{}).get('schema') == 'cat-source-test-work-envelope/1':
            hold['workEnvelope']['allowedWorkers'] = {worker.relative_to(subject.ROOT).as_posix(): subject.hashlib.sha256(worker.read_bytes()).hexdigest()}
            hold_path.write_text(json.dumps(hold))
        args = dict(probe=self, windows=self, job_factory=self.job, spawn=self.spawn,
                    clock=lambda: self.now, sleep=self.sleep, pin=lambda path: {'path': str(path)})
        args.update(changes)
        return subject.PilotSupervisor(self.root/'run', worker, **args)


def install_released_hold(case, root):
    hold=root/'released_hold.json'
    # The second exact source file lets the existing bank-capability negative
    # exercise its own canonical-worker refusal after this fake authority.
    workers={(HERE/name).relative_to(subject.ROOT).as_posix():subject.hashlib.sha256((HERE/name).read_bytes()).hexdigest()
        for name in ('action_export.py','view_probe.py')}
    hold.write_text(json.dumps(dict(schema='cat-export-resource-safety-hold/1',active=False,
        workEnvelope=dict(schema='cat-source-test-work-envelope/1',maxJobBytes=16*subject.GIB,
            maxResidentBytes=16*subject.GIB,maxTimeoutSeconds=600,allowedWorkers=workers))))
    gate=patch.object(subject.resource_safety,'HOLD_PATH',hold);gate.start();case.addCleanup(gate.stop)
    authority=patch.object(subject.resource_safety,'load_work_envelope',SourceTestEnvelope)
    authority.start();case.addCleanup(authority.stop)


class SupervisorTests(unittest.TestCase):
    def setUp(self):
        subject.WORK.mkdir(parents=True, exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(prefix='supervisor-test-', dir=subject.WORK)
        self.root = Path(self.temporary.name)
        self.here = patch.object(subject, 'HERE', self.root); self.here.start()
        self.boundary = Boundary(self.root)
        install_released_hold(self, self.root)

    def tearDown(self): self.here.stop(); self.temporary.cleanup()

    def test_start_only_after_config_assignment_and_affinity_normal_exit_is_not_quality_proof(self):
        before = dict(os.environ)
        result = self.boundary.supervisor().run_pilot()
        self.assertEqual(self.boundary.events, ['configured', 'assigned', 'affinity', 'started'])
        self.assertEqual(result['state'], 'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED')
        self.assertTrue(result['startedTokenIssued']); self.assertTrue(self.boundary.closed)
        self.assertEqual(result['finalJob']['peakJobCommitBytes'], 4*subject.GIB)
        self.assertEqual(result['maximumObservedParent_private'], 3*subject.GIB)
        token = json.loads((self.root/'run/START').read_text())
        self.assertEqual(token['schema'], 'cat-fast-pilot-start/1')
        self.assertEqual((token['pid'], token['supervisorPid'], token['jobCommitLimitBytes'], token['affinity']),
                         (self.boundary.child.pid, os.getpid(), 6*subject.GIB, 20480))
        self.assertEqual(token, result['startToken']); self.assertFalse((self.root/'run/START.pending').exists())
        self.assertEqual(dict(os.environ), before)

    def test_parent_job_requires_explicit_known_breakaway(self):
        self.boundary.startup['currentJob'] = dict(inAnyJob=True, memoryLimitsKnown=True, limitFlags=0x2800)
        result = self.boundary.supervisor().run_pilot()
        self.assertEqual(result['state'], 'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED')
        with tempfile.TemporaryDirectory(dir=subject.WORK) as directory:
            root = Path(directory); boundary = Boundary(root)
            boundary.startup['currentJob'] = dict(inAnyJob=True, memoryLimitsKnown=False)
            with patch.object(subject, 'HERE', root): result = boundary.supervisor().run_pilot()
            self.assertEqual(result['state'], 'FAILED'); self.assertEqual(boundary.spawned, 0)

    def test_windows_token_publish_never_overwrites_preexisting_token(self):
        affinity = self.boundary.affinity
        def stale(handle, mask):
            result = affinity(handle, mask)
            (self.root/'run/START').write_text('untrusted stale token')
            return result
        self.boundary.k.SetProcessAffinityMask = stale
        result = self.boundary.supervisor().run_pilot()
        self.assertEqual(result['state'], 'FAILED'); self.assertFalse(result['startedTokenIssued'])
        self.assertEqual((self.root/'run/START').read_text(), 'untrusted stale token')
        self.assertTrue(self.boundary.closed)

    def test_each_reserve_guard_stops_owned_exit_zero_and_never_calls_it_success(self):
        for field in ('availablePhysical', 'processAvailableCommit', 'systemAvailableCommit'):
            with self.subTest(field=field), tempfile.TemporaryDirectory(dir=subject.WORK) as directory:
                root = Path(directory); boundary = Boundary(root); boundary.low = field
                with patch.object(subject, 'HERE', root): result = boundary.supervisor().run_pilot()
                self.assertEqual((result['state'], result['reason'], result['exitCode']),
                                 ('STOPPED_BY_GUARD', 'memory-reserve', 0))
                self.assertTrue(boundary.closed)

    def test_preexisting_game_renderer_or_lost_scope_refuses_without_any_child(self):
        self.boundary.busy = True
        result = self.boundary.supervisor().run_pilot()
        self.assertEqual(result['reason'], 'game-or-other-renderer')
        self.assertEqual(self.boundary.spawned, 0)
        # A separate run proves scope refusal independently of conflicts.
        with tempfile.TemporaryDirectory(dir=subject.WORK) as directory:
            root = Path(directory); boundary = Boundary(root); boundary.scope = 4
            with patch.object(subject, 'HERE', root): result = boundary.supervisor().run_pilot()
            self.assertEqual(result['reason'], 'host-scope-lost'); self.assertEqual(boundary.spawned, 0)

    def test_budget_must_fit_available_physical_and_commit_headroom(self):
        result = self.boundary.supervisor(job_gib=10).run_pilot()
        self.assertEqual(result['reason'], 'insufficient-headroom-for-capped-pilot')
        self.assertEqual(self.boundary.spawned, 0)

    def test_measured_resident_estimate_separates_physical_admission_from_hard_commit_cap(self):
        for estimate in (None, 3.25):
            with self.subTest(resident_gib=estimate), tempfile.TemporaryDirectory(dir=subject.WORK) as directory:
                root = Path(directory); boundary = Boundary(root); sample = boundary.snapshot
                boundary.snapshot = lambda: dict(sample(), availablePhysical=12*subject.GIB)
                with patch.object(subject, 'HERE', root):
                    result = boundary.supervisor(job_gib=5, resident_gib=estimate).run_pilot()
                self.assertEqual(result['hardJobCommitLimitBytes'], 5*subject.GIB)
                self.assertEqual(result['admissionCommitRequirementBytes'], 13*subject.GIB)
                self.assertEqual(result['residentEstimateExplicit'], estimate is not None)
                if estimate is None:
                    self.assertEqual(result['reason'], 'insufficient-headroom-for-capped-pilot')
                    self.assertEqual(result['admissionResidentEstimateBytes'], 5*subject.GIB)
                    self.assertEqual(boundary.spawned, 0)
                else:
                    self.assertEqual(result['state'], 'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED')
                    self.assertEqual(result['admissionResidentEstimateBytes'], int(3.25*subject.GIB))
                    self.assertEqual(result['admissionPhysicalRequirementBytes'], int(11.25*subject.GIB))
                    self.assertEqual(result['jobBeforeStart']['limitBytes'], 5*subject.GIB)
                    self.assertEqual(result['startToken']['jobCommitLimitBytes'], 5*subject.GIB)
                    self.assertFalse(any('--resident-gib' in arg for arg in result['argv']))
                    self.assertEqual(boundary.events, ['configured', 'assigned', 'affinity', 'started'])

    def test_explicit_resident_admission_keeps_both_commit_requirements_and_exact_thresholds(self):
        requirements = dict(availablePhysical=int(11.25*subject.GIB),
                            processAvailableCommit=13*subject.GIB, systemAvailableCommit=13*subject.GIB)
        for below in (None, *requirements):
            with self.subTest(below=below), tempfile.TemporaryDirectory(dir=subject.WORK) as directory:
                root = Path(directory); boundary = Boundary(root); sample = boundary.snapshot
                values = dict(requirements)
                if below: values[below] -= 1
                boundary.snapshot = lambda: dict(sample(), **values, systemCommitTotal=40*subject.GIB-values['systemAvailableCommit'])
                with patch.object(subject, 'HERE', root):
                    result = boundary.supervisor(job_gib=5, resident_gib=3.25).run_pilot()
                if below is None:
                    self.assertEqual(result['state'], 'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED')
                else:
                    self.assertEqual(result['reason'], 'insufficient-headroom-for-capped-pilot')
                    self.assertEqual(boundary.spawned, 0)

    def test_explicit_resident_estimate_never_changes_running_reserve_floors(self):
        for field in ('availablePhysical', 'processAvailableCommit', 'systemAvailableCommit'):
            with self.subTest(field=field), tempfile.TemporaryDirectory(dir=subject.WORK) as directory:
                root = Path(directory); boundary = Boundary(root); boundary.low = field
                with patch.object(subject, 'HERE', root):
                    result = boundary.supervisor(job_gib=5, resident_gib=3.25).run_pilot()
                self.assertTrue(result['startedTokenIssued'])
                self.assertEqual((result['state'], result['reason']), ('STOPPED_BY_GUARD', 'memory-reserve'))
                self.assertEqual(result['reserveBytes'], 8*subject.GIB)
                self.assertTrue(boundary.closed)

    def test_invalid_resident_estimates_refuse_before_start_or_process(self):
        for estimate in (0, -1, 0.5/subject.GIB, math.inf, -math.inf, math.nan, True, False,
                         '3.25', [], object(), 1e308, 10**400):
            with self.subTest(resident_gib=estimate), self.assertRaisesRegex(ValueError, 'Resident admission estimate'):
                self.boundary.supervisor(resident_gib=estimate)
        self.assertEqual(self.boundary.spawned, 0)
        self.assertFalse((self.root/'run/START').exists())

    def test_assignment_or_affinity_failure_never_releases_start_and_cleans_own_child(self):
        for field in ('assignment_fails', 'affinity_fails'):
            with self.subTest(field=field), tempfile.TemporaryDirectory(dir=subject.WORK) as directory:
                root = Path(directory); boundary = Boundary(root); setattr(boundary, field, True)
                with patch.object(subject, 'HERE', root): result = boundary.supervisor().run_pilot()
                self.assertEqual(result['state'], 'FAILED'); self.assertFalse((root/'run/START').exists())
                self.assertTrue(boundary.closed); self.assertEqual(boundary.child.poll(), 0)

    def test_timeout_stops_only_own_child(self):
        self.boundary.normal = False
        result = self.boundary.supervisor(timeout=.2).run_pilot()
        self.assertEqual(result['reason'], 'pilot-timeout'); self.assertLessEqual(result['seconds'], .3)
        self.assertTrue(self.boundary.closed)

    def test_deadline_during_job_setup_or_affinity_prevents_asset_start(self):
        factory = self.boundary.job
        def delayed(budget):
            job = factory(budget); self.boundary.now = 601.; return job
        result = self.boundary.supervisor(job_factory=delayed).run_pilot()
        self.assertEqual(result['reason'], 'pilot-timeout'); self.assertEqual(self.boundary.spawned, 0)
        self.assertFalse((self.root/'run/START').exists())
        with tempfile.TemporaryDirectory(dir=subject.WORK) as directory:
            root = Path(directory); boundary = Boundary(root); affinity = boundary.affinity
            def late(handle, mask):
                ok = affinity(handle, mask); boundary.now = 601.; return ok
            boundary.k.SetProcessAffinityMask = late
            with patch.object(subject, 'HERE', root): result = boundary.supervisor().run_pilot()
            self.assertEqual(result['reason'], 'pilot-timeout'); self.assertEqual(boundary.spawned, 1)
            self.assertFalse((root/'run/START').exists()); self.assertTrue(boundary.closed)

    def test_owned_stop_before_start_and_while_running_preserves_guard_state(self):
        def stop(path):
            (self.root/'run/STOP').write_text('owned test stop'); return {'path': str(path)}
        result = self.boundary.supervisor(pin=stop).run_pilot()
        self.assertEqual(result['reason'], 'owned-stop'); self.assertEqual(self.boundary.spawned, 0)
        with tempfile.TemporaryDirectory(dir=subject.WORK) as directory:
            root = Path(directory); boundary = Boundary(root)
            def running_stop(seconds):
                boundary.now += seconds; (root/'run/STOP').write_text('owned test stop')
            with patch.object(subject, 'HERE', root): result = boundary.supervisor(sleep=running_stop).run_pilot()
            self.assertEqual((result['state'], result['reason']), ('STOPPED_BY_GUARD', 'owned-stop'))
            self.assertTrue(boundary.closed)

    def test_unknown_native_exit_remains_failed(self):
        def finish(seconds): self.boundary.now += seconds; self.boundary.child.code = 1
        result = self.boundary.supervisor(sleep=finish).run_pilot()
        self.assertEqual(result['state'], 'NATIVE_FAILED'); self.assertEqual(result['exitCode'], 1)

    def test_nonfinite_nonpositive_and_oversized_timeout_refuse(self):
        for budget in (0, -1, math.inf, math.nan, True):
            with self.subTest(budget=budget), self.assertRaises(ValueError): self.boundary.supervisor(job_gib=budget)
        for timeout in (0, -1, 601, math.inf, math.nan, True):
            with self.subTest(timeout=timeout), self.assertRaises(ValueError): self.boundary.supervisor(timeout=timeout)


    def test_default_command_stays_byte_for_byte_unchanged_without_logging(self):
        rest = ['--out', str(self.root/'output with spaces'), '--source-ref', 'a'*40]
        result = self.boundary.supervisor(worker_args=rest).run_pilot()
        expected = [str(subject.support.BLENDER), '--background', '--factory-startup', '-t', '2',
                    '--python-exit-code', '1', '--python', str(self.root/'worker.py'), '--',
                    *rest, '--start-token', str(self.root/'run/START')]
        self.assertEqual(self.boundary.commands, [expected])
        self.assertEqual(subject.subprocess.list2cmdline(result['argv']).encode('utf-16-le'),
                         subject.subprocess.list2cmdline(expected).encode('utf-16-le'))
        self.assertFalse(result['cyclesAllocationLog']['enabled'])
        self.assertEqual(result['cyclesAllocationLog']['blenderArguments'], [])
        self.assertEqual(result['blenderThreads'], 2)
        self.assertEqual(result['startToken']['blenderThreads'], 2)

    def test_single_thread_changes_only_blender_thread_argument_and_records_selection(self):
        result = self.boundary.supervisor(blender_threads=1).run_pilot()
        expected = [str(subject.support.BLENDER), '--background', '--factory-startup', '-t', '1',
                    '--python-exit-code', '1', '--python', str(self.root/'worker.py'), '--',
                    '--start-token', str(self.root/'run/START')]
        self.assertEqual(self.boundary.commands, [expected])
        self.assertEqual(result['argv'], expected)
        self.assertEqual(result['blenderThreads'], 1)
        self.assertEqual(result['startToken']['blenderThreads'], 1)
        saved = json.loads((self.root/'run/SUPERVISION.json').read_text())
        self.assertEqual(saved['blenderThreads'], 1)
        self.assertEqual(saved['affinity'], 20480)
        self.assertEqual(saved['hardJobCommitLimitBytes'], 6*subject.GIB)
        self.assertEqual(saved['reserveBytes'], 8*subject.GIB)
        self.assertEqual(self.boundary.events, ['configured', 'assigned', 'affinity', 'started'])

    def test_thread_count_rejects_noninteger_or_unreviewed_values_before_process(self):
        for value in (None, 0, 3, -1, 1., 2., True, False, '1', [], object()):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'blender_threads'):
                self.boundary.supervisor(blender_threads=value)
        self.assertEqual(self.boundary.spawned, 0)
        self.assertFalse((self.root/'run/START').exists())

    def test_opt_in_adds_only_allowlisted_logging_before_worker_and_records_actual_command(self):
        before = dict(os.environ)
        pins = lambda path: dict(path=str(path), sha256='e'*64, source_ref='d'*40, bytes=123)
        result = self.boundary.supervisor(cycles_allocation_log=True, pin=pins).run_pilot()
        expected = [str(subject.support.BLENDER), '--background', '--factory-startup', '-t', '2',
                    '--python-exit-code', '1', '--debug-cycles', '--verbose', '3',
                    '--python', str(self.root/'worker.py'), '--',
                    '--start-token', str(self.root/'run/START')]
        self.assertEqual(self.boundary.commands, [expected])
        self.assertEqual(result['argv'], expected)
        self.assertEqual(result['cyclesAllocationLog'], dict(enabled=True,
                         blenderArguments=['--debug-cycles', '--verbose', '3'],
                         supervisorSource=result['sources'][0]))
        self.assertEqual(result['cyclesAllocationLog']['supervisorSource']['sha256'], 'e'*64)
        saved = json.loads((self.root/'run/SUPERVISION.json').read_text())
        self.assertEqual(saved['argv'], expected)
        self.assertEqual(saved['cyclesAllocationLog'], result['cyclesAllocationLog'])
        self.assertEqual(self.boundary.events, ['configured', 'assigned', 'affinity', 'started'])
        self.assertEqual(saved['hardJobCommitLimitBytes'], 6*subject.GIB)
        self.assertEqual(saved['reserveBytes'], 8*subject.GIB)
        self.assertEqual(dict(os.environ), before)

    def test_logging_argument_is_strict_boolean_before_any_start_or_process(self):
        for value in (None, 0, 1, 'true', 'false', [], ['--verbose', '5'], object()):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'must be a boolean'):
                self.boundary.supervisor(cycles_allocation_log=value)
        self.assertEqual(self.boundary.spawned, 0)
        self.assertFalse((self.root/'run/START').exists())

    def test_worker_args_cannot_take_ownership_of_supervisor_logging_flag(self):
        for value in ('--cycles-allocation-log', '--cycles-allocation-log=true', '--resident-gib', '--resident-gib=3.25',
                      '--blender-threads', '--blender-threads=1'):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'Supervisor owns'):
                self.boundary.supervisor(worker_args=[value])
        self.assertEqual(self.boundary.spawned, 0)
        self.assertFalse((self.root/'run/START').exists())

    def test_cli_logging_default_and_explicit_opt_in_forward_only_boolean(self):
        for enabled in (False, True):
            calls = []
            def constructor(*args, **kwargs):
                calls.append((args, kwargs))
                return types.SimpleNamespace(run_pilot=lambda: dict(
                    state='EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED', reason=None))
            argv = ['supervise.py', '--run-root', str(self.root/'run'), '--worker', str(self.root/'worker.py')]
            if enabled: argv += ['--cycles-allocation-log']
            argv += ['--', '--out', 'unchanged worker argument']
            with patch.object(subject.sys, 'argv', argv), patch.object(subject, 'PilotSupervisor', constructor), patch('builtins.print'):
                self.assertEqual(subject.main(), 0)
            self.assertEqual(len(calls), 1)
            self.assertIs(calls[0][1]['cycles_allocation_log'], enabled)
            self.assertIsNone(calls[0][1]['resident_gib'])
            self.assertEqual(calls[0][0][2], ['--out', 'unchanged worker argument'])
        with patch.object(subject.sys, 'argv', ['supervise.py', '--run-root', str(self.root/'run'),
                          '--worker', str(self.root/'worker.py'), '--cycles-allocation-log=false']), \
             patch.object(subject.sys, 'stderr', io.StringIO()), \
             patch.object(subject, 'PilotSupervisor') as constructor, self.assertRaises(SystemExit) as caught:
            subject.main()
        self.assertEqual(caught.exception.code, 2)
        constructor.assert_not_called()

    def test_cli_resident_estimate_is_forwarded_only_to_supervisor(self):
        calls = []
        def constructor(*args, **kwargs):
            calls.append((args, kwargs))
            return types.SimpleNamespace(run_pilot=lambda: dict(state='EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED', reason=None))
        argv = ['supervise.py', '--run-root', str(self.root/'run'), '--worker', str(self.root/'worker.py'),
                '--job-gib', '5', '--resident-gib', '3.25', '--', '--out', 'unchanged worker argument']
        with patch.object(subject.sys, 'argv', argv), patch.object(subject, 'PilotSupervisor', constructor), patch('builtins.print'):
            self.assertEqual(subject.main(), 0)
        self.assertEqual(calls[0][1]['job_gib'], 5.)
        self.assertEqual(calls[0][1]['resident_gib'], 3.25)
        self.assertEqual(calls[0][0][2], ['--out', 'unchanged worker argument'])

    def test_cli_threads_defaults_to_two_and_accepts_only_explicit_one_or_two(self):
        for value, expected in ((None, 2), ('1', 1), ('2', 2)):
            calls = []
            def constructor(*args, **kwargs):
                calls.append((args, kwargs))
                return types.SimpleNamespace(run_pilot=lambda: dict(state='EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED', reason=None))
            argv = ['supervise.py', '--run-root', str(self.root/'run'), '--worker', str(self.root/'worker.py')]
            if value is not None: argv += ['--blender-threads', value]
            argv += ['--', '--out', 'unchanged worker argument']
            with patch.object(subject.sys, 'argv', argv), patch.object(subject, 'PilotSupervisor', constructor), patch('builtins.print'):
                self.assertEqual(subject.main(), 0)
            self.assertEqual(calls[0][1]['blender_threads'], expected)
            self.assertIs(type(calls[0][1]['blender_threads']), int)
            self.assertEqual(calls[0][0][2], ['--out', 'unchanged worker argument'])
        for value in ('0', '3', 'true', '1.0'):
            with self.subTest(value=value), patch.object(subject.sys, 'argv', [
                 'supervise.py', '--run-root', str(self.root/'run'), '--worker', str(self.root/'worker.py'),
                 '--blender-threads', value]), patch.object(subject.sys, 'stderr', io.StringIO()), \
                 patch.object(subject, 'PilotSupervisor') as constructor, self.assertRaises(SystemExit) as caught:
                subject.main()
            self.assertEqual(caught.exception.code, 2)
            constructor.assert_not_called()


class Function:
    def __init__(self, call): self.call = call
    def __call__(self, *args): return self.call(*args)


class PrestartCreditTests(unittest.TestCase):
    """Actual supervisor flow; only OS/process/accounting responses are fakes."""
    def setUp(self):
        subject.WORK.mkdir(parents=True, exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(prefix='owned-credit-', dir=subject.WORK)
        self.addCleanup(self.temporary.cleanup)
        self.root, self.ordinal = Path(self.temporary.name), 0
        install_released_hold(self, self.root)

    def run_case(self, *, enabled=True, edit=None, initial_low=False, commit_field=None,
                 running_low=None, stale_after_sample=False, reader_error=None):
        self.ordinal += 1
        root = self.root/str(self.ordinal); root.mkdir()
        boundary = Boundary(root)
        boundary.low = running_low
        original = boundary.snapshot
        reads = []
        def sample():
            value = original()
            if not (root/'run/START').exists():
                value['availablePhysical'] = int((10.9 if initial_low else 10.75 if boundary.spawned else 11.25)*subject.GIB)
                if commit_field:
                    value[commit_field] = int((13.0 if boundary.spawned else 13.5)*subject.GIB)
                    if commit_field=='systemAvailableCommit':
                        value['systemCommitTotal']=value['systemCommitLimit']-value[commit_field]
                if stale_after_sample and boundary.spawned: boundary.now += 2.
            return value
        boundary.snapshot = sample
        def reader(child, job, token, **options):
            self.assertEqual(boundary.events, ['configured', 'assigned', 'affinity'])
            self.assertFalse(token.exists())
            self.assertEqual(options['budget'], int(5.25*subject.GIB))
            self.assertEqual((options['flags'], options['affinity']), (subject.JOB_FLAGS, subject.AFFINITY))
            reads.append(True)
            if reader_error: raise reader_error
            value = dict(schema='cat-owned-prestart-memory/1', complete=True,
                pid=child.pid, process_handle=int(child._handle), job_handle=int(job.handle),
                physical_private_resident_bytes=subject.GIB//2, commit_credit_bytes=0,
                sampled_monotonic=boundary.now,
                historical_peaks_are_not_current=dict(peak_ws=99*subject.GIB, peak_commit=99*subject.GIB))
            if edit: value.update(edit)
            return value
        with patch.object(subject, 'HERE', root):
            result = boundary.supervisor(job_gib=5.25, resident_gib=3,
                physical_prestart_credit=enabled, prestart_reader=reader).run_pilot()
        return result, boundary, reads

    def test_default_off_keeps_actual_postspawn_baseline_refusal_and_never_queries(self):
        result, boundary, reads = self.run_case(enabled=False)
        self.assertEqual((result['state'], result['reason']), ('STOPPED_BY_GUARD', 'insufficient-headroom-for-capped-pilot'))
        self.assertEqual(reads, [])
        self.assertFalse(result['startedTokenIssued'])
        self.assertEqual(result['preStartAdmission']['fallbackReason'], 'explicit-opt-in-disabled')
        self.assertTrue(boundary.closed)

    def test_current_owned_private_resident_only_fixes_double_count_without_changing_caps(self):
        result, boundary, reads = self.run_case()
        self.assertEqual(result['state'], 'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED')
        self.assertEqual(reads, [True])
        decision = result['preStartAdmission']
        self.assertEqual(decision['physicalCreditBytes'], subject.GIB//2)
        self.assertEqual(decision['physicalRequirementBytes'], int(10.5*subject.GIB))
        self.assertEqual(decision['commitCreditBytes'], 0)
        self.assertEqual(decision['commitRequirementBytes'], int(13.25*subject.GIB))
        self.assertEqual(result['admissionPhysicalRequirementBytes'], 11*subject.GIB)
        self.assertEqual(result['hardJobCommitLimitBytes'], int(5.25*subject.GIB))
        self.assertEqual(result['reserveBytes'], 8*subject.GIB)
        self.assertEqual(boundary.events, ['configured', 'assigned', 'affinity', 'started'])
        self.assertFalse(any('--prestart-physical-credit' in part for part in result['argv']))

    def test_initial_admission_still_requires_full_estimate_before_any_child(self):
        result, boundary, reads = self.run_case(initial_low=True)
        self.assertEqual(result['reason'], 'insufficient-headroom-for-capped-pilot')
        self.assertEqual((boundary.spawned, reads), (0, []))
        self.assertFalse(result['startedTokenIssued'])

    def test_both_full_commit_requirements_remain_unchanged_after_spawn(self):
        for field in ('processAvailableCommit', 'systemAvailableCommit'):
            result, boundary, reads = self.run_case(commit_field=field)
            self.assertEqual(result['reason'], 'insufficient-headroom-for-capped-pilot')
            self.assertEqual(result['preStartAdmission']['physicalCreditBytes'], subject.GIB//2)
            self.assertEqual(result['preStartAdmission']['commitCreditBytes'], 0)
            self.assertFalse(result['startedTokenIssued']); self.assertTrue(boundary.closed)

    def test_unsupported_invalid_stale_or_wrong_owned_counter_falls_back_to_full_admission(self):
        bad = [dict(complete=False, reason='EX2 unsupported'), dict(schema='unknown'),
            dict(physical_private_resident_bytes=True), dict(physical_private_resident_bytes=-1),
            dict(physical_private_resident_bytes=4*subject.GIB), dict(pid=999), dict(process_handle=999),
            dict(job_handle=999), dict(commit_credit_bytes=1), dict(commit_credit_bytes=False),
            dict(commit_credit_bytes=0.), dict(sampled_monotonic=-2.),
            dict(sampled_monotonic=2.), dict(sampled_monotonic=math.nan)]
        for edit in bad:
            with self.subTest(edit=edit):
                result, boundary, reads = self.run_case(edit=edit)
                self.assertEqual(result['reason'], 'insufficient-headroom-for-capped-pilot')
                self.assertEqual(result['preStartAdmission']['physicalCreditBytes'], 0)
                self.assertTrue(result['preStartAdmission']['fallbackReason'])
                self.assertFalse(result['startedTokenIssued']); self.assertTrue(boundary.closed)
        result, _, _ = self.run_case(reader_error=OSError('unsupported native current counter'))
        self.assertIn('unsupported native current counter', result['preStartAdmission']['fallbackReason'])

    def test_owned_read_must_still_be_fresh_after_host_sample_and_cancellation_is_not_fallback(self):
        result, _, _ = self.run_case(stale_after_sample=True)
        self.assertEqual(result['state'], 'FAILED')
        self.assertIn('stale-or-slow-memory-telemetry', result['error'])
        with self.assertRaises(KeyboardInterrupt): self.run_case(reader_error=KeyboardInterrupt())

    def test_physical_credit_never_changes_running_reserve_floors(self):
        for field in ('availablePhysical', 'processAvailableCommit', 'systemAvailableCommit'):
            result, boundary, _ = self.run_case(running_low=field)
            self.assertTrue(result['startedTokenIssued'])
            self.assertEqual((result['state'], result['reason']), ('STOPPED_BY_GUARD', 'memory-reserve'))
            self.assertEqual(result['reserveBytes'], 8*subject.GIB); self.assertTrue(boundary.closed)

    def test_mode_is_strict_and_worker_arguments_cannot_enable_it(self):
        root = self.root/'invalid'; root.mkdir(); boundary = Boundary(root)
        with patch.object(subject, 'HERE', root):
            for value in (None, 0, 1, 'yes', []):
                with self.assertRaises(ValueError): boundary.supervisor(physical_prestart_credit=value)
            with self.assertRaises(ValueError): boundary.supervisor(worker_args=['--prestart-physical-credit'])
        self.assertEqual(boundary.spawned, 0)

    def test_cli_default_off_and_opt_in_are_supervisor_only(self):
        for enabled in (False, True):
            calls = []
            def constructor(*args, **options):
                calls.append((args, options))
                return types.SimpleNamespace(run_pilot=lambda:dict(state='EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED',reason=None))
            args = ['supervise.py', '--run-root', str(self.root/'run'), '--worker', str(self.root/'worker.py')]
            if enabled: args.append('--prestart-physical-credit')
            args += ['--', '--out', 'unchanged']
            with patch.object(subject.sys, 'argv', args), patch.object(subject, 'PilotSupervisor', constructor), patch('builtins.print'):
                self.assertEqual(subject.main(), 0)
            self.assertIs(calls[0][1]['physical_prestart_credit'], enabled)
            self.assertEqual(calls[0][0][2], ['--out', 'unchanged'])

    def test_lazy_accounting_executes_only_the_exact_initially_pinned_bytes(self):
        root = self.root/'source_drift';root.mkdir();boundary=Boundary(root)
        helper=root/'accounting.py'
        helper.write_text("def read_owned_prestart(*a,**k): return dict(complete=False,reason='controlled')\n")
        original=boundary.affinity
        marker=root/'executed'
        def affinity(*args):
            helper.write_text("from pathlib import Path\nPath("+repr(str(marker))+ ").write_text('untrusted')\n")
            return original(*args)
        boundary.k.SetProcessAffinityMask=affinity
        def pinned(path):
            raw=path.read_bytes()
            return dict(path=str(path),bytes=len(raw),sha256=subject.hashlib.sha256(raw).hexdigest())
        with patch.object(subject,'HERE',root),patch.object(subject,'ACCOUNTING_PATH',helper):
            result=boundary.supervisor(physical_prestart_credit=True,pin=pinned).run_pilot()
        self.assertIn('bytes changed',result['preStartAdmission']['fallbackReason'])
        self.assertFalse(marker.exists())
        self.assertEqual(result['preStartAdmission']['physicalCreditBytes'],0)


class JobTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory(prefix='job-safety-source-')
        self.addCleanup(temporary.cleanup)
        install_released_hold(self,Path(temporary.name))

    def api(self, bad=False):
        state = types.SimpleNamespace(closed=False, limits=None)
        def set_limits(handle, kind, pointer, length):
            self.assertEqual((handle, kind, length), (12, 9, C.sizeof(subject.ExtendedLimit)))
            state.limits = subject.ExtendedLimit.from_buffer_copy(C.string_at(pointer, length)); return 1
        def query(handle, kind, pointer, length, returned):
            C.memmove(pointer, C.byref(state.limits), length); returned._obj.value = length
            if bad: pointer._obj.JobMemoryLimit -= 1
            return 1
        api = types.SimpleNamespace(SetInformationJobObject=Function(set_limits),
              QueryInformationJobObject=Function(query), CloseHandle=Function(lambda handle: setattr(state, 'closed', True) or 1))
        return api, state

    def test_hard_job_limit_affinity_and_kill_flags_are_read_back_before_assignment(self):
        api, state = self.api()
        def initialize(job): job.api = api; job.handle = 12
        with patch.object(subject.support.OwnedJob, '__init__', initialize):
            job = subject.CappedJob(6*subject.GIB)
            self.assertEqual(job.usage()['limitBytes'], 6*subject.GIB)
            self.assertEqual(state.limits.BasicLimitInformation.LimitFlags, 0x2230)
            self.assertEqual(state.limits.BasicLimitInformation.Affinity, 20480)
            job.close(); self.assertTrue(state.closed)

    def test_incorrect_native_limit_readback_closes_job_and_refuses(self):
        api, state = self.api(bad=True)
        def initialize(job): job.api = api; job.handle = 12
        with patch.object(subject.support.OwnedJob, '__init__', initialize), self.assertRaisesRegex(RuntimeError, 'readback'):
            subject.CappedJob(6*subject.GIB)
        self.assertTrue(state.closed)

    def test_hold_prevents_even_direct_local_capped_job_native_initialization(self):
        subject.resource_safety.HOLD_PATH.write_text(json.dumps(dict(schema='cat-export-resource-safety-hold/1',active=True)))
        with patch.object(subject.support.OwnedJob,'__init__') as native:
            with self.assertRaises(subject.resource_safety.ResourceSafetyError): subject.CappedJob(subject.GIB)
        native.assert_not_called()

    def test_closed_job_never_queries_null_callers_current_job(self):
        api,state=self.api()
        def initialize(job): job.api=api;job.handle=12
        with patch.object(subject.support.OwnedJob,'__init__',initialize):
            job=subject.CappedJob(subject.GIB);job.close()
            with patch.object(api,'QueryInformationJobObject') as query:
                with self.assertRaisesRegex(RuntimeError,'NULL/current-Job'): job.usage()
                query.assert_not_called()


if __name__ == '__main__': unittest.main()
