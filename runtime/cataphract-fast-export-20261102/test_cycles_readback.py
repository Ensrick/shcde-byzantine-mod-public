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
        self.inside_operator = False
        self.callback_phase = None
        self.native_postprocess = True
        self.native_flags = {}
        self.rna_identifier = subject.ENGINE_ID
        self.update_error = self.finish_error = None
        self.compositor_error = self.compositor_hook = None
        self.free_error = None
        self.retain_freed_session = False
        self.duplicate_finish = False
        self.operator_result = {"FINISHED"}
        self.next_pointer = 300
        owner = self

        class Base:
            def __getattribute__(engine, name):
                # Named fake RNA boundary: instance values bypass class declarations.
                if name == "bl_use_postprocess":
                    return owner.native_flags.get(owner.callback_phase, owner.native_postprocess)
                if name == "bl_rna":
                    return NS(identifier=owner.rna_identifier)
                return object.__getattribute__(engine, name)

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

        self.layer = NS(name="OwnedLayer", as_pointer=lambda: 21, use_pass_z=True)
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

        self.stock = NS(bl_idname="CYCLES", bl_use_postprocess=True, update=update, render=render,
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
            self.events.append(("depth_enabled_at_render", self.layer.use_pass_z))
            if self.instance is None:
                self.instance = self.registry[subject.ENGINE_ID]()
            dg = NS(mode="RENDER", scene=self.scene)
            self.inside_operator = True
            try:
                self.callback_phase = "update"
                self.instance.update(self.bpy.data, dg)
                self.callback_phase = "render"
                self.instance.render(dg)
                self.callback_phase = "finish"
                self.instance.render_frame_finish()
                if self.duplicate_finish:
                    self.instance.render_frame_finish()
                if self.scene.render.use_compositing:
                    self.events.append("compositor")
                    if self.compositor_error:
                        raise self.compositor_error
                    if self.compositor_hook:
                        self.compositor_hook(self.instance._result)
                return self.operator_result
            finally:
                self.inside_operator = False
                self.callback_phase = None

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


class PostprocessProofTests(unittest.TestCase):
    def test_public_flag_is_observed_without_inferred_default_or_engine_creation(self):
        for value in (True, False, 1, np.bool_(True), "descriptor", None):
            proof = subject.diagnostic_postprocess_proof(NS(CyclesRender=NS(bl_use_postprocess=value)))
            self.assertIs(proof["qualified"], type(value) is bool and value)
            self.assertEqual(proof["actual_type"], type(value).__module__ + "." + type(value).__qualname__)
            self.assertEqual(proof["declared_descriptor_type"], proof["actual_type"])
            self.assertIs(proof["actual_value"], value if type(value) is bool else None)
            self.assertEqual(proof["registration_source_ref"], "05377985c527e36f04c241610e7332b7828e0cdf")
        proof = subject.diagnostic_postprocess_proof(NS(CyclesRender=NS()))
        self.assertFalse(proof["qualified"])
        self.assertIsNone(proof["actual_type"])
        self.assertIsNone(proof["declared_descriptor_type"])

    def test_descriptor_is_reported_without_repr_or_unwrapping_into_a_flag(self):
        class Descriptor:
            def __repr__(self):
                raise AssertionError("must not call arbitrary descriptor repr")
        value = Descriptor()
        proof = subject.diagnostic_postprocess_proof(NS(CyclesRender=NS(bl_use_postprocess=value)))
        self.assertFalse(proof["qualified"])
        self.assertTrue(proof["actual_type"].endswith(".Descriptor"))
        self.assertTrue(proof["declared_descriptor_type"].endswith(".Descriptor"))
        self.assertLessEqual(len(proof["actual_value_repr"]), 194)
        for value in ("x" * 10000, 1 << 20000):
            proof = subject.diagnostic_postprocess_proof(NS(CyclesRender=NS(bl_use_postprocess=value)))
            self.assertFalse(proof["qualified"])
            self.assertLessEqual(len(proof["actual_value_repr"]), 192)

    def test_public_access_error_is_reported_and_cancellation_propagates(self):
        class Stock:
            @property
            def bl_use_postprocess(self):
                raise RuntimeError("public RNA access refusal")
        proof = subject.diagnostic_postprocess_proof(NS(CyclesRender=Stock()))
        self.assertFalse(proof["qualified"])
        self.assertEqual(proof["declared_descriptor_type"], "builtins.property")
        self.assertEqual(proof["read_error_type"], "builtins.RuntimeError")
        class Cancelled:
            @property
            def bl_use_postprocess(self):
                raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            subject.diagnostic_postprocess_proof(NS(CyclesRender=Cancelled()))


class ManagerTests(unittest.TestCase):
    def test_opt_in_omits_only_unused_depth_and_restores_after_failure(self):
        fake = FakeJobs()
        with fake.manager() as manager:
            baseline, _ = manager.render()
        with self.assertRaisesRegex(RuntimeError, "controlled post-render error"):
            with fake.manager(omit_builtin_depth=True) as manager:
                self.assertIs(fake.layer.use_pass_z, False)
                candidate, receipt = manager.render()
                self.assertIs(receipt["builtin_depth_omitted"], True)
                for before, after in zip(baseline, candidate, strict=True):
                    np.testing.assert_array_equal(before, after)
                raise RuntimeError("controlled post-render error")
        self.assertIs(fake.layer.use_pass_z, True)
        self.assertEqual([event[1] for event in fake.events
                          if isinstance(event, tuple) and event[0] == "depth_enabled_at_render"],
                         [True, False])

    def test_omission_refuses_compositor_and_pre_render_flag_drift(self):
        fake = FakeJobs()
        with self.assertRaisesRegex(RuntimeError, "requires direct readback"):
            fake.manager(diagnostic_compositor=True, omit_builtin_depth=True)
        with fake.manager(omit_builtin_depth=True) as manager:
            fake.layer.use_pass_z = True
            with self.assertRaisesRegex(RuntimeError, "Built-in Depth setting changed"):
                manager.render()
        self.assertEqual(fake.operator_calls, 0)
        self.assertIs(fake.layer.use_pass_z, True)

    def test_diagnostic_bool_refuses_before_signature_probe_or_mutation(self):
        fake = FakeJobs()
        for value in (0, 1, None, "true", [], object(), np.bool_(True)):
            with self.subTest(value=value), patch.object(subject, "official_signature",
                    side_effect=AssertionError("must not probe")):
                with self.assertRaisesRegex(RuntimeError, "diagnostic_compositor.*bool"):
                    subject.CyclesReadback(fake.bpy, np, fake.cycles, fake.scene, fake.layer,
                                          diagnostic_compositor=value)
            self.assertEqual(fake.events, [])

    def test_diagnostic_requires_exact_public_stock_postprocess_before_mutation(self):
        for value in (False, 0, 1, None, "true", np.bool_(True), "missing"):
            fake = FakeJobs()
            if type(value) is str and value == "missing":
                del fake.stock.bl_use_postprocess
            else:
                fake.stock.bl_use_postprocess = value
            with self.subTest(value=value), self.assertRaisesRegex(RuntimeError, "stock.*postprocess"):
                fake.manager(diagnostic_compositor=True)
            self.assertEqual(fake.events, [])
            self.assertEqual(fake.scene.render.engine, "CYCLES")

    def test_default_never_requires_or_copies_optional_stock_postprocess(self):
        fake = FakeJobs()
        del fake.stock.bl_use_postprocess
        manager = fake.manager()
        with manager:
            self.assertNotIn("bl_use_postprocess", manager._type.__dict__)
            fields, receipt = manager.render()
            self.assertFalse(receipt["diagnostic_compositor"])
            self.assertFalse(manager.stats()["diagnostic_compositor"])
            self.assertNotIn("compositor", fake.events)
            self.assertTrue(np.isfinite(fields.aid).all())

    def test_diagnostic_copies_before_fake_compositor_and_reuses_one_engine(self):
        fake = FakeJobs()
        def composite(result):
            # Explicit fake compositor boundary: overwrite RNA after direct copy.
            for value in result.layers[0].passes.values():
                value.rect.values.fill(-999)
        fake.compositor_hook = composite
        manager = fake.manager(diagnostic_compositor=True)
        with manager:
            self.assertIs(manager._type.bl_use_postprocess, True)
            for _ in range(4):
                fields, receipt = manager.render()
                self.assertTrue(receipt["diagnostic_compositor"])
                self.assertTrue(all(np.all(value >= 0) for value in fields))
                self.assertTrue(all(not value.flags.writeable for value in fields))
            self.assertTrue(manager.stats()["diagnostic_compositor"])
            self.assertEqual(fake.events.count("compositor"), 4)
            self.assertEqual(fake.events.count("official.create"), 1)
            self.assertEqual(fake.events.count(("engine", subject.ENGINE_ID)), 1)
            self.assertEqual([event for event in fake.events if event in
                ("official.render", "official.finish", "read_result", "compositor")],
                ["official.render", "official.finish", "read_result", "compositor"] * 4)
        self.assertEqual(fake.events.count("official.free"), 1)
        self.assertEqual(fake.events[-1], ("unregister", "CYCLES", (True, True, False)))

    def test_diagnostic_flag_drift_refuses_before_operator_or_registration(self):
        fake = FakeJobs()
        manager = fake.manager(diagnostic_compositor=True)
        fake.stock.bl_use_postprocess = False
        with self.assertRaisesRegex(RuntimeError, "stock.*postprocess"):
            manager.__enter__()
        self.assertEqual(fake.events, [])
        fake.stock.bl_use_postprocess = True
        with manager:
            for fault in ("scene", "stock", "custom", "module"):
                if fault == "scene":
                    fake.scene.render.use_compositing = False
                elif fault == "stock":
                    fake.stock.bl_use_postprocess = False
                elif fault == "custom":
                    manager._type.bl_use_postprocess = False
                else:
                    fake.cycles.CyclesRender = NS(bl_use_postprocess=True)
                try:
                    with self.subTest(fault=fault), self.assertRaises(RuntimeError):
                        manager.render()
                    self.assertEqual(fake.operator_calls, 0)
                finally:
                    fake.scene.render.use_compositing = True
                    fake.stock.bl_use_postprocess = manager._type.bl_use_postprocess = True
                    fake.cycles.CyclesRender = fake.stock

    def test_diagnostic_success_and_exceptions_restore_both_original_flag_values(self):
        for saved in (True, False):
            for fault in (None, "update", "finish", "compositor", "cancelled", "duplicate"):
                fake = FakeJobs()
                fake.scene.render.use_compositing = saved
                manager = fake.manager(diagnostic_compositor=True)
                if fault in ("update", "finish", "compositor"):
                    setattr(fake, fault + "_error", RuntimeError("injected " + fault))
                elif fault == "cancelled":
                    fake.operator_result = {"CANCELLED"}
                elif fault == "duplicate":
                    fake.duplicate_finish = True
                def run():
                    with manager:
                        manager.render()
                with self.subTest(saved=saved, fault=fault):
                    if fault is None:
                        run()
                    else:
                        with self.assertRaises(RuntimeError):
                            run()
                    self.assertIs(fake.scene.render.use_compositing, saved)
                    self.assertTrue(fake.scene.render.use_sequencer)
                    self.assertFalse(fake.scene.render.use_persistent_data)
                    self.assertEqual(fake.scene.render.engine, "CYCLES")
                    self.assertIs(fake.registry["CYCLES"], fake.stock)
                    self.assertNotIn(subject.ENGINE_ID, fake.registry)
                    self.assertEqual(fake.events.count("official.free"), 1)
                    self.assertFalse(manager._busy)
                    self.assertIsNone(manager._fields)

    def test_diagnostic_preclose_and_foreign_registry_keep_existing_ownership_gates(self):
        fake = FakeJobs()
        seen = []
        def guard():
            seen.append(tuple(getattr(fake.scene.render, key) for key in subject.SAVED_FLAGS))
            self.assertIs(fake.registry[subject.ENGINE_ID], manager._type)
            self.assertEqual(manager.stats()["live_outer_session_handles"], [7001])
        manager = fake.manager(diagnostic_compositor=True, pre_close=guard).__enter__()
        manager.render()
        fake.registry[subject.ENGINE_ID] = object()
        before = list(fake.events)
        with self.assertRaisesRegex(RuntimeError, "foreign readback engine"):
            manager.close()
        self.assertEqual(fake.events, before)
        self.assertFalse(seen)
        fake.registry[subject.ENGINE_ID] = manager._type
        manager.close()
        self.assertEqual(seen, [(True, False, True)])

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


class QualifiedManagerTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        import postprocess_capability as capability
        from test_postprocess_capability import Fixture,SIGNATURE
        self.capability=capability;self.signature=SIGNATURE
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.fixture=Fixture(subject.Path(self.temp.name))
        self.root_patch=patch.object(capability,"WORK",self.fixture.root);self.root_patch.start();self.addCleanup(self.root_patch.stop)
        self.signature_patch=patch.object(subject,"official_signature",return_value=SIGNATURE)
        self.signature_patch.start();self.addCleanup(self.signature_patch.stop)
        self.cap=capability.load_postprocess_capability(self.fixture.hold,SIGNATURE)
        self.fake=FakeJobs();del self.fake.stock.bl_use_postprocess

    def manager(self,**kwargs):
        return subject.CyclesReadback(self.fake.bpy,np,self.fake.cycles,self.fake.scene,self.fake.layer,
            diagnostic_compositor=True,postprocess_capability=self.cap,**kwargs)

    def test_closed_capability_qualifies_only_missing_stock_class_attribute(self):
        proof=subject.diagnostic_postprocess_proof(self.fake.cycles,postprocess_capability=self.cap)
        self.assertTrue(proof["qualified"])
        self.assertTrue(proof["stock_attribute_absent"])
        self.assertIsNone(proof["actual_value"])
        self.assertFalse(proof["postprocess_capability"]["actual_stock_instance_observed"])
        self.assertFalse(subject.diagnostic_postprocess_proof(self.fake.cycles)["qualified"])
        for value in (False,1,None,"true"):
            self.fake.stock.bl_use_postprocess=value
            self.assertFalse(subject.diagnostic_postprocess_proof(self.fake.cycles,postprocess_capability=self.cap)["qualified"])
        class Refused:
            @property
            def bl_use_postprocess(self):raise AttributeError("declared accessor failed")
        self.fake.cycles.CyclesRender=Refused()
        self.assertFalse(subject.diagnostic_postprocess_proof(self.fake.cycles,postprocess_capability=self.cap)["qualified"])

    def test_qualified_instances_record_actual_rna_and_read_no_files_inside_callbacks(self):
        original=self.capability._raw
        calls=[]
        def read(path,expected):
            self.assertFalse(self.fake.inside_operator)
            calls.append(path)
            return original(path,expected)
        with patch.object(self.capability,"_raw",side_effect=read):
            with self.manager() as manager:
                for _ in range(2):
                    fields,receipt=manager.render()
                    self.assertEqual([row["phase"] for row in receipt["postprocess_observations"]],
                        ["update","render","finish"])
                    self.assertTrue(all(row["actual_value"] is True for row in receipt["postprocess_observations"]))
                    self.assertTrue(np.isfinite(fields.rgba).all())
                self.assertEqual(manager.stats()["postprocess_capability"],self.cap.record())
        self.assertEqual(set(calls),set(self.cap.paths))
        self.assertGreaterEqual(len(calls),12)
        self.assertEqual(self.fake.events.count("official.free"),1)

    def test_bad_live_instance_flag_stops_before_each_official_callback(self):
        for phase in ("update","render","finish"):
            for value in (False,1,None):
                self.fake=FakeJobs();del self.fake.stock.bl_use_postprocess
                self.fake.native_flags[phase]=value
                with self.subTest(phase=phase,value=value),self.assertRaisesRegex(RuntimeError,"instance"):
                    with self.manager() as manager:manager.render()
                self.assertNotIn("official."+("finish" if phase=="finish" else phase),self.fake.events)
                self.assertEqual(self.fake.events.count("official.free"),0 if phase=="update" else 1)
                self.assertNotIn(subject.ENGINE_ID,self.fake.registry)

    def test_instance_rna_identity_and_forged_capabilities_refuse(self):
        self.fake.rna_identifier="FOREIGN"
        with self.assertRaisesRegex(RuntimeError,"instance"):
            with self.manager() as manager:manager.render()
        for value in (True,{},object(),object.__new__(self.capability.PostprocessCapability)):
            with self.subTest(value_type=type(value)),self.assertRaises(RuntimeError):
                subject.CyclesReadback(self.fake.bpy,np,self.fake.cycles,self.fake.scene,self.fake.layer,
                    diagnostic_compositor=True,postprocess_capability=value)
        with self.assertRaises(RuntimeError):
            subject.CyclesReadback(self.fake.bpy,np,self.fake.cycles,self.fake.scene,self.fake.layer,
                postprocess_capability=self.cap)

    def test_changed_evidence_blocks_render_and_close_before_mutation(self):
        manager=self.manager().__enter__()
        path=self.cap.paths[0];raw=path.read_bytes();path.write_bytes(raw+b" ")
        try:
            with self.assertRaises(RuntimeError):manager.render()
            self.assertEqual(self.fake.operator_calls,0)
            before=list(self.fake.events)
            with self.assertRaises(RuntimeError):manager.close()
            self.assertEqual(self.fake.events,before)
        finally:
            path.write_bytes(raw);manager.close()
        self.assertNotIn(subject.ENGINE_ID,self.fake.registry)


if __name__ == "__main__":
    unittest.main()
