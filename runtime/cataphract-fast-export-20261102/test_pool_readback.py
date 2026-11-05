"""Controlled compositor/lifetime tests; no Blender, rendering or RNA proof.

The fake manager owns only simulated flag transitions and numeric counters.
Native AOV values, actual Cycles lifetime, GPU fidelity and performance require
the separate bounded native pilot.
"""
import importlib.util
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

from buffers import NativeFields
import pool_readback as subject


class ID:
    def __init__(self, number, **values):
        self.number = number
        self.__dict__.update(values)

    def as_pointer(self):
        return self.number


def compositor_fixture(*, with_z=True):
    """Only the public properties read by the production compositor checker."""
    layer = ID(10, name="NativeLayer", aovs=[NS(name=name, type="VALUE") for name in subject.AOVS])
    render = NS(engine="CYCLES", use_compositing=True, use_sequencer=True,
                use_persistent_data=False, resolution_x=4, resolution_y=3)
    scene = ID(11, name="OwnedScene", use_nodes=True, view_layers=[layer], render=render)
    source = ID(12, type="R_LAYERS", scene=None, layer="", outputs={})
    for number, name in enumerate(("Image", "Depth", *subject.AOVS), start=100):
        # RNA sockets compare native identity, not equal name dictionaries.
        source.outputs[name] = ID(number, name=name)

    def output(number, routes, color):
        inputs = [NS(name=name, links=[NS(from_node=source, from_socket=source.outputs[raw])])
                  for name, raw in routes]
        return ID(number, type="OUTPUT_FILE", inputs=inputs,
                  format=NS(file_format="OPEN_EXR", color_depth="32", color_mode=color))

    rgba = output(13, [("rgba", "Image")], "RGBA")
    routes = [("zaid", subject.AOVS[0]), ("team", subject.AOVS[1]), ("weight", subject.AOVS[2])]
    if with_z:
        routes.insert(0, ("z", "Depth"))
    fields = output(14, routes, "BW")
    scene.node_tree = ID(15, nodes=[source, rgba, fields])
    events = []
    mesh = ID(16)
    cap = NS(s=scene, out=rgba, fields=fields, phase=96, render_backend=None,
             max_pixels=1024, tile_geometry={"one": (mesh, None, None)})
    cap._preflight_parking = lambda: events.append("parking")

    def mesh_guard(meshes, *, allow_slots):
        assert meshes == [mesh] and allow_slots is True
        events.append("mesh_guard")

    cap._preflight_meshes = mesh_guard
    cap._events = events
    return cap, source


UNSET_CAPABILITY = object()


class FakeManager:
    """Explicit fake scope; no claim about native engine ownership/destruction."""
    instances = None

    def __init__(self, bpy, np_module, cycles, scene, layer, *, max_pixels, pre_close, diagnostic_compositor=False,
                 postprocess_capability=UNSET_CAPABILITY):
        self.scene, self.pre_close, self.np = scene, pre_close, np_module
        self.diagnostic_compositor = diagnostic_compositor
        self.postprocess_capability = postprocess_capability
        self.events = bpy.events
        self.saved = {name: getattr(scene.render, name) for name in
                      ("engine", "use_compositing", "use_sequencer", "use_persistent_data")}
        self.entered = self.closed = False
        self.calls = self.frees = 0
        self.instances.append(self)
        self.events.append("manager.init")

    def __enter__(self):
        if self.closed:
            raise RuntimeError("Fake manager already closed")
        self.events.append("manager.enter")
        r = self.scene.render
        r.engine = subject.ENGINE_ID
        r.use_compositing = self.diagnostic_compositor; r.use_sequencer = False
        r.use_persistent_data = True
        self.entered = True
        return self

    def render(self):
        assert self.entered and not self.closed
        self.events.append("manager.render")
        self.calls += 1
        r = self.scene.render
        shape = r.resolution_y, r.resolution_x
        self.last_fields = NativeFields(np.ones((*shape, 4), np.float32),
                                        np.ones(shape, np.float32),
                                        np.ones(shape, np.float32),
                                        np.zeros(shape, np.float32))
        return self.last_fields, dict(sequence=self.calls, constructor_generation=2,
                                     outer_session_handle=7001, extent=(shape[1], shape[0]))

    def close(self):
        if self.closed:
            return dict(complete=True)
        if self.entered:
            self.pre_close()
        self.events.append("manager.restore")
        for key, value in self.saved.items():
            setattr(self.scene.render, key, value)
        self.events.append("manager.unregister")
        self.frees = int(self.calls > 0)
        self.closed = True
        return dict(complete=True)

    def stats(self):
        return dict(calls=self.calls, freed_outer_sessions=self.frees,
                    live_outer_session_handles=[] if self.closed or not self.calls else [7001],
                    initializer_call_scope="Fake count2 may represent same-object repeated __init__")


class PoolReadbackTests(unittest.TestCase):
    def setUp(self):
        self.instances = []
        FakeManager.instances = self.instances

    def backend(self, cap, *, guard=None, mode="pbr2x", diagnostic_compositor=False,postprocess_capability=None):
        bpy = NS(data=NS(filepath="owned-fixture.blend", scenes=[cap.s]), events=cap._events)
        if guard is None:
            guard = lambda: cap._events.append("source_guard")
        with patch.object(subject, "CyclesReadback", FakeManager), \
             patch.dict("sys.modules", {"bpy": bpy, "cycles": NS()}):
            backend = subject.DirectPoolReadback(cap, mode, guard, diagnostic_compositor=diagnostic_compositor,
                postprocess_capability=postprocess_capability)
        return backend, bpy

    def test_optional_capability_forwards_same_object_only_in_diagnostic_mode_and_default_omits_keyword(self):
        # Opaque forwarding boundary only; actual exact sealed type is validated
        # by the maintained CyclesReadback/validator controls, not FakeManager.
        cap,_=compositor_fixture();backend,_=self.backend(cap)
        self.assertIs(backend.manager.postprocess_capability,UNSET_CAPABILITY)
        qualification=object();cap,_=compositor_fixture()
        backend,_=self.backend(cap,diagnostic_compositor=True,postprocess_capability=qualification)
        self.assertIs(backend.manager.postprocess_capability,qualification)
        cap,_=compositor_fixture();count=len(self.instances)
        with self.assertRaisesRegex(RuntimeError,"explicit diagnostic"):
            self.backend(cap,postprocess_capability=qualification)
        self.assertEqual(len(self.instances),count)

    def test_diagnostic_compositor_requires_exact_bool_before_manager_creation(self):
        for value in (None, 0, 1, "true", np.bool_(True)):
            cap, _ = compositor_fixture()
            with self.subTest(value=value), self.assertRaisesRegex(RuntimeError, "exact bool"):
                self.backend(cap, diagnostic_compositor=value)
            self.assertEqual(self.instances, [])

    def test_diagnostic_forwarding_restores_same_owner_flags_and_source_guard(self):
        cap, _ = compositor_fixture(); backend, _ = self.backend(cap, diagnostic_compositor=True)
        backend.__enter__()
        self.assertIs(backend.manager.diagnostic_compositor, True)
        self.assertIs(cap.s.render.use_compositing, True)
        backend.render("pbr2x", (4, 3)); record = backend.close()
        self.assertTrue(record["diagnostic_compositor"] and record["complete"])
        self.assertEqual(cap.s.render.engine, "CYCLES")
        self.assertIs(cap.s.render.use_compositing, True)
        self.assertIs(cap.s.render.use_sequencer, True)
        self.assertIn("source_guard", cap._events)

    def test_diagnostic_does_not_allow_changed_compositor_routes(self):
        cap, _ = compositor_fixture(); backend, _ = self.backend(cap, diagnostic_compositor=True)
        backend.__enter__(); links=list(cap.fields.inputs[-1].links); cap.fields.inputs[-1].links.clear()
        with self.assertRaises(RuntimeError): backend.render("pbr2x", (4, 3))
        cap.fields.inputs[-1].links=links;backend.close()

    def test_raw_value_routes_allow_optional_depth_and_preserve_semantic_identity(self):
        for with_z in (False, True):
            cap, _ = compositor_fixture(with_z=with_z)
            before = subject.compositor_signature(cap)
            # Native _field_layout recreates target sockets, not source sockets.
            cap.fields.inputs = [NS(name=s.name, links=list(s.links)) for s in cap.fields.inputs]
            self.assertEqual(subject.compositor_signature(cap), before)
            self.assertEqual(cap._events, [])

    def test_missing_duplicate_or_nonvalue_native_aov_refuses_before_manager_creation(self):
        for fault in ("missing", "duplicate", "color"):
            cap, _ = compositor_fixture()
            if fault == "missing":
                cap.s.view_layers[0].aovs.pop()
            elif fault == "duplicate":
                cap.s.view_layers[0].aovs.append(NS(name=subject.AOVS[0], type="VALUE"))
            else:
                cap.s.view_layers[0].aovs[1].type = "COLOR"
            with self.subTest(fault=fault), self.assertRaisesRegex(RuntimeError, "VALUE AOV"):
                self.backend(cap)
            self.assertEqual(self.instances, [])
            self.assertEqual(cap.s.render.engine, "CYCLES")

    def test_compositor_formats_and_slot_coverage_refuse_before_manager_creation(self):
        for fault in ("format", "depth", "color", "missing", "duplicate", "extra"):
            cap, _ = compositor_fixture()
            if fault == "format":
                cap.out.format.file_format = "PNG"
            elif fault == "depth":
                cap.fields.format.color_depth = "16"
            elif fault == "color":
                cap.fields.format.color_mode = "RGBA"
            elif fault == "missing":
                cap.fields.inputs = [s for s in cap.fields.inputs if s.name != "weight"]
            elif fault == "duplicate":
                cap.fields.inputs.append(cap.fields.inputs[-1])
            else:
                cap.fields.inputs.append(NS(name="foreign", links=[]))
            with self.subTest(fault=fault), self.assertRaises(RuntimeError):
                self.backend(cap)
            self.assertEqual(self.instances, [])

    def test_exact_rendlayer_socket_scene_layer_and_link_are_required(self):
        for fault in ("type", "lookalike_socket", "wrong_socket", "scene", "layer", "two_links", "two_sources"):
            cap, source = compositor_fixture()
            socket = next(s for s in cap.fields.inputs if s.name == "zaid")
            link = socket.links[0]
            if fault == "type":
                source.type = "MIX"
            elif fault == "lookalike_socket":
                link.from_socket = ID(999, name=subject.AOVS[0])
            elif fault == "wrong_socket":
                link.from_socket = source.outputs[subject.AOVS[1]]
            elif fault == "scene":
                source.scene = ID(99)
            elif fault == "layer":
                source.layer = "ForeignLayer"
            elif fault == "two_links":
                socket.links *= 2
            else:
                other = ID(98, type="R_LAYERS", scene=None, layer="", outputs=source.outputs)
                cap.s.node_tree.nodes.append(other)
                link.from_node = other
            with self.subTest(fault=fault), self.assertRaises(RuntimeError):
                subject.compositor_signature(cap)

    def test_real_nodes_and_one_selected_layer_are_required(self):
        for fault in ("disabled", "tree", "node", "layers"):
            cap, _ = compositor_fixture()
            if fault == "disabled":
                cap.s.use_nodes = False
            elif fault == "tree":
                cap.s.node_tree = None
            elif fault == "node":
                cap.s.node_tree.nodes.remove(cap.fields)
            else:
                cap.s.view_layers *= 2
            with self.subTest(fault=fault), self.assertRaises(RuntimeError):
                subject.compositor_signature(cap)

    def test_mode_existing_backend_and_snapshot_guards_precede_manager_creation(self):
        for fault in ("mode", "guard", "backend", "snapshot"):
            cap, _ = compositor_fixture()
            if fault == "backend":
                cap.render_backend = object()
            elif fault == "snapshot":
                cap.phase = None
            bpy = NS(data=NS(filepath="fixture.blend", scenes=[cap.s]))
            with patch.object(subject, "CyclesReadback", FakeManager), \
                 patch.dict("sys.modules", {"bpy": bpy, "cycles": NS()}):
                with self.subTest(fault=fault), self.assertRaises(RuntimeError):
                    subject.DirectPoolReadback(cap, "hybrid1x" if fault == "mode" else "pbr2x",
                                               None if fault == "guard" else lambda: None)
            self.assertEqual(self.instances, [])

    def test_one_scope_serves_all_groups_and_guards_before_flag_restore(self):
        cap, _ = compositor_fixture()
        before = subject.compositor_signature(cap)
        backend, _ = self.backend(cap)
        with backend:
            self.assertIs(cap.render_backend, backend)
            for width, height in ((4, 3), (3, 4), (4, 3)):
                cap.s.render.resolution_x, cap.s.render.resolution_y = width, height
                fields, receipt = backend.render("pbr2x", (width, height))
                self.assertIs(fields, self.instances[0].last_fields)
                self.assertEqual(receipt["constructor_generation"], 2)
            self.assertEqual(cap._events.count("manager.enter"), 1)
            self.assertNotIn("manager.restore", cap._events)
        self.assertEqual(cap._events[-5:], ["parking", "mesh_guard", "source_guard", "manager.restore", "manager.unregister"])
        self.assertEqual(cap.s.render.engine, "CYCLES")
        self.assertIsNone(cap.render_backend)
        self.assertTrue(backend.record["complete"])
        self.assertEqual(backend.record["calls"], 3)
        self.assertEqual(subject.compositor_signature(cap), before)
        events = list(cap._events)
        self.assertIs(backend.close(), backend.record)
        self.assertEqual(cap._events, events)

    def test_constructor_to_enter_tree_or_route_change_refuses_before_manager_entry(self):
        for fault in ("tree", "route"):
            cap, source = compositor_fixture()
            backend, _ = self.backend(cap)
            if fault == "tree":
                cap.s.node_tree = ID(97, nodes=cap.s.node_tree.nodes)
            else:
                cap.out.inputs[0].links[0].from_socket = source.outputs["Depth"]
            before = list(cap._events)
            with self.subTest(fault=fault), self.assertRaises(RuntimeError):
                backend.__enter__()
            self.assertEqual(cap._events, before)
            self.assertIsNone(cap.render_backend)
            self.assertEqual(cap.s.render.engine, "CYCLES")

    def test_midstream_mandatory_route_change_refuses_before_render(self):
        cap, source = compositor_fixture()
        backend, _ = self.backend(cap)
        backend.__enter__()
        socket = next(s for s in cap.fields.inputs if s.name == "team")
        original = socket.links[0].from_socket
        socket.links[0].from_socket = source.outputs[subject.AOVS[0]]
        before = list(cap._events)
        with self.assertRaises(RuntimeError):
            backend.render("pbr2x", (4, 3))
        self.assertEqual(cap._events, before)
        socket.links[0].from_socket = original
        backend.close()

    def test_optional_z_omission_during_stream_is_allowed_but_restored_for_close(self):
        cap, _ = compositor_fixture()
        backend, _ = self.backend(cap)
        backend.__enter__()
        z = next(s for s in cap.fields.inputs if s.name == "z")
        cap.fields.inputs.remove(z)
        backend.render("pbr2x", (4, 3))
        with self.assertRaises(RuntimeError):
            backend.close()
        self.assertIs(cap.render_backend, backend)
        cap.fields.inputs.insert(0, z)
        backend.close()

    def test_phase_main_and_active_backend_changes_refuse_without_renderer_calls(self):
        for fault in ("phase", "Main", "backend", "arm", "extent"):
            cap, _ = compositor_fixture()
            backend, bpy = self.backend(cap)
            backend.__enter__()
            if fault == "phase":
                cap.phase = 97
            elif fault == "Main":
                bpy.data.filepath = "replacement.blend"
            elif fault == "backend":
                cap.render_backend = object()
            before = list(cap._events)
            with self.subTest(fault=fault), self.assertRaises(RuntimeError):
                backend.render("geometry2x" if fault == "arm" else "pbr2x",
                               (8, 3) if fault == "extent" else (4, 3))
            self.assertEqual(cap._events, before)
            cap.phase = 96
            bpy.data.filepath = "owned-fixture.blend"
            cap.render_backend = backend
            backend.close()

    def test_source_or_mesh_ownership_refusal_keeps_backend_and_flags_until_retry(self):
        for fault in ("source", "mesh"):
            cap, _ = compositor_fixture()
            def refuse(*args, **kwargs):
                raise RuntimeError("injected ownership refusal")
            backend, _ = self.backend(cap, guard=refuse if fault == "source" else None)
            backend.__enter__()
            backend.render("pbr2x", (4, 3))
            original = cap._preflight_meshes
            if fault == "mesh":
                cap._preflight_meshes = refuse
            with self.subTest(fault=fault), self.assertRaisesRegex(RuntimeError, "ownership refusal"):
                backend.close()
            self.assertIs(cap.render_backend, backend)
            self.assertFalse(backend.closed)
            self.assertEqual(cap.s.render.engine, subject.ENGINE_ID)
            self.assertNotIn("manager.restore", cap._events)
            self.assertEqual(self.instances[-1].frees, 0)
            cap._preflight_meshes = original
            backend.guard = lambda: None
            backend.close()

    def test_foreign_backend_close_never_overwrites_it(self):
        cap, _ = compositor_fixture()
        backend, _ = self.backend(cap)
        backend.__enter__()
        foreign = cap.render_backend = object()
        before = list(cap._events)
        with self.assertRaisesRegex(RuntimeError, "foreign pool backend"):
            backend.close()
        self.assertIs(cap.render_backend, foreign)
        self.assertEqual(cap._events, before)
        cap.render_backend = backend
        backend.close()

    def test_primary_and_cleanup_failure_both_survive_and_backend_stays_owned(self):
        cap, _ = compositor_fixture()
        def refuse():
            raise RuntimeError("injected cleanup guard")
        backend, _ = self.backend(cap, guard=refuse)
        with self.assertRaises(BaseExceptionGroup) as raised:
            with backend:
                raise ValueError("injected primary render")
        self.assertIsInstance(raised.exception.exceptions[0], ValueError)
        self.assertIn("primary render", str(raised.exception.exceptions[0]))
        self.assertIn("cleanup guard", str(raised.exception.exceptions[1]))
        self.assertIs(cap.render_backend, backend)
        backend.guard = lambda: None
        backend.close()

    def test_worker_cold_import_precedes_bpy_numpy_and_never_starts_shared_runner(self):
        here = Path(__file__).resolve().parent
        script = ("import runpy,sys;runpy.run_path(sys.argv[1],run_name='cold_worker');"
                  "assert 'bpy' not in sys.modules and 'numpy' not in sys.modules;"
                  "assert 'hybrid_batch_probe' not in sys.modules")
        result = subprocess.run([sys.executable, "-I", "-c", script, str(here / "pool_readback_probe.py")],
                                cwd=here.parents[1], capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_worker_delegates_once_with_exact_catalog_backend_and_source_closure(self):
        here = Path(__file__).resolve().parent
        spec = importlib.util.spec_from_file_location("pool_worker_controls", here / "pool_readback_probe.py")
        worker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(worker)
        catalog, marker, calls = object(), object(), []
        extras = (here / "explicit_owned_catalog.py",)
        argv = list(sys.argv)

        def shared_main(**kwargs):
            calls.append(kwargs)
            return marker

        with patch.dict("sys.modules", {"hybrid_batch_probe": NS(main=shared_main)}):
            actual = worker.main(catalog_factory=catalog, extra_sources=extras)
        self.assertIs(actual, marker)
        self.assertEqual(len(calls), 1)
        self.assertIs(calls[0]["catalog_factory"], catalog)
        self.assertIs(calls[0]["backend_scope_factory"], worker.DirectPoolReadback)
        self.assertEqual(calls[0]["extra_sources"], (*extras, here / "pool_readback_probe.py",
                                                    here / "pool_readback.py", here / "cycles_readback.py"))
        self.assertEqual(sys.argv, argv)
        self.assertEqual(extras, (here / "explicit_owned_catalog.py",))


if __name__ == "__main__":
    unittest.main()
