"""Small selected-graph/actual-constructor controls; no Blender or native load.

The tiny .blend-named file below is deliberately ordinary bytes: the actual
constructor's file hash/size path runs, while Scene loading never runs.
"""
import ast
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import MappingProxyType, SimpleNamespace as NS
import unittest
from unittest.mock import patch

import catalogue_witness_memory_probe as subject

try:
    import numpy as np
except ImportError:
    np = None


@contextmanager
def tiny_bundle():
    import frozen_catalogue as catalogue
    import frozen_pose as native
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)/"FROZEN_FULL_CATALOGUE.blend"
        raw = b"Explicit constructor-only bytes, never a native Scene."
        path.write_bytes(raw)
        fields = dict(policy=dict(render=dict(threads=1, threads_mode="FIXED")),
            objects={"mesh": dict(type="MESH", flags=dict(hide_render=True,
                visible_camera=False), slots=[["DATA", "material"]])},
            materials={"material": {"fixture_recipe": [1.25, "owned fixture text"]}}, images={})
        manifest = catalogue.seal(dict(schema=catalogue.SCHEMA,
            native=dict(version=[4, 4, 0], build_hash="05377985c527", background=True),
            scene_name="SyntheticConstructorOnly", file=dict(bytes=len(raw),
                sha256=hashlib.sha256(raw).hexdigest()), fields=fields,
            cases={"A": [dict(object="mesh", materials=["material"], visible_camera=True)]},
            object_aliases={"logical": "mesh"}, material_names=["material"],
            conservative_input_bytes=4096, quality_equivalence_verified=False,
            complete_bank=False, installed=False))
        bundle = NS(directory=Path(directory), manifest=manifest, bindings={}, frame={},
            result={}, points=MappingProxyType({}), triangles=MappingProxyType({}),
            input_pins={}, _record_seals=(catalogue.digest(manifest),))
        before = native.canonical(manifest)
        yield bundle
        if native.canonical(manifest) != before:
            raise AssertionError("Constructor/profile controls changed source manifest")


class GraphTests(unittest.TestCase):
    def test_shared_identity_counts_once_and_equal_copies_remain_separate(self):
        shared = json.loads('{"key":[12345,1.125]}')
        separate = json.loads('{"key":[12345,1.125]}')
        sizer = subject.GraphSizer()
        once = sizer.measure([shared])
        aliased = sizer.measure([shared, shared])
        copied = sizer.measure([shared, separate])
        self.assertEqual(once.ids, aliased.ids)
        self.assertEqual(once.shallow_bytes, aliased.shallow_bytes)
        self.assertGreater(copied.shallow_bytes, once.shallow_bytes)
        self.assertIn(id(separate), copied.ids)
        self.assertEqual(sum(row["shallow_bytes"] for row in copied.by_type.values()), copied.shallow_bytes)

    def test_exact_scalar_container_sizes_include_keys_and_distinct_bool_int(self):
        key = "".join(["dynamic-", "key"])
        values = [True, 1, False, 0, None, 1.25, b"payload"]
        root = {key: values}
        objects = [root, key, values, *values]
        expected = {id(value): value for value in objects}
        measured = subject.GraphSizer().measure([root])
        self.assertEqual(measured.ids, set(expected))
        self.assertEqual(measured.shallow_bytes, sum(map(sys.getsizeof, expected.values())))
        self.assertEqual(measured.by_type["bool"]["objects"], 2)
        self.assertEqual(measured.by_type["int"]["objects"], 2)

    def test_cycles_and_multiple_roots_terminate_with_identity_union(self):
        first, second = [], {}
        first.append(second); second["back"] = first
        measured = subject.GraphSizer().measure([first, second])
        self.assertEqual(measured.ids, {id(first), id(second), id("back")})
        self.assertEqual(measured.by_type["list"]["objects"], 1)
        self.assertEqual(measured.by_type["dict"]["objects"], 1)

    def test_exclusion_is_exact_identity_and_does_not_mutate_prior_measurement(self):
        shared = ["selected leaf"]
        first, second = {"one": shared}, {"two": shared}
        sizer = subject.GraphSizer()
        baseline = sizer.measure([first]); saved = set(baseline.ids)
        extra = sizer.measure([second], exclude=baseline.ids)
        combined = sizer.measure([first, second])
        self.assertEqual(baseline.ids, saved)
        self.assertFalse(baseline.ids & extra.ids)
        self.assertEqual(combined.ids, baseline.ids | extra.ids)
        self.assertEqual(combined.shallow_bytes, baseline.shallow_bytes+extra.shallow_bytes)

    def test_proxy_public_children_are_walked_but_backing_dict_is_excluded(self):
        backing = {"proxy key": [12345]}
        proxy = MappingProxyType(backing)
        measured = subject.GraphSizer().measure([proxy])
        self.assertNotIn(id(backing), measured.ids)
        self.assertIn(id(proxy), measured.ids)
        self.assertIn(id(backing["proxy key"]), measured.ids)
        self.assertNotIn("dict", measured.by_type)
        self.assertEqual(backing, {"proxy key": [12345]})

    def test_unknown_objects_and_container_subclasses_are_not_traversed(self):
        class Trap(list):
            def __iter__(self):
                raise AssertionError("Unknown subclass traversal must never run")
        for value in (object(), NS(data=[1]), Trap([1]), {1, 2}, bytearray(b"data"), memoryview(b"data")):
            with self.subTest(kind=type(value).__name__), self.assertRaisesRegex(RuntimeError, "Unknown selected"):
                subject.GraphSizer().measure([value])

    def test_node_and_shallow_byte_caps_accept_exact_boundary_then_refuse(self):
        value = "".join(["precise ", "owned size"])
        size = sys.getsizeof(value)
        result = subject.GraphSizer(max_nodes=1, max_bytes=size).measure([value])
        self.assertEqual(result.shallow_bytes, size)
        with self.assertRaisesRegex(RuntimeError, "shallow-byte bound"):
            subject.GraphSizer(max_nodes=1, max_bytes=size-1).measure([value])
        with self.assertRaisesRegex(RuntimeError, "object bound"):
            subject.GraphSizer(max_nodes=1).measure([[value]])

    def test_invalid_policy_bounds_refuse(self):
        for key, maximum in (("max_nodes", subject.MAX_NODES), ("max_bytes", subject.MAX_BYTES)):
            for value in (None, False, True, 0, -1, 1.0, "1", maximum+1):
                with self.subTest(key=key, value=value), self.assertRaisesRegex(RuntimeError, "Bounded graph"):
                    subject.GraphSizer(**{key: value})

    def test_unknown_root_and_exclusion_iterators_refuse_without_iteration(self):
        class Trap:
            def __iter__(self):
                raise AssertionError("Unbounded iterator must not be consumed")
        sizer = subject.GraphSizer()
        for roots, exclude in ((Trap(), ()), ([], Trap()), ([None]*65, ()), ([], [1, 2])):
            bounded = subject.GraphSizer(max_nodes=1) if exclude == [1, 2] else sizer
            with self.subTest(root_kind=type(roots).__name__, exclusion_kind=type(exclude).__name__), \
                    self.assertRaisesRegex(RuntimeError, "Finite selected-root"):
                bounded.measure(roots, exclude=exclude)

    def test_frontier_cap_refuses_before_extending_an_oversized_container(self):
        # All children alias None, so this tests traversal storage admission,
        # independently of the unique-node count or shallow-byte cap.
        with self.assertRaisesRegex(RuntimeError, "traversal frontier bound"):
            subject.GraphSizer(max_nodes=2).measure([[None]*5])

    def test_summary_reports_selected_graph_not_an_extra_copy(self):
        measured = subject.GraphSizer().measure([(None, b"bytes")])
        summary = measured.summary()
        self.assertEqual(summary["unique_objects"], len(measured.ids))
        self.assertEqual(summary["shallow_bytes"], measured.shallow_bytes)
        self.assertIs(summary["by_type"], measured.by_type)
        self.assertEqual(summary["logical_array_view_bytes_including_base_views"], 0)


@unittest.skipIf(np is None, "NumPy runtime is required for backing-owner controls")
class ArrayTests(unittest.TestCase):
    def test_readonly_production_view_base_and_bytes_count_once(self):
        payload = np.arange(6, dtype="<f8").tobytes()
        array = np.frombuffer(payload, dtype="<f8").reshape(2, 3)
        base = array.base
        self.assertIs(base.base, payload)
        before = (array.tobytes(), array.flags.writeable, base.flags.writeable)
        measured = subject.GraphSizer(np).measure([array, array, base, payload])
        self.assertEqual(measured.ids, {id(array), id(base), id(payload)})
        self.assertEqual(measured.shallow_bytes, sum(map(sys.getsizeof, (array, base, payload))))
        self.assertEqual(measured.array_view_nbytes, array.nbytes+base.nbytes)
        self.assertEqual((array.tobytes(), array.flags.writeable, base.flags.writeable), before)

    def test_owning_readonly_array_payload_is_not_added_twice(self):
        array = np.array([[1, 2, 3]], dtype="<i4", copy=True)
        array.flags.writeable = False
        self.assertIsNone(array.base)
        measured = subject.GraphSizer(np).measure([array])
        self.assertEqual(measured.ids, {id(array)})
        self.assertEqual(measured.shallow_bytes, sys.getsizeof(array))
        self.assertGreaterEqual(measured.shallow_bytes, array.nbytes)

    def test_distinct_views_share_one_immutable_byte_owner(self):
        payload = np.arange(9, dtype="<f8").tobytes()
        first, second = (np.frombuffer(payload, dtype="<f8") for _ in range(2))
        measured = subject.GraphSizer(np).measure([first, second])
        self.assertEqual(measured.ids, {id(first), id(second), id(payload)})
        self.assertEqual(measured.shallow_bytes, sum(map(sys.getsizeof, (first, second, payload))))

    def test_mutable_wrong_dtype_strided_and_unknown_backing_refuse(self):
        writable = np.arange(6, dtype="<f8")
        wrong = np.arange(6, dtype="<f4"); wrong.flags.writeable = False
        objects = np.array([None], dtype=object); objects.flags.writeable = False
        source = np.arange(6, dtype="<f8"); source.flags.writeable = False
        strided = source[::2]
        mutable_base = np.arange(6, dtype="<f8")
        readonly_view = mutable_base.view(); readonly_view.flags.writeable = False
        unknown_base = np.frombuffer(memoryview(bytes(48)), dtype="<f8")
        for value in (writable, wrong, objects, strided, readonly_view, unknown_base):
            with self.subTest(dtype=str(value.dtype), base=type(value.base).__name__), self.assertRaises(RuntimeError):
                subject.GraphSizer(np).measure([value])


class ConstructorTests(unittest.TestCase):
    def test_selected_root_helpers_do_not_follow_native_or_module_attributes(self):
        bundle = NS(**{name: [] for name in ("manifest", "bindings", "frame", "result", "points", "triangles", "input_pins", "_record_seals")})
        bundle.directory = object(); bundle.native_secret = object()
        loader = NS(**{name: [] for name in ("_catalogue", "expected", "native", "active_case", "materials", "image_metadata_restoration")})
        loader.owner = object(); loader.bpy = object()
        self.assertEqual(len(subject.GraphSizer().measure(subject.bundle_roots(bundle)).ids), 8)
        self.assertEqual(len(subject.GraphSizer().measure(subject.loader_roots(loader)).ids), 6)

    def test_actual_cpu_constructor_retains_catalogue_copy_and_field_alias(self):
        import frozen_catalogue as catalogue
        import frozen_pose as native
        from catalogue_thread_role import Cpu1ToGpu2Role
        owner, runtime = native._Owner, Cpu1ToGpu2Role.check_runtime
        with tiny_bundle() as bundle, patch.object(catalogue.CatalogueLoader, "load", side_effect=AssertionError("No Scene loads")) as load:
            loader = subject.build_data_loader(bundle, np, gpu=False)
            self.assertIsNot(loader._catalogue, bundle.manifest)
            self.assertEqual(loader._catalogue, bundle.manifest)
            self.assertIs(loader.expected["fields"], loader._catalogue["fields"])
            self.assertIs(loader.expected["fields"], loader.expected["case_fields"]["__canonical_catalogue__"])
            self.assertTrue(loader.owner.profiling_boundary_omitted)
            self.assertIsNone(loader.scene)
            load.assert_not_called()
        self.assertIs(native._Owner, owner)
        self.assertIs(Cpu1ToGpu2Role.check_runtime, runtime)
        self.assertNotIn("bpy", sys.modules)

    def test_actual_gpu_constructor_deep_projection_changes_only_thread_value(self):
        with tiny_bundle() as bundle:
            loader = subject.build_data_loader(bundle, np, gpu=True)
            expected = loader.expected["fields"]
            self.assertIsNot(expected, loader._catalogue["fields"])
            self.assertIsNot(expected["objects"], loader._catalogue["fields"]["objects"])
            self.assertIs(expected, loader.expected["case_fields"]["__canonical_catalogue__"])
            comparison = json.loads(json.dumps(expected)); comparison["policy"]["render"]["threads"] = 1
            self.assertEqual(comparison, bundle.manifest["fields"])
            self.assertEqual(expected["policy"]["render"]["threads"], 2)
            self.assertEqual(loader._catalogue["fields"]["policy"]["render"]["threads"], 1)

    def test_constructor_failure_restores_both_omitted_native_boundaries(self):
        import frozen_pose as native
        from catalogue_thread_role import Cpu1ToGpu2Role
        owner, runtime = native._Owner, Cpu1ToGpu2Role.check_runtime
        with tiny_bundle() as bundle:
            (bundle.directory/"FROZEN_FULL_CATALOGUE.blend").write_bytes(b"hash must now refuse")
            with self.assertRaisesRegex(RuntimeError, "size/source hash differs"):
                subject.build_data_loader(bundle, np, gpu=True)
        self.assertIs(native._Owner, owner)
        self.assertIs(Cpu1ToGpu2Role.check_runtime, runtime)

    def test_counterfactual_is_value_exact_without_mutating_source(self):
        for gpu in (False, True):
            with self.subTest(gpu=gpu), tiny_bundle() as bundle:
                loader = subject.build_data_loader(bundle, np, gpu=gpu)
                model = subject.alias_model(bundle, loader, gpu=gpu)
                self.assertIs(model[0], bundle.manifest)
                self.assertEqual(model[1], loader.expected)
                self.assertIs(model[1]["fields"]["objects"], bundle.manifest["fields"]["objects"])
                self.assertIs(model[1]["fields"], model[1]["case_fields"]["__canonical_catalogue__"])
                if gpu:
                    self.assertIsNot(model[1]["fields"]["policy"]["render"], bundle.manifest["fields"]["policy"]["render"])
                loader.expected["scene_name"] = "unsupported change"
                with self.assertRaisesRegex(RuntimeError, "preserve every projected"):
                    subject.alias_model(bundle, loader, gpu=gpu)

    def test_profile_reports_union_extra_and_counterfactual_as_separate_quantities(self):
        with tiny_bundle() as bundle:
            sizer = subject.GraphSizer(np)
            baseline = sizer.measure(subject.bundle_roots(bundle))
            for gpu in (False, True):
                with self.subTest(gpu=gpu):
                    report = subject.profile_loader(bundle, np, sizer, baseline, gpu=gpu)
                    actual = report["actual_selected_union"]["shallow_bytes"]
                    extra = report["additional_to_bundle"]["shallow_bytes"]
                    modeled = report["counterfactual_shared_union"]["shallow_bytes"]
                    self.assertEqual(actual, baseline.shallow_bytes+extra)
                    self.assertEqual(report["counterfactual_selected_bytes_reduction"], actual-modeled)
                    self.assertFalse(report["aliases"]["bundle_catalogue_same"])
                    self.assertTrue(report["aliases"]["fields_and_case_fields_same"])
                    self.assertEqual(report["aliases"]["projected_fields_same_as_loader"], not gpu)
                    self.assertTrue(report["counterfactual_requires_separate_immutable_seal_lifecycle_qualification"])

    def test_source_contains_no_gc_referents_native_load_or_bpy_import(self):
        tree = ast.parse(Path(subject.__file__).read_text())
        self.assertFalse(any(isinstance(node, ast.Attribute) and node.attr in ("get_referents", "get_referrers", "load") for node in ast.walk(tree)))
        imports = [alias.name for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom)) for alias in node.names]
        self.assertNotIn("bpy", imports)
        self.assertNotIn("gc", imports)

    def test_cold_entry_bootstraps_real_local_imports_before_invalid_pin_gate(self):
        script = r'''
import json,pathlib,runpy,sys
worker=pathlib.Path(sys.argv[1]);root=pathlib.Path.cwd()
assert str(worker.parent) not in sys.path and 'bpy' not in sys.modules
sys.argv=[str(worker),'--input',str(root),'--out',str(root/'unused.json'),'--source-ref','not-a-source-ref']
try:
 runpy.run_path(str(worker),run_name='__main__')
except Exception as error:
 module=sys.modules.get('hybrid_batch_probe')
 result=dict(kind=type(error).__name__,message=str(error),helper=getattr(module,'__file__',None),bpy='bpy' in sys.modules)
 print(json.dumps(result))
 assert not isinstance(error,ModuleNotFoundError) and module is not None and not result['bpy'],result
 assert pathlib.Path(module.__file__).parent==worker.parent,result
else:raise AssertionError('Invalid committed source pin must refuse')
'''
        env = dict(os.environ); env.pop("PYTHONPATH", None)
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([sys.executable, "-I", "-B", "-c", script, str(Path(subject.__file__).resolve())],
                cwd=directory, env=env, text=True, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        report = json.loads(result.stdout)
        self.assertFalse(report["bpy"])


if __name__ == "__main__":
    unittest.main()
