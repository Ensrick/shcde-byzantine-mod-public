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


class RNA:
    def __init__(self, pointer, *, data=None, users=0):
        self.pointer, self.data, self.users = pointer, data, users
    def as_pointer(self): return self.pointer


class RNACollection(list):
    def __init__(self, values, events, kind):
        super().__init__(values); self.events, self.kind = events, kind
    def remove(self, value, **kwargs):
        self.events.append((self.kind, value.as_pointer(), kwargs))
        if self.kind == "object" and value.data is not None: value.data.users -= 1
        super().remove(value)


def inventory_record(delta=0.):
    result = record(delta)
    first = result["metadata"]["objects"][0]
    keys = {}
    for field, key in first["arrays"].items():
        keys[field] = "unselected_"+key
        result["arrays"][keys[field]] = result["arrays"][key].copy()
    result["metadata"]["objects"].append(dict(name="unselected_source", arrays=keys))
    result["metadata"].update(source_union_count=2, full_case_count=2, selected_case_count=2)
    return result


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

    def owned_fixture(self):
        events = []
        source_mesh, source = RNA(100), RNA(1)
        source.data = source_mesh
        coordinate = RNA(2)
        cap = NS(s=RNA(3), session=object(), cases={"all":dict(objects={"a", "b"}, advance=None)},
            sources={"a":source, "b":RNA(4, data=RNA(101))}, coordinates={1:(source, coordinate)},
            clones={}, tiles={}, tile_geometry={}, matrices={}, points={}, triangles={},
            coordinate_matrices={}, phase=None, face=None)
        objects = RNACollection([source, coordinate, cap.s, cap.sources["b"]], events, "object")
        meshes = RNACollection([source_mesh, cap.sources["b"].data], events, "mesh")
        identity = lambda: ("source.blend", 3)
        return cap, objects, meshes, identity, events

    def add_owned_clones(self, cap, objects, meshes):
        for index, name in enumerate(cap.sources):
            mesh = RNA(200+index, users=1)
            clone = RNA(20+index, data=mesh)
            meshes.append(mesh); objects.append(clone); cap.clones[name] = clone
        for field in ("matrices", "points", "triangles"):
            setattr(cap, field, {name:object() for name in cap.clones})
        cap.coordinate_matrices = {1:object()}; cap.phase, cap.face = 96, None

    def test_owned_cleanup_removes_only_new_snapshots_and_is_idempotent(self):
        cap, objects, meshes, identity, events = self.owned_fixture()
        boundary = probe.freeze_snapshot_boundary(cap, objects=objects, meshes=meshes, main_identity=identity)
        self.add_owned_clones(cap, objects, meshes)
        result = probe.clear_owned_snapshot(cap, boundary, objects=objects, meshes=meshes, main_identity=identity)
        self.assertEqual((result["removed_objects"], result["removed_meshes"]), (2, 2))
        self.assertEqual([row[:2] for row in events], [("object",20),("mesh",200),("object",21),("mesh",201)])
        self.assertEqual({v.as_pointer() for v in objects}, {1,2,3,4})
        self.assertEqual({v.as_pointer() for v in meshes}, {100,101})
        again = probe.clear_owned_snapshot(cap, boundary, objects=objects, meshes=meshes, main_identity=identity)
        self.assertEqual((again["removed_objects"], again["removed_meshes"]), (0,0))
        self.assertEqual(len(events), 4)
        self.assertFalse(any((cap.clones, cap.matrices, cap.points, cap.triangles)))

    def test_cleanup_preflights_entire_inventory_before_any_deletion(self):
        for bad in ("shared-second", "unused-mesh", "source-object", "source-mesh", "old-object",
                    "old-mesh", "duplicate-object", "duplicate-mesh", "tile", "main", "inventory"):
            cap, objects, meshes, identity, events = self.owned_fixture()
            boundary = probe.freeze_snapshot_boundary(cap, objects=objects, meshes=meshes, main_identity=identity)
            self.add_owned_clones(cap, objects, meshes)
            if bad == "shared-second": cap.clones["b"].data.users = 2
            if bad == "unused-mesh": cap.clones["b"].data.users = 0
            if bad == "source-object": cap.clones["b"] = cap.sources["b"]
            if bad == "source-mesh": cap.clones["b"].data = cap.sources["b"].data
            if bad == "old-object": cap.clones["b"].pointer = 3
            if bad == "old-mesh": cap.clones["b"].data.pointer = 100
            if bad == "duplicate-object": cap.clones["b"].pointer = 20
            if bad == "duplicate-mesh": cap.clones["b"].data = cap.clones["a"].data
            if bad == "tile": cap.tiles["not-owned"] = object()
            if bad == "main": identity = lambda: ("other.blend", 3)
            if bad == "inventory": cap.session = object()
            with self.subTest(bad=bad), self.assertRaises(RuntimeError):
                probe.clear_owned_snapshot(cap, boundary, objects=objects, meshes=meshes, main_identity=identity)
            self.assertEqual(events, [], bad)

    def test_restage_calls_exact_staged_method_on_same_capture_and_checks_identity(self):
        cap, objects, meshes, identity, events = self.owned_fixture()
        boundary = probe.freeze_snapshot_boundary(cap, objects=objects, meshes=meshes, main_identity=identity)
        cap.snapshot = lambda *a:self.fail("Full override original snapshot used twice")
        class Staged:
            @staticmethod
            def snapshot(actual, frame):
                self.assertIs(actual, cap); events.append(("exact-staged", frame))
        result = probe.restage_full(cap, 96, boundary, staged=NS(StagedNativeCapture=Staged), main_identity=identity)
        self.assertTrue(result["same_full_inventory_and_session"])
        self.assertGreaterEqual(result["exact_method_seconds"], 0.)
        self.assertEqual(result["inventory_before"], result["inventory_after"])
        self.assertEqual(events, [("exact-staged",96)])
        class Mutating:
            @staticmethod
            def snapshot(actual, frame): actual.session = object()
        with self.assertRaisesRegex(RuntimeError, "inventory"):
            probe.restage_full(cap, 96, boundary, staged=NS(StagedNativeCapture=Mutating), main_identity=identity)

    def run_optional_full_staging(self, *, fail_selected=False):
        events, refs = [], []
        class Actor:
            def __init__(self, tag): self.tag, self.staged = tag, False
            def snapshot(self, frame): events.append((self.tag,"original-snapshot",frame))
        def full(p):
            actor = Actor("full"); refs.append(weakref.ref(actor)); events.append(("full","construct")); return actor
        def selected(p):
            self.assertIsNone(refs[0]()); events.append(("selected","construct"))
            if fail_selected: raise RuntimeError("selected fixture refused")
            return Actor("selected")
        def stage(actor, frame, boundary):
            self.assertIs(actor, refs[0]()); self.assertEqual(boundary,{"test-only":True})
            actor.staged = True; events.append(("full","exact-staged",frame))
            return {"same_full_inventory_and_session":True, "exact_method_seconds":0.}
        def clear(actor, boundary):
            control = json.loads((self.out/"FULL_INVENTORY_ORIGINAL.json").read_text())
            self.assertEqual(control["original"]["source_union_count"], 2)
            self.assertFalse(control["native_assembly_executed"])
            self.assertEqual(control["original"]["archive"]["sha256"],
                             probe.sha_file(self.out/"full_inventory_original_geometry.npz"))
            events.append(("full","owned-cleanup")); return {"removed_objects":2}
        def all_description(actor):
            result = inventory_record()
            if actor.staged:
                key = result["metadata"]["objects"][1]["arrays"]["points"]
                result["arrays"][key][0,0] += 1e-8
            return result
        result = probe.run_numeric(self.out, item={"action":"lance_walk","frames":list(range(128))},
            prepared={}, full_factory=full, selected_factory=selected, describe=lambda a:record(),
            verify=lambda a:{"test-only":True}, project=lambda a,f:(384,384,[],{}),
            native_cases=tuple(probe.shadow_catalog()[1].values()), same_prepared=lambda a,b:a==b,
            source_ref="a"*40, source_files={}, compare_full_staged=True,
            freeze_full=lambda a:{"test-only":True}, clear_full=clear, stage_full=stage,
            describe_full=all_description)
        return result, events

    def test_optional_full_staging_adds_proof_without_another_full_constructor(self):
        result, events = self.run_optional_full_staging()
        self.assertEqual(events, [("full","construct"),("full","original-snapshot",96),
            ("full","owned-cleanup"),("full","exact-staged",96),("selected","construct"),
            ("selected","original-snapshot",96)])
        self.assertEqual(result["full_staged_comparison"]["shared_objects"], 2)
        self.assertFalse(result["full_staged_comparison"]["all_numeric_bytes_equal"])
        self.assertTrue(result["comparison"]["all_numeric_bytes_equal"])
        self.assertTrue(result["full_staged_control"]["enabled"])
        self.assertFalse(result["native_assembly_executed"])
        self.assertEqual(result["timings"]["full_staged_snapshot"], 0.)
        self.assertGreaterEqual(result["timings"]["full_staged_snapshot_with_boundary_checks"], 0.)
        for name in ("full_inventory_original_geometry.npz", "full_staged_geometry.npz"):
            self.assertTrue((self.out/name).is_file())

    def test_full_staged_receipts_survive_later_selected_constructor_failure(self):
        with self.assertRaisesRegex(RuntimeError, "selected fixture refused"):
            self.run_optional_full_staging(fail_selected=True)
        control = json.loads((self.out/"FULL_INVENTORY_STAGED.json").read_text())
        self.assertFalse(control["native_assembly_executed"])
        self.assertEqual(control["full_staged_control"]["full_source_objects"], 2)
        self.assertEqual(control["full_staged"]["archive"]["sha256"],
                         probe.sha_file(self.out/"full_staged_geometry.npz"))
        self.assertEqual(control["timings"]["full_staged_snapshot"], 0.)
        self.assertEqual(control["full_staged_comparison"]["shared_objects"], 2)
        self.assertFalse(control["full_staged_comparison"]["all_numeric_bytes_equal"])
        self.assertFalse((self.out/"selected_geometry.npz").exists())
        self.assertFalse((self.out/"MANIFEST.json").exists())

    def test_complete_inventory_rejects_subset_and_default_has_no_added_proof(self):
        result, events = self.run_numeric()
        self.assertFalse(result["full_staged_control"]["enabled"])
        self.assertNotIn("full_staged_snapshot", result["timings"])
        self.assertFalse((self.out/"full_staged_geometry.npz").exists())
        partial = inventory_record()
        partial["metadata"]["source_union_count"] = 170
        with self.assertRaisesRegex(RuntimeError, "complete"):
            probe.require_complete_inventory(partial)


if __name__ == "__main__": unittest.main()
