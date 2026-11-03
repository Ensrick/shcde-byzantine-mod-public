"""Real guard/eviction helpers and graph/hash AST; fake Image RNA only."""
import ast
import importlib.util
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, HERE/filename)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


probe = module("guard_probe_test_subject", "guard_probe.py")
controls = module("guard_probe_actual_hash_controls", "test_guard_cache.py")


class Capture:
    def __init__(self, native, *, changed=False, checks=246):
        self.native, self.rows, self.reports = native, [], []
        self.calls, self.changed, self.checks = 0, changed, checks
        self.image = controls.Image()
        self.material = controls.material(self.image)

    def verify(self):
        self.calls += 1
        with controls.policy.ScopedImageBuffers(self.native, controls.Images) as images:
            for _ in range(self.checks//3):
                self.native.graph(self.material)
        self.reports.append(dict(stage="source-close", **images.report()))
        return dict(source={"scene": "unchanged.blend", "frames": [0, 1]},
                    geometry=True, renders=len(self.rows),
                    source_actions_sha256="changed" if self.changed and self.calls > 1 else "original",
                    cache_only_candidate={"image_scopes": self.reports})


class GuardProbeTests(unittest.TestCase):
    def setUp(self):
        self.native = controls.actual_native_helpers()
        self.original = self.native.sha_image
        self.identity = lambda: ("unchanged.blend", (("Scene", 123),))

    def test_actual_graph_guard_values_exact_and_all246_checks_preserved(self):
        capture = Capture(self.native)
        result = probe.measure_guards(capture, self.native, controls.subject.ReadOnlyImageHashScope,
                                      self.identity)
        self.assertTrue(result["passed"])
        self.assertTrue(all(result["checks"].values()))
        self.assertEqual(result["baseline"], result["candidate"])
        self.assertEqual(result["guard_scope"]["logical_hash_calls"], 246)
        self.assertEqual(result["guard_scope"]["original_hash_calls"], 1)
        self.assertEqual(result["guard_scope"]["reused_hash_calls"], 245)
        self.assertEqual(result["guard_scope"]["retained_image_references"], 0)
        self.assertEqual((capture.image.decodes, capture.image.evictions), (247, 247))
        self.assertEqual(len(result["baseline_diagnostics"]["image_scopes"]), 1)
        self.assertEqual(len(result["candidate_diagnostics"]["image_scopes"]), 2)
        self.assertIs(self.native.sha_image, self.original)

    def test_changed_source_field_is_not_removed_as_diagnostics(self):
        result = probe.measure_guards(Capture(self.native, changed=True), self.native,
                                      controls.subject.ReadOnlyImageHashScope, self.identity)
        self.assertFalse(result["passed"])
        self.assertFalse(result["checks"]["source_guard_values_exact"])
        self.assertTrue(result["checks"]["source_guard_keys_exact"])
        self.assertTrue(result["checks"]["every_logical_image_check_preserved"])

    def test_missing_logical_checks_refuse_even_if_guard_values_equal(self):
        result = probe.measure_guards(Capture(self.native, checks=243), self.native,
                                      controls.subject.ReadOnlyImageHashScope, self.identity)
        self.assertFalse(result["passed"])
        self.assertFalse(result["checks"]["every_logical_image_check_preserved"])
        self.assertTrue(result["checks"]["source_guard_values_exact"])

    def test_guard_failure_restores_original_adapter_and_preserves_exception(self):
        capture = Capture(self.native)
        original_verify = capture.verify
        def verify():
            if capture.calls:
                self.native.graph(capture.material)
                raise ValueError("native guard failed")
            return original_verify()
        capture.verify = verify
        with self.assertRaisesRegex(ValueError, "native guard failed"):
            probe.measure_guards(capture, self.native, controls.subject.ReadOnlyImageHashScope,
                                 self.identity)
        self.assertIs(self.native.sha_image, self.original)

    def test_split_removes_only_explicit_existing_diagnostics_and_freezes_mutable_report(self):
        value = dict(geometry=True, unknown="must compare", cache_only_candidate={"image_scopes": [{}]})
        guard, diag = probe.split_guard(value)
        self.assertEqual(guard, dict(geometry=True, unknown="must compare"))
        value["cache_only_candidate"]["image_scopes"].append({"later": True})
        self.assertEqual(len(diag["image_scopes"]), 1)
        with self.assertRaises(KeyError): probe.split_guard(dict(geometry=True))
        with self.assertRaises(RuntimeError): probe.split_guard(dict(cache_only_candidate={}))

    def test_main_token_precedes_source_imports_and_worker_has_no_render_or_snapshot_call(self):
        tree = ast.parse((HERE/"guard_probe.py").read_text(encoding="utf-8"))
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        calls = [n for n in ast.walk(main) if isinstance(n, ast.Call)]
        gate = next(n.lineno for n in calls if ast.unparse(n.func) == "await_start")
        for node in ast.walk(tree):
            if isinstance(node, ast.Import) and any(a.name == "bpy" for a in node.names):
                self.assertGreater(node.lineno, gate)
            if isinstance(node, ast.ImportFrom) and node.module in {
                    "selective", "source_refs", "guard_cache", "view_probe"}:
                self.assertGreater(node.lineno, gate)
        names = [ast.unparse(n.func) for n in calls]
        self.assertFalse(any("render.render" in name or name.endswith(".snapshot") for name in names))
        self.assertIn("measure_guards", names)
        self.assertIn("committed_helpers", names)
        self.assertEqual(probe.GUARD_REF, "37e1a8dd3")
        self.assertEqual(probe.EXPECTED_IMAGE_CHECKS, 246)


if __name__ == "__main__": unittest.main()
