"""Prepared-cache and projection controls; no Blender/source loading."""
import ast
import copy
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("view_probe_candidate", HERE / "view_probe.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class Matrix:
    def __init__(self, values):
        self.values = values
    def __array__(self, dtype=None, copy=None):
        return np.array(self.values, dtype=dtype, copy=True)


class PreparedTests(unittest.TestCase):
    def data(self):
        return {"refs": {"values": (np.array([1., -0.], dtype=np.float32), Path("source.blend")),
                         "matrix": Matrix(np.eye(4).tolist()), "scalar": np.float32(.25)},
                "donors": {"fixed": [True, 1, .25, None, "name"]}}

    def receipt(self, hit):
        return dict(hit=hit, sha256="a"*64, bytes=20, namespace="root", dependency_sha256="b"*64,
                    dependency_manifest_sha256="b"*64)

    def test_second_native_get_is_actual_hit_with_discovery_blocked(self):
        calls = []
        def loader(*args, **kwargs):
            calls.append(kwargs)
            if len(calls) == 2:
                with self.assertRaisesRegex(RuntimeError, "native discovery"):
                    kwargs["discovery_context_factory"]()
            return self.data(), self.receipt(len(calls) == 2)
        data, proof = probe.verified_preparation(loader, "cache", "root", NS(sf=NS(Matrix=Matrix)), lambda: "scene")
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0], {})
        self.assertTrue(proof["second"]["hit"])
        self.assertTrue(proof["same_typed_values"])
        self.assertTrue(proof["scene_identity_unchanged"])
        self.assertIsNotNone(proof["cold_build_seconds"])

    def test_existing_first_hit_is_not_reported_as_a_cold_build(self):
        _, proof = probe.verified_preparation(lambda *a, **k: (self.data(), self.receipt(True)),
            "cache", "root", NS(sf=NS(Matrix=Matrix)), lambda: "scene")
        self.assertIsNone(proof["cold_build_seconds"])

    def test_cache_miss_modified_hash_typed_values_or_scene_refuses(self):
        for defect in ("miss", "hash", "data", "scene"):
            calls = []
            def loader(*a, **kw):
                calls.append(kw)
                data, receipt = self.data(), self.receipt(bool(kw))
                if kw:
                    if defect == "miss": receipt["hit"] = False
                    if defect == "hash": receipt["sha256"] = "c"*64
                    if defect == "data": data["donors"]["fixed"][1] = True
                return data, receipt
            identities = iter(("before", "after")) if defect == "scene" else iter(("same", "same"))
            with self.subTest(defect=defect), self.assertRaises(RuntimeError):
                probe.verified_preparation(loader, "cache", "root", NS(sf=NS(Matrix=Matrix)), lambda: next(identities))

    def test_typed_comparison_preserves_float_bits_arrays_and_container_types(self):
        data = self.data()
        self.assertTrue(probe.same_typed(data, copy.deepcopy(data), matrix_type=Matrix))
        for a, b in ((0., -0.), (1, True), ([1], (1,)),
                     (np.array([1], np.float32), np.array([1], np.float64))):
            self.assertFalse(probe.same_typed(a, b, matrix_type=Matrix))
        self.assertFalse(probe.same_typed(Matrix([[1, 2, 3], [4, 5, 6]]),
                                          Matrix([[1, 2], [3, 4], [5, 6]]), matrix_type=Matrix))
        with self.assertRaises(TypeError):
            probe.same_typed(NS(), NS(), matrix_type=Matrix)


class ProjectionTests(unittest.TestCase):
    def test_declared_commit_must_match_actual_worker_helpers(self):
        canonical = (HERE/"view_probe.py").read_bytes().replace(b"\r\n", b"\n")
        with patch.object(probe, "HELPERS", ("view_probe.py",)), \
                patch.object(probe.subprocess, "check_output", return_value=canonical) as git:
            result = probe.committed_helpers("a"*40)
            self.assertIn("view_probe.py", result)
            self.assertIn("a"*40+":runtime/cataphract-fast-export-20261102/view_probe.py", git.call_args.args[0])
        with patch.object(probe, "HELPERS", ("view_probe.py",)), \
                patch.object(probe.subprocess, "check_output", return_value=b"different"):
            with self.assertRaisesRegex(RuntimeError, "Uncommitted"):
                probe.committed_helpers("a"*40)

    def test_literal_full_projection_is_negative_when_over_budget(self):
        rows = [dict(snapshot_seconds=1., batch_seconds=5., packet_write_seconds=.2)]*2
        r = probe.project_full(rows, selected_cases=2, total_phases=1504, action_count=17,
            first_get_seconds=80., warm_get_seconds=.5, construction_seconds=5.)
        self.assertEqual(r["estimated_seconds"], 80+17*5.5+1504*(1+37*5.2))
        self.assertFalse(r["projected_render_only_under45"])
        self.assertFalse(r["full_budget_qualified"])

    def test_optimistic_partial_projection_still_does_not_certify_delivery(self):
        r = probe.project_full([dict(snapshot_seconds=.1, batch_seconds=.01, packet_write_seconds=0.)],
            selected_cases=2, total_phases=1504, action_count=17,
            first_get_seconds=1., warm_get_seconds=.1, construction_seconds=.1)
        self.assertTrue(r["projected_render_only_under45"])
        self.assertFalse(r["full_budget_qualified"])

    def test_asset_imports_follow_actual_worker_gate(self):
        tree = ast.parse((HERE/"view_probe.py").read_text(encoding="utf-8"))
        imports = {a.name.split(".")[0] for node in tree.body if isinstance(node, ast.Import) for a in node.names}
        imports |= {n.module.split(".")[0] for n in tree.body if isinstance(n, ast.ImportFrom)}
        self.assertTrue(imports.isdisjoint({"bpy", "numpy", "view_batch", "source_refs"}))
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        gate = next(i for i, n in enumerate(main.body) if isinstance(n, ast.Expr)
            and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Name) and n.value.func.id == "await_start")
        native = next(i for i, n in enumerate(main.body) if isinstance(n, ast.Import)
            and any(a.name == "bpy" for a in n.names))
        self.assertLess(gate, native)


if __name__ == "__main__":
    unittest.main()
