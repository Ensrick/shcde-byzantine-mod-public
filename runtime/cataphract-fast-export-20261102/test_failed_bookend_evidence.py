"""Failure-evidence orchestration tests with explicit fake native/image IO.

Authored by compact_pool_adapter. These exercise actual W production methods,
canonical finite Writer fixtures and original exception propagation. They do
not decode an image, launch Blender, or qualify native image preservation.
"""
import hashlib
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
import test_action_export as actions
import test_adaptive_action as adaptive


def candidate(name, *, baseline=False):
    path = HERE / (("BASELINE_" if baseline else "") + name + ".py")
    spec = importlib.util.spec_from_file_location("failed_bookend_" + path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


subject = candidate("action_export")
policy = candidate("action_export_readback")
for name in ("HERE", "ROOT", "WORK", "NATIVE", "FAST", "PROTECTED_BANK", "FROZEN"):
    setattr(subject, name, getattr(canonical, name))


def failed_report(identifier):
    return dict(preserved=False, initial_node_image_bindings_equal=False,
                initial_node_binding_changed_count=1,
                initial_node_binding_changed_tree_ids=[identifier],
                binding_differences=[dict(tree=identifier, field="node_image", before="a", after="b")])


def assert_pin(test, proof, expected, *, scope, sequence):
    test.assertEqual(set(proof), {"scope", "path", "bytes", "sha256"})
    path = Path(proof["path"])
    raw = path.read_bytes()
    test.assertEqual(proof["scope"], scope)
    test.assertEqual(proof["bytes"], len(raw))
    test.assertEqual(proof["sha256"], hashlib.sha256(raw).hexdigest())
    test.assertEqual(path.name, f"IMAGE_BOOKEND_{sequence:02}_{scope}.json")
    test.assertEqual(json.loads(raw), dict(schema="cat-failed-image-bookend/1", scope=scope,
                                         sequence=sequence, report=expected))
    return path


class EvidenceSinkTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.sink = subject.CleanupProgress(self.directory / "CLEANUP_PROGRESS.jsonl")
        self.addCleanup(self.sink.close)

    def test_three_failed_proofs_are_distinct_exclusive_pinned_snapshots(self):
        originals = [failed_report(index) for index in (11, 12, 13)]
        for sequence, (scope, report) in enumerate(zip(("readback", "readback", "metadata"), originals)):
            proof = self.sink.persist_bookend(scope, report)
            assert_pin(self, proof, report, scope=scope, sequence=sequence)
        originals[0]["binding_differences"].clear()
        self.assertEqual(len(json.loads(Path(self.sink.image_bookends[0]["path"]).read_bytes())
                             ["report"]["binding_differences"]), 1)
        self.assertEqual(len({p["path"] for p in self.sink.report()["image_bookends"]}), 3)
        self.assertEqual(self.sink.errors, [])
        self.assertFalse(self.sink.path.exists())  # Evidence never invents a trace event.

    def test_exact_success_is_silent_and_does_not_consume_attempt_or_old_report_shape(self):
        self.assertIsNone(self.sink.persist_bookend("readback", {"preserved": True}))
        self.assertEqual(list(self.directory.iterdir()), [])
        self.assertNotIn("image_bookends", self.sink.report())
        assert_pin(self, self.sink.persist_bookend("readback", failed_report(1)), failed_report(1),
                   scope="readback", sequence=0)

    def test_guard_rejected_malformed_preserved_value_is_retained_without_reinterpretation(self):
        malformed = {"preserved": 1, "diagnostic": "existing guard rejects nonexact True"}
        assert_pin(self, self.sink.persist_bookend("metadata", malformed), malformed,
                   scope="metadata", sequence=0)

    def test_single_report_limit_refuses_without_writing(self):
        report = {"preserved": False, "detail": "x" * (256 * 1024)}
        self.assertIsNone(self.sink.persist_bookend("readback", report))
        self.assertEqual(list(self.directory.iterdir()), [])
        self.assertIn("Bounded image bookend", self.sink.errors[0])

    def test_four_attempt_and_one_mib_total_limits_are_bounded(self):
        report = {"preserved": False, "detail": "x" * (200 * 1024)}
        proofs = [self.sink.persist_bookend("readback", report) for _ in range(4)]
        self.assertTrue(all(proofs))
        self.assertLessEqual(sum(p["bytes"] for p in proofs), 1024 * 1024)
        self.assertTrue(all(p["bytes"] <= 256 * 1024 for p in proofs))
        self.assertIsNone(self.sink.persist_bookend("metadata", failed_report(5)))
        self.assertEqual(len(list(self.directory.glob("IMAGE_BOOKEND_*.json"))), 4)
        self.assertIn("four", self.sink.errors[-1])

    def test_foreign_file_is_never_overwritten_and_io_failure_is_recorded(self):
        foreign = self.directory / "IMAGE_BOOKEND_00_readback.json"
        foreign.write_bytes(b"foreign evidence\n")
        self.assertIsNone(self.sink.persist_bookend("readback", failed_report(1)))
        self.assertEqual(foreign.read_bytes(), b"foreign evidence\n")
        self.assertEqual(self.sink.image_bookends, [])
        self.assertEqual(len(self.sink.errors), 1)

    def test_invalid_scope_nonprimitive_report_and_closed_sink_refuse_without_getters(self):
        class NativeShell:
            def __getattribute__(self, name): raise AssertionError("Native getter forbidden")
        self.assertIsNone(self.sink.persist_bookend("../escape", failed_report(1)))
        self.assertIsNone(self.sink.persist_bookend("readback", NativeShell()))
        self.assertIsNone(self.sink.persist_bookend("readback", {"preserved": False, "value": float("nan")}))
        self.sink.close()
        self.assertIsNone(self.sink.persist_bookend("metadata", failed_report(1)))
        self.assertEqual(list(self.directory.iterdir()), [])


def readback_scope(sink, *, report, error=None, last_report=None):
    """Actual action_scope; only manager/native fingerprint dependencies fake."""
    events = []
    source = {"source": "sealed source"}
    wrapper = NS(readback_capture=NS(render_backend=None, images=NS(keys={})),
                 verify=lambda: events.append("source") or source)
    execution = NS(action="lance_walk", receipt=lambda: {},
                   verify=lambda stage: events.append("execution") or {})
    class Images:
        def __init__(self, *a, **k): self.last_report = last_report
        def begin_bookend(self): return {}
        def finish_bookend(self):
            events.append("images")
            if error is not None: raise error
            return report
    class Scope:
        def __init__(self, cap, arm, pre_close, entry): self.pre_close = pre_close
    modules = {"action_readback": NS(ActionPoolReadback=Scope, validate_entry=lambda *a: None),
               "image_residency": NS(ImageResidency=Images)}
    with patch.dict(sys.modules, modules):
        scope = policy.action_scope(wrapper, source, bpy=NS(data=NS(images=[], materials=[]), context=NS(scene=None)),
            execution=execution, source_ref="a" * 40, identity=lambda: "identity",
            verify_inputs=lambda stage: events.append("verify_inputs"), cleanup_progress=sink)
    return scope, events


class ReadbackEvidenceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.sink = subject.CleanupProgress(self.directory / "trace.jsonl")
        self.addCleanup(self.sink.close)

    def test_returned_false_is_saved_before_unchanged_readback_guard_throws(self):
        report = failed_report(31)
        scope, events = readback_scope(self.sink, report=report)
        with self.assertRaisesRegex(RuntimeError, "Protected production image/node/payload bookend failed"):
            scope.pre_close()
        self.assertEqual(events, ["source", "execution", "images"])
        self.assertEqual(len(self.sink.image_bookends), 1)
        assert_pin(self, self.sink.image_bookends[0], report, scope="readback", sequence=0)

    def test_fingerprint_exception_retains_last_report_and_same_exception_object(self):
        report = dict(preserved=False, fingerprint_complete=False, diagnostic_error="getter failed")
        primary = RuntimeError("native fingerprint failure")
        scope, events = readback_scope(self.sink, report=None, error=primary, last_report=report)
        with self.assertRaises(RuntimeError) as caught: scope.pre_close()
        self.assertIs(caught.exception, primary)
        assert_pin(self, self.sink.image_bookends[0], report, scope="readback", sequence=0)

    def test_evidence_io_error_cannot_mask_original_fingerprint_exception(self):
        foreign = self.directory / "IMAGE_BOOKEND_00_readback.json"
        foreign.write_bytes(b"foreign\n")
        primary = RuntimeError("native fingerprint failure")
        scope, events = readback_scope(self.sink, report=None, error=primary, last_report=failed_report(32))
        with self.assertRaises(RuntimeError) as caught: scope.pre_close()
        self.assertIs(caught.exception, primary)
        self.assertEqual(foreign.read_bytes(), b"foreign\n")
        self.assertEqual(len(self.sink.errors), 1)

    def test_exception_without_last_report_is_original_and_does_not_invent_evidence(self):
        primary = RuntimeError("early native fingerprint failure")
        scope, events = readback_scope(self.sink, report=None, error=primary)
        with self.assertRaises(RuntimeError) as caught: scope.pre_close()
        self.assertIs(caught.exception, primary)
        self.assertEqual(self.sink.image_bookends, [])


class MetadataEvidenceTests(unittest.TestCase):
    recipe = actions.Tests.recipe
    capture = actions.Tests.capture
    client = actions.Tests.client
    writer = actions.Tests.writer
    exporter = actions.Tests.exporter
    folder = actions.Tests.folder
    assert_closed = actions.Tests.assert_closed

    def setUp(self):
        actions.Tests.setUp(self)
        replacement = patch.object(actions, "subject", subject)
        replacement.start(); self.addCleanup(replacement.stop)

    def failed_exporter(self, report, *, bookend_error=None, phase_error=None):
        value = self.exporter()
        if phase_error is not None:
            class Broken(actions.FinitePhase):
                def export_phase(self, phase, frame): raise phase_error
            value.phase_factory = Broken
        owner = self
        class Option:
            scope = None
            def finish(self):
                owner.assertTrue(all(c.closed for c in owner.captures))
                owner.assertTrue(all(c.closed for c in owner.clients))
                owner.assertEqual(owner.stages[-1], "final-close")
            def report(self): return {"restored": True}
            def publish(self, path): subject.save(path, self.report())
        class Images:
            def begin_bookend(self): self.last_report = None
            def finish_bookend(self):
                self.last_report = report
                if bookend_error is not None: raise bookend_error
                return report
        value.metadata_finish = subject.MetadataFinalizer(Option(), self.outputs / "metadata.json",
                                                         images_factory=lambda cap: Images())
        value.cleanup_progress = subject.CleanupProgress(self.outputs / "cleanup.jsonl")
        return value

    def test_failed_metadata_report_remains_in_end_and_file_without_checkpoint_credit(self):
        report = failed_report(41)
        value = self.failed_exporter(report)
        with self.assertRaisesRegex(RuntimeError, "cleanup/input verification failed"): value.run(1)
        end = subject.read(value.attempt / "END.json")
        self.assertIn("qualified_metadata_images", end)
        self.assertEqual(end["qualified_metadata_images"], report)
        self.assertFalse(end["complete"])
        self.assertFalse((self.folder / "progress.json").exists())
        self.assertEqual(end["qualified_metadata"], {"restored": True})
        proof = end["cleanup_progress"]["image_bookends"][0]
        assert_pin(self, proof, report, scope="metadata", sequence=0)
        self.assert_closed()

    def test_metadata_last_report_fallback_retains_evidence_and_primary_phase_error(self):
        report = dict(preserved=False, fingerprint_complete=False, diagnostic_error="metadata getter failed")
        primary = RuntimeError("primary phase failure")
        value = self.failed_exporter(report, bookend_error=RuntimeError("metadata fingerprint failed"), phase_error=primary)
        with self.assertRaises(RuntimeError) as caught: value.run(1)
        self.assertIs(caught.exception, primary)
        self.assertIsNone(value.metadata_finish.image_report)
        end = subject.read(value.attempt / "END.json")
        self.assertEqual(end["qualified_metadata_images"], report)
        self.assertFalse(end["complete"])
        self.assertFalse((self.folder / "progress.json").exists())
        assert_pin(self, end["cleanup_progress"]["image_bookends"][0], report, scope="metadata", sequence=0)
        self.assert_closed()


class StreamTimingForwardingTests(unittest.TestCase):
    recipe = adaptive.AdaptiveTests.recipe
    capture = adaptive.AdaptiveTests.capture
    client = adaptive.AdaptiveTests.client
    writer = adaptive.AdaptiveTests.writer
    exporter = adaptive.AdaptiveTests.exporter
    folder = adaptive.AdaptiveTests.folder
    assert_closed = adaptive.AdaptiveTests.assert_closed
    adaptive = adaptive.AdaptiveTests.adaptive

    def setUp(self):
        replacement = patch.object(adaptive, "subject", subject)
        replacement.start(); self.addCleanup(replacement.stop)
        adaptive.AdaptiveTests.setUp(self)

    def test_optional_exact_stream_timings_forward_to_end_and_provisional_only_when_present(self):
        timings = {"batches": [{"plan": 0, "render_seconds": 0.125, "read_seconds": 0.25}],
                   "source": "explicit fake phase report"}
        class TimingPhase(actions.FinitePhase):
            def __init__(self, *args, check=None, **kwargs): super().__init__(*args)
            def export_phase(self, phase, frame):
                row = super().export_phase(phase, frame)
                if phase == 0: row["stream_timings"] = timings
                return row
        for phase in (0, 1):
            value = self.adaptive(phase_factory=TimingPhase)
            value.resident_phase_commits = True
            result = value.run(1)
            self.assertTrue(result["complete"])
            end = subject.read(value.attempt / "END.json")
            provisional = subject.read(value.attempt / f"PHASE_{phase:06}.json")
            self.assertIsInstance(provisional["phase_seconds"], float)
            for row in (result["phase_seconds"][0], end["phase_seconds"][0], provisional):
                if phase == 0: self.assertEqual(row["stream_timings"], timings)
                else: self.assertNotIn("stream_timings", row)
            self.assert_closed()


if __name__ == "__main__": unittest.main()
