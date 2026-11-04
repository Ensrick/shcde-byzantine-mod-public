"""Cost-control prediction/limits; native RNA/render coverage remains separate."""
import copy
import importlib.util
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("helmet_noise_cost_control_tested", HERE/"shader_cost_control.py")
subject = importlib.util.module_from_spec(spec)
spec.loader.exec_module(subject)


def fixture():
    graph = dict(nodes=[dict(name=subject.NOISE, type="ShaderNodeTexNoise", inputs=[])] +
        [dict(name=node, type="unchanged", inputs=[[socket, .123], ["other", 7.]])
            for node, socket in subject.TARGETS],
        links=[[subject.NOISE, "Fac", node, socket] for node, socket in subject.TARGETS] +
            [["protected", "out", "protected2", "in"]])
    material = dict(custom=dict(gear_model="sheffrator_helmet"), full_tree=dict(graph=graph),
        original_recipe=dict(tree=copy.deepcopy(graph)), protected="unchanged")
    return dict(materials={"left": material, "right": copy.deepcopy(material),
        "protected": {"unrelated": True}}, objects={"unchanged": {"flags": {"visible_camera": False}}})


class ExpectedTests(unittest.TestCase):
    def test_six_edges_and_both_semantic_graph_views_predicted_without_mutating_original(self):
        original = fixture(); saved = copy.deepcopy(original)
        value = subject.neutral_expected(original, ["left", "right"])
        self.assertEqual(original, saved)
        self.assertEqual(value["objects"], original["objects"])
        self.assertEqual(value["materials"]["protected"], original["materials"]["protected"])
        for name in ("left", "right"):
            mat = value["materials"][name]
            self.assertEqual(mat["protected"], "unchanged")
            for tree in (mat["full_tree"]["graph"], mat["original_recipe"]["tree"]):
                self.assertEqual(tree["links"], [["protected", "out", "protected2", "in"]])
                for node in tree["nodes"][1:]:
                    self.assertEqual(node["inputs"], [[dict(subject.TARGETS)[node["name"]], .5], ["other", 7.]])

    def test_refuse_wrong_material_count_identity_and_owner(self):
        for names in ([], ["left"], ["left", "left"], ["left", "right", "left"]):
            with self.subTest(names=names), self.assertRaisesRegex(RuntimeError, "Exactly two"):
                subject.neutral_expected(fixture(), names)
        d = fixture(); d["materials"]["left"]["custom"]["gear_model"] = "foreign"
        with self.assertRaisesRegex(RuntimeError, "nonhelmet"):
            subject.neutral_expected(d, ["left", "right"])

    def test_refuse_missing_extra_or_wrong_output_edge(self):
        for mutate in (lambda g: g["links"].pop(0),
                       lambda g: g["links"].append([subject.NOISE, "Color", "other", "in"]),
                       lambda g: g["links"][0].__setitem__(1, "Color")):
            d = fixture(); mutate(d["materials"]["left"]["full_tree"]["graph"])
            with self.assertRaisesRegex(RuntimeError, "Exact three"):
                subject.neutral_expected(d, ["left", "right"])

    def test_refuse_nonnoise_and_nonscalar_destination(self):
        d = fixture(); d["materials"]["left"]["full_tree"]["graph"]["nodes"][0]["type"] = "Other"
        with self.assertRaisesRegex(RuntimeError, "3D Noise"):
            subject.neutral_expected(d, ["left", "right"])
        d = fixture(); d["materials"]["right"]["original_recipe"]["tree"]["nodes"][1]["inputs"][0][1] = [1,2,3]
        with self.assertRaisesRegex(RuntimeError, "scalar destination"):
            subject.neutral_expected(d, ["left", "right"])


class CropTests(unittest.TestCase):
    def test_original_grid_margin_and_finite_bounds(self):
        d = subject.crop_from_points([(.4,.3,2.),(.6,.7,3.)], 768,768)
        self.assertEqual(d["canvas"], [768,768])
        self.assertEqual((d["width"],d["height"]),(166,320))
        self.assertEqual(d["actual_native_border"]["border_min_x"],(301+.001)/768)
        self.assertTrue(d["actual_native_border"]["use_crop_to_border"])

    def test_refuse_foreign_nonfinite_behind_clipped_or_large_film(self):
        for points in ([], [(float("nan"),.5,2.)], [(.5,.5,-1.)], [(0.,.5,2.)],
                       [(.1,.1,2.),(.9,.9,2.)]):
            with self.subTest(points=points), self.assertRaises(RuntimeError):
                subject.crop_from_points(points,768,768)


class RestoreTests(unittest.TestCase):
    def scope(self):
        from types import SimpleNamespace as NS
        scope = object.__new__(subject.ActorCostScope)
        scope.active = True; scope.neutral_active = False; scope.sockets = []
        scope.scene = NS(objects=[NS(type="MESH",name="mesh",visible_camera=True)],render=NS(use_border=True))
        scope.saved_flags = {"mesh": False}; scope.saved_crop = {"use_border": False}
        scope.original = {"original": True}; scope.expected = {"declared": True}
        scope.events = []
        scope.verify = lambda: scope.events.append(("verify",copy.deepcopy(scope.expected))) or {"complete":True}
        scope.loader = NS(verify=lambda: scope.events.append(("strict_loader_verify",None)))
        return scope

    def test_strict_guard_before_restoration_and_original_loader_after(self):
        scope = self.scope()
        result = scope.restore()
        self.assertEqual(scope.events,[("verify",{"declared":True}),("verify",{"original":True}),
            ("strict_loader_verify",None)])
        self.assertFalse(scope.scene.objects[0].visible_camera)
        self.assertFalse(scope.scene.render.use_border)
        self.assertFalse(scope.active)
        self.assertTrue(result["original_loader_witness_exact"])

    def test_foreign_mutation_refuses_before_any_owned_restoration(self):
        scope = self.scope()
        def fail(): raise RuntimeError("foreign")
        scope.verify = fail
        with self.assertRaisesRegex(RuntimeError,"foreign"): scope.restore()
        self.assertTrue(scope.scene.objects[0].visible_camera)
        self.assertTrue(scope.scene.render.use_border)
        self.assertTrue(scope.active)

    def test_repeated_restore_does_not_touch_native_state(self):
        scope = self.scope(); scope.active = False
        self.assertEqual(scope.restore(),{"complete":True,"changed":False})
        self.assertEqual(scope.events,[])


class FailureTests(unittest.TestCase):
    def test_entry_failure_retains_original_error_and_factory_bookend_without_native_work(self):
        # Named boundary: no native Main database/RNA/renderer. Exercise the
        # actual result/exception/finally protocol before any Loader exists.
        callback = NS(main_ids=lambda data: {"original": True},
            source_state=lambda ids: ids, context_state=lambda bpy: {"context": True})
        with tempfile.TemporaryDirectory() as temporary, patch.dict(sys.modules,
                {"cycles_callback_probe": callback, "frozen_pose": NS()}), \
                patch.object(subject.stock, "FactoryImages", side_effect=RuntimeError("qualified sink refused")):
            result = subject.run(NS(data=NS()), NS(), NS(), Path(temporary), Path(temporary),
                lambda *args, **kwargs: None, role="actor", api_only=True)
            self.assertFalse(result["complete"])
            self.assertEqual(result["errors"], [{"stage":"entry", "error":"RuntimeError('qualified sink refused')"}])
            self.assertEqual(result["native_render_attempts"],0)
            self.assertTrue(result["factory_main_source_context_exact"])
            self.assertTrue((Path(temporary)/"FAILED.log").is_file())


if __name__ == "__main__": unittest.main()
