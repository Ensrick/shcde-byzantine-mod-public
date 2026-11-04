"""Whole-Snapshot fixture entry/protocol controls; real RNA is Root's gate."""
import ast
import hashlib
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest

import catalogue_snapshot_api_probe as subject


class WholeSnapshotFixtureTests(unittest.TestCase):
    def test_file_slot_identity_uses_socket_names_and_slot_paths_without_slot_name(self):
        class FileSlot:
            path = "native_rgba_"
            bl_rna = NS(identifier="NodeOutputFileSlotFile")
            @property
            def name(self): raise AttributeError("NodeOutputFileSlotFile has no name")
        node = NS(inputs=[NS(name="rgba")], file_slots=[FileSlot()],
            format=NS(file_format="OPEN_EXR", color_mode="RGBA", color_depth="32", exr_codec="ZIP"))
        row = subject.output_identity(node)
        self.assertEqual(row["inputs"], ["rgba"])
        self.assertEqual(row["paths"], ["native_rgba_"])
        self.assertEqual(row["slot_rna"], ["NodeOutputFileSlotFile"])

    def test_actual_fixture_source_closes_writer_and_source_before_real_snapshot_load(self):
        tree = ast.parse(inspect.getsource(subject.run_fixture))
        calls = list(node for node in ast.walk(tree) if isinstance(node, ast.Call))
        def first(name, owner=None):
            matches = [node.lineno for node in calls if (isinstance(node.func, ast.Name)
                and owner is None and node.func.id == name) or (isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name) and node.func.value.id == owner and node.func.attr == name)]
            self.assertTrue(matches, (name, owner))
            return min(matches)
        self.assertLess(first("close", "builder"), first("close_source"))
        self.assertLess(first("close_source"), first("from_fixture", "VerifiedAPIBundle"))
        self.assertLess(first("from_fixture", "VerifiedAPIBundle"), first("from_verified_api_bundle", "CatalogueSnapshot"))
        self.assertLess(first("from_verified_api_bundle", "CatalogueSnapshot"), first("load", "snapshot"))
        self.assertLess(first("load", "snapshot"), first("copy_material", "snapshot"))
        self.assertLess(first("copy_material", "snapshot"), first("close", "snapshot"))

    def test_fixture_does_not_include_renderer_or_device_query_calls(self):
        tree = ast.parse(Path(subject.__file__).read_text())
        names = [node.func.attr for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)]
        self.assertNotIn("render", names)
        self.assertNotIn("get_devices", names)
        self.assertNotIn("run", names)

    def test_frame_writer_uses_the_production_stored_npz_container(self):
        tree = ast.parse(inspect.getsource(subject.write_bundle))
        calls = [node.func.attr for node in ast.walk(tree) if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "np"]
        self.assertEqual(calls, ["savez"])

    def test_written_json_pin_is_the_actual_pretty_file_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"input.json"
            value = dict(synthetic=True, cases=list("ABC"))
            pin = subject.publish(path, value)
            self.assertEqual(json.loads(path.read_text()), value)
            self.assertEqual(pin, dict(bytes=path.stat().st_size,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
            self.assertNotEqual(pin["sha256"], subject.digest(value))

    def test_actual_cold_fixture_entry_reaches_real_pin_gate_before_start(self):
        environment = dict(os.environ)
        environment.pop("PYTHONPATH", None); environment.pop("PYTHONHOME", None)
        code = ("import os,runpy,sys;from pathlib import Path;"
            "worker=sys.argv.pop(1);fast=Path(worker).parent.resolve();"
            "assert all(Path(p).resolve()!=fast for p in sys.path);"
            "assert 'hybrid_batch_probe' not in sys.modules;"
            "assert 'bpy' not in sys.modules;assert 'PYTHONPATH' not in os.environ;"
            "runpy.run_path(worker,run_name='__main__')")
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            result = subprocess.run([sys.executable, "-I", "-B", "-c", code,
                str(Path(subject.__file__).resolve()), "--", "--source-ref", "invalid",
                "--start-token", str(directory/"START.json"), "--out", str(directory/"out")],
                cwd=directory, env=environment, capture_output=True, text=True, timeout=20)
            self.assertEqual(list(directory.iterdir()), [])
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("ModuleNotFoundError", result.stderr)
        self.assertIn("hybrid_batch_probe.py", result.stderr)
        self.assertIn("A complete committed source reference is required", result.stderr)


if __name__ == "__main__": unittest.main()
