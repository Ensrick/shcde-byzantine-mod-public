"""Actual production hook controls with fake process/Job/OS boundaries only."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import resource_safety as safety
import test_supervise as flow
import work_envelope as envelope
from test_work_envelope import authority, gpu_authority, actor_authority, composition_authority


class ProductionEnvelopeTests(unittest.TestCase):
    def setUp(self):
        self.subject = flow.subject
        self.subject.WORK.mkdir(parents=True, exist_ok=True)
        temporary = tempfile.TemporaryDirectory(prefix="work-envelope-test-", dir=self.subject.WORK)
        self.addCleanup(temporary.cleanup); self.root = Path(temporary.name)
        self.boundary = flow.Boundary(self.root)
        self.hold = self.root/"hold.json"
        gate = patch.object(safety, "HOLD_PATH", self.hold); gate.start(); self.addCleanup(gate.stop)
        self.record = dict(schema="cat-export-resource-safety-hold/1", active=False, workEnvelope=authority())
        for row in self.record["workEnvelope"]["allowedWorkers"]:
            row["sha256"] = hashlib.sha256((self.subject.ROOT/row["path"]).read_bytes()).hexdigest()
        self.write_hold()
        self.worker = self.subject.HERE/"bounded_mesh_cleanup_probe.py"

    def write_hold(self): self.hold.write_text(json.dumps(self.record))

    def pilot(self, **changes):
        b = self.boundary
        args = dict(job_gib=.5, resident_gib=.25, timeout=30, blender_threads=1,
            probe=b, windows=b, job_factory=b.job, spawn=b.spawn,
            clock=lambda: b.now, sleep=b.sleep, pin=lambda path: {"path": str(path)})
        args.update(changes)
        worker = args.pop("worker", self.worker)
        return self.subject.PilotSupervisor(self.root/"run", worker, **args)

    def test_released_hold_without_caps_never_admits(self):
        self.record.pop("workEnvelope"); self.write_hold()
        with self.assertRaises((safety.ResourceSafetyError, envelope.WorkEnvelopeError)): self.pilot()
        self.assertEqual((self.boundary.samples, self.boundary.spawned), (0, 0))
        self.assertFalse((self.root/"run").exists())

    def test_over_budget_direct_job_refuses_before_native_base_constructor(self):
        with patch.object(self.subject.support.OwnedJob, "__init__", return_value=None) as native, \
                patch.object(self.subject.CappedJob, "_configure_limits", return_value=None):
            with self.assertRaises((safety.ResourceSafetyError, envelope.WorkEnvelopeError)):
                self.subject.CappedJob(envelope.MAX_JOB_BYTES+1)
            native.assert_not_called()

    def test_tiny_authority_refuses_bank_role_before_capability_can_scan_inputs(self):
        from action_pilot import FiniteBankCapability
        capability = object.__new__(FiniteBankCapability)
        capability.validate = Mock(side_effect=AssertionError("Bank input scan preceded tiny authority"))
        with self.assertRaises((safety.ResourceSafetyError, envelope.WorkEnvelopeError)):
            self.pilot(bank_capability=capability)
        capability.validate.assert_not_called()

    def test_default_or_oversized_roles_refuse_before_probe_outputs_or_spawn(self):
        for changes in (dict(job_gib=6), dict(resident_gib=None), dict(resident_gib=.250001),
                dict(timeout=600), dict(blender_threads=2), dict(cycles_allocation_log=True),
                dict(physical_prestart_credit=True)):
            with self.subTest(changes=changes), self.assertRaises((safety.ResourceSafetyError, envelope.WorkEnvelopeError)):
                self.pilot(**changes)
        self.assertEqual((self.boundary.samples, self.boundary.spawned), (0, 0))
        self.assertFalse((self.root/"run").exists())

    def test_wrong_current_worker_path_or_sha_refuses_before_probe_and_output(self):
        with self.assertRaises((safety.ResourceSafetyError, envelope.WorkEnvelopeError)):
            self.pilot(worker=self.subject.HERE/"pose_fanout_probe.py")
        self.record["workEnvelope"]["allowedWorkers"][0]["sha256"] = "0"*64
        self.write_hold()
        with self.assertRaises((safety.ResourceSafetyError, envelope.WorkEnvelopeError)): self.pilot()
        self.assertEqual((self.boundary.samples, self.boundary.spawned), (0, 0))
        self.assertFalse((self.root/"run").exists())

    def test_narrowed_authority_blocks_existing_pilot_before_output_and_probe(self):
        pilot = self.pilot()
        self.record["workEnvelope"]["maxJobBytes"] = 1; self.write_hold()
        with self.assertRaises((safety.ResourceSafetyError, envelope.WorkEnvelopeError)): pilot.run_pilot()
        self.assertFalse((self.root/"run").exists())
        self.assertEqual((self.boundary.samples, self.boundary.spawned), (0, 0))

    def test_changed_authority_after_assignment_closes_owned_job_without_start(self):
        original = self.boundary.job
        def factory(budget):
            job = original(budget)
            assigned = job.assign
            def change(child):
                assigned(child)
                self.record["workEnvelope"]["maxJobBytes"] = 1; self.write_hold()
            job.assign = change
            return job
        result = self.pilot(job_factory=factory).run_pilot()
        self.assertFalse(result["startedTokenIssued"])
        self.assertTrue(self.boundary.closed)
        self.assertFalse((self.root/"run/START").exists())

    def test_exact_tiny_current_authority_reaches_only_fake_start_and_natural_close(self):
        parent, captured = dict(os.environ), {}
        def spawn(command, **options):
            captured.update(options["env"])
            return self.boundary.spawn(command, **options)
        result = self.pilot(spawn=spawn).run_pilot()
        self.assertTrue(result["startedTokenIssued"], result)
        self.assertEqual((result["state"], result["blenderThreads"]), ("EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED", 1))
        self.assertTrue(self.boundary.closed)
        self.assertEqual(result["hardJobCommitLimitBytes"], envelope.MAX_JOB_BYTES)
        self.assertEqual(captured["OMP_NUM_THREADS"], "1")
        self.assertEqual(captured["OPENBLAS_NUM_THREADS"], "1")
        self.assertEqual(result["argv"], [str(self.subject.support.BLENDER), '--background', '--factory-startup',
            '-t', '1', '--python-exit-code', '1', '--python', str(self.worker), '--',
            '--start-token', str(self.root/'run/START')])
        self.assertEqual(set(result["startToken"]), {'schema','pid','supervisorPid','jobCommitLimitBytes',
            'affinity','blenderThreads','issuedUtc'})
        self.assertEqual(dict(os.environ), parent)

    def gpu_role(self):
        self.record["workEnvelope"] = gpu_authority()
        self.worker = self.subject.HERE/"gpu_safety_probe.py"
        # The registry is a set of eligible workers, not an ordered selection.
        # Bind this positive fixture to the exact worker it actually requests.
        self.record["workEnvelope"]["allowedWorkers"] = [dict(
            path=self.worker.relative_to(self.subject.ROOT).as_posix(),
            sha256=hashlib.sha256(self.worker.read_bytes()).hexdigest())]
        self.write_hold()

    def gpu_pilot(self, **changes):
        args = dict(job_gib=4, resident_gib=1.25, timeout=45, blender_threads=2, cycles_allocation_log=True)
        args.update(changes)
        return self.pilot(**args)

    def test_cpu_authority_refuses_gpu_worker_and_two_threads_before_native(self):
        for changes in (dict(worker=self.subject.HERE/"gpu_safety_probe.py"), dict(blender_threads=2)):
            with self.subTest(changes=changes), self.assertRaises((safety.ResourceSafetyError, envelope.WorkEnvelopeError)):
                self.pilot(**changes)
        self.assertEqual((self.boundary.samples, self.boundary.spawned), (0, 0))
        self.assertFalse((self.root/"run").exists())

    def test_exact_gpu_authority_reaches_only_six_job_worker_fake_command(self):
        self.gpu_role()
        parent, captured = dict(os.environ), {}
        def spawn(command, **options):
            captured.update(options["env"])
            return self.boundary.spawn(command, **options)
        result = self.gpu_pilot(spawn=spawn).run_pilot()
        self.assertTrue(result["startedTokenIssued"], result)
        self.assertEqual(result["hardJobCommitLimitBytes"], 4*envelope.GIB)
        self.assertEqual(result["admissionResidentEstimateBytes"], 5*envelope.GIB//4)
        self.assertEqual(result["timeoutSeconds"], 45)
        command = self.boundary.commands[0]
        self.assertEqual(command[command.index("-t")+1], "2")
        self.assertEqual(command[command.index("--verbose")+1], "3")
        self.assertIn("--debug-cycles", command)
        self.assertEqual(Path(command[command.index("--python")+1]), self.worker)
        self.assertTrue(self.boundary.closed)
        self.assertEqual(captured["OMP_NUM_THREADS"], "2")
        self.assertEqual(dict(os.environ), parent)

    def test_gpu_worker_itself_uses_registry_authority_without_native_import(self):
        self.gpu_role()
        import gpu_safety_probe
        self.assertEqual(gpu_safety_probe.authorize(), self.record["workEnvelope"])

    def test_gpu_unsafe_caps_paths_roles_refuse_before_probe_output_spawn(self):
        self.gpu_role()
        for changes in (dict(job_gib=4.000001), dict(resident_gib=1.250001), dict(timeout=45.0001),
                dict(blender_threads=1), dict(cycles_allocation_log=False), dict(physical_prestart_credit=True),
                dict(worker=self.subject.HERE/"bounded_mesh_cleanup_probe.py"),
                dict(worker=self.subject.HERE/"pose_fanout_probe.py"),
                dict(worker=self.subject.HERE/"aov_split_probe.py")):
            with self.subTest(changes=changes), self.assertRaises((safety.ResourceSafetyError, envelope.WorkEnvelopeError)):
                self.gpu_pilot(**changes)
        self.assertEqual((self.boundary.samples, self.boundary.spawned), (0, 0))
        self.assertFalse((self.root/"run").exists())

    def test_released_gpu_stage_does_not_revive_unscoped_legacy_capped_jobs(self):
        self.gpu_role()
        with patch.object(self.subject.support.OwnedJob, "__init__", return_value=None) as native, \
                patch.object(self.subject.CappedJob, "_configure_limits", return_value=None):
            for budget in (envelope.GIB//2, 7*envelope.GIB//2, 4*envelope.GIB):
                with self.subTest(budget=budget), self.assertRaises(envelope.WorkEnvelopeError):
                    self.subject.CappedJob(budget)
            native.assert_not_called()

    def test_default_native_factory_requires_exact_pilot_and_renews_worker_proof(self):
        self.gpu_role()
        pilot = self.gpu_pilot(job_factory=self.subject.CappedJob)
        def configure(instance, budget, affinity):
            fake = self.boundary.job(budget)
            instance.handle, instance.usage, instance.assign, instance.close = fake.handle, fake.usage, fake.assign, fake.close
        with patch.object(self.subject.support.OwnedJob, "__init__", return_value=None) as native, \
                patch.object(self.subject.CappedJob, "_configure_limits", autospec=True, side_effect=configure) as limits:
            with self.assertRaisesRegex(ValueError, "exact current supervisor"): pilot.create_job()
            result = pilot.run_pilot()
            self.assertTrue(result["startedTokenIssued"], result)
            native.assert_called_once()
            self.assertEqual(limits.call_args.args[1:], (4*envelope.GIB, self.subject.AFFINITY))
            self.assertIsNone(pilot._job_creation_scope)
            with self.assertRaisesRegex(ValueError, "exact current supervisor"):
                self.subject.CappedJob(4*envelope.GIB, pilot=pilot)
        self.record["workEnvelope"]["allowedWorkers"][0]["sha256"] = "0"*64
        self.write_hold()
        with patch.object(self.subject.support.OwnedJob, "__init__", return_value=None) as native:
            pilot._job_creation_scope = object()  # Explicit fake run_pilot boundary; current bytes still must revalidate.
            with self.assertRaises(envelope.WorkEnvelopeError): pilot.create_job()
            self.assertIsNone(pilot._job_creation_scope)
            native.assert_not_called()

    def test_foreign_pilot_token_and_changed_stage_refuse_before_native_constructor(self):
        self.gpu_role()
        with patch.object(self.subject.support.OwnedJob, "__init__", return_value=None) as native:
            with self.assertRaisesRegex(ValueError, "exact current supervisor"):
                self.subject.CappedJob(4*envelope.GIB, pilot=Mock())
            native.assert_not_called()
        pilot = self.gpu_pilot(job_factory=self.subject.CappedJob)
        self.record["workEnvelope"] = authority()
        self.write_hold()
        with patch.object(self.subject.support.OwnedJob, "__init__", return_value=None) as native:
            pilot._job_creation_scope = object()  # Simulate the sole production construction point, not native work.
            with self.assertRaises(envelope.WorkEnvelopeError): pilot.create_job()
            native.assert_not_called()

    def actor_role(self):
        self.record["workEnvelope"] = actor_authority()
        self.worker = self.subject.HERE/"catalogue_slice_probe.py"
        self.record["workEnvelope"]["allowedWorkers"][0]["sha256"] = hashlib.sha256(self.worker.read_bytes()).hexdigest()
        self.write_hold()

    def actor_pilot(self, **changes):
        args = dict(job_gib=5.25, resident_gib=3, timeout=300, blender_threads=2, cycles_allocation_log=True)
        args.update(changes)
        return self.pilot(**args)

    def test_actor_scope_constructs_only_fixed_slice_fake_command(self):
        self.actor_role()
        result = self.actor_pilot().run_pilot()
        self.assertTrue(result["startedTokenIssued"], result)
        self.assertEqual((result["hardJobCommitLimitBytes"], result["admissionResidentEstimateBytes"],
            result["timeoutSeconds"], result["blenderThreads"]), (21*envelope.GIB//4, 3*envelope.GIB, 300, 2))
        command = self.boundary.commands[0]
        self.assertEqual(Path(command[command.index("--python")+1]), self.worker)
        self.assertEqual(command[command.index("--verbose")+1], "3")
        self.assertTrue(self.boundary.closed)

    def test_final_actor_worker_authorization_matches_registry_before_native_import(self):
        self.actor_role()
        import catalogue_slice_probe
        self.assertIsNone(catalogue_slice_probe.authorize())

    def test_actor_wrong_caps_worker_flags_refuse_before_probe_native_or_output(self):
        self.actor_role()
        for changes in (dict(job_gib=5.250001), dict(resident_gib=3.000001), dict(timeout=300.01),
                dict(blender_threads=1), dict(cycles_allocation_log=False), dict(physical_prestart_credit=True),
                dict(worker=self.subject.HERE/"gpu_safety_probe.py"), dict(worker=self.subject.HERE/"pose_mesh_probe.py"),
                dict(worker=self.subject.HERE/"catalogue_gpu_probe.py")):
            with self.subTest(changes=changes), self.assertRaises((safety.ResourceSafetyError, envelope.WorkEnvelopeError)):
                self.actor_pilot(**changes)
        self.assertEqual((self.boundary.samples, self.boundary.spawned), (0, 0))
        self.assertFalse((self.root/"run").exists())

    def test_cpu_and_tiny_gpu_records_do_not_authorize_actor_slice(self):
        for role in (None, self.gpu_role):
            if role: role()
            with self.assertRaises((safety.ResourceSafetyError, envelope.WorkEnvelopeError)):
                self.actor_pilot(worker=self.subject.HERE/"catalogue_slice_probe.py")
        self.assertEqual((self.boundary.samples, self.boundary.spawned), (0, 0))

    def test_actor_gpu_scope_does_not_revive_any_unscoped_native_job(self):
        self.actor_role()
        with patch.object(self.subject.support.OwnedJob, "__init__", return_value=None) as native, \
                patch.object(self.subject.CappedJob, "_configure_limits", return_value=None):
            for budget in (envelope.GIB//2, 4*envelope.GIB, 21*envelope.GIB//4):
                with self.subTest(budget=budget), self.assertRaises(envelope.WorkEnvelopeError): self.subject.CappedJob(budget)
            native.assert_not_called()

    def test_actor_default_native_factory_uses_same_one_use_verified_gpu_scope(self):
        self.actor_role()
        pilot = self.actor_pilot(job_factory=self.subject.CappedJob)
        def configure(instance, budget, affinity):
            fake = self.boundary.job(budget)
            instance.handle, instance.usage, instance.assign, instance.close = fake.handle, fake.usage, fake.assign, fake.close
        with patch.object(self.subject.support.OwnedJob, "__init__", return_value=None) as native, \
                patch.object(self.subject.CappedJob, "_configure_limits", autospec=True, side_effect=configure) as limits:
            with self.assertRaisesRegex(ValueError, "exact current supervisor"): pilot.create_job()
            result = pilot.run_pilot()
            self.assertTrue(result["startedTokenIssued"], result)
            native.assert_called_once()
            self.assertEqual(limits.call_args.args[1:], (21*envelope.GIB//4, self.subject.AFFINITY))
            self.assertIsNone(pilot._job_creation_scope)
            with self.assertRaisesRegex(ValueError, "exact current supervisor"):
                self.subject.CappedJob(21*envelope.GIB//4, pilot=pilot)

    def test_actor_authority_switch_after_assignment_cancels_without_start(self):
        self.actor_role()
        original = self.boundary.job
        def factory(budget):
            job = original(budget)
            assigned = job.assign
            def change(child):
                assigned(child)
                self.gpu_role()
            job.assign = change
            return job
        result = self.actor_pilot(job_factory=factory).run_pilot()
        self.assertFalse(result["startedTokenIssued"])
        self.assertTrue(self.boundary.closed)
        self.assertFalse((self.root/"run/START").exists())


    def composition_role(self):
        self.record["workEnvelope"] = composition_authority()
        self.worker = self.subject.HERE/"composition_quality_probe.py"
        self.record["workEnvelope"]["allowedWorkers"][0]["sha256"] = hashlib.sha256(self.worker.read_bytes()).hexdigest()
        self.write_hold()

    def composition_pilot(self, **changes):
        args = dict(job_gib=.5, resident_gib=.5, timeout=75, blender_threads=1, cycles_allocation_log=False)
        args.update(changes)
        return self.pilot(**args)

    def test_composition_python_bridge_has_fixed_isolated_command_and_explicit_start_runtime(self):
        self.composition_role()
        parent, captured = dict(os.environ), {}
        def spawn(command, **options):
            captured.update(options['env'])
            return self.boundary.spawn(command, **options)
        result = self.composition_pilot(worker_args=['--out', 'fixed-output', '--source-ref', 'a'*40], spawn=spawn).run_pilot()
        self.assertTrue(result['startedTokenIssued'], result)
        self.assertEqual(result['argv'], [self.subject.sys.executable, '-I', '-B', str(self.worker),
            '--out', 'fixed-output', '--source-ref', 'a'*40, '--start-token', str(self.root/'run/START')])
        self.assertEqual(result['workerRuntime'], 'python')
        self.assertEqual(result['startToken']['workerRuntime'], 'python')
        self.assertEqual(set(result['startToken']), {'schema','pid','supervisorPid','jobCommitLimitBytes',
            'affinity','blenderThreads','issuedUtc','workerRuntime'})
        self.assertEqual((result['hardJobCommitLimitBytes'], result['admissionResidentEstimateBytes'],
            result['timeoutSeconds']), (envelope.GIB//2, envelope.GIB//2, 75))
        self.assertEqual(result['cyclesAllocationLog']['blenderArguments'], [])
        self.assertEqual(captured['OMP_NUM_THREADS'], '1')
        self.assertTrue(self.boundary.closed)
        self.assertEqual(dict(os.environ), parent)

    def test_composition_runtime_is_not_a_caller_or_cli_choice(self):
        self.composition_role()
        with self.assertRaises(TypeError): self.composition_pilot(worker_runtime='blender')
        for option in ('--worker-runtime', '--runtime=blender', '--executable=foreign.exe'):
            with self.subTest(option=option), self.assertRaises(ValueError): self.composition_pilot(worker_args=[option])
        pilot = self.composition_pilot()
        pilot.worker_runtime = 'blender'
        with self.assertRaisesRegex(ValueError, 'runtime changed'): pilot.run_pilot()
        self.assertEqual((self.boundary.samples, self.boundary.spawned), (0, 0))
        self.assertFalse((self.root/'run').exists())

    def test_composition_wrong_caps_and_roles_refuse_before_probe_or_output(self):
        self.composition_role()
        for changes in (dict(job_gib=.500001), dict(resident_gib=.500001), dict(timeout=75.01),
                dict(blender_threads=2), dict(cycles_allocation_log=True), dict(physical_prestart_credit=True),
                dict(worker=self.subject.HERE/'pose_mesh_probe.py'), dict(worker=self.subject.HERE/'gpu_safety_probe.py')):
            with self.subTest(changes=changes), self.assertRaises((safety.ResourceSafetyError, envelope.WorkEnvelopeError)):
                self.composition_pilot(**changes)
        self.assertEqual((self.boundary.samples, self.boundary.spawned), (0, 0))
        self.assertFalse((self.root/'run').exists())

    def test_old_stages_do_not_authorize_python_worker_even_at_fitting_caps(self):
        for role in (None, self.gpu_role, self.actor_role):
            if role: role()
            with self.assertRaises((safety.ResourceSafetyError, envelope.WorkEnvelopeError)):
                self.composition_pilot(worker=self.subject.HERE/'composition_quality_probe.py')
        self.assertEqual((self.boundary.samples, self.boundary.spawned), (0, 0))

    def test_python_quality_stage_rejects_unscoped_native_jobs_before_native_base(self):
        self.composition_role()
        with patch.object(self.subject.support.OwnedJob, '__init__', return_value=None) as native:
            for budget in (1, envelope.GIB//4, envelope.GIB//2):
                with self.subTest(budget=budget), self.assertRaises(envelope.WorkEnvelopeError): self.subject.CappedJob(budget)
            native.assert_not_called()

    def test_python_default_native_factory_requires_exact_one_use_scope_and_fresh_authority(self):
        self.composition_role()
        pilot = self.composition_pilot(job_factory=self.subject.CappedJob)
        def configure(instance, budget, affinity):
            fake = self.boundary.job(budget)
            instance.handle, instance.usage, instance.assign, instance.close = fake.handle, fake.usage, fake.assign, fake.close
        with patch.object(self.subject.support.OwnedJob, '__init__', return_value=None) as native, \
                patch.object(self.subject.CappedJob, '_configure_limits', autospec=True, side_effect=configure):
            with self.assertRaisesRegex(ValueError, 'exact current supervisor'): pilot.create_job()
            result = pilot.run_pilot()
            self.assertTrue(result['startedTokenIssued'], result)
            native.assert_called_once()
            self.assertIsNone(pilot._job_creation_scope)
            with self.assertRaisesRegex(ValueError, 'exact current supervisor'): pilot.create_job()
        self.record['workEnvelope']['allowedWorkers'][0]['sha256'] = '0'*64; self.write_hold()
        with patch.object(self.subject.support.OwnedJob, '__init__', return_value=None) as native:
            pilot._job_creation_scope = object()
            with self.assertRaises(envelope.WorkEnvelopeError): pilot.create_job()
            self.assertIsNone(pilot._job_creation_scope)
            native.assert_not_called()

    def test_python_authority_switch_after_assignment_closes_without_start(self):
        self.composition_role()
        original = self.boundary.job
        def factory(budget):
            job = original(budget); assigned = job.assign
            def change(child):
                assigned(child)
                self.record['workEnvelope'] = authority(); self.write_hold()
            job.assign = change
            return job
        result = self.composition_pilot(job_factory=factory).run_pilot()
        self.assertFalse(result['startedTokenIssued'])
        self.assertTrue(self.boundary.closed)
        self.assertFalse((self.root/'run/START').exists())


if __name__ == "__main__": unittest.main()
