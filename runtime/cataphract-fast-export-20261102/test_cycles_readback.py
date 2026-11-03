"""Pure-array and controlled separate-job lifecycle tests; no native Blender proof.

The fake operator owns a simulated engine between jobs and explicitly invokes
its finalizer on engine restoration. This tests manager control flow, not RNA
ownership, native destructor timing, Cycles session reuse or rendering fidelity.
"""
from contextlib import contextmanager
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

import cycles_readback as subject


class Rect:
    def __init__(self, values):
        self.values = values
        self.reads = []

    def foreach_get(self, output):
        self.reads.append((output.dtype, output.ndim, output.size))
        np.copyto(output, self.values.ravel())


def result_for(extent=(3, 2), *, marker=0):
    width, height = extent
    passes = {}
    for ordinal, (_, name, channels) in enumerate(subject.PASS_LAYOUT):
        values = np.arange(width * height * channels, dtype=np.float32)
        values = (values + ordinal * 100 + marker).reshape(height, width, channels)
        passes[name] = NS(channels=channels, rect=Rect(values))
    return NS(resolution_x=width, resolution_y=height,
              layers=[NS(name="OwnedLayer", passes=passes)])


class FakeJobs:
    """Finite fake RNA/engine boundary; the simulation is not native evidence."""
    def __init__(self):
        self.events = []
        self.registry = {}
        self.instance = None
        self.marker = 0
        self.operator_calls = 0
        self.update_error = self.finish_error = None
        self.free_error = None
        self.retain_freed_session = False
        self.duplicate_finish = False
        self.operator_result = {"FINISHED"}
        self.next_pointer = 300
        owner = self

        class Base:
            def __init__(engine):
                owner.next_pointer += 1
                engine._fake_pointer = owner.next_pointer
                engine._result = None

            def as_pointer(engine):
                return engine._fake_pointer

            def get_result(engine):
                if engine._result is None:
                    raise RuntimeError("Fake result unavailable until official finish")
                owner.events.append("read_result")
                return engine._result

            @classmethod
            def bl_rna_get_subclass_py(cls, identifier, default=None):
                return owner.registry.get(identifier, default)

        class Render:
            def __init__(render):
                render._engine = "CYCLES"
                render.use_compositing = True
                render.use_sequencer = True
                render.use_persistent_data = False
                render.threads_mode = "FIXED"
                render.threads = 2
                render.resolution_percentage = 100
                render.resolution_x, render.resolution_y = 3, 2
                render.use_border = render.use_crop_to_border = False

            @property
            def engine(render):
                return render._engine

            @engine.setter
            def engine(render, value):
                owner.events.append(("engine", value))
                if value != render._engine and owner.instance is not None:
                    instance, owner.instance = owner.instance, None
                    # Explicit fake native-owner release; not a Python GC proof.
                    instance.__del__()
                render._engine = value

        self.layer = NS(name="OwnedLayer", as_pointer=lambda: 21)
        self.scene = NS(name="OwnedScene", as_pointer=lambda: 20,
                        view_layers=[self.layer], render=Render())
        self.factory = NS(as_pointer=lambda: 10)
        self.context = NS(scene=self.factory, view_layer=NS(as_pointer=lambda: 11))

        @contextmanager
        def override(**values):
            previous = {key: getattr(self.context, key) for key in values}
            for key, value in values.items():
                setattr(self.context, key, value)
            try:
                yield
            finally:
                for key, value in previous.items():
                    setattr(self.context, key, value)

        self.context.temp_override = override

        def update(engine, data, dg):
            self.events.append("official.update")
            if not engine.session:
                engine.session = 7001
                self.events.append("official.create")
            if self.update_error:
                raise self.update_error

        def render(engine, dg):
            self.events.append("official.render")
            r = self.scene.render
            engine._pending = result_for((r.resolution_x, r.resolution_y), marker=self.marker)
            engine._result = None

        def finish(engine):
            self.events.append("official.finish")
            if self.finish_error:
                raise self.finish_error
            engine._result = engine._pending

        def free(engine):
            self.events.append("official.free")
            if self.free_error:
                raise self.free_error
            if self.retain_freed_session:
                return
            del engine.session

        self.stock = NS(bl_idname="CYCLES", update=update, render=render,
                        render_frame_finish=finish, update_render_passes=lambda *args: None)
        for name in subject.FLAGS:
            setattr(self.stock, name, False)
        self.registry["CYCLES"] = self.stock

        def register(cls):
            self.events.append("register")
            self.registry[cls.bl_idname] = cls

        def unregister(cls):
            r = self.scene.render
            self.events.append(("unregister", r.engine,
                                tuple(getattr(r, key) for key in subject.SAVED_FLAGS)))
            del self.registry[cls.bl_idname]

        def operation(**kwargs):
            self.operator_calls += 1
            assert kwargs == dict(scene=self.scene.name, layer=self.layer.name, write_still=False)
            assert self.context.scene is self.scene and self.context.view_layer is self.layer
            if self.instance is None:
                self.instance = self.registry[subject.ENGINE_ID]()
            dg = NS(mode="RENDER", scene=self.scene)
            self.instance.update(self.bpy.data, dg)
            self.instance.render(dg)
            self.instance.render_frame_finish()
            if self.duplicate_finish:
                self.instance.render_frame_finish()
            return self.operator_result

        self.bpy = NS(context=self.context, data=NS(scenes=[self.factory, self.scene]),
                      types=NS(RenderEngine=Base),
                      app=NS(background=True, is_job_running=lambda name: False),
                      utils=NS(register_class=register, unregister_class=unregister),
                      ops=NS(render=NS(render=operation)))
        self.cycles = NS(CyclesRender=self.stock, engine=NS(free=free))

    def manager(self, **kwargs):
        with patch.object(subject, "official_signature", return_value={"fake_boundary": True}):
            return subject.CyclesReadback(self.bpy, np, self.cycles, self.scene, self.layer, **kwargs)


class PassReaderTests(unittest.TestCase):
    def test_all_fields_use_exact_flat_float32_and_top_down_owned_arrays(self):
        result = result_for()
        values = subject.read_native_passes(result, (3, 2), "OwnedLayer", np)
        for (field, name, channels), actual in zip(subject.PASS_LAYOUT, values):
            rect = result.layers[0].passes[name].rect
            expected = rect.values[::-1]
            if channels == 1:
                expected = expected[:, :, 0]
            np.testing.assert_array_equal(actual, expected)
            self.assertEqual(rect.reads, [(np.dtype(np.float32), 1, 6 * channels)])
            self.assertEqual(actual.dtype, np.float32)
            self.assertTrue(actual.flags.c_contiguous)
            self.assertFalse(actual.flags.writeable)
            self.assertFalse(np.shares_memory(actual, rect.values))
            rect.values.fill(-999)
            self.assertTrue(np.all(actual >= 0), field)
        self.assertEqual(sum(a.nbytes for a in values), 3 * 2 * 28)

    def test_non_square_resizes_recompute_shapes_and_have_no_old_buffer_aliases(self):
        previous = None
        for extent in ((3, 2), (2, 3), (3, 2)):
            current = subject.read_native_passes(result_for(extent), extent, "OwnedLayer", np)
            self.assertEqual(current.rgba.shape, (extent[1], extent[0], 4))
            self.assertEqual(current.aid.shape, (extent[1], extent[0]))
            if previous is not None:
                self.assertFalse(np.shares_memory(current.rgba, previous.rgba))
            previous = current

    def test_bad_film_budget_fails_before_allocating_or_reading(self):
        for extent in ((0, 2), (-1, 2), (True, 2), (3.0, 2), (1025, 1024)):
            with self.subTest(extent=extent), patch.object(np, "empty", side_effect=AssertionError("must not allocate")):
                with self.assertRaisesRegex(RuntimeError, "Finite native film"):
                    subject.read_native_passes(None, extent, "OwnedLayer", np)

    def test_result_extent_and_layer_identity_are_required(self):
        for fault in ("none", "size", "name", "two_layers"):
            result = result_for()
            if fault == "none":
                result = None
            elif fault == "size":
                result.resolution_x = 7
            elif fault == "name":
                result.layers[0].name = "ForeignLayer"
            else:
                result.layers *= 2
            with self.subTest(fault=fault), self.assertRaises(RuntimeError):
                subject.read_native_passes(result, (3, 2), "OwnedLayer", np)

    def test_every_missing_or_wrong_channel_pass_refuses(self):
        for _, name, channels in subject.PASS_LAYOUT:
            for fault in ("missing", "channels"):
                result = result_for()
                if fault == "missing":
                    del result.layers[0].passes[name]
                else:
                    result.layers[0].passes[name].channels = channels + 1
                with self.subTest(name=name, fault=fault), self.assertRaisesRegex(RuntimeError, "Missing/wrong"):
                    subject.read_native_passes(result, (3, 2), "OwnedLayer", np)

    def test_nonfinite_field_refuses_without_normalizing_or_clamping(self):
        for _, name, _ in subject.PASS_LAYOUT:
            for value in (np.nan, np.inf, -np.inf):
                result = result_for()
                result.layers[0].passes[name].rect.values.flat[0] = value
                with self.subTest(name=name, value=value), self.assertRaisesRegex(RuntimeError, "Nonfinite"):
                    subject.read_native_passes(result, (3, 2), "OwnedLayer", np)


class ManagerTests(unittest.TestCase):
    def test_three_separate_jobs_retain_one_fake_engine_until_flags_restore(self):
        fake = FakeJobs()
        manager = fake.manager()
        with manager:
            outputs, receipts = [], []
            for extent, marker in (((3, 2), 0), ((2, 3), 9), ((3, 2), 0)):
                fake.scene.render.resolution_x, fake.scene.render.resolution_y = extent
                fake.marker = marker
                fields, receipt = manager.render()
                outputs.append(fields)
                receipts.append(receipt)
            stats = manager.stats()
            self.assertEqual((stats["constructors"], stats["created_outer_sessions"], stats["freed_outer_sessions"]), (1, 1, 0))
            self.assertEqual((stats["official_updates"], stats["native_renders"], stats["official_finishes"]), (3, 3, 3))
            self.assertEqual({r["constructor_generation"] for r in receipts}, {1})
            self.assertEqual(len({r["engine_pointer"] for r in receipts}), 1)
            self.assertEqual({r["outer_session_handle"] for r in receipts}, {7001})
            self.assertEqual([r["extent"] for r in receipts], [(3, 2), (2, 3), (3, 2)])
            self.assertEqual(fake.events.count("official.free"), 0)
            self.assertEqual(fake.events.count(("engine", subject.ENGINE_ID)), 1)
            np.testing.assert_array_equal(outputs[0].rgba, outputs[2].rgba)
            self.assertNotEqual(float(outputs[0].rgba[0, 0, 0]), float(outputs[1].rgba[0, 0, 0]))
        self.assertEqual(fake.events.count("official.free"), 1)
        self.assertEqual(fake.events[-1], ("unregister", "CYCLES", (True, True, False)))
        self.assertFalse(manager.stats()["live_outer_session_handles"])
        self.assertIs(fake.registry["CYCLES"], fake.stock)
        self.assertNotIn(subject.ENGINE_ID, fake.registry)
        self.assertIs(fake.context.scene, fake.factory)
        before = list(fake.events)
        self.assertTrue(manager.close()["complete"])
        self.assertEqual(fake.events, before)

    def test_identifier_collision_and_stock_identity_fail_before_mutation(self):
        for fault in ("collision", "stock"):
            fake = FakeJobs()
            manager = fake.manager()
            fake.registry[subject.ENGINE_ID if fault == "collision" else "CYCLES"] = object()
            with self.subTest(fault=fault), self.assertRaises(RuntimeError):
                manager.__enter__()
            self.assertEqual(fake.events, [])
            self.assertEqual(fake.scene.render.engine, "CYCLES")

    def test_bad_manager_budget_refuses_before_signature_probe(self):
        fake = FakeJobs()
        for bound in (0, -1, True, 3.5, subject.MAX_PIXELS + 1):
            with self.subTest(bound=bound), patch.object(subject, "official_signature", side_effect=AssertionError("must not probe")):
                with self.assertRaisesRegex(RuntimeError, "film bound"):
                    subject.CyclesReadback(fake.bpy, np, fake.cycles, fake.scene, fake.layer, max_pixels=bound)

    def test_flags_film_and_context_guards_block_operator_calls(self):
        for fault in ("flags", "film", "context", "view_layer", "thread", "foreign_registry"):
            fake = FakeJobs()
            manager = fake.manager(max_pixels=6)
            with manager:
                restore = None
                if fault == "flags":
                    fake.scene.render.use_compositing = True
                    restore = lambda: setattr(fake.scene.render, "use_compositing", False)
                elif fault == "film":
                    fake.scene.render.resolution_x = 4
                elif fault == "context":
                    fake.context.scene = fake.scene
                    restore = lambda: setattr(fake.context, "scene", fake.factory)
                elif fault == "view_layer":
                    original_layer = fake.context.view_layer
                    fake.context.view_layer = fake.layer
                    restore = lambda: setattr(fake.context, "view_layer", original_layer)
                elif fault == "foreign_registry":
                    fake.registry[subject.ENGINE_ID] = object()
                    restore = lambda: fake.registry.update({subject.ENGINE_ID: manager._type})
                try:
                    if fault == "thread":
                        with patch.object(subject.threading, "get_ident", return_value=manager._thread + 1):
                            with self.assertRaises(RuntimeError):
                                manager.render()
                    else:
                        with self.assertRaises(RuntimeError):
                            manager.render()
                    self.assertEqual(fake.operator_calls, 0)
                finally:
                    if restore:
                        restore()

    def test_official_update_or_finish_error_remains_primary_and_scope_frees(self):
        for fault in ("update", "finish"):
            fake = FakeJobs()
            manager = fake.manager()
            setattr(fake, fault + "_error", RuntimeError("injected official " + fault))
            with self.subTest(fault=fault):
                with self.assertRaisesRegex(RuntimeError, "injected official " + fault):
                    with manager:
                        manager.render()
                self.assertFalse(manager._busy)
                self.assertIsNone(manager._job)
                self.assertIsNone(manager._fields)
                self.assertEqual(fake.events.count("official.free"), 1)
                self.assertNotIn(subject.ENGINE_ID, fake.registry)

    def test_duplicate_finish_and_cancelled_operator_never_return_fields(self):
        for fault in ("duplicate", "cancelled"):
            fake = FakeJobs()
            manager = fake.manager()
            fake.duplicate_finish = fault == "duplicate"
            if fault == "cancelled":
                fake.operator_result = {"CANCELLED"}
            with self.subTest(fault=fault), self.assertRaises(RuntimeError):
                with manager:
                    manager.render()
            self.assertFalse(manager._busy)
            self.assertIsNone(manager._fields)
            self.assertEqual(fake.events.count("official.free"), 1)

    def test_foreign_close_registry_refuses_without_overwriting_or_unregistering(self):
        fake = FakeJobs()
        manager = fake.manager().__enter__()
        fake.registry[subject.ENGINE_ID] = object()
        before = list(fake.events)
        with self.assertRaisesRegex(RuntimeError, "foreign readback engine"):
            manager.close()
        self.assertEqual(fake.events, before)
        fake.registry[subject.ENGINE_ID] = manager._type
        manager.close()

    def test_pre_close_hook_runs_with_live_session_before_any_restore_or_unregister(self):
        fake = FakeJobs()

        def guard():
            fake.events.append("pre_close_guard")
            self.assertEqual(fake.scene.render.engine, subject.ENGINE_ID)
            self.assertEqual(tuple(getattr(fake.scene.render, key) for key in subject.SAVED_FLAGS), (False, False, True))
            self.assertIs(fake.registry[subject.ENGINE_ID], manager._type)
            self.assertEqual(manager.stats()["live_outer_session_handles"], [7001])
            self.assertEqual(manager.stats()["freed_outer_sessions"], 0)

        manager = fake.manager(pre_close=guard).__enter__()
        manager.render()
        result = manager.close()
        self.assertTrue(result["caller_pre_close_guard_checked"])
        self.assertLess(fake.events.index("pre_close_guard"), fake.events.index(("engine", "CYCLES")))
        self.assertLess(fake.events.index(("engine", "CYCLES")), len(fake.events) - 1)

    def test_pre_close_hook_failure_preserves_engine_flags_registration_and_session(self):
        fake = FakeJobs()

        def guard():
            raise RuntimeError("injected caller ownership refusal")

        manager = fake.manager(pre_close=guard).__enter__()
        manager.render()
        before = list(fake.events)
        with self.assertRaisesRegex(RuntimeError, "caller ownership refusal"):
            manager.close()
        self.assertEqual(fake.events, before)
        self.assertEqual(fake.scene.render.engine, subject.ENGINE_ID)
        self.assertEqual(tuple(getattr(fake.scene.render, key) for key in subject.SAVED_FLAGS), (False, False, True))
        self.assertIs(fake.registry[subject.ENGINE_ID], manager._type)
        self.assertEqual(manager.stats()["live_outer_session_handles"], [7001])
        self.assertEqual(manager.stats()["freed_outer_sessions"], 0)
        self.assertFalse(manager._preclose_checked)
        manager.pre_close = None  # Restore only this fake fixture's cleanup path.
        manager.close()

    def test_free_exception_or_retained_handle_cannot_report_cleanup_complete(self):
        for fault in ("throws", "retains"):
            fake = FakeJobs()
            manager = fake.manager().__enter__()
            manager.render()
            if fault == "throws":
                fake.free_error = RuntimeError("injected official free")
            else:
                fake.retain_freed_session = True
            with self.subTest(fault=fault), self.assertRaisesRegex(RuntimeError, "release incomplete"):
                manager.close()
            self.assertTrue(manager.stats()["live_outer_session_handles"])
            self.assertTrue(manager.stats()["cleanup_errors"])
            self.assertEqual(manager.stats()["freed_outer_sessions"], 0)
            self.assertNotIn(subject.ENGINE_ID, fake.registry)
            self.assertEqual(fake.scene.render.engine, "CYCLES")

    def test_operation_and_cleanup_failure_keep_both_errors(self):
        fake = FakeJobs()
        manager = fake.manager()
        fake.finish_error = RuntimeError("injected primary finish")
        fake.free_error = RuntimeError("injected cleanup free")
        with self.assertRaises(BaseExceptionGroup) as raised:
            with manager:
                manager.render()
        self.assertEqual(str(raised.exception.exceptions[0]), "injected primary finish")
        self.assertIn("release incomplete", str(raised.exception.exceptions[1]))
        self.assertTrue(any("injected cleanup free" in row for row in manager.stats()["cleanup_errors"]))

    def test_official_signature_refuses_wrong_build_before_reading_sources(self):
        wrong = NS(app=NS(background=False, version=(4, 4, 0), build_hash=b"05377985c527"))
        with patch.object(subject.Path, "read_bytes", side_effect=AssertionError("must not read")):
            with self.assertRaisesRegex(RuntimeError, "Pinned background"):
                subject.official_signature(wrong, NS())


if __name__ == "__main__":
    unittest.main()
