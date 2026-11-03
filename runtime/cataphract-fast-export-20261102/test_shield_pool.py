"""Shield-pool adapter lifecycle controls with explicit fake native boundaries.

The actual adapter runs against cooperative fake Pool/Full/CachedSource classes.
No Blender, RNA, library I/O, rendering, memory saving or source equivalence is
emulated or established. Root independently reviews and owns native qualification.
"""
import builtins
from contextlib import contextmanager
import copy
import importlib.util
import itertools
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace as NS
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
SOURCE_FLAG = "original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged"


def load_adapter():
    spec = importlib.util.spec_from_file_location("shield_pool_test_target", HERE/"shield_pool.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


adapter = load_adapter()


@contextmanager
def forbid_imports(*names):
    original = builtins.__import__
    attempts = []

    def guarded(name, *args, **kwargs):
        if name.split(".")[0] in names:
            attempts.append(name)
            raise AssertionError("Forbidden native/helper import: "+name)
        return original(name, *args, **kwargs)

    with patch("builtins.__import__", guarded):
        yield attempts


class BoundaryFailure(RuntimeError):
    pass


class Environment:
    """Only lifecycle and MRO are modeled; source/image callbacks are sentinels."""
    def __init__(self):
        self.events, self.depth = [], 0
        self.pool_error = self.cache_error = self.source_error = None
        self.cache_init_error = self.native_error = self.pool_verify_error = None
        self.pool_receipt = dict(complete=True, remaining_owned_ids=0)
        self.cache_receipt = dict(closed=True, owned_master_ids=0)
        self.native_receipt = {SOURCE_FLAG: True}
        self.sha = object()
        self.n, self.images = NS(sha=self.sha), object()
        self.library = NS(policy=NS(ScopedImageBuffers=self.scope),
                          frozen=NS(n=self.n), Images=self.images)
        self.native = NS(verify=self.native_verify)
        self.staged = NS(native=self.native,
                         efficient=NS(speed_capture=NS(cache=self.library)))
        self.bpy = object()
        self.batch = ModuleType("hybrid_batch")
        self.helper = ModuleType("shield_library_cache")
        self.batch.bpy, self.batch.staged = self.bpy, self.staged
        self.batch._Pool, self.full = self.classes()
        self.batch.full_capture_class = self.full_capture_class
        self.batch.create_capture = self.off_create
        self.helper.capture_class = self.capture_class
        self.off_result, self.instance, self.factory_call = object(), None, None

    @contextmanager
    def scope(self, native, images):
        if native is not self.n or images is not self.images:
            raise AssertionError("Image scope received the wrong original boundary")
        before = native.sha
        self.depth += 1
        self.events.append(("scope.enter", self.depth))
        native.sha = object()
        try:
            yield NS(report=lambda: dict(fake_image_scope=True))
        finally:
            native.sha = before
            self.events.append(("scope.exit", self.depth))
            self.depth -= 1

    def native_verify(self, capture):
        self.events.append(("native.verify", self.depth))
        if self.native_error is not None:
            raise self.native_error
        return copy.deepcopy(self.native_receipt)

    def full_capture_class(self, staged):
        if staged is not self.staged:
            raise AssertionError("Wrong staged source factory input")
        return self.full

    def off_create(self, item, scratch, **kwargs):
        self.factory_call = (item, scratch, kwargs)
        return self.off_result

    def classes(self):
        env = self

        class Full:
            def __init__(self, item, scratch, *, prepared):
                env.instance = self
                if not hasattr(self, "shield_cache"):
                    raise AssertionError("Cooperative MRO skipped CachedSource.__init__")
                with env.scope(env.n, env.images):
                    env.events.append(("full.init", env.depth))
                    env.source_arguments = (item, scratch, prepared)
                    if env.source_error is not None:
                        raise env.source_error

            def verify(self):
                with env.scope(env.n, env.images):
                    env.events.append(("full.verify", env.depth))
                    return env.native.verify(self)

        class Pool:
            full_source = False

            def __init__(self, item, scratch, *, selected=None, prepared=None, **kwargs):
                env.instance = self
                env.events.append(("pool.init", env.depth))
                env.pool_arguments = (item, scratch, selected, prepared, kwargs)
                if not self.full_source or selected is not None or prepared is None:
                    raise ValueError("Full native inventory requires prepared inputs and no subset")
                super().__init__(item, scratch, prepared=prepared)
                env.events.append(("pool.ready", env.depth))

            def verify(self):
                env.events.append(("pool.verify", env.depth))
                if env.pool_verify_error is not None:
                    raise env.pool_verify_error
                return super().verify()

            def close(self):
                env.events.append(("pool.close", env.depth))
                if env.pool_error is not None:
                    raise env.pool_error
                return copy.deepcopy(env.pool_receipt)

        return Pool, Full

    def capture_class(self, base, bpy, *, enabled):
        if base is not self.full or bpy is not self.bpy or enabled is not True:
            raise AssertionError("Enabled factory did not compose the exact full source")
        env = self

        class Cache:
            def __init__(self):
                env.events.append(("cache.init", env.depth))
                if env.cache_init_error is not None:
                    raise env.cache_init_error
                self.closed = False

            def verify(self):
                env.events.append(("cache.verify", env.depth))

            def report(self):
                return dict(enabled=True, closed=self.closed,
                            owned_master_ids=0 if self.closed else 3)

            def close(self):
                env.events.append(("cache.close", env.depth))
                if env.cache_error is not None:
                    raise env.cache_error
                self.closed = env.cache_receipt.get("closed") is True
                return copy.deepcopy(env.cache_receipt)

        class CachedSource(base):
            def __init__(self, *args, **kwargs):
                env.instance = self
                self.shield_cache = Cache()
                super().__init__(*args, **kwargs)

            def verify(self):
                result = super().verify()
                self.shield_cache.verify()
                return result

        self.cached_source = CachedSource
        return CachedSource

    @contextmanager
    def installed(self):
        with patch.dict(sys.modules, {"hybrid_batch": self.batch,
                                      "shield_library_cache": self.helper}):
            yield self

    def create(self, **kwargs):
        with self.installed():
            return adapter.create_capture("frozen-item", "owned-scratch", enabled=True,
                                          full_inventory=True, prepared={"frozen": True}, **kwargs)


class FactoryTests(unittest.TestCase):
    def test_module_import_does_not_import_native_or_pool_helpers(self):
        with forbid_imports("bpy", "numpy", "mathutils", "hybrid_batch", "shield_library_cache") as attempts:
            module = load_adapter()
        self.assertTrue(callable(module.create_capture))
        self.assertEqual(attempts, [])

    def test_default_off_delegates_exact_arguments_without_shield_import(self):
        env, item, scratch = Environment(), object(), object()
        options = dict(prepared=object(), encoder=object(), stage=object(), selected=("one",),
                       max_contexts=3, verify_reuse=True)
        with env.installed(), forbid_imports("shield_library_cache") as attempts:
            result = adapter.create_capture(item, scratch, **options)
        self.assertIs(result, env.off_result)
        self.assertIs(env.factory_call[0], item)
        self.assertIs(env.factory_call[1], scratch)
        self.assertEqual(env.factory_call[2], dict(full_inventory=False, **options))
        self.assertEqual(attempts, [])
        self.assertEqual(env.events, [])

    def test_disabled_full_inventory_remains_the_existing_factory(self):
        env = Environment()
        with env.installed(), forbid_imports("shield_library_cache"):
            result = adapter.create_capture("item", "scratch", enabled=False,
                                            full_inventory=True, prepared="original")
        self.assertIs(result, env.off_result)
        self.assertEqual(env.factory_call[2], dict(full_inventory=True, prepared="original"))

    def test_modes_reject_non_bools_and_enabled_subsets_before_import(self):
        bad = [dict(enabled=1), dict(enabled=None), dict(full_inventory=1),
               dict(full_inventory="yes"), dict(enabled=True, full_inventory=False)]
        for options in bad:
            with self.subTest(options=options), forbid_imports("hybrid_batch", "shield_library_cache"):
                with self.assertRaises(ValueError):
                    adapter.create_capture("item", "scratch", **options)

    def test_enabled_mro_private_cache_and_full_pool_guards(self):
        env = Environment()
        encoder, stage = object(), object()
        cap = env.create(encoder=encoder, stage=stage, max_contexts=3)
        self.assertTrue(cap.full_source)
        self.assertIsInstance(cap, env.batch._Pool)
        self.assertIsInstance(cap, env.cached_source)
        self.assertEqual(env.events[:4], [("pool.init", 0), ("cache.init", 0),
                                         ("scope.enter", 1), ("full.init", 1)])
        self.assertIs(env.pool_arguments[4]["encoder"], encoder)
        self.assertIs(env.pool_arguments[4]["stage"], stage)
        self.assertEqual(env.source_arguments, ("frozen-item", "owned-scratch", {"frozen": True}))
        self.assertEqual(env.depth, 0)
        self.assertIs(env.n.sha, env.sha)
        for options in (dict(prepared=None), dict(prepared={}, selected=("subset",))):
            fresh = Environment()
            with self.subTest(options=options), fresh.installed(), self.assertRaises(ValueError):
                adapter.create_capture("item", "scratch", enabled=True, full_inventory=True, **options)
            self.assertNotIn("cache.init", [name for name, _ in fresh.events])

    def test_constructor_failure_restores_original_scope_and_exception(self):
        for field in ("source_error", "cache_init_error"):
            env = Environment()
            primary = BoundaryFailure(field)
            setattr(env, field, primary)
            with self.subTest(field=field), self.assertRaises(BoundaryFailure) as caught:
                env.create()
            self.assertIs(caught.exception, primary)
            self.assertEqual(env.depth, 0)
            self.assertIs(env.n.sha, env.sha)
            self.assertGreaterEqual(env.instance._shield_metrics["constructor_seconds"], 0.)


class LifecycleTests(unittest.TestCase):
    def assert_primitive_status(self, cap):
        status = cap.shield_library_status()
        json.dumps(status, allow_nan=False)
        self.assertEqual(status["status"], "EXPERIMENTAL_UNQUALIFIED")
        self.assertEqual(status["strict_source_numeric_status"], "FAILED_STRICT_PHASE96_UV36")
        self.assertIs(status["quality_equivalence_verified"], False)
        return status

    def test_verify_outer_scope_covers_pool_cache_and_existing_inner_scope(self):
        env, ticks = Environment(), itertools.count()
        with patch.object(adapter.time, "monotonic", lambda: next(ticks)/4):
            cap = env.create()
            env.events.clear()
            result = cap.verify()
        self.assertEqual(result, {SOURCE_FLAG: True})
        self.assertEqual(env.events, [("scope.enter", 1), ("pool.verify", 1),
            ("scope.enter", 2), ("full.verify", 2), ("native.verify", 2),
            ("scope.exit", 2), ("cache.verify", 1), ("scope.exit", 1)])
        status = self.assert_primitive_status(cap)
        self.assertEqual(status["timings"]["constructor_seconds"], .25)
        self.assertEqual(status["timings"]["verify_seconds"], .25)
        status["timings"]["verify_seconds"] = -100
        self.assertEqual(cap.shield_library_status()["timings"]["verify_seconds"], .25)
        self.assertEqual(env.depth, 0)
        self.assertIs(env.n.sha, env.sha)

    def test_verify_failure_restores_scope_and_preserves_primary(self):
        env = Environment(); cap = env.create()
        primary = BoundaryFailure("pool shader guard failed")
        env.pool_verify_error = primary
        with self.assertRaises(BoundaryFailure) as caught:
            cap.verify()
        self.assertIs(caught.exception, primary)
        self.assertEqual(env.depth, 0)
        self.assertIs(env.n.sha, env.sha)

    def test_close_order_original_guard_and_repeat_without_rna_or_scope_access(self):
        env = Environment(); cap = env.create(); env.events.clear()

        def forbidden(*args, **kwargs):
            raise AssertionError("Closed adapter touched RNA/dispatch again")

        env.native.verify = forbidden  # The adapter must retain the original captured function.
        cap.verify = forbidden
        first = cap.close()
        self.assertEqual(env.events, [("pool.close", 0), ("scope.enter", 1),
            ("cache.close", 1), ("scope.exit", 1), ("scope.enter", 1),
            ("native.verify", 1), ("scope.exit", 1)])
        self.assertIs(first["complete"], True)
        self.assertIs(first["original_source_guard"][SOURCE_FLAG], True)
        self.assertEqual(first["shield_cache"]["owned_master_ids"], 0)
        self.assert_primitive_status(cap)
        events = list(env.events)
        cap._shield_image_scope = forbidden
        cap.shield_cache = NS(close=forbidden, report=forbidden)
        first["shield_cache"]["owned_master_ids"] = 99
        second = cap.close()
        self.assertIs(second["already_closed"], True)
        self.assertEqual(second["shield_cache"]["owned_master_ids"], 0)
        self.assertEqual(env.events, events)
        json.dumps(second, allow_nan=False)

    def test_pool_failure_stops_cache_and_original_guard(self):
        env = Environment(); cap = env.create(); env.events.clear()
        primary = BoundaryFailure("pool cleanup failed"); env.pool_error = primary
        with self.assertRaises(BoundaryFailure) as caught:
            cap.close()
        self.assertIs(caught.exception, primary)
        self.assertEqual(env.events, [("pool.close", 0)])
        status = self.assert_primitive_status(cap)
        self.assertEqual(status["cleanup"]["errors"][0]["stage"], "pool_close")
        self.assertIs(status["cleanup"]["complete"], False)

    def test_incomplete_pool_receipt_stops_cache(self):
        env = Environment(); cap = env.create(); env.events.clear()
        env.pool_receipt["complete"] = False
        with self.assertRaisesRegex(RuntimeError, "pool IDs"):
            cap.close()
        self.assertEqual(env.events, [("pool.close", 0)])
        self.assertEqual(self.assert_primitive_status(cap)["cleanup"]["errors"][0]["stage"], "pool_close")

    def test_cache_failure_restores_scope_stops_native_and_preserves_primary(self):
        env = Environment(); cap = env.create(); env.events.clear()
        primary = BoundaryFailure("cache close failed"); env.cache_error = primary
        with self.assertRaises(BoundaryFailure) as caught:
            cap.close()
        self.assertIs(caught.exception, primary)
        self.assertEqual(env.events, [("pool.close", 0), ("scope.enter", 1),
                                    ("cache.close", 1), ("scope.exit", 1)])
        self.assertEqual(env.depth, 0)
        self.assertIs(env.n.sha, env.sha)
        self.assertEqual(self.assert_primitive_status(cap)["cleanup"]["errors"][0]["stage"], "cache_close")

    def test_unclosed_or_nonempty_cache_receipt_stops_native(self):
        for receipt in (dict(closed=False, owned_master_ids=0), dict(closed=True, owned_master_ids=1)):
            env = Environment(); cap = env.create(); env.events.clear()
            env.cache_receipt = receipt
            with self.subTest(receipt=receipt), self.assertRaisesRegex(RuntimeError, "masters remain"):
                cap.close()
            self.assertNotIn("native.verify", [name for name, _ in env.events])
            self.assertEqual(self.assert_primitive_status(cap)["cleanup"]["errors"][0]["stage"], "cache_close")

    def test_original_guard_exception_or_nontrue_flag_is_not_success(self):
        for failure in ("exception", "false", "missing", "truthy-int"):
            env = Environment(); cap = env.create(); env.events.clear()
            primary = BoundaryFailure("original guard failed")
            if failure == "exception": env.native_error = primary
            else: env.native_receipt = ({SOURCE_FLAG: False} if failure == "false" else
                                       {SOURCE_FLAG: 1} if failure == "truthy-int" else {})
            with self.subTest(failure=failure), self.assertRaises(RuntimeError) as caught:
                cap.close()
            if failure == "exception": self.assertIs(caught.exception, primary)
            self.assertLess(env.events.index(("cache.close", 1)), env.events.index(("native.verify", 1)))
            self.assertEqual(env.depth, 0)
            self.assertIs(env.n.sha, env.sha)
            status = self.assert_primitive_status(cap)
            self.assertIs(status["cleanup"]["complete"], False)
            self.assertEqual(status["cleanup"]["errors"][0]["stage"], "original_source_verify")

    def test_large_primary_error_cannot_be_replaced_by_receipt_serialization(self):
        env = Environment(); cap = env.create(); env.events.clear()
        primary = BoundaryFailure("diagnostic-overflow:"+"x"*(80*1024)); env.pool_error = primary
        with self.assertRaises(BoundaryFailure) as caught:
            cap.close()
        self.assertIs(caught.exception, primary)
        self.assertEqual(env.events, [("pool.close", 0)])
        status = self.assert_primitive_status(cap)
        self.assertIs(status["cleanup"]["complete"], False)
        self.assertLessEqual(len(json.dumps(status).encode("utf-8")), 64*1024)


if __name__ == "__main__":
    unittest.main()
