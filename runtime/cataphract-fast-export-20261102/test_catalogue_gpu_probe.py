"""Finite worker orchestration and refusal controls; no render/field emulation."""
import json
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import catalogue_gpu_probe as subject

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FAILED_ENTRY_REF = "0312378d51102e30e10742164dd4d3785c8f8acc"
FAILED_ENTRY_SHA = "b2edf91b8b9ce1ef66232b1d5dc912c6206bfaba6b3a85a2a0844a4310b4e7cd"


def cold_entry(worker, directory, *, extra_args=()):
    """Model Blender -P's file execution without a supplied script directory.

    The child is isolated, starts outside the repository, imports the actual
    maintained helper, and stops at its invalid-source-reference gate before
    START or any Blender import. No helper module is preloaded or replaced.
    """
    environment = dict(os.environ)
    environment.pop("PYTHONPATH", None)
    environment.pop("PYTHONHOME", None)
    bootstrap = (
        "import os,runpy,sys; from pathlib import Path; "
        "worker=sys.argv.pop(1); fast=Path(sys.argv.pop(1)).resolve(); "
        "assert all(Path(p).resolve()!=fast for p in sys.path); "
        "assert 'hybrid_batch_probe' not in sys.modules; "
        "assert 'PYTHONPATH' not in os.environ; "
        "runpy.run_path(worker,run_name='__main__')"
    )
    return subprocess.run([sys.executable, "-I", "-B", "-c", bootstrap,
        str(worker), str(HERE), "--", "--source-ref", "deliberately-invalid",
        "--start-token", str(directory/"START.json"), "--out", str(directory/"output"),
        "--scratch", str(directory/"scratch"), "--input", str(directory/"input"), "--api-only", *extra_args],
        cwd=directory, env=environment, capture_output=True, text=True, timeout=20)


class ColdEntryTests(unittest.TestCase):
    def test_actual_031_source_reproduces_missing_import_in_isolated_file_entry(self):
        raw = subprocess.check_output(["git", "-C", str(ROOT), "show", FAILED_ENTRY_REF+
            ":runtime/cataphract-fast-export-20261102/catalogue_gpu_probe.py"])
        self.assertEqual(hashlib.sha256(raw).hexdigest(), FAILED_ENTRY_SHA)
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            failed = directory/"failed_031.py"; failed.write_bytes(raw)
            result = cold_entry(failed, directory)
            self.assertFalse((directory/"output").exists())
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ModuleNotFoundError: No module named 'hybrid_batch_probe'", result.stderr)

    def test_current_actual_script_reaches_real_source_pin_gate_from_cold_entry(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            result = cold_entry(HERE/"catalogue_gpu_probe.py", directory)
            self.assertEqual(list(directory.iterdir()), [])
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("ModuleNotFoundError", result.stderr)
        self.assertIn("hybrid_batch_probe.py", result.stderr)
        self.assertIn("A complete committed source reference is required", result.stderr)


def fixture(*, threads=2, stream_fail=False, post_verify_fail=False, unsafe_material_report=False):
    events, pool_options = [], {}
    keys = tuple("case_"+str(i) for i in range(74))
    entries = [key+"__face_"+str(face) for key in keys for face in range(8)]
    boxes = {entry: (2, 2, 10, 10) for entry in entries}
    plans = []
    for index in range(24):
        group = entries[index*25:(index+1)*25] if index < 23 else entries[575:]
        plans.append(NS(width=100, height=100, pixels=10000,
            placements=[(entry, i, 0) for i, entry in enumerate(group)]))
    class Snapshot:
        color_case_order = keys
        phase = source_frame = 96
        def input_proof(self): events.append("input_proof"); return dict(complete=True)
    class Cap:
        def __init__(self, snapshot, **options):
            pool_options.update(options)
            self.exact_materials = options.get("exact_tile_materials", False)
            self.stage = options["stage"]
            self.phase = 96; self.render_backend = None; self._render_calls = 0
            self.s = NS(render=NS(threads=threads), cycles=NS(device="GPU"))
            self.max_pixels, self.max_contexts, self.tile_width = 2**20, 32, 1024
            self.entry_views = dict.fromkeys(entries)
            self.render_catalog = NS(report=lambda: dict(complete=True))
        def verify(self):
            events.append("verify")
            if post_verify_fail and events.count("verify") == 2:
                raise RuntimeError("post-facing canonical field difference")
            return dict(complete=True)
        def _facing_matrices(self, face): events.append(("face", face))
        def _boxes(self, actual): return boxes
        def stream_views(self, sink, **options):
            events.append("stream")
            for index, plan in enumerate(plans):
                options["plan_validator"](index, plan, boxes)
                self.stage("pre_render")
                if stream_fail: raise RuntimeError("render boundary failure")
                self._render_calls += 1
            for key in keys:
                for face in range(8): sink(key, face, b"source protocol", {}, None, {})
            return dict(views=592, batches=[{}]*24)
        def close(self): events.append("pool_close"); return dict(complete=True, remaining_owned_ids=0)
        def exact_tile_material_report(self):
            events.append("exact_material_report")
            return dict(enabled=self.exact_materials, source_materials=3,
                unique_field_records=2, saved_derivative_copies=1,
                original_ids_reassigned=int(unsafe_material_report), quality_equivalence_verified=False)
    class Sink:
        def __init__(self, *arguments, **options): self.rows = []
        def __call__(self, key, face, packet, *rest):
            self.rows.append(dict(case=key, face=face, phase=96, sha256=str(face), file="proof.cly", bytes=len(packet)))
        def finish(self): return self.rows
    class Backend:
        def __init__(self, cap, mode, guard): self.cap, self.guard, self.record = cap, guard, {}
        def __enter__(self):
            events.append("backend_enter"); self.cap.render_backend = self; return self
        def __exit__(self, *error):
            events.append("backend_close"); self.guard(); self.cap.render_backend = None
            self.record["complete"] = True
    def factory(*, resident): events.append(("policy", resident)); return Cap
    return NS(snapshot=Snapshot(), factory=factory, sink=Sink, backend=Backend,
        planner=lambda *a, **k: plans, events=events, boxes=boxes, pool_options=pool_options)


class WorkerTests(unittest.TestCase):
    def test_snapshot_load_failure_retains_stage_traceback_and_closes_input_owner(self):
        events = []
        class Snapshot:
            load_stage = "file_outputs"
            def __init__(self, *arguments, **options): events.append("constructor")
            def load(self): raise AttributeError("actual Snapshot.load boundary")
            def close(self): events.append("source_close"); return dict(complete=True)
        # Only the dependency/lifecycle boundary is controlled. The independent
        # cold-entry tests still import the real maintained pin gate in -I children.
        modules = {"catalogue_snapshot": NS(CatalogueSnapshot=Snapshot),
            "hybrid_batch_probe": NS(PacketSink=None),
            "native_packet": NS(encode=None, quantize_depth_mm=None),
            "pool_readback": NS(DirectPoolReadback=None), "view_batch": NS(plan_batches=None)}
        with tempfile.TemporaryDirectory() as folder, patch.dict(sys.modules, modules):
            root = Path(folder); out, scratch = root/"out", root/"scratch"
            out.mkdir(); scratch.mkdir()
            result = subject.run_comparison(None, None, root/"input", out, scratch,
                lambda name, **values: events.append(name), api_only=True, working_threads=1)
        self.assertFalse(result["complete"])
        self.assertEqual(result["failure_stage"], "snapshot_load")
        self.assertEqual(result["failure_policy"], "ordinary")
        self.assertEqual(result["snapshot_load_stage"], "file_outputs")
        self.assertIn("AttributeError: actual Snapshot.load boundary", result["traceback"])
        self.assertLessEqual(len(result["traceback"]), 32768)
        self.assertEqual(events[-1], "source_close")
        self.assertEqual(result["cleanup_errors"], [])

    def test_api_and_gpu_role_are_explicit_and_invalid_combinations_refuse(self):
        subject.validate_mode(True, 1, False)
        subject.validate_mode(False, 2, True)
        for api_only, threads, enabled in ((True, 2, False), (True, 1, True), (False, 1, False),
                (False, 2, False), (False, 1, True), (1, 1, False), (True, True, False), (False, 2, 1)):
            with self.subTest(api_only=api_only, threads=threads, enabled=enabled), self.assertRaises(RuntimeError):
                subject.validate_mode(api_only, threads, enabled)
        # Invalid mode refuses before optional native/numerical dependencies are imported.
        with self.assertRaisesRegex(RuntimeError, "GPU2"):
            subject.run_comparison(None, None, None, None, None, None,
                api_only=False, working_threads=2, thread_role=None)

    def run_policy(self, value, out, *, api_only=False, budget=None, exact_tile_materials=False):
        return subject.capture_policy(value.snapshot, resident=False, out=out, np=None,
            stage=lambda *a, **k: None, budget=budget or subject.PacketBudget(), api_only=api_only,
            pool_factory=value.factory, sink_type=value.sink, encoder=lambda *a: None,
            quantize=lambda *a: None, backend_factory=value.backend, planner=value.planner,
            api_plan_checker=lambda *a: value.events.append("native_translation_boundary") or dict(complete=True),
            exact_tile_materials=exact_tile_materials)

    def test_default_material_policy_omits_hook_kwarg_and_registry_report(self):
        value = fixture(threads=1)
        with tempfile.TemporaryDirectory() as folder:
            result = self.run_policy(value, Path(folder), api_only=True)
        self.assertTrue(result["complete"])
        self.assertIs(result["exact_tile_materials_enabled"], False)
        self.assertNotIn("exact_tile_materials", value.pool_options)
        self.assertNotIn("exact_tile_materials", result)
        self.assertNotIn("exact_material_report", value.events)

    def test_explicit_material_policy_passes_hook_and_records_counts_after_source_guard(self):
        value = fixture(threads=1)
        with tempfile.TemporaryDirectory() as folder:
            result = self.run_policy(value, Path(folder), api_only=True, exact_tile_materials=True)
        self.assertTrue(result["complete"])
        self.assertIs(value.pool_options["exact_tile_materials"], True)
        self.assertIs(result["exact_tile_materials_enabled"], True)
        self.assertEqual(result["exact_tile_materials"]["saved_derivative_copies"], 1)
        self.assertEqual(result["exact_tile_materials"]["original_ids_reassigned"], 0)
        self.assertFalse(result["exact_tile_materials"]["quality_equivalence_verified"])
        self.assertLess(max(i for i, event in enumerate(value.events) if event == "verify"),
            value.events.index("exact_material_report"))
        self.assertEqual(value.events[-1], "pool_close")

    def test_unsafe_material_report_fails_and_preserves_cleanup(self):
        value = fixture(threads=1, unsafe_material_report=True)
        with tempfile.TemporaryDirectory() as folder:
            result = self.run_policy(value, Path(folder), api_only=True, exact_tile_materials=True)
        self.assertFalse(result["complete"])
        self.assertIn("unchanged canonical IDs", result["errors"][0])
        self.assertEqual(value.events[-1], "pool_close")

    def test_material_policy_requires_bool_before_pool_or_native_imports(self):
        value = fixture(threads=1)
        with tempfile.TemporaryDirectory() as folder, self.assertRaisesRegex(RuntimeError, "exact-tile-materials"):
            self.run_policy(value, Path(folder), api_only=True, exact_tile_materials=1)
        self.assertEqual(value.events, [])
        with self.assertRaisesRegex(RuntimeError, "exact-tile-materials"):
            subject.run_comparison(None, None, None, None, None, None,
                api_only=True, working_threads=1, exact_tile_materials=1)

    def test_cli_optin_pins_helper_only_when_requested_before_start_or_native(self):
        import hybrid_batch_probe as maintained
        class ReachedPin(Exception): pass
        for enabled in (False, True):
            captured = []
            def stop(reference, *, paths):
                captured.extend(paths); raise ReachedPin()
            with self.subTest(enabled=enabled), tempfile.TemporaryDirectory() as folder:
                directory = Path(folder)
                argv = [str(HERE/"catalogue_gpu_probe.py"), "--", "--source-ref", "0"*40,
                    "--input", str(directory/"input"), "--out", str(directory/"out"),
                    "--scratch", str(directory/"scratch"), "--start-token", str(directory/"START"), "--api-only"]
                if enabled: argv.append("--exact-tile-materials")
                with patch.object(sys, "argv", argv), patch.object(maintained, "pin_sources", stop), self.assertRaises(ReachedPin):
                    subject.main()
                self.assertEqual(list(directory.iterdir()), [])
            self.assertEqual(HERE/"exact_tile_materials.py" in captured, enabled)

    def test_optin_cold_script_still_reaches_actual_source_gate_before_start(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            result = cold_entry(HERE/"catalogue_gpu_probe.py", directory, extra_args=("--exact-tile-materials",))
            self.assertEqual(list(directory.iterdir()), [])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("A complete committed source reference is required", result.stderr)
        self.assertNotIn("ModuleNotFoundError", result.stderr)

    def test_comparison_forwards_explicit_policy_and_closes_source(self):
        for enabled in (False, True):
            events = []
            class Snapshot:
                def __init__(self, *args, **kwargs): events.append("constructor")
                def load(self): events.append("load")
                def close(self): events.append("source_close"); return dict(complete=True)
            def capture(snapshot, **options):
                self.assertIs(options["exact_tile_materials"], enabled)
                return dict(complete=True, cleanup_errors=[], render_attempts=0)
            modules = {"catalogue_snapshot": NS(CatalogueSnapshot=Snapshot),
                "catalogue_pool": NS(capture_class=None), "hybrid_batch_probe": NS(PacketSink=None),
                "native_packet": NS(encode=None, quantize_depth_mm=None),
                "pool_readback": NS(DirectPoolReadback=None), "view_batch": NS(plan_batches=None)}
            with self.subTest(enabled=enabled), tempfile.TemporaryDirectory() as folder, \
                 patch.dict(sys.modules, modules), patch.object(subject, "capture_policy", capture):
                root = Path(folder); out, scratch = root/"out", root/"scratch"
                out.mkdir(); scratch.mkdir()
                result = subject.run_comparison(None, None, root/"input", out, scratch,
                    lambda *args, **kwargs: None, api_only=True, working_threads=1,
                    policies=(False,), exact_tile_materials=enabled)
            self.assertTrue(result["complete"])
            self.assertIs(result["exact_tile_materials_enabled"], enabled)
            self.assertEqual(events, ["constructor", "load", "source_close"])

    def test_api_path_uses_native_facing_protocol_without_backend_or_packets(self):
        value = fixture(threads=1)
        with tempfile.TemporaryDirectory() as folder:
            result = self.run_policy(value, Path(folder), api_only=True)
        self.assertTrue(result["complete"])
        self.assertEqual(result["metadata_views"], 592)
        self.assertEqual([row for row in value.events if isinstance(row, tuple) and row[0] == "face"],
            [("face", i) for i in range(8)])
        self.assertNotIn("backend_enter", value.events)
        self.assertIn("native_translation_boundary", value.events)
        self.assertEqual(sum(len(row["placements"]) for row in result["plans"]), 592)
        self.assertEqual(result["render_attempts"], 0)
        self.assertEqual(value.events[-1], "pool_close")

    def test_api_post_facing_native_field_failure_refuses_and_still_closes_pool(self):
        value = fixture(threads=1, post_verify_fail=True)
        with tempfile.TemporaryDirectory() as folder:
            result = self.run_policy(value, Path(folder), api_only=True)
        self.assertFalse(result["complete"])
        self.assertIn("post-facing canonical field difference", result["errors"][0])
        self.assertEqual(value.events[-1], "pool_close")
        self.assertEqual(result["cleanup_errors"], [])

    def test_native_translation_boundary_rejects_python_list_camera_vectors(self):
        cap = NS(cam=NS(right=[1., 0., 0.], up=[0., 1., 0.], d=[0., 0., 1.]))
        class RequiredNativeVector: pass
        with self.assertRaisesRegex(RuntimeError, "native mathutils.Vector"):
            subject.native_translation_proof(cap, [], {}, translator=lambda *a: self.fail("type guard skipped"),
                vector_type=RequiredNativeVector)

    def test_api_planning_type_failure_refuses_and_still_closes_pool(self):
        value = fixture(threads=1)
        def refuse(*arguments): raise RuntimeError("native camera vector boundary failed")
        with tempfile.TemporaryDirectory() as folder:
            result = subject.capture_policy(value.snapshot, resident=False, out=Path(folder), np=None,
                stage=lambda *a, **k: None, budget=subject.PacketBudget(), api_only=True,
                pool_factory=value.factory, sink_type=value.sink, encoder=lambda *a: None,
                quantize=lambda *a: None, backend_factory=value.backend, planner=value.planner,
                api_plan_checker=refuse)
        self.assertFalse(result["complete"])
        self.assertIn("native camera vector boundary failed", result["errors"][0])
        self.assertEqual(value.events[-1], "pool_close")

    def test_full_three_repeats_keep_all_views_plans_and_close_scope_before_pool(self):
        value = fixture()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            result = self.run_policy(value, root)
            self.assertEqual(list(root.iterdir()), [])  # Closed reports are deferred until global bookends.
        self.assertTrue(result["complete"])
        self.assertEqual([len(row["packets"]) for row in result["passes"]], [592]*3)
        self.assertEqual(result["render_attempts"], 72)
        self.assertEqual(result["render_calls"], 72)
        self.assertEqual(len(result["plans"]), 24)
        self.assertTrue(result["passes"][2]["repeat96"]["exact"])
        self.assertLess(value.events.index("backend_close"), value.events.index("pool_close"))

    def test_render_failure_counts_attempt_and_closes_backend_and_pool(self):
        value = fixture(stream_fail=True)
        with tempfile.TemporaryDirectory() as folder:
            result = self.run_policy(value, Path(folder))
        self.assertFalse(result["complete"])
        self.assertEqual(result["render_attempts"], 1)
        self.assertIn("render boundary failure", result["errors"][0])
        self.assertIn("backend_close", value.events)
        self.assertEqual(value.events[-1], "pool_close")

    def test_gpu_thread_conflict_refuses_without_backend_entry(self):
        value = fixture(threads=1)
        with tempfile.TemporaryDirectory() as folder:
            result = self.run_policy(value, Path(folder))
        self.assertFalse(result["complete"])
        self.assertIn("two-thread", result["errors"][0])
        self.assertNotIn("backend_enter", value.events)

    def test_packet_estimate_refuses_before_backend_entry(self):
        value = fixture()
        with tempfile.TemporaryDirectory() as folder:
            result = self.run_policy(value, Path(folder), budget=subject.PacketBudget(128))
        self.assertFalse(result["complete"])
        self.assertIn("output estimate", result["errors"][0])
        self.assertNotIn("backend_enter", value.events)

    def test_packet_byte_budget_rejects_invalid_or_overflow_reservations(self):
        budget = subject.PacketBudget(100)
        budget.reserve(100)
        for count in (True, 0, -1, 1, 1.0):
            with self.subTest(count=count), self.assertRaises(RuntimeError): budget.reserve(count)
        for limit in (True, 0, -1, subject.MAX_PACKET_BYTES+1):
            with self.subTest(limit=limit), self.assertRaises(RuntimeError): subject.PacketBudget(limit)

    def test_actual_box_estimate_keeps_all592_and_deflate_overhead(self):
        value = fixture()
        estimated = subject.output_estimate(value.boxes, 6)
        self.assertGreater(estimated, 592*10*10*12*6)
        with self.assertRaises(RuntimeError): subject.output_estimate(dict(list(value.boxes.items())[:-1]), 6)
        broken = dict(value.boxes); broken[next(iter(broken))] = (2, 2, 10., 10)
        with self.assertRaises(RuntimeError): subject.output_estimate(broken, 6)

    def test_pass_reports_never_publish_closed_after_global_source_failure(self):
        value = fixture()
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder); (out/"ordinary").mkdir()
            policy = self.run_policy(value, out/"ordinary")
            result = dict(complete=False, errors=["source bookend changed"], cleanup_errors=[], policies=[policy])
            subject.publish_policy_reports(out, result)
            report = json.loads((out/"ordinary/PASS0.json").read_text())
            self.assertFalse(report["complete"])
            self.assertIn("source bookend changed", report["errors"])
            self.assertEqual(len(report["passes"]), 1)
            self.assertEqual(len(report["passes"][0]["packets"]), 592)


if __name__ == "__main__": unittest.main()
