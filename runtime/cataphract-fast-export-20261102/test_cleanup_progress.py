"""W-only cleanup observability controls; native/renderer services stay fake.

Authored by compact_pool_adapter. Only the two explicit W candidates execute;
canonical action fixtures, Writer, queue and source-order guards remain intact.
"""
import ast
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

ROOT = next(p for p in Path(__file__).resolve().parents
            if (p / "runtime/cataphract-fast-export-20261102/action_export.py").is_file())
FAST = ROOT / "runtime/cataphract-fast-export-20261102"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(FAST))
import action_export as canonical
import test_adaptive_action as fixture
import test_action_export as actions


def candidate(name):
    spec = importlib.util.spec_from_file_location("cleanup_candidate_" + name, HERE / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


subject = candidate("action_export")
policy = candidate("action_export_readback")
for name in ("HERE", "ROOT", "WORK", "NATIVE", "FAST", "PROTECTED_BANK", "FROZEN"):
    setattr(subject, name, getattr(canonical, name))


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


class JournalTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "cleanup.jsonl"

    def test_lazy_default_and_repeated_close_emit_no_file(self):
        sink = subject.CleanupProgress(self.path)
        self.assertFalse(self.path.exists())
        sink.close(); sink.close(); sink("ignored", "before")
        self.assertFalse(self.path.exists())
        self.assertEqual(sink.report(), dict(rows=0, bytes=0, errors=[], closed=True))

    def test_exact_jsonl_sequence_and_byte_accounting(self):
        sink = subject.CleanupProgress(self.path)
        sink("pool", "before"); sink("pool", "after"); sink.close()
        actual = rows(self.path)
        self.assertEqual([(r["sequence"], r["stage"], r["event"]) for r in actual],
                         [(0, "pool", "before"), (1, "pool", "after")])
        self.assertTrue(all(type(r["monotonic_seconds"]) is float for r in actual))
        self.assertEqual(sink.report(), dict(rows=2, bytes=self.path.stat().st_size,
                                            errors=[], closed=True))

    def test_32_row_limit_records_one_error_and_stops_writing(self):
        sink = subject.CleanupProgress(self.path)
        for _ in range(34): sink("x", "before")
        sink.close()
        self.assertEqual(len(rows(self.path)), 32)
        self.assertEqual(sink.rows, 32)
        self.assertLessEqual(self.path.stat().st_size, 16384)
        self.assertEqual(len(sink.errors), 1)
        self.assertIn("bound", sink.errors[0])

    def test_byte_bound_refuses_before_creating_or_writing(self):
        sink = subject.CleanupProgress(self.path)
        with patch.object(subject.json, "dumps", return_value="x" * 16384):
            sink("x", "before")
        sink.close()
        self.assertFalse(self.path.exists())
        self.assertEqual(sink.rows, 0)
        self.assertEqual(len(sink.errors), 1)

    def test_existing_file_is_preserved_and_io_failure_does_not_escape(self):
        self.path.write_bytes(b"foreign\n")
        sink = subject.CleanupProgress(self.path)
        sink("pool", "before"); sink("pool", "after"); sink.close()
        self.assertEqual(self.path.read_bytes(), b"foreign\n")
        self.assertEqual((sink.rows, len(sink.errors)), (0, 1))

    def test_fsync_failure_is_recorded_once_and_close_still_runs(self):
        sink = subject.CleanupProgress(self.path)
        with patch.object(subject.os, "fsync", side_effect=OSError("diagnostic fsync failed")):
            sink("pool", "before"); sink("pool", "after")
        sink.close()
        self.assertTrue(sink.closed)
        self.assertTrue(sink.stream.closed)
        self.assertEqual(len(sink.errors), 1)
        self.assertIn("diagnostic fsync failed", sink.errors[0])


class ActionCleanupTests(unittest.TestCase):
    recipe = fixture.AdaptiveTests.recipe
    capture = fixture.AdaptiveTests.capture
    client = fixture.AdaptiveTests.client
    writer = fixture.AdaptiveTests.writer
    exporter = fixture.AdaptiveTests.exporter
    folder = fixture.AdaptiveTests.folder
    assert_closed = fixture.AdaptiveTests.assert_closed
    request = fixture.AdaptiveTests.request
    adaptive = fixture.AdaptiveTests.adaptive

    def setUp(self):
        replacement = patch.object(fixture, "subject", subject)
        replacement.start(); self.addCleanup(replacement.stop)
        fixture.AdaptiveTests.setUp(self)

    def test_default_none_creates_no_journal_and_preserves_existing_proof_order(self):
        value = self.exporter()
        self.assertIsNone(value.cleanup_progress)
        result = value.run(1)
        self.assertTrue(result["complete"])
        self.assertNotIn("cleanup_progress", result)
        self.assertEqual(self.stages, ["before-construction", "after-construction", "before-close", "final-close"])
        self.assertFalse(list(value.attempt.glob("*CLEANUP*")))
        self.assert_closed()

    def test_positive_resident_yield_marks_existing_cleanup_before_checkpoint(self):
        owner = self
        class Requested(fixture.phase.PhaseExporter):
            def export_phase(self, phase, frame):
                if phase == 1: owner.request()
                return super().export_phase(phase, frame)
        value = self.adaptive(phase_factory=Requested)
        value.resident_phase_commits = True
        path = self.outputs / "positive_cleanup.jsonl"
        value.cleanup_progress = subject.CleanupProgress(path)
        result = value.run(3)
        self.assertTrue(result["complete"])
        self.assertTrue(result["yielded_for_memory"])
        self.assertEqual(result["phase_end"], 1)
        self.assertEqual(subject.read(self.folder / "progress.json")["phases_done"], 1)
        self.assertEqual(result["cleanup_errors"], [])
        events = [(r["stage"], r["event"]) for r in rows(path)]
        self.assertEqual(events, [(stage, event) for stage in
            ("source_guard", "verify_resident_yield", "writers", "shadow", "capture", "final_check", "verify_final")
            for event in ("before", "after")])
        self.assertEqual(result["cleanup_progress"]["rows"], len(events))
        self.assertEqual(self.stages, ["before-construction", "after-construction",
                                      "before-resident-yield-close", "final-close"])
        self.assertTrue(subject.read(self.gate_root / "MEMORY_QUIESCED.json")["checkpoint"])
        self.assert_closed()

    def test_full_32_marker_normal_positive_and_late_close_yields_keep_credit_without_duplicates(self):
        for mode in ("normal", "phase_yield", "late_close_yield"):
            yielded = mode != "normal"
            with self.subTest(mode=mode):
                # Separate real phase/Writer/pressure namespaces. Readback and
                # metadata are explicit IO fakes; their marker routes also have
                # the actual scope/Capture AST controls below.
                case = ActionCleanupTests()
                case.setUp()
                try:
                    class Requested(fixture.phase.PhaseExporter):
                        def export_phase(self, phase, frame):
                            if mode == "phase_yield" and phase == 1: case.request()
                            return super().export_phase(phase, frame)
                    value = case.adaptive(phase_factory=Requested)
                    value.resident_phase_commits = True
                    path = case.outputs / "full_cleanup.jsonl"
                    sink = subject.CleanupProgress(path)
                    value.cleanup_progress = sink
                    backends = []
                    class Readback:
                        def __init__(self):
                            self.entered = self.closed = False
                            self.record = {}; self.close_calls = 0; self.heavy_closes = 0
                        def __enter__(self): self.entered = True; return self
                        def close(self):
                            self.close_calls += 1
                            if self.closed: return
                            for stage in ("readback_source", "readback_execution",
                                          "readback_images", "readback_verify_inputs"):
                                sink(stage, "before"); sink(stage, "after")
                            self.closed = True; self.heavy_closes += 1
                            self.record["complete"] = True
                            if mode == "late_close_yield": case.request()
                    def readback(*args):
                        result = Readback(); backends.append(result); return result
                    value.readback_factory = readback
                    make_capture = value.capture_factory
                    def capture(item):
                        result = make_capture(item); original_close = result.close
                        def close():
                            sink("capture_pool", "before")
                            receipt = original_close()
                            sink("capture_pool", "after")
                            sink("snapshot_clear", "before"); sink("snapshot_clear", "after")
                            return receipt
                        result.close = close
                        return result
                    value.capture_factory = capture
                    class Option:
                        scope = None
                        def finish(self): pass
                        def report(self): return {"finished": True}
                        def publish(self, path): subject.save(path, self.report())
                    class Images:
                        def begin_bookend(self): return {}
                        def finish_bookend(self): return {"preserved": True}
                    value.metadata_finish = subject.MetadataFinalizer(Option(), case.outputs / "metadata.json",
                                                                      images_factory=lambda cap: Images())
                    result = value.run(3 if mode == "phase_yield" else 1)
                    self.assertTrue(result["complete"])
                    self.assertEqual(result.get("yielded_for_memory", False), yielded)
                    self.assertEqual(result["phase_end"], 1)
                    self.assertEqual(subject.read(case.folder / "progress.json")["phases_done"], 1)
                    self.assertEqual(result["cleanup_errors"], [])
                    self.assertEqual(result["cleanup_progress"]["errors"], [])
                    trace = [(r["stage"], r["event"]) for r in rows(path)]
                    self.assertEqual(len(trace), 32)
                    self.assertLessEqual(sink.rows, 32)
                    self.assertLessEqual(sink.bytes, 16384)
                    self.assertNotIn(("readback_retry", "before"), trace)
                    self.assertEqual(trace.count(("readback", "before")), 1)
                    self.assertEqual(trace.count(("readback", "after")), 1)
                    close_calls = 3 if mode == "late_close_yield" else 2
                    self.assertEqual((len(backends), backends[0].close_calls, backends[0].heavy_closes),
                                     (1, close_calls, 1))
                    self.assert_closed()
                    case.assert_closed()
                    ack = case.gate_root / "MEMORY_QUIESCED.json"
                    self.assertEqual(ack.exists(), yielded)
                finally:
                    case.doCleanups()

    def test_journal_error_never_masks_original_phase_error_or_leaks_resources(self):
        primary = RuntimeError("actual phase failure")
        class Broken(actions.FinitePhase):
            def export_phase(self, phase, frame): raise primary
        value = self.exporter(phase_factory=Broken)
        blocked = self.outputs / "blocked_journal"; blocked.mkdir()
        value.cleanup_progress = subject.CleanupProgress(blocked)
        with self.assertRaises(RuntimeError) as caught: value.run(1)
        self.assertIs(caught.exception, primary)
        end = subject.read(value.attempt / "END.json")
        self.assertFalse(end["complete"])
        self.assertTrue(any("cleanup_progress:" in error for error in end["cleanup_errors"]))
        self.assertFalse((self.folder / "progress.json").exists())
        self.assert_closed()

    def test_constructor_rejects_untyped_cleanup_callback(self):
        constructor = subject.ActionExporter
        with patch.object(subject, "ActionExporter", lambda *a, **k: constructor(*a, **k, cleanup_progress=lambda *a: None)):
            with self.assertRaisesRegex(RuntimeError, "Explicit cleanup journal"):
                self.exporter()

    def test_main_allocates_journal_only_in_cooperative_branch(self):
        tree = ast.parse(Path(subject.__file__).read_bytes())
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        assignment = next(n for n in ast.walk(main) if isinstance(n, ast.Assign)
                          and any(isinstance(t, ast.Name) and t.id == "cleanup_progress" for t in n.targets))
        self.assertIsInstance(assignment.value, ast.IfExp)
        self.assertEqual(ast.unparse(assignment.value.test), "args.cooperative_memory")
        self.assertEqual(ast.unparse(assignment.value.orelse), "None")


class ReadbackAndCaptureTests(unittest.TestCase):
    def scope(self, marker=None, failure=None):
        events = []
        source = {"source": "sealed source"}
        def verify():
            events.append("source.verify")
            if failure is not None: raise failure
            return dict(source)
        wrapper = NS(readback_capture=NS(render_backend=None, images=NS(keys={})), verify=verify)
        execution = NS(action="lance_walk", receipt=lambda: events.append("execution.receipt") or {},
                       verify=lambda stage: events.append("execution.verify") or {"complete": True})
        class Images:
            def __init__(self, *a, **k): pass
            def begin_bookend(self): return {}
            def finish_bookend(self): events.append("images.finish"); return {"preserved": True}
        class Scope:
            def __init__(self, cap, arm, pre_close, entry): self.pre_close = pre_close
        modules = {"action_readback": NS(ActionPoolReadback=Scope,
                    validate_entry=lambda *a: events.append("validate_entry")),
                   "image_residency": NS(ImageResidency=Images)}
        with patch.dict(sys.modules, modules):
            result = policy.action_scope(wrapper, source, bpy=NS(data=NS(images=[], materials=[]), context=NS(scene=None)),
                execution=execution, source_ref="a" * 40, identity=lambda: "identity",
                verify_inputs=lambda stage: events.append("verify_inputs"), cleanup_progress=marker)
        events.clear()
        return result, events

    def test_preclose_markers_surround_unchanged_source_execution_image_input_order(self):
        marked = []
        scope, events = self.scope(lambda stage, event: marked.append((stage, event)))
        scope.pre_close()
        self.assertEqual(events, ["source.verify", "execution.verify", "execution.receipt",
                                  "validate_entry", "images.finish", "verify_inputs"])
        self.assertEqual(marked, [(stage, event) for stage in
            ("readback_source", "readback_execution", "readback_images", "readback_verify_inputs")
            for event in ("before", "after")])
        default, unmarked = self.scope(); default.pre_close()
        self.assertEqual(unmarked, events)

    def test_preclose_primary_failure_keeps_unfinished_marker_without_later_stages(self):
        marked = []; primary = RuntimeError("source bookend failure")
        scope, events = self.scope(lambda stage, event: marked.append((stage, event)), primary)
        with self.assertRaises(RuntimeError) as caught: scope.pre_close()
        self.assertIs(caught.exception, primary)
        self.assertEqual(events, ["source.verify"])
        self.assertEqual(marked, [("readback_source", "before")])

    def test_actual_capture_wrapper_marks_pool_before_numeric_snapshot_clear(self):
        tree = ast.parse(Path(subject.__file__).read_bytes())
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        node = next(n for n in main.body if isinstance(n, ast.ClassDef) and n.name == "Capture")
        events = []
        namespace = dict(cleanup_progress=lambda stage, event: events.append((stage, event)),
            need=subject.need, clear_owned_snapshot=lambda *a, **k: events.append("snapshot.clear") or {"complete": True},
            bpy=NS(data=NS(objects=[], meshes=[])), identity=lambda: "identity")
        exec(compile(ast.Module(body=[node], type_ignores=[]), subject.__file__, "exec"), namespace)
        wrapper = namespace["Capture"].__new__(namespace["Capture"])
        wrapper.capture = NS(matrices={}, points={}, triangles={}, close=lambda: events.append("pool.close") or {})
        wrapper.boundary = None
        self.assertEqual(wrapper.close(), {"complete": True})
        self.assertEqual(events, [("capture_pool", "before"), "pool.close", ("capture_pool", "after"),
                                  ("snapshot_clear", "before"), "snapshot.clear", ("snapshot_clear", "after")])


if __name__ == "__main__": unittest.main()
