"""Actual production hook controls with fake process/Job/OS boundaries only."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import resource_safety as safety
import test_supervise as flow
import work_envelope as envelope
from test_work_envelope import authority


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
        result = self.pilot().run_pilot()
        self.assertTrue(result["startedTokenIssued"], result)
        self.assertEqual((result["state"], result["blenderThreads"]), ("EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED", 1))
        self.assertTrue(self.boundary.closed)
        self.assertEqual(result["hardJobCommitLimitBytes"], envelope.MAX_JOB_BYTES)


if __name__ == "__main__": unittest.main()
