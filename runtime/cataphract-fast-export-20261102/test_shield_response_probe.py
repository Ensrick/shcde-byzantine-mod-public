"""Array/control admission tests; no actual Blender or shield quality claim."""
import ast
from contextlib import contextmanager
import copy
import hashlib
import importlib.util
from pathlib import Path
import sys
import subprocess
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("shield_response_subject", HERE / "shield_response_probe.py")
subject = importlib.util.module_from_spec(spec); spec.loader.exec_module(subject)


def fields(color=.3, indirect=.2, glossy=.05):
    """Independent known scene-linear equation with unequal alpha/coverage."""
    alpha = np.array([[0., .25, .6, 1.], [1., .5, .25, 0.]], np.float32)
    coverage = np.array([[0., .5, .8, 1.], [1., .8, .5, 0.]], np.float32)
    def rgb(value, weight=1):
        return np.full((*alpha.shape, 4), value, np.float32) * np.asarray(weight, np.float32)[..., None]
    combined = np.empty((*alpha.shape, 4), np.float32)
    combined[:, :, :3] = (color * (.8 + indirect) + glossy * .5) * alpha[..., None]
    combined[:, :, 3] = alpha
    return dict(rgba=combined, depth=np.full_like(alpha, 4.), team=alpha * .2,
        coverage=coverage, albedo=rgb(color, coverage),
        diffuse_color=rgb(color, coverage), diffuse_direct=rgb(.8), diffuse_indirect=rgb(indirect),
        glossy_color=rgb(glossy, coverage), glossy_direct=rgb(.4), glossy_indirect=rgb(.1))


class ResponseTests(unittest.TestCase):
    def test_target_render_oracle_reconstructs_only_when_transport_is_same(self):
        base, yellow = fields(), fields(color=.7)
        report, predictions = subject.response_analysis(base, yellow, np)
        np.testing.assert_allclose(predictions["reused_diffuse_transport_and_glossy"], yellow["rgba"], atol=1e-7)
        self.assertTrue(report["target_color_is_rendered_oracle"])
        self.assertFalse(report["target_transfer_qualified"])
        # Only the product is observable here: swapping one coverage factor
        # between Color and Light is algebraically indistinguishable.
        self.assertEqual({report["association_calibration"]["color_association"],
            report["association_calibration"]["light_association"]}, {"coverage_weighted", "straight"})

    def test_changed_indirect_is_measured_without_combined_residual(self):
        base, yellow = fields(), fields(color=.7, indirect=.6)
        report, predictions = subject.response_analysis(base, yellow, np)
        self.assertGreater(report["hypotheses"]["reused_diffuse_transport_and_glossy"]["maximum_absolute"], .27)
        np.testing.assert_allclose(predictions["diagnostic_base_direct_actual_target_indirect_base_glossy"], yellow["rgba"], atol=1e-7)

    def test_changed_glossy_is_kept_separate(self):
        base, yellow = fields(), fields(color=.7, glossy=.25)
        report, predictions = subject.response_analysis(base, yellow, np)
        self.assertGreater(report["hypotheses"]["reused_diffuse_transport_and_glossy"]["maximum_absolute"], .09)
        np.testing.assert_allclose(predictions["diagnostic_reused_diffuse_transport_actual_target_glossy"], yellow["rgba"], atol=1e-7)
        self.assertGreater(report["hypotheses"]["diagnostic_actual_target_diffuse_transport_base_glossy"]["maximum_absolute"], .09)

    def test_unmodeled_combined_changes_do_not_get_hidden_by_residual(self):
        base, yellow = fields(), fields(color=.7)
        yellow["rgba"][:, :, :3] += .03 * yellow["rgba"][:, :, 3:4]
        report, predictions = subject.response_analysis(base, yellow, np)
        self.assertGreater(report["same_source_yellow_reconstruction"]["maximum_absolute"], .029)
        self.assertGreater(report["hypotheses"]["reused_diffuse_transport_and_glossy"]["maximum_absolute"], .029)

    def test_actual_inputs_are_read_only_and_predictions_preserve_base_alpha(self):
        base, yellow = fields(), fields(color=.7)
        snapshots = [{k: a.copy() for k, a in v.items()} for v in (base, yellow)]
        for values in (base, yellow):
            for a in values.values(): a.flags.writeable = False
        _, predictions = subject.response_analysis(base, yellow, np)
        for current, old in zip((base, yellow), snapshots):
            for key in old: np.testing.assert_array_equal(current[key], old[key])
        for candidate in predictions.values(): np.testing.assert_array_equal(candidate[:, :, 3], base["rgba"][:, :, 3])

    def test_different_shape_and_nonfinite_fields_refuse(self):
        for name, value in (("coverage", np.zeros((1, 4), np.float32)),
                            ("diffuse_indirect", np.full((2, 4, 4), np.nan, np.float32))):
            base, yellow = fields(), fields(color=.7)
            yellow[name] = value
            with self.subTest(field=name), self.assertRaises((RuntimeError, ValueError)):
                subject.response_analysis(base, yellow, np)


class AdmissionTests(unittest.TestCase):
    def case(self):
        return dict(objects={"R100_Shield_01_Part_0.001", "R100_Shield_01_Part_1.001", "body"},
            groups={"R100_Shield_01_Part_0.001": "shield", "R100_Shield_01_Part_1.001": "shield", "body": "core"})

    def test_pairing_is_explicit_source_family_not_generic_suffix_guess(self):
        self.assertEqual(subject.role_parts(self.case()), {0: "R100_Shield_01_Part_0.001", 1: "R100_Shield_01_Part_1.001"})
        for bad in ("R100_Shield_02_Part_0", "R100_Shield_01_Part_2", "R100_Shield_01_Part_0.0001", "unrelated_Part_0"):
            case = self.case(); old = "R100_Shield_01_Part_0.001"
            case["objects"].remove(old); case["groups"].pop(old)
            case["objects"].add(bad); case["groups"][bad] = "shield"
            with self.subTest(name=bad), self.assertRaisesRegex(RuntimeError, "Unknown/ambiguous"):
                subject.role_parts(case)

    def test_duplicate_and_missing_parts_refuse(self):
        case = self.case(); case["objects"].add("R100_Shield_01_Part_0"); case["groups"]["R100_Shield_01_Part_0"] = "shield"
        with self.assertRaisesRegex(RuntimeError, "ambiguous"): subject.role_parts(case)
        case = self.case(); case["objects"].remove("R100_Shield_01_Part_1.001")
        with self.assertRaisesRegex(RuntimeError, "Exactly"): subject.role_parts(case)

    def test_hard_budget_has_no_boolean_or_over_limit_bypass(self):
        self.assertEqual(subject.validate_budget(2**30), 2**30)
        for value in (True, False, 0, -1, 5 * 2**30 + 1, float(2**30)):
            with self.subTest(value=value), self.assertRaises(RuntimeError): subject.validate_budget(value)

    def test_unchanged_metal_surface_flags_are_not_hidden_by_shader_equality(self):
        base = NS(surface_render_method="DITHERED", use_backface_culling=False)
        self.assertEqual(subject.surface_flags_pair((base, copy.copy(base)))[0],
            dict(surface_render_method="DITHERED", use_backface_culling=False))
        for other in (NS(surface_render_method="BLENDED", use_backface_culling=False),
                      NS(surface_render_method="DITHERED", use_backface_culling=True), NS()):
            with self.subTest(other=vars(other)), self.assertRaisesRegex(RuntimeError, "surface settings differ"):
                subject.surface_flags_pair((base, other))

    def test_no_asset_import_before_start_and_no_source_scene_write(self):
        tree = ast.parse((HERE / "shield_response_probe.py").read_text())
        top = {a.name.split(".")[0] for n in tree.body if isinstance(n, ast.Import) for a in n.names}
        self.assertTrue(top.isdisjoint({"bpy", "numpy", "selective", "snapshot", "transfer"}))
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        start = next(i for i, n in enumerate(main.body) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and getattr(n.value.func, "id", None) == "await_start")
        native = next(i for i, n in enumerate(main.body) if isinstance(n, ast.Import) and any(a.name == "bpy" for a in n.names))
        self.assertLess(start, native)
        calls = {n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        self.assertTrue(calls.isdisjoint({"save_as_mainfile", "save_mainfile", "user_clear", "orphan_purge"}))


class NativeLike(NS):
    def as_pointer(self): return id(self)


class Context:
    @contextmanager
    def temp_override(self, **values):
        old = {key: getattr(self, key) for key in values}
        try:
            for key, value in values.items(): setattr(self, key, value)
            yield self
        finally:
            for key, value in old.items(): setattr(self, key, value)


class ContextNodes(list):
    """Stub only Blender4.4's CTX_data_scene node initializer boundary."""
    def __init__(self, tree, context): super().__init__(); self.tree, self.context = tree, context
    def new(self, kind):
        assert kind == "CompositorNodeRLayers"
        scene = self.context.scene
        node = NativeLike(type="R_LAYERS", scene=scene, layer=scene.view_layers[0].name,
            id_data=self.tree, outputs=[NS(name="Image", identifier="Image")])
        self.append(node); return node


class ContextScene(NativeLike):
    def __init__(self, name, context):
        super().__init__(name=name, render=NS(engine="BLENDER_EEVEE_NEXT"),
            view_layers=[NativeLike(name=name + "Layer")], node_tree=None)
        self.context = context
    @property
    def use_nodes(self): return self.node_tree is not None
    @use_nodes.setter
    def use_nodes(self, value):
        if value and self.node_tree is None:
            self.node_tree = NativeLike(is_embedded_data=True)
            self.node_tree.nodes = ContextNodes(self.node_tree, self.context)
            self.node_tree.nodes.new("CompositorNodeRLayers")


class ContextContractTests(unittest.TestCase):
    def fixture(self):
        context = Context(); factory = ContextScene("factory", context)
        context.scene, context.view_layer = factory, factory.view_layers[0]
        bpy = NS(context=context, data=NS(scenes=NS(new=lambda name: ContextScene(name, context))))
        return bpy, factory

    def test_actual_failed_constructor_red_and_owned_creation_green(self):
        # Execute the exact failed API construction statements, not a rewritten
        # candidate renderer. Only native context-dependent initialization is a
        # fake; Root's paired API control must establish that boundary natively.
        path = "runtime/cataphract-fast-export-20261102/shield_response_probe.py"
        raw = subprocess.check_output(["git", "show", "3d17db26adb54918e70082c464cf52f78dcc9622:" + path], cwd=HERE.parents[1])
        self.assertEqual(hashlib.sha256(raw).hexdigest(), "4f4e01208e9c8898559c44112a8ab3a8924021cfc1c53c8f125330d228a45625")
        api = next(n for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef) and n.name == "api_fixture")
        body = next(n for n in api.body if isinstance(n, ast.Try)).body
        construction = []
        for node in body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "scene" for t in node.targets): construction.append(node)
            elif isinstance(node, ast.Assign) and any(ast.unparse(t) in ("scene.render.engine", "scene.use_nodes") for t in node.targets): construction.append(node)
        self.assertEqual(len(construction), 3)
        bpy, factory = self.fixture(); namespace = dict(bpy=bpy)
        exec(compile(ast.Module(body=construction, type_ignores=[]), path + "@3d17", "exec"), namespace)
        scene = namespace["scene"]; cap = NS(s=scene)
        self.assertIs(scene.node_tree.nodes[0].scene, factory)
        with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
            with self.assertRaisesRegex(RuntimeError, "source scene/layer/context") as raised:
                subject.render_layer_context(cap, bpy)
        self.assertFalse(raised.exception.diagnostic["owned_source_context_exact"])
        scene.node_tree.nodes.clear()  # Fake owned negative-control teardown only.
        node, receipt = subject.create_owned_render_layer(cap, bpy)
        self.assertIs(node.scene, scene); self.assertTrue(receipt["owned_source_context_exact"])
        self.assertIs(bpy.context.scene, factory)
        self.assertIs(bpy.context.view_layer, factory.view_layers[0])

    def test_existing_node_cannot_be_replaced_or_retargeted_by_creator(self):
        bpy, factory = self.fixture(); scene = ContextScene("owned", bpy.context); scene.use_nodes = True
        before = list(scene.node_tree.nodes)
        with self.assertRaisesRegex(RuntimeError, "cannot replace"): subject.create_owned_render_layer(NS(s=scene), bpy)
        self.assertEqual(list(scene.node_tree.nodes), before); self.assertIs(before[0].scene, factory)

    def test_wrong_layer_context_or_tree_refuses_with_primitive_diagnostic(self):
        for fault in ("layer", "context", "tree"):
            bpy, factory = self.fixture(); scene = ContextScene("owned", bpy.context); scene.use_nodes = True
            scene.node_tree.nodes.clear(); node, _ = subject.create_owned_render_layer(NS(s=scene), bpy)
            with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
                if fault == "layer": node.layer = "foreign"
                elif fault == "context": bpy.context.view_layer = factory.view_layers[0]
                else: node.id_data = NativeLike()
                with self.subTest(fault=fault), self.assertRaisesRegex(RuntimeError, "source scene/layer/context") as raised:
                    subject.render_layer_context(NS(s=scene), bpy)
                self.assertFalse(raised.exception.diagnostic["owned_source_context_exact"])

    def test_foreign_owned_id_user_refuses_before_reference_mutation(self):
        class OwnedID:
            def __init__(self, users=0): self.users, self.use_fake_user = users, False
            def as_pointer(self): return id(self)
        scene, material, foreign = OwnedID(), OwnedID(), OwnedID()
        scene.collection = OwnedID()
        mappings = {scene: set(), material: set()}
        owner = NS(owned={"scenes": [scene], "materials": [material]},
            bpy=NS(data=NS(user_map=lambda **kwargs: mappings)),
            qualified_scene_extra=lambda now, users: None)
        self.assertTrue(subject.legacy_owned_preflight(owner, {})["complete"])
        mappings[material] = {foreign}; material.users = 1
        mutations = []
        with self.assertRaisesRegex(RuntimeError, "Foreign user"):
            subject.legacy_owned_preflight(owner, {})
            mutations.append("clear borrowed reference")
        self.assertEqual(mutations, [])
        mappings[material] = set()
        with self.assertRaisesRegex(RuntimeError, "Unqualified owned users"):
            subject.legacy_owned_preflight(owner, {})
        material.users = 0; material.use_fake_user = True
        with self.assertRaisesRegex(RuntimeError, "Unqualified owned users"):
            subject.legacy_owned_preflight(owner, {})


class ReferenceDiagnosticTests(unittest.TestCase):
    def test_placeholder_count_difference_is_reported_without_admission(self):
        before = {"scenes": [dict(pointer=11, users=1, fake=False)]}
        actual = copy.deepcopy(before); expected = copy.deepcopy(before); expected["scenes"][0]["users"] = 2
        report = subject.source_state_diagnostic(before, actual, expected)
        self.assertTrue(report["complete"]); self.assertTrue(report["original_source_exact"])
        self.assertFalse(report["assumed_source_exact"])
        self.assertEqual(report["differences"]["expected_versus_actual"],
            [dict(path=["scenes", 0, "users"], left=2, right=1)])
        self.assertEqual(expected["scenes"][0]["users"], 2)

    def test_public_scene_diagnostic_retains_set_and_count_as_distinct_values(self):
        class Value:
            def __init__(self, pointer): self.p = pointer
            def as_pointer(self): return self.p
        scene = Value(10); scene.users = 1; scene.use_extra_user = True; scene.use_fake_user = False
        owners = {Value(22), Value(21)}
        report = subject.scene_reference_diagnostic(scene, NS(data=NS(user_map=lambda **kw: {scene: owners})))
        self.assertEqual(report["users"], 1); self.assertTrue(report["extra"])
        self.assertEqual(report["incoming_owners"], [21, 22])

    def test_actual_old_guard_fails_and_exact_source_guard_passes_native_receipt(self):
        path = "runtime/cataphract-fast-export-20261102/shield_response_probe.py"
        old = subprocess.check_output(["git", "show", "72151b9e131417dbeda03f876be7597bb029815d:" + path], cwd=HERE.parents[1])
        def actual_parts(source):
            fn = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == "api_fixture")
            body = next(n for n in fn.body if isinstance(n, ast.Try)).body
            expected = [n for n in body if (isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "expected" for t in n.targets))
                or (isinstance(n, ast.For) and isinstance(n.target, ast.Name) and n.target.id == "row")]
            guard = next(n.test for n in ast.walk(fn) if isinstance(n, ast.If) and any(
                isinstance(x, ast.Constant) and x.value == "Legacy borrowed Scene reference lacks exact source/context/ownership proof"
                for statement in n.body for x in ast.walk(statement)))
            return expected, guard
        class Value:
            def __init__(self, pointer, **fields): self.p = pointer; self.__dict__.update(fields)
            def as_pointer(self): return self.p
        # Actual162814 receipt: users1/extraTrue before AND after, original
        # SourceState EXACT, incoming Main-owner SET adds the one owned Scene.
        factory = Value(1906724315232, users=1)
        window = Value(1906724334368)
        scene = Value(1906790621256)
        tree = Value(44, is_embedded_data=True); scene.node_tree = tree
        node = Value(45, type="R_LAYERS", id_data=tree, scene=factory); tree.nodes = [node]
        original = {"scenes": [dict(pointer=factory.p, users=1, fake=False)]}
        owners = {window, scene}; context = {"scene": factory.p}
        namespace = dict(json=__import__("json"), owner=NS(protected=original), current=copy.deepcopy(original),
            context_state=lambda bpy: context, bpy=NS(data=NS(user_map=lambda **kw: {factory: owners})),
            source_context=context, factory_scene=factory, factory_users=1, factory_owners={window},
            scene=scene, legacy_layer=node, pointer=lambda value: value.as_pointer())
        def evaluate(source):
            expected, guard = actual_parts(source)
            local = dict(namespace)
            exec(compile(ast.Module(body=expected, type_ignores=[]), "actual_expected_state", "exec"), local)
            return eval(compile(ast.Expression(guard), "actual_reference_guard", "eval"), local)
        self.assertTrue(evaluate(old))  # Actual old production predicate RED.
        candidate = (HERE / "shield_response_probe.py").read_bytes()
        self.assertFalse(evaluate(candidate))  # Same actual facts, strict equality GREEN.
        namespace["current"]["scenes"][0]["users"] = 2
        self.assertTrue(evaluate(candidate))  # No public count/source tolerance.
        namespace["current"] = copy.deepcopy(original); owners.add(Value(999))
        self.assertTrue(evaluate(candidate))  # No foreign owner allowance.


class MemoryPolicyTests(unittest.TestCase):
    def test_asset_free_api_refuses_actor_memory_options_before_source_or_native_imports(self):
        args = ["probe", "--", "--start-token", "unused", "--source-ref", "unused", "--out", "unused", "--scratch", "unused", "--cache", "unused", "--api-only"]
        for extra in (["--image-residency", "observe"], ["--image-residency", "inactive"],
                      ["--metadata-oracle", "unused/ORACLE.json"]):
            with self.subTest(extra=extra), patch.object(sys, "argv", args + extra):
                with self.assertRaisesRegex(ValueError, "Asset-free API"):
                    subject.main()

    def test_default_off_keeps_original_render_activation_untouched(self):
        subject.validate_memory_options(NS(api_only=False, image_residency="off", metadata_oracle=None))
        cap = NS(facing=lambda face: self.fail("OFF must leave original activation to render"))
        subject.prepare_residency_render(cap, None, key="shield_01", face=0, label="first")

    def test_existing_inactive_policy_preserves_current_camera_hidden_indirect_actor(self):
        import test_image_residency as fixture
        from hybrid_batch_probe import ResidencyEvidence
        f = fixture.Fixture(); events = []
        f.scene.objects[0].hide_render = True
        class Cap:
            def facing(self, face): events.append(("facing", face))
            def activate(self, key):
                self.assert_facing = events[-1] == ("facing", 0)
                events.append(("activate", key)); f.scene.objects[0].hide_render = False
            def assert_render_isolation(self): events.append("isolation")
        cap = Cap()
        for mode in ("observe", "inactive"):
            f.active._loaded = f.unused._loaded = True
            with tempfile.TemporaryDirectory() as directory:
                evidence = ResidencyEvidence(f.policy, lambda *a, **k: None,
                    lambda *a, **k: None, Path(directory) / "images.jsonl", mode)
                evidence.start()
                self.assertEqual(f.unused.freed, 0)  # Constructor inventory never evicts.
                subject.prepare_residency_render(cap, evidence, key="shield_01_yellow", face=0, label="yellow")
                report = evidence.finish()
            self.assertTrue(cap.assert_facing)
            self.assertFalse(f.scene.objects[0].visible_camera)
            self.assertEqual(f.active.freed, 0)  # Secondary rays still read this actor.
            self.assertEqual(f.unused.freed, int(mode == "inactive"))
            self.assertTrue(report["bookend_after"]["preserved"])
            f.policy._bookend = None

    def test_actual_observation_read_boundary_precedes_post_sweep_and_failure_skips_it(self):
        tree = ast.parse((HERE / "shield_response_probe.py").read_bytes())
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        sequence = next(n for n in ast.walk(main) if isinstance(n, ast.For)
            and isinstance(n.iter, ast.Name) and n.iter.id == "SEQUENCE")
        def relevant(n):
            return (isinstance(n, ast.For) and isinstance(n.iter, ast.Name) and n.iter.id == "PASS_NAMES") or (
                isinstance(n, ast.If) and any(isinstance(x, ast.Constant) and x.value == "after_field_read" for x in ast.walk(n)))
        code = compile(ast.Module(body=[n for n in sequence.body if relevant(n)], type_ignores=[]), "actual_read_boundary", "exec")
        names = ("diffuse_color", "diffuse_direct", "diffuse_indirect", "glossy_color", "glossy_direct", "glossy_indirect", "albedo", "coverage")
        for fail in (False, True):
            events = []
            class Reader:
                def read_rgba(self, path, shape):
                    events.append(path.name)
                    if fail: raise RuntimeError("read failed")
                    return 1
                read_scalar = read_rgba
            def post(name, **kw):
                self.assertEqual(len(events), 8); events.append(name)
            with tempfile.TemporaryDirectory() as directory:
                scratch = Path(directory)
                for name in names: (scratch / ("prefix_" + name + "_0001.exr")).touch()
                scope = dict(PASS_NAMES=names, scratch=scratch, prefix="prefix_", arrays={}, reader=Reader(),
                    rgba=np.zeros((2, 3, 4)), residency=post, label="base", key="shield_01")
                if fail:
                    with self.assertRaisesRegex(RuntimeError, "read failed"): exec(code, scope)
                    self.assertNotIn("after_field_read", events)
                else:
                    exec(code, scope); self.assertEqual(events[-1], "after_field_read")

    def test_real_metadata_scope_restores_even_when_monitor_and_reference_fail(self):
        import test_metadata_option as fixture
        option_module, native_fixture = fixture.subject, fixture.fixtures
        native = native_fixture.fixtures.fixtures.native(); images = native_fixture.fixtures.original.Images
        original = native.sha_image, images.image
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); path = fixture.OptionTests().references(root)
            with patch.object(option_module.QualifiedMetadata, "from_oracle", return_value=fixture.fixture_catalog()):
                option = option_module.MetadataOption(path, work_root=root)
            option.activate(native, images, decoder=("fixture", "build"), identity=lambda: 1,
                native_path=native.sha_image.__code__.co_filename, image_path=images.image.__code__.co_filename)
            path.write_text(path.read_text() + " ")
            def broken_monitor(*args): raise RuntimeError("monitor failed")
            with self.assertRaises(BaseExceptionGroup) as raised:
                subject.finish_metadata_option(option, root / "metadata.json", broken_monitor)
            self.assertEqual((native.sha_image, images.image), original)
            self.assertFalse(option.scope.active)
            self.assertIsNotNone(raised.exception.diagnostic)
            self.assertTrue((root / "metadata.json").is_file())


if __name__ == "__main__": unittest.main()
