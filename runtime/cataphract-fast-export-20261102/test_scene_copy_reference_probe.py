"""Pointer classification, cleanup setter and cold-entry controls; no Blender."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import scene_copy_reference_probe as subject


class ID:
    def __init__(self, p, name="id", **values):
        self.p, self.name = p, name
        self.bl_rna = NS(identifier="Scene")
        self.__dict__.update(values)
    def as_pointer(self): return self.p


def observation():
    def scene(p, tree, node):
        return dict(pointer=p, tree=dict(pointer=tree, embedded=True),
            nodes=[dict(pointer=node, type="R_LAYERS", id_data_pointer=tree, scene=dict(pointer=p))], links=[])
    return dict(source=scene(1, 10, 100), copy=scene(2, 20, 200))


class ReferenceTests(unittest.TestCase):
    def test_classification_uses_native_pointer_and_reports_python_identity_separately(self):
        source, copied = ID(1), ID(2)
        for value, category, is_source, is_copy in ((None, "none", False, False),
                (source, "source", True, False), (copied, "copy", False, True),
                (ID(1), "source", False, False), (ID(2), "copy", False, False),
                (ID(99), "foreign", False, False)):
            with self.subTest(category=category, pointer=subject.pointer(value)):
                row = subject.reference_record(value, source, copied)
                self.assertEqual(row["native_classification"], category)
                self.assertIs(row["python_is_source"], is_source)
                self.assertIs(row["python_is_copy"], is_copy)

    def test_independence_guard_does_not_promote_any_reference_category(self):
        for category in ("none", "source", "copy", "foreign"):
            value = observation()
            value["copy"]["nodes"][0]["scene"] = dict(native_classification=category)
            result = subject.guard_independent_copy(value)
            self.assertTrue(result["complete"])
            self.assertFalse(result["reference_category_accepted_for_production"])

    def test_shared_scene_tree_node_or_wrong_embedded_owner_refuses(self):
        for fault in ("scene", "tree", "node", "node_owner", "embedded", "extra_node", "source_reference"):
            value = observation()
            if fault == "scene": value["copy"]["pointer"] = value["source"]["pointer"]
            elif fault == "tree": value["copy"]["tree"]["pointer"] = value["source"]["tree"]["pointer"]
            elif fault == "node": value["copy"]["nodes"][0]["pointer"] = value["source"]["nodes"][0]["pointer"]
            elif fault == "node_owner": value["copy"]["nodes"][0]["id_data_pointer"] = 999
            elif fault == "embedded": value["copy"]["tree"]["embedded"] = False
            elif fault == "extra_node": value["copy"]["nodes"].append(deepcopy(value["copy"]["nodes"][0]))
            else: value["source"]["nodes"][0]["scene"]["pointer"] = 999
            with self.subTest(fault=fault), self.assertRaises(RuntimeError):
                subject.guard_independent_copy(value)

    def test_cleanup_normalization_mutates_only_the_exact_new_copied_node(self):
        source, copied = ID(1), ID(2)
        source_tree, copied_tree = ID(10), ID(20)
        source_node = ID(100, scene=source, id_data=source_tree)
        copied_node = ID(200, scene=source, id_data=copied_tree)
        source_tree.nodes, copied_tree.nodes = [source_node], [copied_node]
        source.node_tree, copied.node_tree = source_tree, copied_tree
        owner = NS(owned={"scenes": {1: source, 2: copied}}, before={"scenes": {}})
        row = subject.normalize_owned_copy(source, copied, owner, observation())
        self.assertIs(source_node.scene, source)
        self.assertIs(copied_node.scene, copied)
        self.assertEqual(row["before"]["native_classification"], "source")
        self.assertEqual(row["after"]["native_classification"], "copy")

    def test_wrong_copied_node_identity_refuses_before_setter(self):
        source, copied, tree = ID(1), ID(2), ID(20)
        node = ID(201, scene=source, id_data=tree)
        tree.nodes = [node]; copied.node_tree = tree
        owner = NS(owned={"scenes": {1: source, 2: copied}}, before={"scenes": {}})
        with self.assertRaisesRegex(RuntimeError, "identity changed"):
            subject.normalize_owned_copy(source, copied, owner, observation())
        self.assertIs(node.scene, source)

    def test_raw_receipt_is_fsynced_before_atomic_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"RAW.json"
            replace = Path.replace
            seen = []
            with patch.object(subject.os, "fsync", wraps=subject.os.fsync) as sync:
                def record(source, destination):
                    seen.append(sync.call_count)
                    return replace(source, destination)
                with patch.object(Path, "replace", record): pin = subject.publish(path, observation())
            self.assertEqual(seen, [1])
            self.assertEqual(json.loads(path.read_text()), observation())
            self.assertEqual(pin, dict(bytes=path.stat().st_size,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
            self.assertNotEqual(pin["sha256"], subject.digest(observation()))

    def test_actual_cold_script_reaches_real_pin_gate_before_start_or_native_import(self):
        environment = dict(os.environ)
        environment.pop("PYTHONPATH", None); environment.pop("PYTHONHOME", None)
        code = ("import os,runpy,sys;from pathlib import Path;"
            "worker=sys.argv.pop(1);fast=Path(worker).parent.resolve();"
            "assert all(Path(p).resolve()!=fast for p in sys.path);"
            "assert 'hybrid_batch_probe' not in sys.modules;"
            "assert 'bpy' not in sys.modules;"
            "assert 'PYTHONPATH' not in os.environ;"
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
