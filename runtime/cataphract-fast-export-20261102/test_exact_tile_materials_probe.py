"""Cold entry and cleanup ownership boundaries; actual RNA stays Root's gate."""
import ast
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest

import exact_tile_materials_probe as subject


class Material:
    def __init__(self, pointer):
        self.pointer = pointer
        self.library = None
        self.use_fake_user = False
        self.use_extra_user = False
        self.users = 0

    def as_pointer(self):
        return self.pointer


def cleanup_fixture():
    owned = [Material(21), Material(22)]
    incoming, removed = {}, []
    class Materials:
        def remove(self, value, *, do_unlink):
            if do_unlink:
                raise AssertionError("Removal must not unlink a foreign owner")
            removed.append(value)
    bpy = NS(data=NS(materials=Materials(),
        user_map=lambda *, subset: {value: incoming.get(value, set()) for value in subset}))
    return bpy, owned, incoming, removed


class ExactTileMaterialProbeTests(unittest.TestCase):
    def test_actual_isolated_original_file_entry_reaches_source_pin_before_start_native_or_output(self):
        environment = dict(os.environ)
        environment.pop("PYTHONPATH", None); environment.pop("PYTHONHOME", None)
        worker = Path(subject.__file__).resolve()
        before = hashlib.sha256(worker.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            result = subprocess.run([sys.executable, "-I", "-B", str(worker), "--",
                "--source-ref", "deliberately-invalid", "--start-token", str(directory / "START.json"),
                "--out", str(directory / "output")], cwd=directory, env=environment,
                capture_output=True, text=True, timeout=20)
            self.assertEqual(list(directory.iterdir()), [])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("A complete committed source reference is required", result.stderr)
        self.assertIn("hybrid_batch_probe.py", result.stderr)
        self.assertNotIn("ModuleNotFoundError", result.stderr)
        self.assertNotIn("await_budget", result.stderr)
        self.assertEqual(hashlib.sha256(worker.read_bytes()).hexdigest(), before)

    def test_entire_derivative_batch_is_preflighted_before_any_owned_id_is_removed(self):
        def canonical(value, incoming, protected): protected.add(value.as_pointer())
        def fake_user(value, incoming, protected): value.use_fake_user = True
        def extra_user(value, incoming, protected): value.use_extra_user = True
        def positive_users(value, incoming, protected): value.users = 1
        def foreign_incoming(value, incoming, protected): incoming[value] = {object()}
        def linked_library(value, incoming, protected): value.library = object()
        for mutate in (canonical, fake_user, extra_user, positive_users, foreign_incoming, linked_library):
            with self.subTest(refusal=mutate.__name__):
                bpy, owned, incoming, removed = cleanup_fixture()
                protected, before = {100}, tuple(owned)
                mutate(owned[-1], incoming, protected)
                with self.assertRaisesRegex(RuntimeError, "foreign users"):
                    subject.release_derivatives(bpy, owned, protected)
                self.assertEqual(removed, [])
                self.assertEqual(tuple(owned), before)

    def test_successful_cleanup_removes_exact_declared_zero_user_ids_without_forced_unlink(self):
        bpy, owned, incoming, removed = cleanup_fixture()
        before = tuple(owned)
        protected = Material(100)
        result = subject.release_derivatives(bpy, owned, {protected.as_pointer()})
        self.assertEqual(tuple(removed), before)
        self.assertEqual(owned, [])
        self.assertNotIn(protected, removed)
        self.assertEqual(result, dict(complete=True, remaining_owned_ids=0))

    def test_native_fixture_has_no_render_or_gpu_query_calls(self):
        tree = ast.parse(Path(subject.__file__).read_text())
        attributes = {node.func.attr for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)}
        self.assertTrue({"render", "get_devices", "refresh_devices"}.isdisjoint(attributes))
        self.assertNotIn("bpy", sys.modules)


if __name__ == "__main__":
    unittest.main()
