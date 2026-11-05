"""Tiny cleanup fixture entry/ownership contracts; no native process or API."""
import ast
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import bounded_mesh_cleanup_probe as subject


class TinyGateTests(unittest.TestCase):
    def test_actual_pool_methods_refuse_protected_borrowed_and_repeated_registration(self):
        methods = subject.pool_methods()
        mesh = NS(as_pointer=lambda: 10)
        cap = NS(_protected={"meshes": {10}}, _owned={"meshes": {}}, sources={}, clones={},
            render_catalog=NS(borrowed_ids=lambda: dict(meshes={11}, objects=set())))
        with self.assertRaises(RuntimeError): methods["_own"](cap, "meshes", mesh)
        with self.assertRaises(RuntimeError): methods["_own"](cap, "meshes", NS(as_pointer=lambda: 11))
        fresh = NS(as_pointer=lambda: 12)
        self.assertIs(methods["_own"](cap, "meshes", fresh), fresh)
        with self.assertRaises(RuntimeError): methods["_own"](cap, "meshes", fresh)
        cap.sources = {"source": NS(data=mesh)}
        self.assertEqual(methods["_protected_geometry"](cap), {10, 11})

    def test_active_hold_is_checked_before_any_start_budget_or_native_import(self):
        import resource_safety
        arguments = ["probe", "--source-ref", "invalid", "--start-token", "unused", "--out", "unused"]
        with patch.object(subject.sys, "argv", arguments), \
                patch.object(resource_safety, "require_released_hold", side_effect=RuntimeError("expected HOLD")):
            with self.assertRaisesRegex(RuntimeError, "expected HOLD"): subject.main()

    def test_oversized_job_refuses_before_output_sampler_or_bpy(self):
        import resource_safety
        arguments = ["probe", "--source-ref", "a"*40, "--start-token", "unused", "--out", "unused"]
        sampler = NS(calls=0)
        def forbidden_sampler(): raise AssertionError("Sampler after oversized Job")
        frontend = NS(pin_sources=lambda *args, **kw: {}, current_memory_sampler=forbidden_sampler)
        assembly = NS(await_budget=lambda path: subject.MAX_JOB_BYTES+1)
        with patch.object(subject.sys, "argv", arguments), \
                patch.object(resource_safety, "require_released_hold"), \
                patch.dict("sys.modules", {"hybrid_batch_probe": frontend, "assembly_probe": assembly}):
            with self.assertRaisesRegex(RuntimeError, "512MiB"): subject.main()

    def test_no_actor_render_save_or_gpu_query_and_exact_tiny_limit(self):
        tree = ast.parse(Path(subject.__file__).read_text(encoding="utf8"))
        calls = {node.func.attr for node in ast.walk(tree) if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)}
        self.assertTrue(calls.isdisjoint({"render", "open_mainfile", "save_mainfile", "save_as_mainfile",
            "get_devices", "refresh_devices"}))
        self.assertEqual(subject.MAX_JOB_BYTES, 512*2**20)
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
        gate = next(index for index, node in enumerate(main.body) if isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name)
            and node.value.func.id == "require_released_hold")
        native = next(index for index, node in enumerate(main.body) if isinstance(node, ast.Import)
            and any(name.name == "bpy" for name in node.names))
        self.assertLess(gate, native)


if __name__ == "__main__": unittest.main()
