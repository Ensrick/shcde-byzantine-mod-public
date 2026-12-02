"""Prepared-cache and projection controls; no Blender/source loading."""
import ast
import copy
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("view_probe_candidate", HERE / "view_probe.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class Matrix:
    def __init__(self, values):
        self.values = values
    def __array__(self, dtype=None, copy=None):
        return np.array(self.values, dtype=dtype, copy=True)


class PreparedTests(unittest.TestCase):
    def data(self):
        return {"refs": {"values": (np.array([1., -0.], dtype=np.float32), Path("source.blend")),
                         "matrix": Matrix(np.eye(4).tolist()), "scalar": np.float32(.25)},
                "donors": {"fixed": [True, 1, .25, None, "name"]}}

    def receipt(self, hit):
        return dict(hit=hit, sha256="a"*64, bytes=20, namespace="root", dependency_sha256="b"*64,
                    dependency_manifest_sha256="b"*64)

    def test_second_native_get_is_actual_hit_with_discovery_blocked(self):
        calls = []
        def loader(*args, **kwargs):
            calls.append(kwargs)
            if len(calls) == 2:
                with self.assertRaisesRegex(RuntimeError, "native discovery"):
                    kwargs["discovery_context_factory"]()
            return self.data(), self.receipt(len(calls) == 2)
        data, proof = probe.verified_preparation(loader, "cache", "root", NS(sf=NS(Matrix=Matrix)), lambda: "scene")
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0], {})
        self.assertTrue(proof["second"]["hit"])
        self.assertTrue(proof["same_typed_values"])
        self.assertTrue(proof["scene_identity_unchanged"])
        self.assertIsNotNone(proof["cold_build_seconds"])

    def test_existing_first_hit_is_not_reported_as_a_cold_build(self):
        _, proof = probe.verified_preparation(lambda *a, **k: (self.data(), self.receipt(True)),
            "cache", "root", NS(sf=NS(Matrix=Matrix)), lambda: "scene")
        self.assertIsNone(proof["cold_build_seconds"])

    def test_cache_miss_modified_hash_typed_values_or_scene_refuses(self):
        for defect in ("miss", "hash", "data", "scene"):
            calls = []
            def loader(*a, **kw):
                calls.append(kw)
                data, receipt = self.data(), self.receipt(bool(kw))
                if kw:
                    if defect == "miss": receipt["hit"] = False
                    if defect == "hash": receipt["sha256"] = "c"*64
                    if defect == "data": data["donors"]["fixed"][1] = True
                return data, receipt
            identities = iter(("before", "after")) if defect == "scene" else iter(("same", "same"))
            with self.subTest(defect=defect), self.assertRaises(RuntimeError):
                probe.verified_preparation(loader, "cache", "root", NS(sf=NS(Matrix=Matrix)), lambda: next(identities))

    def test_typed_comparison_preserves_float_bits_arrays_and_container_types(self):
        data = self.data()
        self.assertTrue(probe.same_typed(data, copy.deepcopy(data), matrix_type=Matrix))
        for a, b in ((0., -0.), (1, True), ([1], (1,)),
                     (np.array([1], np.float32), np.array([1], np.float64))):
            self.assertFalse(probe.same_typed(a, b, matrix_type=Matrix))
        self.assertFalse(probe.same_typed(Matrix([[1, 2, 3], [4, 5, 6]]),
                                          Matrix([[1, 2], [3, 4], [5, 6]]), matrix_type=Matrix))
        with self.assertRaises(TypeError):
            probe.same_typed(NS(), NS(), matrix_type=Matrix)


class ProductionHitTests(unittest.TestCase):
    """One production loader call; the real loader owns codec/dependency proof."""
    data = PreparedTests.data
    receipt = PreparedTests.receipt

    def test_one_hit_brackets_loader_and_does_not_claim_two_get_equivalence(self):
        events = []
        def identity():
            events.append('scene')
            return 'main-scene'
        def loader(*args, **kwargs):
            events.append('load')
            with self.assertRaisesRegex(RuntimeError, 'native discovery'):
                kwargs['discovery_context_factory']()
            return self.data(), self.receipt(True)
        data, proof = probe.validated_preparation_hit(loader, 'cache', 'root', NS(), identity)
        self.assertEqual(events, ['scene', 'load', 'scene'])
        self.assertTrue(probe.same_typed(data, self.data(), matrix_type=Matrix))
        self.assertEqual(proof['validated_gets'], 1)
        self.assertTrue(proof['cache']['hit'])
        self.assertTrue(proof['discovery_blocked'])
        self.assertTrue(proof['scene_identity_unchanged'])
        for key in ('first', 'second', 'first_get_seconds', 'warm_get_seconds', 'same_typed_values'):
            self.assertNotIn(key, proof)

    def test_miss_discovery_loader_failure_or_changed_scene_withholds_receipt(self):
        for defect in ('miss', 'discovery', 'loader', 'scene', 'pair', 'receipt'):
            calls, events = [], []
            def identity():
                events.append('scene')
                return 'changed' if defect == 'scene' and calls else 'same'
            def loader(*args, **kwargs):
                calls.append(kwargs)
                if defect == 'discovery': kwargs['discovery_context_factory']()
                if defect == 'loader': raise ValueError('actual loader failed')
                data, receipt = self.data(), self.receipt(defect != 'miss')
                if defect == 'pair': data = {'refs': {}}
                if defect == 'receipt': del receipt['dependency_manifest_sha256']
                return data, receipt
            with self.subTest(defect=defect), self.assertRaises((RuntimeError, ValueError)):
                probe.validated_preparation_hit(loader, 'cache', 'root', NS(), identity)
            self.assertEqual(len(calls), 1)
            self.assertEqual(events, ['scene', 'scene'])

    def source_fixture(self):
        # Reuse the maintained tiny-source setup, not another fake cache codec.
        import test_source_refs as source_tests
        fixture = source_tests.DependencyTests('runTest')
        fixture.setUp()
        self.addCleanup(fixture.tearDown)
        return fixture, source_tests.subject

    def test_real_loader_rehashes_one_manifest_and_decodes_typed_hit(self):
        fixture, source = self.source_fixture()
        original, _ = fixture.load()
        with patch.object(source, 'dependency_manifest', wraps=source.dependency_manifest) as manifest:
            data, proof = probe.validated_preparation_hit(source.load_prepared, fixture.cache,
                fixture.root, fixture.loadout, lambda: 'scene')
        self.assertEqual(manifest.call_count, 1)
        self.assertEqual((fixture.calls, fixture.enters), (1, 1))
        self.assertTrue(proof['cache']['hit'])
        self.assertTrue(probe.same_typed(original, data, matrix_type=type(original['refs']['transform'])))
        self.assertEqual(proof['cache']['dependency_manifest_sha256'], proof['cache']['dependency_sha256'])
        self.assertEqual(sum(row['kind'] == 'scene' for row in proof['cache']['dependency_manifest']['files']), 11)

    def test_real_loader_rejects_source_or_donor_changes_without_discovery(self):
        for defect in ('donor', 'helper', 'missing'):
            with self.subTest(defect=defect):
                fixture, source = self.source_fixture()
                fixture.load()
                prior = fixture.cache.read_bytes()
                if defect == 'donor':
                    fixture.write(fixture.root/fixture.coats[0]['scene'], b'changed donor bytes')
                elif defect == 'helper':
                    fixture.write(fixture.extra, b'changed loaded source helper')
                else:
                    fixture.cache.unlink()
                with self.assertRaises((ValueError, RuntimeError)):
                    probe.validated_preparation_hit(source.load_prepared, fixture.cache,
                        fixture.root, fixture.loadout, lambda: 'scene')
                self.assertEqual((fixture.calls, fixture.enters), (1, 1))
                if defect != 'missing': self.assertEqual(fixture.cache.read_bytes(), prior)

    def test_real_codec_rejects_corrupt_and_invalid_typed_payloads(self):
        import hashlib
        import json
        for defect in ('integrity', 'typed'):
            with self.subTest(defect=defect):
                fixture, source = self.source_fixture()
                fixture.load()
                raw = fixture.cache.read_bytes()
                if defect == 'integrity':
                    corrupt = raw[:-1]+bytes([raw[-1]^1])
                else:
                    codec = source.cache
                    body = json.loads(raw[codec.HEADER.size:])
                    body['data'] = ['unsupported_object', 'must not construct']
                    payload = json.dumps(body, separators=(',', ':')).encode('utf-8')
                    corrupt = codec.HEADER.pack(b'CPR1', len(payload), hashlib.sha256(payload).digest())+payload
                fixture.cache.write_bytes(corrupt)
                with self.assertRaises(source.cache.CacheError):
                    probe.validated_preparation_hit(source.load_prepared, fixture.cache,
                        fixture.root, fixture.loadout, lambda: 'scene')
                self.assertEqual((fixture.calls, fixture.enters), (1, 1))
                self.assertEqual(fixture.cache.read_bytes(), corrupt)


class ProductionPreparationEntryTests(unittest.TestCase):
    """Execute the actual production entry blocks with only loader/Blender doubles."""
    data = PreparedTests.data
    receipt = PreparedTests.receipt

    def entry(self, name):
        tree = ast.parse((HERE/name).read_bytes())
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'main')
        calls, scenes = [], []
        def identity():
            scenes.append('scene')
            return 'same-main'
        def loader(*args, **kwargs):
            calls.append(kwargs)
            with self.assertRaises(RuntimeError): kwargs['discovery_context_factory']()
            return self.data(), self.receipt(True)
        scope = dict(load_prepared=loader, identity=identity, CACHE='cache', cache='cache', ROOT='root',
            sys=sys, result={}, metadata_option=object(), args=NS(action_readback=False),
            bpy=NS(data=NS(filepath='scene', scenes=[])), need=lambda ok, why: self.assertTrue(ok, why))
        imports = [node for node in ast.walk(main) if isinstance(node, ast.ImportFrom) and node.module == 'view_probe']
        if name == 'action_export.py':
            block = next(node for node in main.body if isinstance(node, ast.If)
                and 'metadata_option is not None' in ast.unparse(node.test)
                and any(isinstance(x, ast.ImportFrom) and x.module == 'view_probe' for x in node.body))
            body = [block]
        else:
            owner = next(node for node in ast.walk(main) if isinstance(node, ast.Try)
                and any(isinstance(x, ast.FunctionDef) and x.name == 'cached_only' for x in node.body))
            start = next(i for i, node in enumerate(owner.body) if isinstance(node, ast.FunctionDef) and node.name == 'cached_only')
            end = next(i for i, node in enumerate(owner.body) if isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name) and t.value.id == 'result'
                    and isinstance(t.slice, ast.Constant) and t.slice.value == 'prepared_cache' for t in node.targets))
            body = imports+owner.body[start:end+1]
        with patch.dict(sys.modules, {'view_probe': probe, 'loadout': NS(sf=NS(Matrix=Matrix))}):
            exec(compile(ast.Module(body=body, type_ignores=[]), name, 'exec'), scope)
        self.assertEqual(len(calls), 1, 'PREPARED-SINGLE-01: production must perform exactly one freshly validated hit')
        self.assertEqual(scope['preparation']['validated_gets'], 1)
        self.assertTrue(scope['preparation']['cache']['hit'])
        self.assertNotIn('second', scope['preparation'])
        self.assertNotIn('same_typed_values', scope['preparation'])

    def test_actor_production_entry_uses_one_validated_hit(self):
        self.entry('actor_same_film_probe.py')

    def test_action_production_entry_uses_one_validated_hit(self):
        self.entry('action_export.py')


class ProjectionTests(unittest.TestCase):
    def test_declared_commit_must_match_actual_worker_helpers(self):
        canonical = (HERE/"view_probe.py").read_bytes().replace(b"\r\n", b"\n")
        with patch.object(probe, "HELPERS", ("view_probe.py",)), \
                patch.object(probe.subprocess, "check_output", return_value=canonical) as git:
            result = probe.committed_helpers("a"*40)
            self.assertIn("view_probe.py", result)
            self.assertIn("a"*40+":runtime/cataphract-fast-export-20261102/view_probe.py", git.call_args.args[0])
        with patch.object(probe, "HELPERS", ("view_probe.py",)), \
                patch.object(probe.subprocess, "check_output", return_value=b"different"):
            with self.assertRaisesRegex(RuntimeError, "Uncommitted"):
                probe.committed_helpers("a"*40)

    def test_literal_full_projection_is_negative_when_over_budget(self):
        rows = [dict(snapshot_seconds=1., batch_seconds=5., packet_write_seconds=.2)]*2
        r = probe.project_full(rows, selected_cases=2, total_phases=1504, action_count=17,
            first_get_seconds=80., warm_get_seconds=.5, construction_seconds=5.)
        self.assertEqual(r["estimated_seconds"], 80+17*5.5+1504*(1+37*5.2))
        self.assertFalse(r["projected_render_only_under45"])
        self.assertFalse(r["full_budget_qualified"])

    def test_optimistic_partial_projection_still_does_not_certify_delivery(self):
        r = probe.project_full([dict(snapshot_seconds=.1, batch_seconds=.01, packet_write_seconds=0.)],
            selected_cases=2, total_phases=1504, action_count=17,
            first_get_seconds=1., warm_get_seconds=.1, construction_seconds=.1)
        self.assertTrue(r["projected_render_only_under45"])
        self.assertFalse(r["full_budget_qualified"])

    def test_asset_imports_follow_actual_worker_gate(self):
        tree = ast.parse((HERE/"view_probe.py").read_text(encoding="utf-8"))
        imports = {a.name.split(".")[0] for node in tree.body if isinstance(node, ast.Import) for a in node.names}
        imports |= {n.module.split(".")[0] for n in tree.body if isinstance(n, ast.ImportFrom)}
        self.assertTrue(imports.isdisjoint({"bpy", "numpy", "view_batch", "source_refs"}))
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        gate = next(i for i, n in enumerate(main.body) if isinstance(n, ast.Expr)
            and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Name) and n.value.func.id == "await_start")
        native = next(i for i, n in enumerate(main.body) if isinstance(n, ast.Import)
            and any(a.name == "bpy" for a in n.names))
        self.assertLess(gate, native)


if __name__ == "__main__":
    unittest.main()
