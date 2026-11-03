"""Fixture/entry contracts only; fake join results do not prove native normals."""
import ast
import builtins
import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def load_probe():
    spec = importlib.util.spec_from_file_location("normal_domain_test_target", HERE/"normal_domain_probe.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


probe = load_probe()


class JoinBoundary:
    """Owned-copy/cleanup protocol fake; no Blender normal calculation modeled."""
    def __init__(self, *, mismatch=False, position_error=0, mutate_source=False, cleanup_error=False):
        self.objects, self.owners = [], []
        self.mismatch, self.position_error = mismatch, position_error
        self.mutate_source, self.cleanup_error = mutate_source, cleanup_error
        env = self

        class Rows:
            def __init__(self, count):self.count, self.flags = count, [True]*count
            def __len__(self):return self.count
            def foreach_set(self, name, values):self.flags = list(values)

        class Mesh:
            def __init__(self):self.custom, self.attributes = False, NS(new=lambda **kw:NS(data=Rows(0)))
            def from_pydata(self, vertices, edges, polygons):
                self.vertices, self.polygons, self.loops = list(vertices), Rows(len(polygons)), range(sum(map(len, polygons)))
            def update(self):pass
            def normals_split_custom_set(self, values):self.custom = True
            def copy(self):return copy.deepcopy(self)
            @property
            def normals_domain(self):
                if self.custom:return "CORNER"
                if all(self.polygons.flags):return "POINT"
                if not any(self.polygons.flags):return "FACE"
                return "CORNER"

        class Object:
            def __init__(self, mesh):self.data = mesh
            def copy(self):return Object(self.data)

        class Owner:
            def __init__(self, bpy):self.closed, self.items = 0, [];env.owners.append(self)
            def add(self, kind, item):
                self.items.append((kind, item))
                return item
            def close(self):
                self.closed += 1
                if env.cleanup_error:raise RuntimeError("Injected owned cleanup failure")
                return dict(complete=True)

        class GeometryMismatch(RuntimeError):
            def __init__(self):
                self.diagnostic = dict(maximum_abs_error=dict(position=env.position_error, normal=.9))

        class Join:
            def _join_common(self, copies, details):
                if env.mutate_source:env.objects[0].data.vertices[0] = (9, 9, 9)
                return copies[0]

        def obj_new(name, mesh):
            ob = Object(mesh);env.objects.append(ob);return ob
        def signature(ob):return (tuple(ob.data.vertices), tuple(ob.data.polygons.flags), ob.data.custom)
        def compare(before, after):
            if env.mismatch:raise GeometryMismatch()
            return dict(passed=True)
        collection = lambda name:NS(objects=NS(link=lambda ob:None))
        self.bpy = NS(data=NS(collections=NS(new=collection), meshes=NS(new=lambda name:Mesh()),
            objects=NS(new=obj_new)), context=NS(scene=NS(collection=NS(children=NS(link=lambda c:None))),
            view_layer=NS(update=lambda:None)))
        self.Matrix, self.Owner = NS(Identity=lambda n:tuple(range(n))), Owner
        self.join = NS(signature=signature, CornerRecords=lambda *a, **kw:object(),
            normal_features=lambda ob:dict(domain=ob.data.normals_domain),
            TAGS=("source", "corner"), OccluderJoin=Join, compare_records=compare, GeometryMismatch=GeometryMismatch)


class NormalDomainProbeTests(unittest.TestCase):
    def test_cold_import_is_stdlib_only_and_fixture_declares_five_native_cases(self):
        original = builtins.__import__
        def guarded(name, *args, **kwargs):
            if name.split(".")[0] in {"bpy", "numpy", "mathutils", "occluder_join", "join_probe"}:
                raise AssertionError("Heavy import before guarded main: "+name)
            return original(name, *args, **kwargs)
        with patch("builtins.__import__", guarded):module = load_probe()
        self.assertEqual(module.CASES, (("point_face", "POINT", "FACE", False),
            ("point_custom", "POINT", "CUSTOM", False), ("point_control", "POINT", "POINT", True),
            ("face_control", "FACE", "FACE", True), ("corner_control", "CORNER", "CUSTOM", True)))
        tree = ast.parse((HERE/"normal_domain_probe.py").read_bytes())
        calls = [n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)]
        self.assertNotIn("render", calls)
        self.assertFalse({"save_as_mainfile", "open_mainfile", "read_factory_settings"} & set(calls))

    def test_run_case_expected_result_source_and_position_failures_still_cleanup(self):
        import numpy as np
        for label, left, right, expected in probe.CASES:
            env = JoinBoundary(mismatch=not expected)
            result = probe.run_case(env.bpy, np, env.Matrix, env.join, env.Owner, label, left, right, expected)
            with self.subTest(label=label):
                self.assertTrue(result["complete"], result)
                self.assertTrue(result["source_signatures_unchanged"])
                self.assertEqual(env.owners[0].closed, 1)
                self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
        for options, expected in ((dict(mismatch=True, position_error=.1), False),
                                  (dict(mutate_source=True), True), (dict(cleanup_error=True), True)):
            env = JoinBoundary(**options)
            result = probe.run_case(env.bpy, np, env.Matrix, env.join, env.Owner,
                "injected", "POINT", "FACE" if not expected else "POINT", expected)
            with self.subTest(options=options):
                self.assertFalse(result["complete"])
                self.assertEqual(env.owners[0].closed, 1)

    def test_actual_main_checks_start_and_two_gib_budget_before_native_imports(self):
        for budget in (True, 0, 2*2**30+1, 2*2**30):
            with self.subTest(budget=budget), tempfile.TemporaryDirectory() as directory:
                root, events = Path(directory), []
                work = root/"_work";work.mkdir()
                token = root/"START";token.write_text(json.dumps(dict(jobCommitLimitBytes=budget)))
                out, scratch = work/"out", work/"scratch"
                modules = dict(hybrid_batch_probe=NS(pin_sources=lambda *a, **kw:{}),
                    material_probe=NS(await_start=lambda path:events.append("START")),
                    bpy=NS(app=NS(version=(4, 4, 1))), numpy=NS(), mathutils=NS(Matrix=object()),
                    occluder_join=NS(), join_probe=NS(OwnedIDs=object()))
                original = builtins.__import__
                def tracked(name, *args, **kwargs):
                    if name in ("bpy", "numpy", "mathutils"):events.append(name)
                    return original(name, *args, **kwargs)
                argv = ["fixture", "--", "--start-token", str(token), "--out", str(out),
                    "--scratch", str(scratch), "--source-ref", "a"*40]
                with patch.dict(sys.modules, modules), patch.object(probe, "ROOT", root), \
                     patch.object(sys, "argv", argv), patch("builtins.__import__", tracked):
                    with self.assertRaises(RuntimeError):probe.main()
                self.assertEqual(events[0], "START")
                if type(budget) is int and budget == 2*2**30:
                    self.assertIn("bpy", events)
                    self.assertLess(events.index("START"), events.index("bpy"))
                    result = json.loads((out/"COMPARISON.json").read_text())
                    self.assertFalse(result["complete"])
                    self.assertIn("Exact Blender4.4.0", result["error"])
                    self.assertFalse(result["production_fallback_enabled"])
                    self.assertFalse(result["source_saved"])
                else:
                    self.assertEqual(events, ["START"])
                    self.assertFalse(out.exists())

    def test_publish_refuses_nonfinite_and_oversized_receipts_without_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"receipt.json"
            with self.assertRaises(ValueError):probe.publish(path, dict(value=float("nan")))
            self.assertFalse(path.exists())
            with self.assertRaisesRegex(RuntimeError, "1MiB"):probe.publish(path, dict(value="x"*(2**20)))
            self.assertFalse(path.exists())
            probe.publish(path, dict(complete=False, native_unverified=True))
            self.assertEqual(json.loads(path.read_text()), dict(complete=False, native_unverified=True))


if __name__ == "__main__":unittest.main()
