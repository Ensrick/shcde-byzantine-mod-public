"""Source-only frozen-render input/ownership/stock-job controls."""
import hashlib
import ast
from contextlib import contextmanager
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace as NS

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("shield_frozen_render_subject", HERE / "shield_frozen_render.py")
subject = importlib.util.module_from_spec(spec); spec.loader.exec_module(subject)


class SplitInputTests(unittest.TestCase):
    def test_large_native_receipt_roundtrips_through_split_producer_and_reader(self):
        import shield_frozen_extract as producer
        import hybrid_batch_probe
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            blend = root / "FROZEN_SHIELD.blend"; blend.write_bytes(b"controlled-native-file")
            crop = dict(width=55, height=129, origin=[358, 233], canvas=[768, 768],
                actual_native_border=dict(use_border=True, use_crop_to_border=True,
                    border_min_x=.4, border_max_x=.5, border_min_y=.5, border_max_y=.7))
            expected = dict(schema="cat-frozen-pose-input/1", file=dict(bytes=blend.stat().st_size,
                sha256=hashlib.sha256(blend.read_bytes()).hexdigest()), conservative_input_bytes=287292835,
                cases=dict(shield_01=[], shield_01_yellow=[]), controlled_large_witness="x" * (8 * 2**20))
            reference = producer.write_frozen_input(root, expected)
            pins = {"controlled.py": dict(bytes=1, sha256="0" * 64)}
            cpu = dict(schema="cat-shield-frozen-extract/1", complete=True, freeze_complete=True,
                errors=[], cleanup_errors=[], facing=5, crop=crop, frozen_input=reference, source_files=pins,
                source_ref="a" * 40, dependencies=dict(shader_graphs_qualified=True))
            cpu_path = root / "SHIELD_FROZEN_EXTRACT.json"
            producer.publish(root, cpu)
            with patch.object(subject, "WORK", root), patch.object(subject, "verify_producer_sources", return_value=dict(complete=True)):
                value = subject.write_input_manifest(cpu_path, root / "INPUT.json", consumer_source_ref="b" * 40)
                loaded = subject.FrozenRenderInput(root / "INPUT.json", consumer_source_ref="b" * 40)
                self.assertEqual(loaded.expected, expected)
                self.assertEqual(loaded.facing, 5)
                self.assertEqual(value["native_input_receipt"]["sha256"], reference["sha256"])
                self.assertGreater(value["native_input_receipt"]["bytes"], subject.MAX_JSON_BYTES)
                self.assertLess(cpu_path.stat().st_size, subject.MAX_JSON_BYTES)
                self.assertEqual(loaded.verify()["kind"], "original_shield")
                raw = (root / "FROZEN_INPUT.json").read_bytes()
                (root / "FROZEN_INPUT.json").write_bytes(raw[:-2] + b" \n")
                with self.assertRaisesRegex(RuntimeError, "witness changed|checksum"):
                    loaded.verify()

    def test_closed_cpu_face_is_mandatory_and_range_checked_without_fallback(self):
        tree = ast.parse((HERE / "shield_frozen_render.py").read_bytes())
        init = next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == "__init__"
            and any(isinstance(item, ast.Attribute) and item.attr == "facing" for item in ast.walk(node)))
        assignment = next(node for node in ast.walk(init) if isinstance(node, ast.Assign)
            and any(isinstance(t, ast.Attribute) and t.attr == "facing" for t in node.targets))
        self.assertEqual(ast.unparse(assignment.value), "0 if tiny else self.cpu['facing']")
        for value in (True, -1, 8, 5.):
            cpu = NS(facing=value)
            predicate = next(node.args[0] for node in ast.walk(init) if isinstance(node, ast.Call)
                and any(isinstance(arg, ast.Constant) and arg.value == "Closed CPU original facing0..7 required" for arg in node.args))
            self.assertFalse(eval(compile(ast.Expression(predicate), "face_contract", "eval"), dict(self=cpu)))

    def test_native_and_small_report_caps_are_explicit_and_unchanged(self):
        import shield_frozen_extract as producer
        self.assertEqual(subject.MAX_JSON_BYTES, producer.MAX_RECEIPT_BYTES)
        self.assertEqual(subject.MAX_FROZEN_WITNESS_BYTES, producer.MAX_FROZEN_INPUT_BYTES)
        self.assertEqual(subject.MAX_JSON_BYTES, 8 * 2**20)
        self.assertEqual(subject.MAX_FROZEN_WITNESS_BYTES, 128 * 2**20)
        self.assertEqual(subject.MAX_JOB_BYTES, 5 * 2**30)
        for value in (True, 0, -1, 5 * 2**30 + 1):
            with self.assertRaises(RuntimeError): subject.validate_budget(value)


class HistoricalProducerTests(unittest.TestCase):
    """Real pin/AST policy; Git object reads are the named controlled boundary."""
    OLD = b'''VALUE = 1
class FrozenPoseBuilder:
    def build(self): return VALUE
class FrozenPoseLoader:
    """Loader is unused by the original CPU extractor."""
    def load(self): return 1
'''
    NEW = OLD.replace(b"def load(self): return 1", b"def load(self): return 2\n    def restore(self, images): return images")

    @contextmanager
    def inputs(self, *, current=None, kind="cat-shield-frozen-extract/1"):
        import hybrid_batch_probe as hbp
        import execution_inputs
        current = self.NEW if current is None else current
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            helper = root / subject.FROZEN_HELPER
            helper.parent.mkdir(parents=True)
            helper.write_bytes(current)
            other = root / "other.py"; other.write_bytes(b"SOURCE = 1\n")
            old_ref, consumer_ref = "a" * 40, "b" * 40
            committed = {old_ref: {subject.FROZEN_HELPER: self.OLD, "other.py": other.read_bytes()},
                         consumer_ref: {subject.FROZEN_HELPER: current, "other.py": other.read_bytes()}}
            pins = {key: dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
                    for key, raw in committed[old_ref].items()}
            cpu = dict(schema=kind, source_ref=old_ref, source_files=pins)
            actual_pin_sources = hbp.pin_sources
            def pin_sources(ref, paths, *, root):
                return actual_pin_sources(ref, paths=paths, root=root, read_git=lambda key: committed[ref][key])
            def blob(root, ref, key): return committed[ref][key]
            with patch.object(hbp, "pin_sources", side_effect=pin_sources), patch.object(execution_inputs, "git_blob", side_effect=blob):
                yield NS(root=root, helper=helper, other=other, cpu=cpu, consumer_ref=consumer_ref,
                    committed=committed, strict=lambda: actual_pin_sources(old_ref, paths=[helper, other], root=root,
                        read_git=lambda key: committed[old_ref][key]))

    def test_actual_old_strict_red_and_loader_only_compatibility_green(self):
        with self.inputs() as f:
            with self.assertRaisesRegex(RuntimeError, "Uncommitted streamed-pool helper"):
                f.strict()
            before = json.dumps(f.cpu, sort_keys=True)
            result = subject.verify_producer_sources(f.cpu, f.consumer_ref, root=f.root)
            self.assertEqual(result["mode"], "historical_original_producer_current_loader")
            self.assertTrue(result["producer_ast_outside_loader_exact"])
            self.assertEqual(result["producer_source_ref"], "a" * 40)
            self.assertEqual(result["consumer_source_ref"], "b" * 40)
            self.assertFalse(result["current_loader_native_qualified"])
            self.assertEqual(json.dumps(f.cpu, sort_keys=True), before)
            self.assertEqual(result, subject.verify_producer_sources(f.cpu, f.consumer_ref, root=f.root))

    def test_same_sources_remain_strict_for_original_and_tiny(self):
        for kind in ("cat-shield-frozen-extract/1", "cat-frozen-pose-api/1"):
            with self.subTest(kind=kind), self.inputs(current=self.OLD, kind=kind) as f:
                self.assertEqual(subject.verify_producer_sources(f.cpu, f.consumer_ref, root=f.root)["mode"], "strict_current_sources")
        with self.inputs(kind="cat-frozen-pose-api/1") as f:
            with self.assertRaisesRegex(RuntimeError, "Tiny producer executes Loader"):
                subject.verify_producer_sources(f.cpu, f.consumer_ref, root=f.root)

    def test_builder_extra_top_level_and_class_header_changes_refuse(self):
        for raw in (self.NEW.replace(b"return VALUE", b"return 3"), self.NEW + b"EXTRA = 1\n",
                    self.NEW.replace(b"class FrozenPoseLoader:", b"class FrozenPoseLoader(object):"),
                    self.NEW + b"\nloader = FrozenPoseLoader()\n",
                    self.NEW + b"\nclass FrozenPoseLoader:\n    pass\n"):
            with self.subTest(raw=raw), self.inputs(current=raw) as f:
                with self.assertRaisesRegex(RuntimeError, "Producer AST|class header|reference Loader|Exactly one"):
                    subject.verify_producer_sources(f.cpu, f.consumer_ref, root=f.root)

    def test_executable_class_statements_method_defaults_and_annotations_refuse(self):
        for body in (b"    value = 1\n", b"    value: int\n", b"    initialize()\n",
                     b"    @decorate\n    def method(self): pass\n", b"    def method(self, x=1): pass\n",
                     b"    def method(self, *, x=1): pass\n", b"    def method(self, x: int): pass\n",
                     b"    def method(self) -> int: pass\n"):
            raw = self.NEW + body
            with self.subTest(body=body), self.inputs(current=raw) as f:
                with self.assertRaisesRegex(RuntimeError, "only inert|no executable"):
                    subject.verify_producer_sources(f.cpu, f.consumer_ref, root=f.root)

    def test_historical_pin_wrong_ref_uncommitted_consumer_and_other_sources_refuse(self):
        with self.inputs() as f:
            for ref in (None, "HEAD", "a" * 39, True):
                with self.subTest(ref=ref), self.assertRaisesRegex(RuntimeError, "Explicit complete committed consumer"):
                    subject.verify_producer_sources(f.cpu, ref, root=f.root)
            with self.assertRaisesRegex(RuntimeError, "Uncommitted streamed-pool helper"):
                subject.verify_producer_sources(f.cpu, f.cpu["source_ref"], root=f.root)
            f.cpu["source_files"][subject.FROZEN_HELPER]["sha256"] = "0" * 64
            with self.assertRaisesRegex(RuntimeError, "Historical committed helper bytes/SHA"):
                subject.verify_producer_sources(f.cpu, f.consumer_ref, root=f.root)
        with self.inputs() as f:
            f.helper.write_bytes(self.NEW + b"# uncommitted\n")
            with self.assertRaisesRegex(RuntimeError, "Uncommitted streamed-pool helper"):
                subject.verify_producer_sources(f.cpu, f.consumer_ref, root=f.root)
        with self.inputs() as f:
            f.other.write_bytes(b"SOURCE = 2\n")
            with self.assertRaisesRegex(RuntimeError, "Uncommitted streamed-pool helper"):
                subject.verify_producer_sources(f.cpu, f.consumer_ref, root=f.root)

    def test_reserved_class_namespace_method_names_refuse_before_import(self):
        for name in ("__slots__", "__qualname__", "__classcell__"):
            raw = self.NEW + ("    def " + name + "(self): pass\n").encode()
            with self.subTest(name=name), self.inputs(current=raw) as f:
                with self.assertRaises(TypeError):
                    exec(compile(raw, "controlled_class_creation", "exec"), {})
                with self.assertRaisesRegex(RuntimeError, "class-namespace construction policy"):
                    subject.verify_producer_sources(f.cpu, f.consumer_ref, root=f.root)

    def test_explicit_consumer_is_required_at_both_admission_entry_points(self):
        import inspect
        for entry in (subject.FrozenRenderInput, subject.write_input_manifest):
            parameter = inspect.signature(entry).parameters["consumer_source_ref"]
            self.assertIs(parameter.default, inspect.Parameter.empty)
            self.assertEqual(parameter.kind, inspect.Parameter.KEYWORD_ONLY)
        main = next(node for node in ast.parse((HERE / "shield_frozen_render.py").read_bytes()).body
                    if isinstance(node, ast.FunctionDef) and node.name == "main")
        call = next(node for node in ast.walk(main) if isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name) and node.func.id == "FrozenRenderInput")
        self.assertEqual(ast.unparse(next(item.value for item in call.keywords if item.arg == "consumer_source_ref")), "args.source_ref")


class Atom(NS):
    counter = 100
    __hash__ = object.__hash__
    __eq__ = object.__eq__
    def __init__(self, **fields):
        Atom.counter += 1
        super().__init__(name="atom", users=0, use_fake_user=False, use_extra_user=False,
                         library=None, session_uid=Atom.counter, has_data=False, **fields)
    def as_pointer(self): return self.session_uid


def atom(**fields):
    value = Atom()
    vars(value).update(fields)
    return value


def fixture():
    from cycles_callback_probe import KINDS
    from aov_probe import PASSES, ALBEDO
    crop = dict(width=2, height=2, origin=[8, 16], canvas=[32, 32],
        actual_native_border=dict(use_border=True, use_crop_to_border=True,
            border_min_x=.25, border_max_x=.3125, border_min_y=.5, border_max_y=.5625))
    render = NS(**crop["actual_native_border"], filepath="original_filepath", engine="CYCLES",
        resolution_x=32, resolution_y=32, resolution_percentage=100, threads=2)
    layer = atom(name="ViewLayer")
    scene = atom(name="OwnedScene", render=render, view_layers=[layer],
        cycles=NS(device="CPU", samples=64, seed=0, use_animated_seed=False,
            use_adaptive_sampling=False, use_denoising=False, filter_width=1.5, pixel_filter_type="BLACKMAN_HARRIS"),
        camera=atom(name="Camera", matrix_world=np.eye(4).tolist(), data=NS(ortho_scale=2., clip_start=.01, clip_end=100.)),
        world=atom(name="World"), objects=[], active_case="A")
    rlayer = atom(type="R_LAYERS", scene=scene, layer=layer.name)
    specs = {"rgba": ("Image",), "native": tuple(v for _, v in subject.NATIVE[1:]),
        "observations": tuple(v[1] for v in PASSES.values()) + (ALBEDO, "CAT_NATIVE_WEIGHT")}
    rlayer.outputs = {key: atom(name="Native display " + key, identifier=key)
                      for keys in specs.values() for key in keys}
    nodes = {}
    for key, sockets in specs.items():
        node = atom(type="OUTPUT_FILE", mute=False, base_path="old_" + key,
            format=NS(file_format="OPEN_EXR", color_depth="32", exr_codec="ZIP", color_mode="BW" if key == "native" else "RGBA"),
            inputs=[NS(links=[NS(from_node=rlayer, from_socket=rlayer.outputs[name])]) for name in sockets],
            file_slots=[NS(path=f"old_{key}_{i}", use_node_format=True) for i in range(len(sockets))])
        nodes[key] = node
    scene.node_tree = NS(nodes=[rlayer, *nodes.values()])
    factory_scene, factory_layer = atom(name="Factory", node_tree=None), atom(name="FactoryLayer")
    rr = atom(name="Render Result", type="RENDER_RESULT", source="VIEWER", users=1)
    viewer = atom(name="Viewer Node", type="COMPOSITING", source="VIEWER")
    data = NS(**{kind: [] for kind in KINDS}, filepath="", window_managers=[NS(windows=[])])
    data.images = [rr, viewer]; data.scenes = [factory_scene]
    data.user_map = lambda subset=None: {value: set() for value in subset or data.images}
    context = NS(scene=factory_scene, view_layer=factory_layer)
    @contextmanager
    def override(**fields):
        saved = {key: getattr(context, key) for key in fields}
        for key, value in fields.items(): setattr(context, key, value)
        try: yield
        finally:
            for key, value in saved.items(): setattr(context, key, value)
    context.temp_override = override
    layer.update = lambda: None
    events = []
    bpy = NS(data=data, context=context)
    bpy.ops = NS(render=NS(render=lambda **kwargs: {"FINISHED"}))
    source = NS(value=dict(kind="tiny_api"), crop=crop, extent=dict(width=2, height=2, pixels=4),
        facing=0,
        cases=dict(shield_01="A", shield_01_yellow="B"), expected={}, blend=Path("controlled.blend"),
        verify=lambda: dict(complete=True))
    original_outputs = subject.OutputScope(scene, nodes, crop, Path("scratch"), "controlled_").state()
    class Loader:
        def __init__(self, *args): self.scene = scene
        def load(self): data.scenes.append(scene); events.append("load"); return scene
        def activate(self, key): self.scene.active_case = key; events.append("activate_" + key)
        def verify(self):
            assert subject.OutputScope(scene, nodes, crop, Path("scratch"), "controlled_").state() == original_outputs
            events.append("verify"); return dict(complete=True)
        def close(self): data.scenes.remove(scene); events.append("close"); return dict(complete=True)
    return NS(bpy=bpy, source=source, scene=scene, nodes=nodes, events=events,
        api=NS(FrozenPoseLoader=Loader), result=rr, viewer=viewer)


class NativeContractTests(unittest.TestCase):
    def test_reader_file_images_require_fresh_zero_user_unowned_identity(self):
        f = fixture()
        class Images(list):
            def load(self, path, *, check_existing):
                self.assert_existing = check_existing
                image = atom(name="decoded", type="IMAGE", source="FILE")
                self.append(image); return image
            def remove(self, image, *, do_unlink):
                self.unlink = do_unlink
                super().remove(image)
        images = Images(f.bpy.data.images); f.bpy.data.images = images
        transport = subject.FileImages(f.bpy, [Path("owned.exr")])
        decoded = transport.load(Path("owned.exr"), check_existing=False)
        self.assertFalse(images.assert_existing)
        decoded.users = 1
        with self.assertRaisesRegex(RuntimeError, "unknown/foreign"): transport.remove(decoded)
        self.assertIn(decoded, images)
        decoded.users = 0
        f.bpy.data.user_map = lambda subset=None: {decoded: {f.result}}
        with self.assertRaisesRegex(RuntimeError, "unknown/foreign"): transport.remove(decoded)
        f.bpy.data.user_map = lambda subset=None: {value: set() for value in subset or images}
        transport.remove(decoded)
        self.assertFalse(images.unlink); self.assertFalse(transport.live)
        self.assertIn(f.result, images)
        with self.assertRaisesRegex(RuntimeError, "unknown/foreign"): transport.remove(f.result)

    def test_gpu_selection_reuses_first_optix_and_restores_process_local_flags(self):
        devices = [NS(id="cpu", name="CPU", type="CPU", use=True),
            NS(id="first", name="first", type="OPTIX", use=False),
            NS(id="second", name="second", type="OPTIX", use=True)]
        prefs = NS(compute_device_type="NONE", devices=devices, get_devices=lambda: None)
        bpy = NS(context=NS(preferences=NS(addons={"cycles": NS(preferences=prefs)})))
        scope = subject.DeviceScope(bpy, tiny=False)
        self.assertTrue(scope.apply()["query_performed"])
        self.assertEqual([d.use for d in devices], [False, True, False])
        self.assertTrue(scope.close()["complete"])
        self.assertEqual(prefs.compute_device_type, "NONE")
        self.assertEqual([d.use for d in devices], [True, False, True])

    def test_factory_sink_payload_allowed_but_identity_metadata_and_owners_fail_closed(self):
        f = fixture(); guard = subject.FactoryImages(f.bpy)
        f.result.has_data = True  # Renderer payload is deliberately advisory.
        self.assertTrue(guard.check()["factory_image_identity_metadata_exact"])
        f.result.users = 2
        with self.assertRaises(RuntimeError): guard.check()
        f.result.users = 1
        f.bpy.data.user_map = lambda subset=None: {f.result: {atom()}}
        with self.assertRaisesRegex(RuntimeError, "Main owners"): guard.check()

    def test_missing_or_new_render_result_refuses_without_admission_or_deletion(self):
        f = fixture(); f.bpy.data.images.remove(f.result)
        with self.assertRaisesRegex(RuntimeError, "Preexisting qualified"): subject.FactoryImages(f.bpy)
        f = fixture(); guard = subject.FactoryImages(f.bpy)
        f.bpy.data.images.append(atom(name="Render Result", type="RENDER_RESULT", source="VIEWER"))
        with self.assertRaises(RuntimeError): guard.check()
        self.assertEqual(len(f.bpy.data.images), 3)

    def test_actual_link_layout_and_formats_refuse_unknown_or_missing_outputs(self):
        f = fixture()
        self.assertEqual(set(subject.output_nodes(f.scene)), {"rgba", "native", "observations"})
        # Same guessed display label is insufficient: actual native identity
        # must be exactly the result of layer.outputs[authoritativeLookup].
        actual = f.nodes["observations"].inputs[0].links[0].from_socket
        f.nodes["observations"].inputs[0].links[0].from_socket = atom(name=actual.name, identifier=actual.identifier)
        with self.assertRaisesRegex(RuntimeError, "Unknown/duplicate"): subject.output_nodes(f.scene)

    def test_output_scope_restores_exact_paths_filepath_and_crop(self):
        f = fixture(); scope = subject.OutputScope(f.scene, f.nodes, f.source.crop, Path("owned"), "test_")
        before = scope.state(); during = scope.apply()
        self.assertNotEqual(before, during)
        self.assertTrue(scope.restore()["output_paths_crop_filepath_exact"])
        self.assertEqual(scope.state(), before)

    def test_native_fields_use_own_aov_weight_and_preserve_float32(self):
        rgba = np.ones((2, 2, 4), np.float32); rgba[:, :, 3] = .5
        raw = dict(rgba=rgba, z=np.full((2, 2), 3, np.float32), zaid=np.full((2, 2), 6, np.float32),
            team=np.full((2, 2), .5, np.float32), weight=np.full((2, 2), 2, np.float32))
        arrays, _ = subject.native_arrays(raw, np)
        self.assertTrue(np.array_equal(arrays["depth"], np.full((2, 2), 3, np.float32)))
        self.assertTrue(np.array_equal(arrays["team"], np.full((2, 2), .125, np.float32)))
        raw["weight"].fill(0)
        with self.assertRaisesRegex(RuntimeError, "weight"): subject.native_arrays(raw, np)

    def test_no_actor_import_or_evaluated_mesh_extraction_and_start_precedes_native_import(self):
        tree = ast.parse((HERE / "shield_frozen_render.py").read_bytes())
        imports = [name.name for node in ast.walk(tree) if isinstance(node, ast.Import) for name in node.names]
        imports += [node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
        self.assertFalse(set(imports) & {"capture", "loadout", "selective", "snapshot", "frozen_pose_probe"})
        calls = [ast.unparse(node.func) for node in ast.walk(tree) if isinstance(node, ast.Call)]
        self.assertFalse(any(name.endswith(("evaluated_get", "new_from_object", "to_mesh")) for name in calls))
        self.assertEqual(calls.count("bpy.ops.render.render"), 1)
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
        start = next(node for node in ast.walk(main) if isinstance(node, ast.Call) and ast.unparse(node.func) == "await_budget")
        native = next(node for node in main.body if isinstance(node, ast.Import) and any(n.name == "bpy" for n in node.names))
        frozen = next(node for node in ast.walk(main) if isinstance(node, ast.Call) and ast.unparse(node.func) == "FrozenRenderInput")
        actual_job = next(node for node in ast.walk(main) if isinstance(node, ast.Call)
            and ast.unparse(node.func) == "need" and any(isinstance(v, ast.Constant) and v.value == "Actual whole Job differs from START" for v in node.args))
        self.assertLess(start.lineno, actual_job.lineno)
        self.assertLess(actual_job.lineno, frozen.lineno)
        self.assertLess(frozen.lineno, native.lineno)
        self.assertLess(start.lineno, native.lineno)


class StockSequenceTests(unittest.TestCase):
    def run_case(self, *, failed_render=0):
        f = fixture(); rendered = []
        def render(**kwargs):
            self.assertIs(f.bpy.context.scene, f.scene)
            self.assertEqual(kwargs, dict(scene=f.scene.name, write_still=False))
            rendered.append(f.scene.active_case)
            if len(rendered) == failed_render: raise RuntimeError("controlled stock render failure")
            return {"FINISHED"}
        f.bpy.ops.render.render = render
        def read(bpy, numpy, scratch, prefix, extent):
            from aov_probe import PASS_NAMES
            scalar = np.ones((2, 2), np.float32)
            colour = np.ones((2, 2, 4), np.float32)
            colour[:, :, :3] = (.8, .12, .04) if f.scene.active_case == "A" else (.04, .2, .8)
            arrays = dict(rgba=colour, depth=scalar * 3, team=scalar * .25)
            for name in PASS_NAMES: arrays[name] = scalar.copy() if name == "coverage" else colour.copy()
            files = {}
            for name in [key for key, _ in subject.NATIVE] + list(PASS_NAMES):
                path = Path(scratch) / (prefix + name + "_0001.exr"); path.write_bytes(b"controlled")
                files[name] = subject.pin(path, 1024)
            return arrays, dict(controlled=True), files
        with tempfile.TemporaryDirectory() as directory:
            out, scratch = Path(directory) / "out", Path(directory) / "scratch"
            out.mkdir(); scratch.mkdir()
            with patch.object(subject, "read_fields", side_effect=read):
                result = subject.run_loaded(f.bpy, np, f.source, out, scratch,
                    lambda *args, **kwargs: None, api=f.api)
            files = sorted(path.name for path in out.iterdir())
        return result, rendered, f.events, files

    def test_actual_five_stock_sequence_archive_analysis_and_exact_restoration(self):
        result, rendered, events, files = self.run_case()
        self.assertTrue(result["complete"], result)
        self.assertEqual(rendered, ["A", "A", "B", "B", "A"])
        self.assertEqual(result["render_attempts"], 5)
        self.assertEqual(len(result["passes"]), 5)
        self.assertEqual(result["temporary_exrs_remaining"], [])
        self.assertEqual(len([name for name in files if name.endswith(".npz")]), 6)
        self.assertTrue(result["factory_main_source_context_exact"])
        self.assertFalse(result["quality_equivalence_verified"])
        self.assertFalse(result["target_transfer_qualified"])
        self.assertEqual(events[-1], "close")

    def test_stock_failure_keeps_primary_and_closes_without_extra_jobs(self):
        result, rendered, events, _ = self.run_case(failed_render=2)
        self.assertFalse(result["complete"])
        self.assertEqual(rendered, ["A", "A"])
        self.assertIn("controlled stock render failure", result["errors"][0]["error"])
        self.assertEqual(result["cleanup_errors"], [])
        self.assertTrue(result["loader_cleanup"]["complete"])
        self.assertTrue(result["base_repeat_output_restore"]["complete"])
        self.assertTrue(result["factory_main_source_context_exact"])
        self.assertEqual(events[-1], "close")


if __name__ == "__main__":
    unittest.main()
