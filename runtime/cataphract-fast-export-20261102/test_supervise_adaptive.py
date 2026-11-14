"""Real adaptive supervisor/parser; fake host, child and Job boundaries only.

No worker, native Job, process, telemetry query or memory pressure is launched.
Every authority document belongs to a disposable synthetic repository root.
"""
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

import pressure_gate
from test_supervise import Boundary, subject


HERE = Path(__file__).resolve().parent
MIB, GIB = 2**20, 2**30
WORKER = "runtime/cataphract-fast-export-20261102/adaptive_control_probe.py"


class AdaptiveBoundary(Boundary):
    """Fresh synthetic observations include the assigned preSTART child."""
    def __init__(self, root):
        super().__init__(root)
        self.available = 17*GIB
        self.runtime_available = self.runtime_commit = None
        self.runtime_stale = False
        self.current_ws, self.job_peak = 16*MIB, 16*MIB
        self.current_private = 16*MIB
        self.private_sample_hook = None
        self.private_reads = 0
        self.counter_reads = []
        self.runtime_hook = None
        self.ack_mode, self.ack_edit = "valid", None
        self.request_seen = None
        self.close_error = False
        self.supervised = None

    def snapshot(self):
        # The real policy deliberately rejects reused host/owned timestamps.
        self.now += .01
        value = super().snapshot()
        value["availablePhysical"] = self.available
        if (self.root/"run/START").exists():
            if self.runtime_available is not None:
                value["availablePhysical"] = self.runtime_available
            if self.runtime_commit is not None:
                value["processAvailableCommit"] = self.runtime_commit
                value["systemAvailableCommit"] = self.runtime_commit
                value["systemCommitTotal"] = value["systemCommitLimit"]-self.runtime_commit
            if self.runtime_stale:
                value["monotonicSeconds"] = self.now-2.
        return value

    def counters(self, child):
        assert child is self.child and "assigned" in self.events
        started = (self.root/"run/START").exists()
        self.counter_reads.append(dict(started=started, seconds=self.now, ws=self.current_ws))
        if started and self.runtime_hook is not None:
            operation, self.runtime_hook = self.runtime_hook, None
            operation()
        # Deliberately distinct values: parent private/peak WS must not replace
        # fresh own WS or the separate current Job-member private estimate.
        return dict(ws=self.current_ws, peak_ws=48*MIB, private=32*MIB, peak_commit=40*MIB)

    def job(self, budget):
        result = super().job(budget)
        usage, close = result.usage, result.close
        def bounded_usage():
            return dict(usage(), peakJobCommitBytes=self.job_peak,
                priorityClass=subject.subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        def owned_close():
            close()
            if self.close_error:
                raise RuntimeError("injected owned Job close failure")
        result.usage, result.close = bounded_usage, owned_close
        return result

    def acknowledge(self):
        token = self.root/"run/START"
        gate = pressure_gate.PressureGate.from_start(token, allowed_root=self.root,
            pid=self.child.pid, parent_pid=os.getpid())
        try:
            gate.poll("after_owned_chunk")
        except pressure_gate.CooperativeMemoryYield:
            pass
        else:
            raise AssertionError("A published pressure request must latch a real gate yield")
        value = gate.acknowledge_cleanup(dict(complete=True, remaining_owned_resources=0, errors=[]))
        if self.ack_edit is not None:
            self.ack_edit(value)
            (self.root/"run/MEMORY_QUIESCED.json").write_text(json.dumps(value), encoding="utf8")

    def sleep(self, seconds):
        assert 0 <= seconds <= .1
        self.now += max(seconds, .001)
        request = self.root/"run/MEMORY_PRESSURE.json"
        if request.exists():
            if self.request_seen is None:
                self.request_seen = json.loads(request.read_text())
                if self.ack_mode == "valid":
                    self.acknowledge()
                    self.child.code = 0
                elif self.ack_mode == "exit_without_ack":
                    self.child.code = 0
            # A stalled worker neither ACKs nor exits; the parent grace is finite.
        elif self.normal:
            self.child.code = 0


class AdaptiveSupervisorTests(unittest.TestCase):
    def setUp(self):
        subject.WORK.mkdir(parents=True, exist_ok=True)
        temporary = tempfile.TemporaryDirectory(prefix="supervisor-adaptive-test-", dir=subject.WORK)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.fast = self.root/"runtime/cataphract-fast-export-20261102"
        self.fast.mkdir(parents=True)
        self.work = self.root
        self.worker = self.root/WORKER
        self.worker.write_text("# Explicit source-fake worker; never executed.\n", encoding="utf8")
        self.hold_path = self.root/"OWNED_HOLD.json"
        self.hold = dict(schema="cat-export-resource-safety-hold/1", active=False,
            workEnvelope=dict(schema="cat-adaptive-cpu-work-envelope/1", stage="adaptive-cpu-control",
                maxJobBytes=128*MIB, maxResidentBytes=64*MIB, maxTimeoutSeconds=30.,
                blenderThreads=1, allowedWorkers=[dict(path=WORKER,
                    sha256=hashlib.sha256(self.worker.read_bytes()).hexdigest())]),
            adaptiveMemory=dict(enabled=True,
                policySha256=hashlib.sha256((HERE/"adaptive_memory.py").read_bytes()).hexdigest(),
                pressureGateSha256=hashlib.sha256((HERE/"pressure_gate.py").read_bytes()).hexdigest()))
        self.save_hold()
        stack = ExitStack(); self.addCleanup(stack.close)
        for owner, name, value in ((subject, "ROOT", self.root), (subject, "HERE", self.fast),
                (subject, "WORK", self.work), (subject.resource_safety, "HOLD_PATH", self.hold_path),
                (subject, "ADAPTIVE_POLICY_PATH", HERE/"adaptive_memory.py"),
                (subject, "PRESSURE_GATE_PATH", HERE/"pressure_gate.py"),
                (subject, "JOB_PRIVATE_PATH", HERE/"job_private_commit.py")):
            stack.enter_context(patch.object(owner, name, value))
        # The fake run is below the real parser's synthetic owned WORK root.
        self.boundary = AdaptiveBoundary(self.root)

    def save_hold(self):
        self.hold_path.write_text(json.dumps(self.hold), encoding="utf8")

    def supervisor(self, **changes):
        args = dict(job_gib=1/8, resident_gib=1/16, timeout=30., blender_threads=1,
            adaptive_memory=True, probe=self.boundary, windows=self.boundary,
            job_factory=self.boundary.job, spawn=self.boundary.spawn,
            clock=lambda: self.boundary.now, sleep=self.boundary.sleep,
            pin=lambda path: dict(path=str(path)))
        # The pin boundary is synthetic; production Git/source pinning is not
        # bypassed by a fake authority or by invoking an actual subprocess.
        args.update(changes)
        result = subject.PilotSupervisor(self.root/"run", self.worker, **args)
        self.boundary.supervised = result
        if result.adaptive_memory:
            boundary = self.boundary
            class CurrentReader:
                """Explicit fake OS census; the real sampler has separate controls."""
                def __init__(self, job, pid, **unused): self.job, self.pid = job, pid
                def sample(self):
                    boundary.private_reads += 1
                    if boundary.private_sample_hook is not None:
                        boundary.private_sample_hook()
                    value = boundary.current_private
                    return dict(schema="cat-job-private-commit-sum/1", accounting="job-member-current-private-sum",
                        job_handle=self.job, private_commit_bytes=value,
                        members=[dict(pid=self.pid, creation_filetime=1, private_commit_bytes=value)],
                        before_pids=[self.pid], after_pids=[self.pid],
                        observed_monotonic_seconds=boundary.now, query_seconds=.001,
                        atomic_kernel_job_charge=False)
            reader = patch.object(result._job_private_module, "JobPrivateCommitSampler", CurrentReader)
            reader.start(); self.addCleanup(reader.stop)
        return result

    def run_case(self, **changes):
        return self.supervisor(**changes).run_pilot()

    def assert_before_probe(self):
        self.assertEqual((self.boundary.samples, self.boundary.spawned), (0, 0))
        self.assertFalse((self.root/"run").exists())
        self.assertEqual(self.boundary.events, [])

    def assert_retired(self, record):
        self.assertTrue(self.boundary.closed)
        self.assertTrue(record["ownedJobCloseCompleted"])
        self.assertEqual(record["cleanupErrors"], [])

    def test_real_stage_parser_enforces_exact_caps_and_worker_before_probe(self):
        cases = (dict(job_gib=1/8+1/GIB), dict(resident_gib=1/16+1/GIB),
            dict(timeout=30.01), dict(blender_threads=2), dict(cycles_allocation_log=True),
            dict(physical_prestart_credit=True), dict(bank_capability=object()))
        for change in cases:
            with self.subTest(change=change), self.assertRaises((ValueError, RuntimeError)):
                self.supervisor(**change)
            self.assert_before_probe()
        self.worker.write_text("# Changed after exact authority.\n", encoding="utf8")
        with self.assertRaises((ValueError, RuntimeError)):
            self.supervisor()
        self.assert_before_probe()

    def test_adaptive_mode_requires_strict_boolean_and_exact_enabled_hash_authority(self):
        original = deepcopy(self.hold)
        for invalid in (None, 0, 1, "true"):
            with self.subTest(flag=invalid), self.assertRaises((ValueError, RuntimeError)):
                self.supervisor(adaptive_memory=invalid)
            self.assert_before_probe()
        for field, value in (("enabled", False), ("enabled", 1), ("policySha256", "0"*64),
                ("pressureGateSha256", "0"*64), ("extra", True)):
            self.hold = deepcopy(original); self.hold["adaptiveMemory"][field] = value; self.save_hold()
            with self.subTest(field=field, value=value), self.assertRaises((ValueError, RuntimeError)):
                self.supervisor()
            self.assert_before_probe()
        self.hold = deepcopy(original); del self.hold["adaptiveMemory"]; self.save_hold()
        with self.assertRaises((ValueError, RuntimeError)):
            self.supervisor()
        self.assert_before_probe()

    def test_active_or_mismatched_stage_never_reaches_probe_or_spawn(self):
        original = deepcopy(self.hold)
        for change in ("active", "schema", "worker"):
            self.hold = deepcopy(original)
            if change == "active": self.hold["active"] = True
            if change == "schema": self.hold["workEnvelope"]["schema"] = "cat-tiny-cpu-work-envelope/1"
            if change == "worker": self.hold["workEnvelope"]["allowedWorkers"][0]["path"] = WORKER.replace("adaptive_control", "pose_mesh")
            self.save_hold()
            with self.subTest(change=change), self.assertRaises((ValueError, RuntimeError)):
                self.supervisor()
            self.assert_before_probe()

    def test_worker_and_authority_cannot_both_change_after_constructor(self):
        pilot = self.supervisor()
        self.worker.write_text("# Different source-fake worker for a later session.\n", encoding="utf8")
        self.hold["workEnvelope"]["allowedWorkers"][0]["sha256"] = hashlib.sha256(self.worker.read_bytes()).hexdigest()
        self.save_hold()
        with self.assertRaisesRegex(ValueError, "identities cannot change"):
            pilot.run_pilot()
        self.assert_before_probe()

    def test_helper_and_authority_cannot_both_change_while_old_policy_is_loaded(self):
        original = deepcopy(self.hold)
        for name, global_name, field in (("adaptive_memory.py", "ADAPTIVE_POLICY_PATH", "policySha256"),
                ("pressure_gate.py", "PRESSURE_GATE_PATH", "pressureGateSha256")):
            self.hold = deepcopy(original); self.save_hold()
            owned = self.fast/name
            raw = (HERE/name).read_bytes(); owned.write_bytes(raw)
            with self.subTest(helper=name), patch.object(subject, global_name, owned):
                pilot = self.supervisor()
                owned.write_bytes(raw+b"\n# A new helper identity requires a new session.\n")
                self.hold["adaptiveMemory"][field] = hashlib.sha256(owned.read_bytes()).hexdigest()
                self.save_hold()
                with self.assertRaisesRegex(ValueError, "identities cannot change"):
                    pilot.run_pilot()
                self.assert_before_probe()

    def test_start_is_exact_session_bound_python_and_follows_assignment(self):
        before = dict(os.environ)
        record = self.run_case()
        self.assertEqual(record["state"], "EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED")
        token = json.loads((self.root/"run/START").read_text())
        self.assertEqual(token, record["startToken"])
        adaptive = token["adaptiveMemory"]
        self.assertEqual(set(adaptive), {"schema", "session"})
        self.assertEqual(adaptive["schema"], "cat-adaptive-start/1")
        self.assertIsNotNone(re.fullmatch("[0-9a-f]{32}", adaptive["session"]))
        self.assertEqual((token["jobCommitLimitBytes"], token["blenderThreads"], token["workerRuntime"]),
            (128*MIB, 1, "python"))
        self.assertEqual(self.boundary.commands[0][1:3], ["-I", "-B"])
        self.assertNotIn("--background", self.boundary.commands[0])
        self.assertTrue(all(row["started"] for row in self.boundary.counter_reads))
        self.assertTrue(any(row["started"] for row in self.boundary.counter_reads))
        self.assertEqual(self.boundary.events[:3], ["configured", "assigned", "affinity"])
        self.assertEqual(record["finalJob"]["peakJobCommitBytes"], 16*MIB)
        self.assertFalse((self.root/"run/MEMORY_PRESSURE.json").exists())
        self.assert_retired(record)
        self.assertEqual(dict(os.environ), before)

    def test_adaptive_admission_uses_bounded_growth_instead_of_static_eight_gib_floor(self):
        self.boundary.available = 5*GIB
        record = self.run_case()
        self.assertTrue(record["startedTokenIssued"])
        self.assertEqual(record["state"], "EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED")
        self.assert_retired(record)

    def test_bootstrap_charges_current_private_plus_full_declared_growth_before_start(self):
        self.boundary.job_peak = self.boundary.current_private = 80*MIB
        record = self.run_case()
        self.assertEqual(record["state"], "STOPPED_BY_GUARD")
        self.assertIn("adaptive-admission-deferred", record["reason"])
        self.assertEqual(self.boundary.spawned, 1)
        self.assertFalse(record["startedTokenIssued"])
        self.assertEqual(record["adaptiveMemory"]["lastObservation"]["observed_job_commit_bytes"], 80*MIB)
        self.assertEqual(record["finalJob"]["peakJobCommitBytes"], 80*MIB)
        self.assert_retired(record)

    def test_runtime_uses_current_ws_target_and_zero_additional_commit_growth(self):
        self.boundary.current_ws = 64*MIB
        self.boundary.private_sample_hook = lambda: setattr(self.boundary, "current_private",
            96*MIB if (self.root/"run/START").exists() else 16*MIB)
        self.boundary.runtime_available = 4*GIB
        self.boundary.runtime_hook = lambda: (setattr(self.boundary, "job_peak", 96*MIB),
            setattr(self.boundary, "current_private", 96*MIB))
        record = self.run_case()
        self.assertEqual(record["state"], "EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED")
        self.assertFalse((self.root/"run/MEMORY_PRESSURE.json").exists())
        self.assertEqual(record["finalJob"]["peakJobCommitBytes"], 96*MIB)
        decision = record["adaptiveMemory"]["lastDecision"]
        self.assertEqual(decision["physical_growth_bytes"], 0)
        self.assertEqual(decision["projected_available_physical_bytes"], 4*GIB)
        self.assertEqual(decision["projected_job_commit_bytes"], 96*MIB)
        self.assert_retired(record)

    def test_default_off_keeps_static_reserve(self):
        self.boundary.available = 5*GIB
        record = self.run_case(adaptive_memory=False)
        self.assertEqual(record["state"], "STOPPED_BY_GUARD")
        self.assertFalse(record["startedTokenIssued"])
        self.assertEqual(self.boundary.spawned, 0)
        self.assertFalse((self.root/"run/MEMORY_PRESSURE.json").exists())

    def test_default_off_normal_exit_omits_adaptive_session_and_pressure_files(self):
        record = self.run_case(adaptive_memory=False)
        self.assertNotIn("preStartAfterCapabilityHostSample", record)
        self.assertEqual(record["state"], "EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED")
        self.assertNotIn("adaptiveMemory", record["startToken"])
        self.assertEqual(self.boundary.counter_reads, [dict(started=True,
            seconds=self.boundary.counter_reads[0]["seconds"], ws=16*MIB)])
        self.assertFalse((self.root/"run/MEMORY_PRESSURE.json").exists())
        self.assert_retired(record)

    def test_soft_pressure_requires_matching_gate_ack_and_clean_zero_exit(self):
        self.boundary.runtime_available = 3*GIB
        record = self.run_case()
        self.assertEqual(record["state"], "YIELDED_FOR_MEMORY")
        self.assertEqual(record["exitCode"], 0)
        request = self.boundary.request_seen
        self.assertEqual(set(request), {"schema", "session", "sequence", "reason"})
        self.assertEqual(request["schema"], "cat-memory-pressure-request/1")
        self.assertEqual(request["session"], record["startToken"]["adaptiveMemory"]["session"])
        self.assertIs(type(request["sequence"]), int)
        self.assertGreaterEqual(request["sequence"], 1)
        ack = json.loads((self.root/"run/MEMORY_QUIESCED.json").read_text())
        self.assertEqual(set(ack), {"schema", "status", "session", "sequence", "pid", "boundary",
            "cleanup_report", "checkpoint", "proof_sha256", "parent_must_verify_exit"})
        self.assertEqual((ack["session"], ack["sequence"], ack["pid"]),
            (request["session"], request["sequence"], self.boundary.child.pid))
        self.assert_retired(record)

    def test_public_pause_event_only_requests_yield_and_cannot_credit_memory(self):
        self.boundary.runtime_hook = lambda: self.boundary.supervised.request_cooperative_pause("host workload requested pause")
        record = self.run_case()
        self.assertEqual(record["state"], "YIELDED_FOR_MEMORY")
        self.assertEqual(self.boundary.request_seen["reason"], "host workload requested pause")
        self.assertEqual(record["finalJob"]["peakJobCommitBytes"], self.boundary.job_peak)
        self.assert_retired(record)

    def test_zero_exit_without_ack_is_not_successful_memory_yield(self):
        self.boundary.runtime_available = 3*GIB
        self.boundary.ack_mode = "exit_without_ack"
        record = self.run_case()
        self.assertNotEqual(record["state"], "YIELDED_FOR_MEMORY")
        self.assertNotEqual(record["state"], "EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED")
        self.assertEqual(record["exitCode"], 0)
        self.assert_retired(record)

    def test_missing_ack_worker_is_retired_after_three_second_grace(self):
        self.boundary.runtime_available = 3*GIB
        self.boundary.ack_mode = "stall"
        record = self.run_case()
        self.assertNotEqual(record["state"], "YIELDED_FOR_MEMORY")
        self.assertGreaterEqual(record["seconds"], 3.)
        self.assertLess(record["seconds"], 4.)
        self.assertTrue(self.boundary.request_seen)
        self.assert_retired(record)

    def test_foreign_ack_cannot_promote_clean_exit_to_yield(self):
        self.boundary.runtime_available = 3*GIB
        self.boundary.ack_edit = lambda value: value.update(session="f"*32)
        record = self.run_case()
        self.assertNotEqual(record["state"], "YIELDED_FOR_MEMORY")
        self.assertNotEqual(record["state"], "EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED")
        self.assert_retired(record)

    def test_ack_proof_hash_is_not_substituted_for_owner_cleanup(self):
        self.boundary.runtime_available = 3*GIB
        def dirty(value):
            value["cleanup_report"]["remaining_owned_resources"] = 1
            encoded = json.dumps(dict(cleanup_report=value["cleanup_report"], checkpoint=value["checkpoint"]),
                allow_nan=False, separators=(",", ":")).encode()
            value["proof_sha256"] = hashlib.sha256(encoded).hexdigest()
        self.boundary.ack_edit = dirty
        record = self.run_case()
        self.assertNotEqual(record["state"], "YIELDED_FOR_MEMORY")
        self.assertNotEqual(record["state"], "EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED")
        self.assert_retired(record)

    def test_job_close_failure_prevents_yield_even_with_valid_worker_ack(self):
        self.boundary.runtime_available = 3*GIB
        self.boundary.close_error = True
        record = self.run_case()
        self.assertNotEqual(record["state"], "YIELDED_FOR_MEMORY")
        self.assertEqual(record["state"], "FAILED")
        self.assertTrue(record["cleanupErrors"])

    def test_valid_ack_followed_by_stop_cannot_promote_to_yield(self):
        self.boundary.runtime_available = 3*GIB
        self.boundary.ack_edit = lambda value: (self.root/"run/STOP").write_text("stop after ACK", encoding="utf8")
        record = self.run_case()
        self.assertEqual(record["state"], "STOPPED_BY_GUARD")
        self.assertEqual(record["reason"], "owned-stop")
        self.assertIs(record["adaptiveYielded"], False)
        self.assertEqual(json.loads((self.root/"run/MEMORY_QUIESCED.json").read_text())["status"], "CLEANED_UP")
        self.assert_retired(record)

    def test_deadline_after_valid_ack_still_overrides_clean_exit(self):
        self.boundary.runtime_available = 3*GIB
        def expire(value):
            self.boundary.now = self.boundary.supervised.deadline
        self.boundary.ack_edit = expire
        record = self.run_case()
        self.assertEqual(record["state"], "STOPPED_BY_GUARD")
        self.assertEqual(record["reason"], "pilot-timeout")
        self.assertIs(record["adaptiveYielded"], False)
        self.assert_retired(record)

    def test_stop_arriving_during_final_ack_validation_is_checked_again(self):
        self.boundary.runtime_available = 3*GIB
        pilot = self.supervisor()
        read = pilot._pressure_protocol._read
        def late_stop(path):
            value = read(path)
            if Path(path).name == "MEMORY_QUIESCED.json":
                self.assertTrue(self.boundary.closed)
                (self.root/"run/STOP").write_text("stop during final ACK validation", encoding="utf8")
            return value
        with patch.object(pilot._pressure_protocol, "_read", late_stop):
            record = pilot.run_pilot()
        self.assertEqual(record["state"], "STOPPED_BY_GUARD")
        self.assertEqual(record["reason"], "owned-stop")
        self.assertIs(record["adaptiveYielded"], False)
        self.assert_retired(record)

    def test_critical_pressure_is_fatal_even_with_external_pause_event(self):
        self.boundary.runtime_available = GIB
        self.boundary.runtime_hook = lambda: self.boundary.supervised.request_cooperative_pause("soft event cannot override critical")
        record = self.run_case()
        self.assertNotEqual(record["state"], "YIELDED_FOR_MEMORY")
        self.assertNotEqual(record["state"], "EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED")
        self.assertFalse((self.root/"run/MEMORY_QUIESCED.json").exists())
        self.assert_retired(record)

    def test_policy_current_read_retains_trigger_even_when_final_job_peak_is_older(self):
        job = self.boundary.job
        runtime_reads = []
        def different_policy_read(budget):
            result = job(budget); usage = result.usage
            def measured():
                value = usage()
                if (self.root/"run/START").exists():
                    runtime_reads.append(True)
                    if len(runtime_reads) == 2:
                        value["peakJobCommitBytes"] = budget+4096
                        self.boundary.current_private = budget+4096
                return value
            result.usage = measured
            return result
        record = self.run_case(job_factory=different_policy_read)
        self.assertEqual(record["state"], "STOPPED_BY_GUARD")
        self.assertEqual(record["reason"], "adaptive-critical: critical-pressure-or-job-cap")
        self.assertEqual(len(runtime_reads), 2)  # Main telemetry then existing policy read; no extra query.
        self.assertLess(record["finalJob"]["peakJobCommitBytes"], record["hardJobCommitLimitBytes"])
        adaptive = record["adaptiveMemory"]
        self.assertEqual(adaptive["lastJobUsage"]["peakJobCommitBytes"], record["hardJobCommitLimitBytes"]+4096)
        observation = adaptive["lastObservation"]
        self.assertEqual(observation["observed_job_commit_bytes"], adaptive["lastJobUsage"]["peakJobCommitBytes"])
        self.assertEqual(observation["commit_accounting"], "job-member-current-private-sum")
        self.assertEqual(observation["own_working_set_bytes"], self.boundary.current_ws)
        self.assertEqual(observation["available_physical_bytes"], self.boundary.available)
        self.assertEqual(adaptive["lastDecision"]["mode"], "CRITICAL")
        self.assertEqual(adaptive["lastDecision"]["projected_job_commit_bytes"], 0)
        self.assert_retired(record)

    def test_stale_runtime_telemetry_is_fatal_and_never_becomes_soft_yield(self):
        self.boundary.runtime_stale = True
        record = self.run_case()
        self.assertNotEqual(record["state"], "YIELDED_FOR_MEMORY")
        self.assertNotEqual(record["state"], "EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED")
        self.assertFalse((self.root/"run/MEMORY_QUIESCED.json").exists())
        self.assert_retired(record)

    def test_reused_fresh_runtime_sample_is_fatal_without_retrying_into_admission(self):
        self.boundary.normal = False
        snapshot, sleep = self.boundary.snapshot, self.boundary.sleep
        runtime_samples = []
        in_decision = [False]
        original_reason = subject.PilotSupervisor._adaptive_reason
        def decision(owner, *args, **kwargs):
            in_decision[0] = True
            try: return original_reason(owner, *args, **kwargs)
            finally: in_decision[0] = False
        def replay_once():
            value = snapshot()
            if (self.root/"run/START").exists() and in_decision[0]:
                if len(runtime_samples) == 1:
                    value["monotonicSeconds"] = runtime_samples[0]["monotonicSeconds"]
                runtime_samples.append(dict(value))
            return value
        def finish_if_replay_was_hidden(seconds):
            sleep(seconds)
            if len(runtime_samples) >= 2:
                self.boundary.child.code = 0
        with patch.object(self.boundary, "snapshot", replay_once), \
                patch.object(subject.PilotSupervisor, "_adaptive_reason", decision), \
                patch.object(self.boundary, "sleep", finish_if_replay_was_hidden):
            record = self.run_case()
        self.assertEqual(record["state"], "STOPPED_BY_GUARD")
        self.assertEqual(record["reason"], "adaptive-critical: reused-or-regressed-telemetry")
        self.assertEqual(len(runtime_samples), 2)
        age = self.boundary.now-runtime_samples[-1]["monotonicSeconds"]
        self.assertGreater(age, 0.)
        self.assertLess(age, 1.)
        self.assertEqual(record["adaptiveMemory"]["lastDecision"]["mode"], "CRITICAL")
        self.assertFalse((self.root/"run/MEMORY_PRESSURE.json").exists())
        self.assert_retired(record)

    def test_owned_stop_during_runtime_remains_fatal(self):
        self.boundary.runtime_hook = lambda: (self.root/"run/STOP").write_text("stop", encoding="utf8")
        record = self.run_case()
        self.assertEqual(record["reason"], "owned-stop")
        self.assertEqual(record["state"], "STOPPED_BY_GUARD")
        self.assertFalse((self.root/"run/MEMORY_QUIESCED.json").exists())
        self.assert_retired(record)


class ProductionAdaptiveSupervisorTests(unittest.TestCase):
    """Real role parser and supervisor, explicit fake bank-admission boundary."""
    save_hold = AdaptiveSupervisorTests.save_hold
    assert_before_probe = AdaptiveSupervisorTests.assert_before_probe
    assert_retired = AdaptiveSupervisorTests.assert_retired
    run_case = AdaptiveSupervisorTests.run_case

    def setUp(self):
        AdaptiveSupervisorTests.setUp(self)
        from action_pilot import FiniteBankCapability
        self.worker = self.fast/"action_export.py"
        self.worker.write_text("# Explicit finite-bank worker boundary; never executed.\n", encoding="utf8")
        self.cap = object.__new__(FiniteBankCapability)
        self.cap.cooperative_memory, self.cap.maximum, self.cap.closed_checkpoint_proof = True, 1, None
        self.cap.args = ("--cooperative-memory", "--max-phases", "1")
        self.cap.run = self.root/"run"
        self.bank_admission_calls = []
        owner = self
        def validate(cap, run, worker, args, budget, timeout):
            # This named boundary stands for expensive bank/source proof only.
            # Exact capability type, canonical args and real stage parsing remain.
            owner.assertIs(cap, owner.cap)
            owner.assertEqual((run, worker, tuple(args), budget, timeout),
                (owner.cap.run, owner.worker, owner.cap.args, 6*GIB, 300.))
            owner.assertFalse((owner.root/"run/START").exists(), "Pristine bank proof cannot run after worker writes")
            owner.bank_admission_calls.append(True)
            return dict(sha256="a"*64)
        replacement = patch.object(FiniteBankCapability, "validate", validate)
        replacement.start(); self.addCleanup(replacement.stop)
        self.hold["workEnvelope"] = dict(schema="cat-adaptive-export-phase-work-envelope/1",
            stage="adaptive-export-phase", maxJobBytes=6*GIB, maxResidentBytes=3*GIB,
            maxTimeoutSeconds=300., blenderThreads=2, cyclesAllocationLog=True,
            allowedWorkers=[dict(path="runtime/cataphract-fast-export-20261102/action_export.py",
                sha256=hashlib.sha256(self.worker.read_bytes()).hexdigest())])
        self.save_hold()

    def supervisor(self, **changes):
        options = dict(job_gib=6., resident_gib=3., timeout=300., blender_threads=2,
            cycles_allocation_log=True, bank_capability=self.cap, worker_args=self.cap.args)
        options.update(changes)
        return AdaptiveSupervisorTests.supervisor(self, **options)

    def delayed_final_capability(self, operation=lambda: None):
        from action_pilot import FiniteBankCapability
        validate = FiniteBankCapability.validate
        def delayed(cap, *args, **kwargs):
            result = validate(cap, *args, **kwargs)
            if len(self.bank_admission_calls) == 4:
                self.boundary.now += 1.2  # Expensive metadata proof, within2s progress lease.
                operation()
            return result
        return patch.object(FiniteBankCapability, "validate", delayed)

    def test_fresh_adaptive_sample_after_slow_capability_allows_start(self):
        with self.delayed_final_capability(): record = self.run_case()
        self.assertEqual(record["state"], "EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED")
        self.assertIs(record["startedTokenIssued"], True)
        old = record["preStartAdmission"]["hostSample"]
        fresh = record["preStartAfterCapabilityHostSample"]
        self.assertGreater(fresh["monotonicSeconds"]-old["monotonicSeconds"], 1.)
        self.assertEqual((record["maximumTelemetryAgeSeconds"], record["maximumTelemetryQuerySeconds"],
            record["maximumProgressGapSeconds"]), (1., .5, 2.))
        self.assertEqual(record["preStartAdmission"]["physicalCreditBytes"], 0)
        self.assert_retired(record)

    def test_fresh_low_memory_after_capability_refuses_start(self):
        with self.delayed_final_capability(lambda: setattr(self.boundary, "available", 3*GIB)):
            record = self.run_case()
        self.assertEqual(record["state"], "STOPPED_BY_GUARD")
        self.assertTrue(record["reason"].startswith("adaptive-admission-deferred:"))
        self.assertIs(record["startedTokenIssued"], False)
        self.assertEqual(record["preStartAfterCapabilityHostSample"]["availablePhysical"], 3*GIB)
        self.assertFalse((self.root/"run/START").exists())
        self.assert_retired(record)

    def test_newly_queried_stale_sample_after_capability_still_refuses_start(self):
        snapshot = self.boundary.snapshot
        def stale():
            value = snapshot()
            if len(self.bank_admission_calls) == 4:
                value["monotonicSeconds"] = self.boundary.now-2.
            return value
        with self.delayed_final_capability(), patch.object(self.boundary, "snapshot", stale):
            record = self.run_case()
        self.assertEqual(record["state"], "FAILED")
        self.assertIn("stale-or-slow-memory-telemetry", record["error"])
        self.assertIn("preStartAfterCapabilityHostSample", record)
        self.assertIs(record["startedTokenIssued"], False)
        self.assertFalse((self.root/"run/START").exists())
        self.assert_retired(record)

    def assert_pending(self, record):
        self.assertEqual(record["state"], "UNACKNOWLEDGED_PAUSE_REQUIRES_COMPLETION_PROOF")
        self.assertEqual(record["reason"], "parent-natural-completion-proof-required")
        self.assertIs(record["adaptiveYielded"], False)
        self.assertIs(record["parentCompletionProofRequired"], True)
        self.assertIs(record["adaptiveMemory"]["acknowledgmentPresent"], False)
        self.assertNotIn("checkpoint", record["adaptiveMemory"])
        self.assert_retired(record)

    def test_exact_production_role_uses_small_bootstrap_below_old_static_admission(self):
        self.boundary.available = 5*GIB
        record = self.run_case()
        self.assertEqual(record["state"], "EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED")
        self.assertEqual(record["admissionResidentEstimateBytes"], 3*GIB)
        self.assertEqual(record["admissionPhysicalRequirementBytes"], 4*GIB+GIB//2)
        self.assertEqual(record["admissionCommitRequirementBytes"], 4*GIB+GIB//2)
        self.assertEqual(record["preStartAdmission"]["physicalCreditBytes"], 0)
        self.assertEqual(record["adaptiveMemory"]["cleanupGraceSeconds"], 60.)
        self.assertEqual(record["hardJobCommitLimitBytes"], 6*GIB)
        self.assertEqual(record["timeoutSeconds"], 300.)
        self.assertEqual(record["workerRuntime"], "blender")
        self.assertEqual(len(self.bank_admission_calls), 4)
        self.assert_retired(record)

    def test_production_rejects_wrong_caps_runtime_flags_and_default_off_before_probe(self):
        for changes in (dict(job_gib=6.+1/GIB), dict(resident_gib=3.+1/GIB), dict(timeout=300.1),
                dict(blender_threads=1), dict(cycles_allocation_log=False), dict(physical_prestart_credit=True),
                dict(bank_capability=None), dict(bank_capability=object()), dict(adaptive_memory=False)):
            with self.subTest(changes=changes), self.assertRaises(ValueError): self.supervisor(**changes)
            self.assert_before_probe()

    def test_production_requires_exact_capability_type_true_cooperation_and_one_phase(self):
        for attribute, value in (("cooperative_memory", False), ("cooperative_memory", 1),
                ("maximum", 2), ("maximum", True), ("maximum", 1.0)):
            original = getattr(self.cap, attribute)
            setattr(self.cap, attribute, value)
            with self.subTest(attribute=attribute, value=value), self.assertRaises(ValueError): self.supervisor()
            setattr(self.cap, attribute, original)
            self.assert_before_probe()
        from action_pilot import FiniteBankCapability
        class ForeignCapability(FiniteBankCapability): pass
        foreign = object.__new__(ForeignCapability); foreign.__dict__.update(self.cap.__dict__)
        with self.assertRaises(ValueError): self.supervisor(bank_capability=foreign)
        self.assert_before_probe()
        self.cap.args = ("--max-phases", "1")
        with self.assertRaises(ValueError): self.supervisor()
        self.assert_before_probe()

    def test_production_contract_cannot_rebind_after_admission(self):
        pilot = self.supervisor()
        self.cap.args += ("--changed",)
        pilot.args = list(self.cap.args)
        with self.assertRaisesRegex(ValueError, "identities cannot change"): pilot.validate_work_envelope()
        self.assert_before_probe()

    def test_clean_requested_exit_without_ack_requires_parent_natural_proof(self):
        self.boundary.runtime_available = 3*GIB
        self.boundary.ack_mode = "exit_without_ack"
        record = self.run_case()
        self.assert_pending(record)
        self.assertFalse((self.root/"run/MEMORY_QUIESCED.json").exists())

    def test_production_valid_ack_keeps_the_existing_yield_contract(self):
        self.boundary.runtime_available = 3*GIB
        record = self.run_case()
        self.assertEqual(record["state"], "YIELDED_FOR_MEMORY")
        self.assertIs(record["adaptiveYielded"], True)
        self.assertNotIn("parentCompletionProofRequired", record)
        self.assert_retired(record)

    def test_malformed_ack_does_not_become_pending_natural_completion(self):
        self.boundary.runtime_available = 3*GIB
        self.boundary.ack_edit = lambda ack: ack.update(session="f"*32)
        record = self.run_case()
        self.assertEqual(record["state"], "FAILED")
        self.assertNotIn("parentCompletionProofRequired", record)
        self.assert_retired(record)

    def test_partial_ack_evidence_refuses_pending_proof(self):
        self.boundary.runtime_available = 3*GIB
        self.boundary.ack_mode = "exit_without_ack"
        sleep = self.boundary.sleep
        def partial(seconds):
            sleep(seconds)
            if self.boundary.request_seen:
                (self.root/"run/.MEMORY_QUIESCED.tmp").write_text("partial", encoding="utf8")
        with patch.object(self.boundary, "sleep", partial): record = self.run_case()
        self.assertEqual(record["state"], "FAILED")
        self.assertNotIn("parentCompletionProofRequired", record)
        self.assert_retired(record)

    def test_pending_requires_clean_job_closure(self):
        self.boundary.runtime_available = 3*GIB
        self.boundary.ack_mode = "exit_without_ack"
        self.boundary.close_error = True
        record = self.run_case()
        self.assertEqual(record["state"], "FAILED")
        self.assertNotIn("parentCompletionProofRequired", record)

    def test_late_stop_during_pending_start_validation_remains_fatal(self):
        self.boundary.runtime_available = 3*GIB
        self.boundary.ack_mode = "exit_without_ack"
        pilot = self.supervisor(); read = pilot._pressure_protocol._read
        def stop(path):
            value = read(path)
            if self.boundary.closed and Path(path).name == "START":
                (self.root/"run/STOP").write_text("stop during pending proof", encoding="utf8")
            return value
        with patch.object(pilot._pressure_protocol, "_read", stop): record = pilot.run_pilot()
        self.assertEqual((record["state"], record["reason"]), ("STOPPED_BY_GUARD", "owned-stop"))
        self.assertNotIn("parentCompletionProofRequired", record)
        self.assert_retired(record)

    def test_production_grace_preserves_guards_but_has_finite_overall_deadline(self):
        self.boundary.runtime_available = 3*GIB
        self.boundary.ack_mode = "stall"
        record = self.run_case()
        self.assertEqual(record["state"], "STOPPED_BY_GUARD")
        self.assertEqual(record["reason"], "adaptive-cleanup-grace-expired")
        self.assertGreaterEqual(record["seconds"], 60.)
        self.assertLess(record["seconds"], 61.)
        self.assert_retired(record)

    def test_pending_proof_refuses_start_identity_change(self):
        self.boundary.runtime_available = 3*GIB
        self.boundary.ack_mode = "exit_without_ack"
        sleep = self.boundary.sleep
        def changed(seconds):
            sleep(seconds)
            if self.boundary.request_seen:
                path = self.root/"run/START"
                path.write_text(path.read_text()+" ", encoding="utf8")
        with patch.object(self.boundary, "sleep", changed): record = self.run_case()
        self.assertEqual(record["state"], "FAILED")
        self.assertNotIn("parentCompletionProofRequired", record)
        self.assert_retired(record)

    def test_deadline_during_pending_retirement_validation_remains_fatal(self):
        self.boundary.runtime_available = 3*GIB
        self.boundary.ack_mode = "exit_without_ack"
        pilot = self.supervisor(); read = pilot._pressure_protocol._read
        def expired(path):
            value = read(path)
            if self.boundary.closed and Path(path).name == "START":
                self.boundary.now = pilot.deadline
            return value
        with patch.object(pilot._pressure_protocol, "_read", expired): record = pilot.run_pilot()
        self.assertEqual((record["state"], record["reason"]), ("STOPPED_BY_GUARD", "pilot-timeout"))
        self.assertNotIn("parentCompletionProofRequired", record)
        self.assert_retired(record)

    def test_unrequested_natural_exit_still_honors_terminal_stop(self):
        job = self.boundary.job
        def close_stop(budget):
            result = job(budget); close = result.close
            def stopped():
                close()
                (self.root/"run/STOP").write_text("stop after natural exit", encoding="utf8")
            result.close = stopped
            return result
        record = self.run_case(job_factory=close_stop)
        self.assertEqual((record["state"], record["reason"]), ("STOPPED_BY_GUARD", "owned-stop"))
        self.assertIs(record["adaptiveYielded"], False)
        self.assert_retired(record)

    def test_natural_completion_refuses_start_changed_during_job_close(self):
        job = self.boundary.job
        def changed_job(budget):
            result = job(budget); close = result.close
            def changed():
                close()
                path = self.root/"run/START"
                path.write_text(path.read_text()+" ", encoding="utf8")
            result.close = changed
            return result
        record = self.run_case(job_factory=changed_job)
        self.assertEqual(record["state"], "FAILED")
        self.assertIn("Adaptive START changed", record["error"])
        self.assertIs(record["adaptiveYielded"], False)
        self.assert_retired(record)

    def test_production_critical_pressure_never_offers_natural_credit(self):
        self.boundary.runtime_available = GIB
        record = self.run_case()
        self.assertEqual(record["state"], "STOPPED_BY_GUARD")
        self.assertNotIn("parentCompletionProofRequired", record)
        self.assert_retired(record)

    def test_production_stale_telemetry_never_offers_natural_credit(self):
        self.boundary.runtime_stale = True
        record = self.run_case()
        self.assertEqual(record["state"], "FAILED")
        self.assertNotIn("parentCompletionProofRequired", record)
        failure = record["firstMemoryTelemetryFailure"]
        self.assertFalse(failure["captureFailed"])
        self.assertEqual(failure["callsite"], "runtime-loop-host-after-counters")
        self.assertGreater(failure["sampleAgeSeconds"], 1.)
        self.assertEqual((failure["maximumSampleAgeSeconds"], failure["maximumQuerySeconds"]), (1., .5))
        self.assertIn("stale-or-slow-memory-telemetry", record["error"])
        self.assertLess(len(json.dumps(failure, allow_nan=False).encode()), 8192)
        self.assert_retired(record)


    def test_raw_runtime_post_envelope_fresh_rows_and_refusals(self):
        # The complete run_pilot path owns START, incoming validation, logging,
        # policy and cleanup. Only guardian-presence/pulse routing is doubled
        # after START, using the existing fake child/Job/OS fixture. This is not
        # raw authority, native telemetry or scheduling/renderer qualification.
        from types import SimpleNamespace
        for fault in (None, 'incoming-stale', 'fresh-stale'):
            with self.subTest(fault=fault):
                owner = ProductionAdaptiveSupervisorTests()
                try:
                    owner.setUp()
                    pilot = owner.supervisor()
                    rows, delayed, pulses = [], [], []
                    snapshot = owner.boundary.snapshot
                    def observed():
                        value = snapshot()
                        if delayed and fault == 'fresh-stale':
                            value['monotonicSeconds'] -= 1.001
                        rows.append(deepcopy(value))
                        return value
                    def after_start():
                        pilot.raw_guardian = SimpleNamespace(pulse=lambda stage: pulses.append(stage))
                        validate = pilot.validate_work_envelope
                        def actual_envelope_then_delay_once():
                            value = validate()
                            if not delayed:
                                owner.boundary.now += 1.1805498999892734
                                delayed.append(owner.boundary.now)
                            return value
                        pilot.validate_work_envelope = actual_envelope_then_delay_once
                    owner.boundary.runtime_hook = after_start
                    owner.boundary.runtime_stale = fault == 'incoming-stale'
                    with patch.object(owner.boundary, 'snapshot', observed):
                        record = pilot.run_pilot()
                    self.assertTrue(record['startedTokenIssued'])
                    owner.assert_retired(record)
                    self.assertEqual(pulses, [])  # No fake progress credit.
                    logged = [json.loads(line) for line in (pilot.run/'samples.jsonl').read_text(encoding='utf-8').splitlines()]
                    if fault is None:
                        self.assertIsNone(record['error'])
                        self.assertNotIn('firstMemoryTelemetryFailure', record)
                        self.assertEqual(len(logged), 1)
                        incoming = logged[0]['memory']
                        self.assertIn(incoming, rows)
                        fresh = [row for row in rows if row['monotonicSeconds'] >= delayed[0]]
                        self.assertEqual(len(fresh), 2)
                        self.assertLess(incoming['monotonicSeconds'], fresh[0]['monotonicSeconds'])
                        self.assertGreater(fresh[1]['monotonicSeconds'], fresh[0]['monotonicSeconds'])
                    else:
                        self.assertEqual(record['state'], 'FAILED')
                        self.assertIn('stale-or-slow-memory-telemetry', record['error'])
                        diagnostic = record['firstMemoryTelemetryFailure']
                        self.assertFalse(diagnostic['captureFailed'])
                        self.assertEqual((diagnostic['maximumSampleAgeSeconds'], diagnostic['maximumQuerySeconds']), (1., .5))
                        expected = 'runtime-loop-host-after-counters' if fault == 'incoming-stale' else 'reason-host-after-envelope'
                        self.assertEqual(diagnostic['callsite'], expected)
                        self.assertGreater(diagnostic['sampleAgeSeconds'], 1.)
                        self.assertEqual(len(logged), 0 if fault == 'incoming-stale' else 1)
                        if fault == 'incoming-stale':
                            self.assertEqual(delayed, [])  # Incoming refusal is never resampled.
                finally:
                    self.assertTrue(owner.doCleanups())

    def test_nonraw_runtime_retains_legacy_two_argument_override(self):
        pilot = self.supervisor()
        original = pilot.reason
        calls = []
        def old_two_arguments(sample, owned=None):
            before = self.boundary.samples
            value = original(sample, owned)
            calls.append((sample, owned, self.boundary.samples-before))
            return value
        # Admission keeps the real original method. Install the old two-argument
        # override only after actual START, before the ordinary runtime call.
        self.boundary.runtime_hook = lambda: setattr(pilot, 'reason', old_two_arguments)
        record = pilot.run_pilot()
        self.assertTrue(record['startedTokenIssued'])
        self.assertIsNone(record['error'])
        self.assertIsNone(pilot.raw_guardian)
        self.assertNotIn('firstMemoryTelemetryFailure', record)
        self.assert_retired(record)
        self.assertEqual(len(calls), 1)  # Existing normal fake exits after one loop.
        self.assertEqual(calls[0][1], self.boundary.child.pid)
        # Only the existing adaptive post-owned fresh query, with no additional
        # post-envelope query and no new keyword sent to an old override.
        self.assertEqual(calls[0][2], 1)
        logged = [json.loads(line) for line in (pilot.run/'samples.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertEqual(logged[0]['memory'], calls[0][0])



class FirstMemoryTelemetryFailureTests(unittest.TestCase):
    """Actual validator/wrapper; controlled primitive samples and no OS calls."""
    def owner(self):
        owner = object.__new__(subject.PilotSupervisor)
        owner.policy = subject.resource_safety.DesktopReservePolicy()
        owner._first_memory_telemetry_failure = None
        def forbidden_clock():
            raise AssertionError("Observation wrapper must use the original caller now")
        owner.clock = forbidden_clock
        return owner

    def sample(self, *, measured=100., query=.0002):
        return dict(schema='cat-native-memory-probe/1', processId=123,
            monotonicSeconds=measured, querySeconds=query, totalPhysical=32*GIB,
            availablePhysical=16*GIB, processCommitLimit=40*GIB, processAvailableCommit=30*GIB,
            systemCommitLimit=40*GIB, systemCommitTotal=10*GIB,
            systemAvailableCommit=30*GIB, scopeProcessCount=400)

    def test_aged_row_is_copied_once_and_original_refusal_survives(self):
        owner, sample = self.owner(), self.sample()
        original = deepcopy(sample)
        with self.assertRaises(subject.resource_safety.ResourceSafetyError) as caught:
            owner._validate_memory(sample, 101.001, 'reason-host-after-envelope')
        self.assertEqual(str(caught.exception), 'stale-or-slow-memory-telemetry')
        failure = owner._first_memory_telemetry_failure
        self.assertEqual(failure['sampleFields'], original)
        self.assertEqual(failure['validationNow'], 101.001)
        self.assertAlmostEqual(failure['sampleAgeSeconds'], 1.001)
        self.assertEqual(failure['querySeconds'], .0002)
        self.assertFalse(failure['captureFailed'])
        sample['monotonicSeconds'] = 999.
        with self.assertRaises(subject.resource_safety.ResourceSafetyError):
            owner._validate_memory(self.sample(query=.5001), 100.6, 'adaptive-fresh-host-after-owned')
        self.assertIs(owner._first_memory_telemetry_failure, failure)
        self.assertEqual(failure['sampleFields'], original)
        self.assertEqual(failure['callsite'], 'reason-host-after-envelope')
        self.assertLess(len(json.dumps(failure, allow_nan=False).encode()), 8192)

    def test_slow_query_keeps_distinct_inputs_and_original_limits(self):
        owner = self.owner()
        with self.assertRaises(subject.resource_safety.ResourceSafetyError) as caught:
            owner._validate_memory(self.sample(query=.5001), 100.5002, 'adaptive-fresh-host-after-owned')
        self.assertEqual(str(caught.exception), 'stale-or-slow-memory-telemetry')
        failure = owner._first_memory_telemetry_failure
        self.assertAlmostEqual(failure['sampleAgeSeconds'], .5002)
        self.assertEqual(failure['querySeconds'], .5001)
        self.assertEqual((failure['maximumQuerySeconds'], failure['maximumSampleAgeSeconds']), (.5, 1.))
        self.assertTrue(failure['noNewTelemetryOrClockQuery'])

    def test_valid_current_row_returns_same_reserves_without_failure_or_clock_query(self):
        owner, sample = self.owner(), self.sample()
        expected = owner.policy.validate(sample, 100.1)
        actual = owner._validate_memory(sample, 100.1, 'runtime-loop-host-after-counters')
        self.assertEqual(actual, expected)
        self.assertIsNone(owner._first_memory_telemetry_failure)

    def test_diagnostic_fault_cannot_replace_original_exception(self):
        owner = self.owner()
        class BrokenDiagnosticText(subject.resource_safety.ResourceSafetyError):
            def __str__(self):
                raise RuntimeError('Controlled diagnostic formatting fault')
        original = BrokenDiagnosticText('original policy refusal')
        class ExplicitFailedPolicy:
            def validate(self, sample, now):
                raise original
        owner.policy = ExplicitFailedPolicy()  # Only this diagnostic-fault leaf is doubled.
        try:
            owner._validate_memory(self.sample(), 100.1, 'runtime-loop-host-after-counters')
        except BaseException as caught:
            self.assertIs(caught, original)
        else:
            self.fail('Original policy refusal was swallowed')
        self.assertTrue(owner._first_memory_telemetry_failure['captureFailed'])
        self.assertLess(len(json.dumps(owner._first_memory_telemetry_failure, allow_nan=False).encode()), 8192)


if __name__ == "__main__":
    unittest.main()
