"""Array/control admission tests; no actual Blender or shield quality claim."""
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


if __name__ == "__main__": unittest.main()
