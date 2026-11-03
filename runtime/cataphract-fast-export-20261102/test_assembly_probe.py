"""Original-entry routing and numeric control flow; explicit fake actor boundaries.

NumPy/NPZ are real. No Blender, real model, source scene, renderer or bank opens.
"""
import ast
from contextlib import contextmanager
import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
import weakref

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT/"_work/cataphract-fast-export-20261102/assembly_probe_source/tests"
spec = importlib.util.spec_from_file_location("assembly_probe_subject", HERE/"assembly_probe.py")
probe = importlib.util.module_from_spec(spec); spec.loader.exec_module(probe)


def record(delta=0.):
    names = ("points", "triangles", "stored_matrix", "clone_matrix", "clone_points", "clone_triangles")
    points = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]])
    arrays = dict(points=points+delta, triangles=np.array([[0, 1, 2]], dtype="<i4"),
        stored_matrix=np.eye(4), clone_matrix=np.eye(4), clone_points=points.copy(),
        clone_triangles=np.array([[0, 1, 2]], dtype="<i4"))
    return dict(arrays=arrays, metadata=dict(objects=[dict(name="body", arrays={k:k for k in names})],
        cases={key:dict(role="horse", objects=["body"], groups={"body":"horse"}, slots={"body":["same"]})
               for key in probe.SELECTED}))


class Tests(unittest.TestCase):
    def setUp(self):
        WORK.mkdir(parents=True, exist_ok=True)
        self.directory = tempfile.TemporaryDirectory(dir=WORK)
        self.out = Path(self.directory.name)
    def tearDown(self):
        self.assertTrue(self.out.resolve().is_relative_to(WORK.resolve()))
        self.directory.cleanup()

    def test_full_constructor_and_snapshot_route_exact_original_not_staged_or_tiled(self):
        calls = []
        class Native:
            def __init__(self, item, scratch, **kwargs): calls.append(("original-init", kwargs))
            def snapshot(self, frame): calls.append(("original-snapshot", frame))
            def verify(self): calls.append(("original-verify",)); return {"fixture_guard":True}
        class Staged(Native):
            def __init__(self, *args, **kwargs): self.fail("Staged constructor used")
            def snapshot(self, frame): raise AssertionError("Staged candidate must not be original authority")
        class Scope:
            def __init__(self, *args): pass
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def report(self): return {"fixture_scope":True}
        cache = NS(policy=NS(ScopedImageBuffers=Scope), frozen=NS(n=object()), Images=object())
        staged = NS(native=Native, StagedNativeCapture=Staged, efficient=NS(speed_capture=NS(cache=cache)))
        cls = probe.full_capture_class(staged)
        cap = cls({"action":"fixture"}, self.out, prepared={"refs":{"r":1}, "donors":{"d":2}})
        cap.snapshot(96); self.assertTrue(cap.verify()["fixture_guard"])
        self.assertEqual([v[0] for v in calls], ["original-init", "original-snapshot", "original-verify"])
        extra, shadows = probe.shadow_catalog()
        self.assertEqual(calls[0][1]["extra"], extra)
        self.assertEqual((len(extra), len(shadows)), (4, 6))
        self.assertEqual(set(cap.tiles) | set(cap.tile_geometry), set())
        self.assertEqual(calls[0][1]["mask_mode"], "native")

    def test_exact_geometry_and_clone_readback_are_separate_not_tolerance_accepted(self):
        full, selected = record(), record(1e-8)
        same = probe.compare_assemblies(full, record())
        self.assertTrue(same["all_numeric_bytes_equal"])
        changed = probe.compare_assemblies(full, selected)
        self.assertFalse(changed["all_numeric_bytes_equal"])
        fields = changed["objects"][0]["fields"]
        self.assertFalse(fields["points"]["byte_equal"])
        self.assertGreater(fields["points"]["maximum_abs_difference"], 0)
        self.assertTrue(fields["clone_points"]["byte_equal"])
        self.assertTrue(fields["clone_matrix"]["byte_equal"])

    def test_missing_object_dtype_shape_or_context_change_is_visible(self):
        full = record()
        for change in ("missing", "dtype", "shape", "context"):
            selected = record()
            if change == "missing": selected["metadata"]["objects"][0]["name"] = "other"
            if change == "dtype": selected["arrays"]["points"] = selected["arrays"]["points"].astype(np.float32)
            if change == "shape": selected["arrays"]["points"] = selected["arrays"]["points"][:2]
            if change == "context": selected["metadata"]["cases"][probe.SELECTED[0]]["slots"]["body"] = ["different"]
            result = probe.compare_assemblies(full, selected)
            with self.subTest(change=change):
                if change == "context": self.assertFalse(result["case_memberships_and_material_graphs_equal"])
                else: self.assertFalse(result["all_numeric_bytes_equal"])

    def test_description_reads_owned_clone_data_not_an_evaluated_graph(self):
        calls = []
        material = NS(name="OriginalMaterial", as_pointer=lambda: 10)
        points = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]])
        triangles = np.array([[0, 1, 2]], dtype=np.int32)
        mesh = NS(points=points, triangles=triangles)
        cap = NS(cases={key:dict(role="horse", objects={"body"}, groups={"body":"horse"},
            slots={"body":[material, None]}) for key in probe.SELECTED},
            clones={"body":NS(data=mesh, matrix_world=np.eye(4))}, points={"body":points},
            triangles={"body":triangles}, matrices={"body":np.eye(4)}, sources={"body":object()}, phase=96)
        def graph(m): calls.append(m.name); return "a"*64
        result = probe.describe_capture(cap, probe.SELECTED,
            world_geometry=lambda m,matrix:(m.points.copy(), m.triangles.copy()), material_graph=graph)
        self.assertEqual(calls, ["OriginalMaterial"])
        self.assertFalse(result["metadata"]["late_evaluated_graph_reads"])
        self.assertEqual(len(result["arrays"]), 6)
        points[0, 0] = 5
        self.assertEqual(result["arrays"]["source_0000_points"][0, 0], 0)

    def test_npz_is_exact_numeric_and_preserved_on_refusal(self):
        arrays = record()["arrays"]
        path = self.out/"numeric.npz"
        pin = probe.write_arrays(path, arrays)
        with np.load(path, allow_pickle=False) as actual:
            for key, expected in arrays.items():
                self.assertEqual(actual[key].dtype, expected.dtype)
                self.assertEqual(actual[key].tobytes(), expected.tobytes())
        self.assertEqual(pin["sha256"], probe.sha_file(path))
        with self.assertRaises(FileExistsError): probe.write_arrays(path, arrays)
        with patch.object(probe, "MAX_ARRAY_BYTES", 1), self.assertRaisesRegex(ValueError, "128MiB"):
            probe.write_arrays(self.out/"too-large.npz", arrays)
        self.assertFalse((self.out/"too-large.npz").exists())
        with self.assertRaisesRegex(ValueError, "numeric"):
            probe.write_arrays(self.out/"object.npz", {"bad":np.array([object()], dtype=object)})

    def run_numeric(self, delta=0., mutate=False):
        events, full_refs = [], []
        prepared = {"refs":{"plain":[1, 2]}, "donors":{"plain":True}}
        class Actor:
            def __init__(self, tag): self.tag = tag
            def snapshot(self, frame): events.append((self.tag, "snapshot", frame))
        def full(p):
            actor = Actor("full"); full_refs.append(weakref.ref(actor)); events.append(("full", "construct"))
            if mutate: p["refs"]["plain"].append(3)
            return actor
        def selected(p):
            self.assertIsNone(full_refs[0]())
            self.assertIs(p, prepared)
            events.append(("selected", "construct")); return Actor("selected")
        def describe(actor): return record(delta if actor.tag == "selected" else 0.)
        def verify(actor): events.append((actor.tag, "verify")); return {"explicit_fake_guard":True}
        def project(actor, face):
            self.assertEqual((actor.tag, face), ("full", 0))
            return (384, 384, [(63, np.array([[32, 32], [64, 32], [32, 64]], dtype="<i4"),
                np.array([[0, 1, 2]], dtype="<i4"))], {"groups":1})
        result = probe.run_numeric(self.out, item={"action":"lance_walk", "frames":list(range(128))},
            prepared=prepared, full_factory=full, selected_factory=selected, describe=describe, verify=verify,
            project=project, native_cases=tuple(probe.shadow_catalog()[1].values()), same_prepared=lambda a,b:a==b,
            source_ref="a"*40, source_files={"explicit_test_boundary":"fixtures only"})
        return result, events

    def test_actual_control_flow_releases_full_actor_then_records_real_npz_protocol(self):
        result, events = self.run_numeric(delta=1e-8)
        self.assertEqual(events, [("full", "construct"), ("full", "snapshot", 96), ("full", "verify"),
            ("selected", "construct"), ("selected", "snapshot", 96), ("selected", "verify")])
        self.assertFalse(result["comparison"]["all_numeric_bytes_equal"])
        self.assertFalse(result["native_assembly_executed"])
        self.assertFalse(result["rgb_rendered"])
        self.assertFalse(result["complete_bank"])
        shadow = json.loads((self.out/"SHADOW_GROUPS.json").read_text())
        self.assertFalse(shadow["original_projector"])
        with np.load(self.out/shadow["archive"]["file"], allow_pickle=False) as data:
            self.assertEqual(int(data["width"]), 384)
            self.assertEqual(data["memberships"].tolist(), [63])
            self.assertEqual(data["group_63_pts32"].dtype.str, "<i4")
            self.assertEqual(data["group_63_triangles"].shape, (1, 3))

    def test_prepared_mutation_stops_before_selected_load(self):
        with self.assertRaisesRegex(RuntimeError, "Full assembly changed"):
            self.run_numeric(mutate=True)
        self.assertFalse((self.out/"selected_geometry.npz").exists())

    def test_job_budget_is_positive_integer_and_never_above_5_point_5_gib(self):
        self.assertEqual(probe.validate_budget(11*2**29), 11*2**29)
        self.assertEqual(probe.validate_budget(2**30), 2**30)
        for bad in (0, -1, True, 5.5*2**30, 6*2**30):
            with self.subTest(bad=bad), self.assertRaisesRegex(RuntimeError, "5.5GiB"):
                probe.validate_budget(bad)

    def test_unknown_shadow_order_refuses_before_any_constructor(self):
        with self.assertRaisesRegex(RuntimeError, "six-case"):
            probe.run_numeric(self.out, item={}, prepared={}, full_factory=lambda *a:self.fail("actor opened"),
                selected_factory=None, describe=None, verify=None, project=None, native_cases=("wrong",),
                same_prepared=None, source_ref="a"*40, source_files={})

    def test_main_checks_committed_source_then_hard_gate_before_actor_import(self):
        events = []
        argv = ["blender", "--", "--source-ref", "a"*40, "--start-token", str(self.out/"START.json"),
                "--out", str(self.out/"packets"), "--scratch", str(self.out/"scratch")]
        def source(ref): events.append("source"); return {}
        def gate(path): events.append("hard-start"); raise RuntimeError("gate refused")
        with patch.object(probe.sys, "argv", argv), patch.object(probe, "committed_sources", side_effect=source), \
                patch.object(probe, "await_budget", side_effect=gate), self.assertRaisesRegex(RuntimeError, "gate refused"):
            probe.main()
        self.assertEqual(events, ["source", "hard-start"])
        self.assertFalse((self.out/"packets").exists())
        tree = ast.parse((HERE/"assembly_probe.py").read_text(encoding="utf-8"))
        imports = [node for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))]
        self.assertFalse(any(any(alias.name.split(".")[0] in ("numpy", "bpy", "selective") for alias in node.names)
                             for node in imports))
        self.assertNotIn("bpy.ops.render", (HERE/"assembly_probe.py").read_text(encoding="utf-8"))


if __name__ == "__main__": unittest.main()
