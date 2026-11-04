"""Allocator orchestration controls; fake only native/memory/lifecycle edges."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest

import catalogue_memory_probe as subject


def boundaries(*, native_change=False, working_change=False, input_change=False, proof_fail=False,
               api_complete=True, command_error=False, result_code=0):
    events, publications = [], {}
    class Snapshot:
        def __init__(self):
            self.inputs = self.verifies = 0
            self.bundle = NS(verify_files=lambda: events.append("physical_files"))
        def input_proof(self):
            events.append("input_proof"); self.inputs += 1
            return dict(complete=True, seal=2 if input_change and self.inputs > 1 else 1)
        def verify(self):
            events.append("canonical_verify"); self.verifies += 1
            if proof_fail: raise RuntimeError("native canonical fields changed")
            return dict(complete=True, exact=True)
    class Allocator:
        proof = dict(pinned=True)
        command_attempted = False
        last_command = None
        calls = 0
        def clean(self):
            events.append("native_command"); self.calls += 1
            self.command_attempted = True
            self.last_command = dict(result=result_code, accepted=result_code in (0, 4),
                cleanup_reported=result_code == 0, seconds=.01)
            if command_error: raise RuntimeError("public command failure")
            return self.last_command
    samples = 0
    def sample():
        nonlocal samples
        events.append("memory"); samples += 1
        return dict(private_bytes=1000-samples*100, working_set_bytes=2000-samples*100,
            job_peak_commit_bytes=5000+samples*100, job_limit_bytes=subject.MAX_JOB_BYTES,
            current_job_commit_bytes=None, current_job_commit_available=False)
    states = 0
    def native_state(snapshot):
        nonlocal states
        events.append("native_state"); states += 1
        return dict(exact=2 if native_change and states > 1 else 1,
            working_fields_sha256="changed" if working_change and states > 1 else "same")
    def publish(name, value):
        events.append(name); publications[name] = copy.deepcopy(value)
    def exercise():
        events.append("actual_api_boundary")
        return dict(complete=api_complete, api_only=True, render_attempts=0,
            render_calls=0, metadata_views=592, cleanup_errors=[])
    return NS(snapshot=Snapshot(), allocator=Allocator(), profile=subject.MemoryProfile(sample),
        state=native_state, publish=publish, exercise=exercise, events=events, publications=publications)


def run(fixture, *, purge=False):
    return subject.experiment(fixture.snapshot, fixture.allocator, fixture.profile,
        fixture.state, fixture.publish, fixture.exercise, purge=purge)


class MemoryExperimentTests(unittest.TestCase):
    def test_default_observation_never_invokes_allocator(self):
        fixture = boundaries(); result = run(fixture)
        self.assertTrue(result["complete"])
        self.assertFalse(result["purge_requested"])
        self.assertEqual(fixture.allocator.calls, 0)
        self.assertNotIn("CALLING_COMMAND.json", fixture.publications)
        self.assertEqual(result["native_before"], result["native_after"])
        self.assertEqual(result["input_before"], result["input_after"])

    def test_purge_once_has_fsynced_breadcrumb_before_uninterrupted_measurement_pair(self):
        fixture = boundaries(); result = run(fixture, purge=True)
        self.assertTrue(result["complete"])
        self.assertEqual(fixture.allocator.calls, 1)
        index = fixture.events.index("native_command")
        self.assertEqual(fixture.events[index-2:index+3],
            ["CALLING_COMMAND.json", "memory", "native_command", "memory", "AFTER_COMMAND.json"])
        self.assertLess(index, fixture.events.index("canonical_verify"))
        self.assertEqual(result["immediate_current_bytes_released"],
            dict(private_bytes=100, working_set_bytes=100))
        self.assertGreater(fixture.profile.rows[1]["memory"]["job_peak_commit_bytes"],
            fixture.profile.rows[0]["memory"]["job_peak_commit_bytes"])
        self.assertFalse(result["gpu_fit_qualified"])

    def test_no_effect_is_recorded_and_not_promoted_to_cleanup_reported(self):
        fixture = boundaries(result_code=4); result = run(fixture, purge=True)
        self.assertTrue(result["complete"])
        self.assertEqual(result["command"]["result"], 4)
        self.assertFalse(result["command"]["cleanup_reported"])
        self.assertFalse(result["quality_verified"])

    def test_command_error_never_retries_and_still_attempts_full_post_proof(self):
        fixture = boundaries(command_error=True); result = run(fixture, purge=True)
        self.assertFalse(result["complete"])
        self.assertEqual(fixture.allocator.calls, 1)
        self.assertTrue(result["allocator_final"]["command_attempted"])
        self.assertIn("canonical_verify", fixture.events)
        self.assertIn("public command failure", result["traceback"])

    def test_changed_native_identity_or_input_or_art_fields_refuses_success(self):
        for options in (dict(native_change=True), dict(working_change=True),
                        dict(input_change=True), dict(proof_fail=True)):
            with self.subTest(options=options):
                fixture = boundaries(**options); result = run(fixture, purge=True)
                self.assertFalse(result["complete"])
                self.assertEqual(fixture.allocator.calls, 1)
                self.assertIn("post-command proof:", result["errors"][-1])

    def test_failed_api_path_prevents_allocator_command(self):
        fixture = boundaries(api_complete=False); result = run(fixture, purge=True)
        self.assertFalse(result["complete"])
        self.assertEqual(fixture.allocator.calls, 0)
        self.assertNotIn("CALLING_COMMAND.json", fixture.publications)

    def test_api_must_really_be_no_render_full592(self):
        for update in (dict(api_only=False), dict(render_attempts=1), dict(render_calls=1), dict(metadata_views=591)):
            fixture = boundaries(); original = fixture.exercise
            fixture.exercise = lambda: dict(original(), **update)
            result = run(fixture, purge=True)
            self.assertFalse(result["complete"])
            self.assertEqual(fixture.allocator.calls, 0)

    def test_current_delta_does_not_conflate_job_peak_with_reclamation(self):
        before = dict(memory=dict(private_bytes=10, working_set_bytes=20, job_peak_commit_bytes=100))
        after = dict(memory=dict(private_bytes=12, working_set_bytes=19, job_peak_commit_bytes=200))
        self.assertEqual(subject.current_delta(before, after), dict(private_bytes=-2, working_set_bytes=1))

    def test_profile_refuses_wrong_job_and_noninteger_counter(self):
        for current in (dict(job_limit_bytes=3*2**30), dict(private_bytes=True)):
            sample = dict(private_bytes=1, working_set_bytes=1, job_peak_commit_bytes=1,
                job_limit_bytes=subject.MAX_JOB_BYTES); sample.update(current)
            with self.assertRaises(RuntimeError):
                subject.MemoryProfile(lambda: sample).mark("bad")

    def test_profiled_existing_hooks_preserve_result_and_measure_failure_exit(self):
        events = []
        class Base:
            def __init__(self, *a, **k): events.append("constructor")
            def _load_stage(self, name): events.append(name); return 17
            def verify(self): events.append("verify"); raise RuntimeError("expected proof failure")
        profile = boundaries().profile
        instance = subject.profiled_snapshot_type(Base)(memory_profile=profile)
        self.assertEqual(instance._load_stage("canonical_verify"), 17)
        with self.assertRaisesRegex(RuntimeError, "expected proof failure"): instance.verify()
        self.assertEqual(instance.observed_verify_calls, 1)
        self.assertEqual(events, ["constructor", "canonical_verify", "verify"])
        self.assertEqual(profile.rows[-1]["label"], "after_snapshot_verify_1")

    def test_atomic_bounded_publisher_keeps_actual_json_and_no_pending(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"result.json"
            subject.publish(path, dict(complete=True))
            self.assertEqual(json.loads(path.read_text()), dict(complete=True))
            self.assertEqual(list(Path(folder).iterdir()), [path])

    def test_cold_actual_file_entry_reaches_maintained_source_pin_before_start(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            environment = dict(os.environ)
            environment.pop("PYTHONPATH", None); environment.pop("PYTHONHOME", None)
            bootstrap = ("import runpy,sys; from pathlib import Path; "
                "worker=sys.argv.pop(1); fast=Path(sys.argv.pop(1)).resolve(); "
                "assert all(Path(p).resolve()!=fast for p in sys.path); "
                "assert 'hybrid_batch_probe' not in sys.modules; "
                "runpy.run_path(worker,run_name='__main__')")
            result = subprocess.run([sys.executable, "-I", "-B", "-c", bootstrap,
                str(Path(subject.__file__)), str(Path(subject.__file__).resolve().parent),
                "--", "--source-ref", "deliberately-invalid", "--start-token", str(directory/"START"),
                "--out", str(directory/"output"), "--scratch", str(directory/"scratch"),
                "--input", str(directory/"input")], cwd=directory, env=environment,
                capture_output=True, text=True, timeout=20)
            self.assertEqual(list(directory.iterdir()), [])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("A complete committed source reference is required", result.stderr)
        self.assertNotIn("ModuleNotFoundError", result.stderr)


if __name__ == "__main__":
    unittest.main()
