"""Named helper/ownership boundaries only; actual native API remains unverified."""
import ast
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

import frozen_pose_probe as probe


class Harness:
    def __init__(self, fault=None):
        self.fault = fault; self.live = set(); self.events = []; self.source = None
        self.bpy = NS(app=NS(background=True, version=(4, 4, 0), build_hash=b"05377985c527"))

    def snapshot(self, bpy): return dict(live=sorted(self.live))
    def inputs(self, source): return dict(marker=source.marker)
    def layer(self, scene): return dict(name=scene.name)
    def bindings(self, scene): return dict(case=scene.case, objects=["DATA", "OBJECT"])

    def make_source(self, *args):
        harness = self
        class Source:
            marker = "untouched"
            scene = NS(name="source", collection=object(), node_tree=object())
            mesh_objects = (object(), object()); material_pair = (object(), object()); coordinates = (object(),); lights = (object(),)
            result = {}
            def build(self): harness.events.append("source.build"); harness.live.add("source")
            def close(self):
                harness.events.append("source.close")
                if "builder" in harness.live: raise RuntimeError("foreign builder owner")
                harness.live.discard("source"); self.result = dict(cleanup=dict(complete=True))
        self.source = Source(); return self.source

    def api(self):
        harness = self
        class Builder:
            def __init__(self, bpy, np, spec):
                self.spec = spec; self.scene = NS(name="builder", collection=object(), node_tree=object(), case="A")
                harness.live.add("builder")
            def build(self):
                harness.events.append("builder.build")
                if harness.fault == "alias": self.scene.collection = self.spec.scene.collection
                if harness.fault == "source": harness.source.marker = "changed"
                return dict(complete=True)
            def activate(self, key): self.scene.case = key
            def write(self, path):
                harness.events.append("builder.write")
                if harness.fault == "write": raise OSError("write failed")
                path.write_bytes(b"controlled native writer boundary")
                result = dict(schema="cat-frozen-pose-input/1", scene_name=self.scene.name, active_case="A",
                    cases=dict(A=[], B=[]), case_fields=dict(A={}, B={}),
                    file=dict(bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
                if harness.fault == "write_receipt": result["file"]["sha256"] = "0" * 64
                return result
            def close(self):
                harness.events.append("builder.close")
                if harness.fault == "builder_cleanup": raise RuntimeError("builder cleanup failed")
                harness.live.discard("builder"); return dict(complete=True, remaining_owned_ids=0)
        class Loader:
            def __init__(self, bpy, np, path, expected):
                harness.events.append("loader.construct")
                if harness.live: raise AssertionError("Load did not start in clean factory")
                self.scene = NS(name="loader", collection=object(), node_tree=object(), case="A")
            def load(self): harness.events.append("loader.load"); harness.live.add("loader"); return self.scene
            def activate(self, key): self.scene.case = key
            def verify(self):
                if harness.fault == "verify": raise RuntimeError("reload fields differ")
                return dict(complete=True)
            def close(self):
                harness.events.append("loader.close"); harness.live.discard("loader")
                return dict(complete=True, remaining_owned_ids=0)
        return NS(FrozenBinding=lambda *args: args, FrozenCase=lambda *args: args,
            FrozenPoseSpec=lambda scene, objects, cases, **kw: NS(scene=scene, objects=objects, cases=cases, **kw),
            FrozenPoseBuilder=Builder, FrozenPoseLoader=Loader)

    def run(self, out):
        return probe.run_fixture(self.bpy, np, None, out, lambda *args, **kwargs: None,
            api=self.api(), make_source=self.make_source, factory_snapshot=self.snapshot,
            input_snapshot=self.inputs, read_bindings=self.bindings, check_layer=self.layer)


class Tests(unittest.TestCase):
    def test_actual_orchestration_closes_source_before_second_clean_loader_stage(self):
        harness = Harness()
        with tempfile.TemporaryDirectory() as out: result = harness.run(out)
        self.assertTrue(result["complete"], result)
        self.assertLess(harness.events.index("builder.close"), harness.events.index("source.close"))
        self.assertLess(harness.events.index("source.close"), harness.events.index("loader.construct"))
        self.assertEqual(result["phase_order"], ["source_built", "source_closed_before_load", "loaded_in_clean_factory", "loader_closed"])
        self.assertTrue(result["source_inputs_exact"] and result["final_factory_exact"])
        self.assertFalse(result["quality_equivalence_verified"] or result["promoted"])
        self.assertEqual(result["render_attempts"], 0)

    def test_alias_source_mutation_write_or_reload_failure_never_report_complete(self):
        for fault in ("alias", "source", "write", "write_receipt", "verify"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as out:
                harness = Harness(fault); result = harness.run(out)
                self.assertFalse(result["complete"]); self.assertTrue(result["errors"])
                self.assertEqual(harness.live, set())
                self.assertTrue(result["final_factory_exact"])

    def test_failed_builder_cleanup_retains_primary_failure_and_source_foreign_guard(self):
        harness = Harness("builder_cleanup")
        with tempfile.TemporaryDirectory() as out: result = harness.run(out)
        self.assertFalse(result["complete"])
        self.assertIn("builder cleanup failed", result["errors"][0])
        self.assertTrue(any("foreign builder owner" in error for error in result["cleanup_errors"]))
        self.assertFalse(result["final_factory_exact"])
        self.assertNotIn("loader.construct", harness.events)

    def test_receipt_is_detached_and_nonfinite_refuses(self):
        value = dict(rows=[dict(number=1)])
        copied = probe.primitive(value); value["rows"][0]["number"] = 2
        self.assertEqual(copied["rows"][0]["number"], 1)
        with self.assertRaises(ValueError): probe.primitive(dict(value=float("nan")))
        with self.assertRaises(RuntimeError): probe.primitive(dict(value="x" * 600000))

    def test_native_imports_follow_committed_start_and_actual_job_gate(self):
        tree = ast.parse(Path(probe.__file__).read_text())
        self.assertFalse(any(isinstance(node, ast.Import) and any(v.name in ("bpy", "numpy", "cycles", "frozen_pose") for v in node.names) for node in tree.body))
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
        lines = {name: min(node.lineno for node in ast.walk(main) if isinstance(node, ast.Call) and ast.unparse(node.func) == name) for name in ("pin_sources", "await_start", "current_memory_sampler")}
        imported = min(node.lineno for node in main.body if isinstance(node, ast.Import) and node.names[0].name == "bpy")
        self.assertLess(lines["pin_sources"], lines["await_start"])
        self.assertLess(lines["await_start"], lines["current_memory_sampler"])
        self.assertLess(lines["current_memory_sampler"], imported)

    def test_source_coordinate_release_uses_complete_guard_before_only_owned_edges(self):
        for fault in (None, "foreign", "coordinate"):
            with self.subTest(fault=fault):
                events = []; tree = object(); coord = object()
                class Base:
                    def __init__(self, *args): self.owned = {}; self.result = {}
                    def close(self): events.append("existing_eevee_close")
                class Node:
                    id_data = tree
                    def __init__(self): self.value = coord if fault != "coordinate" else object()
                    @property
                    def object(self): return self.value
                    @object.setter
                    def object(self, value): events.append("clear"); self.value = value
                node = Node(); material = NS(as_pointer=lambda: 10, node_tree=tree)
                def preflight(owner):
                    events.append("whole_main_preflight")
                    if fault == "foreign": raise RuntimeError("foreign user")
                modules = {"eevee_api_probe": NS(EeveeAPIFixture=Base),
                    "cycles_callback_probe": NS(Fixture=object),
                    "cycles_readback_probe": NS(ReadbackFixture=NS(pre_close_guard=preflight))}
                with patch.dict(sys.modules, modules):
                    owner = probe.source_owner(None, None, None, None)
                    owner.owned = dict(materials=[material]); owner.coordinates = (coord,)
                    owner.coordinate_nodes = [(material, node)]
                    if fault:
                        with self.assertRaises(RuntimeError): owner.close()
                        self.assertEqual(events, ["whole_main_preflight"])
                    else:
                        # Receipt uses pointer metadata, like the named native
                        # Object boundary. Identity comparisons still use `is`.
                        pointer_coord = NS(as_pointer=lambda: 20)
                        owner.coordinates = (pointer_coord,); node.value = pointer_coord
                        node.as_pointer = lambda: 30
                        owner.close()
                        self.assertEqual(events, ["whole_main_preflight", "clear", "existing_eevee_close"])
                        self.assertIsNone(node.object)

    def test_budget_and_actual_job_mismatch_refuse_before_native_or_output(self):
        for budget, actual in ((probe.MAX_JOB_BYTES + 1, None), (probe.MAX_JOB_BYTES, probe.MAX_JOB_BYTES - 1)):
            with self.subTest(budget=budget), tempfile.TemporaryDirectory() as folder:
                root = Path(folder); token = root / "START"; out = root / "out"
                token.write_text(json.dumps(dict(jobCommitLimitBytes=budget)))
                argv = ["probe", "--", "--source-ref", "a" * 40, "--out", str(out), "--start-token", str(token)]
                worker = NS(pin_sources=lambda *args, **kw: {}, source_paths=lambda: [],
                    current_memory_sampler=lambda: (lambda: dict(job_limit_bytes=actual), {}),
                    StageLog=lambda *args: self.fail("StageLog allocated before Job guard"))
                modules = {"hybrid_batch_probe": worker, "material_probe": NS(await_start=lambda path: None),
                    "execution_inputs": NS(ExecutionInputs=lambda *args: None)}
                with patch.dict(sys.modules, modules), patch.object(sys, "argv", argv), self.assertRaises(RuntimeError):
                    probe.main()
                self.assertFalse(out.exists())


if __name__ == "__main__": unittest.main()
