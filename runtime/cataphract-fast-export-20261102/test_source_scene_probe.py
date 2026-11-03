"""Saved-scene probe controls; native open/Job boundaries are named fakes.

The actual public scene_contract reader and streaming file signatures run here.
No Blender, actor constructor, evaluation, renderer or native memory is emulated.
"""
import ast
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

import source_scene_probe as probe


class Native:
    number = 100

    def __init__(self, name, **fields):
        Native.number += 1
        self.pointer, self.name = Native.number, name
        self.__dict__.update(fields)

    def as_pointer(self): return self.pointer


class Harness:
    def __init__(self, root, fault=None, budget=probe.MAX_JOB_BYTES):
        self.root, self.fault, self.events, self.budget = Path(root), fault, [], budget
        self.path = self.root / "art/cataphract/source/lance_walk.blend"
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b"controlled original saved source")
        self.item = dict(action="lance_walk", scene=self.path.relative_to(self.root).as_posix(),
                         source_bytes=self.path.stat().st_size, sha256=hashlib.sha256(self.path.read_bytes()).hexdigest())
        self.inputs = self.root / "inputs.json"
        self.inputs.write_text(json.dumps(dict(actions=[dict(action="other", scene="do not open"), self.item])))
        self.out = self.root / "_work/cataphract-fast-export-20261102/owned"
        self.token = self.root / "START"
        self.token.write_text(json.dumps(dict(jobCommitLimitBytes=budget)))
        animation = Native("empty animation container", action=None, drivers=[], nla_tracks=[])
        self.scene = Native("saved active scene", library=None, animation_data=animation,
                            sequence_editor=None, view_layers=[NS(name="saved layer")])
        self.bpy = NS(app=NS(background=True, version=(4, 4, 0), build_hash=b"05377985c527"),
                      context=NS(scene=self.scene))
        self.bpy.data = NS(filepath="", scenes=[self.scene], objects=[NS(type="MESH"), NS(type="MESH"), NS(type="LIGHT")],
                           meshes=[object()], materials=[object()], images=[], armatures=[object()],
                           actions=[object(), object()], libraries=[], collections=[object()])
        self.bpy.ops = NS(wm=NS(open_mainfile=self.open_source))

    def open_source(self, *, filepath, use_scripts):
        self.events.append("open exact source")
        if Path(filepath) != self.path or use_scripts is not False:
            raise AssertionError("Unexpected file or embedded-script execution")
        self.bpy.data.filepath = str(self.path if self.fault != "native path" else self.root / "foreign.blend")
        if self.fault == "source changed": self.path.write_bytes(b"changed while open")

    def run(self, *, out=None):
        harness = self
        def pins(*args, **kwargs):
            self.events.append("committed pins")
            if self.fault == "uncommitted": raise RuntimeError("uncommitted producer")
            return {str(path): "pinned" for path in kwargs["paths"]}
        def sampler():
            self.events.append("actual Job")
            actual = self.budget - 1 if self.fault == "Job mismatch" else self.budget
            return lambda: dict(job_limit_bytes=actual), dict(observed="actual Job boundary")
        class Execution:
            def __init__(self, root, ref, action):
                harness.events.append("execution pin")
                if action != "lance_walk": raise AssertionError("Wrong action")
            def verify(self, stage): harness.events.append(stage)
            def receipt(self): return dict(action="lance_walk", verified=True)
        class Stages:
            def __init__(self, path, sample): harness.events.append("stage logger")
            def __call__(self, name, **values): harness.events.append(name)
            def summary(self): return dict(samples=2, observed_job_peak_bytes=1234)
            def close(self): harness.events.append("stages closed")
        modules = {"bpy": self.bpy,
            "hybrid_batch_probe": NS(pin_sources=pins, source_paths=lambda: [],
                current_memory_sampler=sampler, StageLog=Stages),
            "execution_inputs": NS(ExecutionInputs=Execution),
            "material_probe": NS(await_start=lambda path: self.events.append("START"))}
        argv = ["probe", "--", "--source-ref", "a" * 40, "--out", str(out or self.out),
                "--start-token", str(self.token)]
        with patch.dict(sys.modules, modules), patch.object(probe, "ROOT", self.root), \
                patch.object(probe, "INPUTS", self.inputs), patch.object(sys, "argv", argv):
            probe.main()
        return json.loads((self.out / "SOURCE_SCENE.json").read_text())


class Tests(unittest.TestCase):
    def test_committed_start_and_actual_job_gates_precede_native_import(self):
        parsed = ast.parse(Path(probe.__file__).read_text())
        self.assertFalse(any(isinstance(value, ast.Import) and any(name.name == "bpy" for name in value.names)
                             for value in parsed.body))
        main = next(value for value in parsed.body if isinstance(value, ast.FunctionDef) and value.name == "main")
        native_import = next(value.lineno for value in main.body if isinstance(value, ast.Import)
                             and any(name.name == "bpy" for name in value.names))
        calls = {name: min(value.lineno for value in ast.walk(main) if isinstance(value, ast.Call)
                          and ast.unparse(value.func) == name)
                 for name in ("pin_sources", "await_start", "current_memory_sampler", "source_item")}
        self.assertLess(calls["pin_sources"], calls["await_start"])
        self.assertLess(calls["await_start"], calls["current_memory_sampler"])
        self.assertLess(calls["current_memory_sampler"], calls["source_item"])
        self.assertLess(calls["source_item"], native_import)
        job_guard = next(value for value in ast.walk(main) if isinstance(value, ast.Call)
                         and ast.unparse(value.func) == "need" and "job_limit_bytes" in ast.unparse(value))
        self.assertLess(job_guard.lineno, native_import)
        inspect = next(value for value in parsed.body if isinstance(value, ast.FunctionDef)
                       and value.name == "inspect_saved_scene")
        calls = [value.func for value in ast.walk(inspect) if isinstance(value, ast.Call)]
        self.assertFalse(any(isinstance(value, ast.Attribute) and value.attr in
            ("frame_set", "evaluated_depsgraph_get", "update", "render", "save_as_mainfile", "snapshot")
            for value in calls))
        self.assertFalse(any(isinstance(value, ast.Name) and value.id in
            ("Session", "FrozenPoseBuilder", "FrozenPoseLoader", "StagedNativeCapture") for value in calls))

    def test_source_item_selects_only_lance_walk_and_refuses_escape_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            harness = Harness(folder)
            with patch.object(probe, "ROOT", harness.root), patch.object(probe, "INPUTS", harness.inputs):
                item, path = probe.source_item()
                self.assertEqual(item, harness.item)
                self.assertEqual(path, harness.path)
                for value in ("../foreign.blend", "/absolute.blend", "art/cataphract/../../foreign.blend", "other.blend"):
                    harness.item["scene"] = value
                    harness.inputs.write_text(json.dumps(dict(actions=[harness.item])))
                    with self.subTest(value=value), self.assertRaises(RuntimeError): probe.source_item()

    def test_hash_is_streaming_and_detects_file_metadata_changes_during_read(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "source.blend"
            raw = b"bounded source" * 100
            path.write_bytes(raw)
            with patch.object(Path, "read_bytes", side_effect=AssertionError("Whole-file buffering is forbidden")):
                self.assertEqual(probe.file_signature(path), dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
        changing = NS(stat=Mock(side_effect=[NS(st_size=3, st_mtime_ns=1), NS(st_size=3, st_mtime_ns=2)]),
                      open=lambda mode: io.BytesIO(b"abc"))
        with self.assertRaisesRegex(RuntimeError, "changed while hashing"): probe.file_signature(changing)

    def test_wrong_version_or_hash_refuses_before_opening_source(self):
        with tempfile.TemporaryDirectory() as folder:
            harness = Harness(folder)
            for field, value in (("background", False), ("version", (4, 4, 1)), ("build_hash", b"wrong")):
                with self.subTest(field=field), patch.object(harness.bpy.app, field, value), self.assertRaises(RuntimeError):
                    probe.inspect_saved_scene(harness.bpy, harness.path, harness.item, lambda *a, **kw: None)
            for change in (dict(sha256="0" * 64), dict(source_bytes=1)):
                with self.subTest(change=change), self.assertRaisesRegex(RuntimeError, "bytes/SHA"):
                    probe.inspect_saved_scene(harness.bpy, harness.path, dict(harness.item, **change), lambda *a, **kw: None)
            self.assertNotIn("open exact source", harness.events)

    def test_saved_false_predicate_is_complete_observation_with_metadata_and_exact_bookends(self):
        with tempfile.TemporaryDirectory() as folder:
            harness = Harness(folder)
            before = harness.path.read_bytes()
            result = harness.run()
            self.assertTrue(result["complete"] and result["original_file_unchanged"])
            self.assertFalse(result["saved_active_scene_contract"]["original_guard_predicates"]["animation_data_is_none"])
            self.assertTrue(result["saved_active_scene_contract"]["animation_data"]["present"])
            self.assertEqual(result["source_file_before"], result["source_file_after"])
            self.assertEqual(result["file_final"], result["source_file_before"])
            self.assertEqual(harness.path.read_bytes(), before)
            self.assertEqual(result["loaded_data_counts"]["actions"], 2)
            self.assertEqual(result["loaded_object_types"], dict(MESH=2, LIGHT=1))
            self.assertEqual(result["stage_memory"], dict(samples=2, observed_job_peak_bytes=1234))
            self.assertFalse(result["constructor_live_scene_verified"] or result["factory_main_return_claimed"])
            self.assertFalse(result["promoted"] or result["quality_equivalence_verified"])
            self.assertEqual([result[name] for name in ("explicit_evaluation_calls", "snapshots", "render_attempts", "saves")], [0] * 4)
            self.assertEqual(harness.events.count("open exact source"), 1)
            self.assertLess(harness.events.index("actual Job"), harness.events.index("open exact source"))

    def test_pin_budget_job_and_output_path_refuse_before_assets(self):
        cases = [("uncommitted", probe.MAX_JOB_BYTES), ("Job mismatch", probe.MAX_JOB_BYTES),
                 (None, True), (None, 0), (None, probe.MAX_JOB_BYTES + 1), ("output path", probe.MAX_JOB_BYTES)]
        for fault, budget in cases:
            with self.subTest(fault=fault, budget=budget), tempfile.TemporaryDirectory() as folder:
                harness = Harness(folder, fault, budget)
                out = harness.root / "outside-owned-root" if fault == "output path" else None
                with self.assertRaises(RuntimeError): harness.run(out=out)
                self.assertNotIn("open exact source", harness.events)
                self.assertFalse(harness.out.exists())

    def test_changed_source_or_native_open_path_fails_with_preserved_numeric_report(self):
        for fault in ("source changed", "native path"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as folder:
                harness = Harness(folder, fault)
                with self.assertRaisesRegex(RuntimeError, "inspection failed"): harness.run()
                result = json.loads((harness.out / "SOURCE_SCENE.json").read_text())
                self.assertFalse(result["complete"])
                self.assertTrue(result["errors"])
                self.assertEqual(harness.events.count("open exact source"), 1)
                self.assertIn("stages closed", harness.events)


if __name__ == "__main__": unittest.main()
