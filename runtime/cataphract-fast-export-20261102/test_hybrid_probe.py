"""Fake native/RNA boundary, original CLY codec and lossless field controls only."""
import ast
import copy
import importlib.util
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
import zlib

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hybrid_probe as probe
import native_scale_probe as native
from adaptive_probe import SamplingScope, error_stats
from test_adaptive_probe import Capture as CameraCapture

spec = importlib.util.spec_from_file_location("hybrid_test_original_codec",
    HERE.parents[1]/"art/cataphract/production/full_variants_20261028/layer_packet.py")
codec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(codec)


class Material:
    next_id = 100
    def __init__(self, kind="pbr", *, bad_aov=False):
        Material.next_id += 1
        self.pointer, self.kind = Material.next_id, kind
        self.name = kind + str(self.pointer)
        self.node_tree = NS(nodes=[NS(type="OUTPUT_AOV", aov_name=name,
            inputs={"Value": NS(default_value=2. if bad_aov else 1., links=[])}) for name in sorted(probe.AOVS)])
        for index, node in enumerate(self.node_tree.nodes):
            node.name, node.bl_idname, node.outputs = "aov"+str(index), "ShaderNodeOutputAOV", {}
            node.inputs["Value"].identifier = "Value"
        authored = emission("Authored_Emission", (.2, .3, .4, 1), .5)
        self.node_tree.nodes.append(authored)
        self.node_tree.links = Links()
        enum = NS(type="ENUM", is_readonly=False, enum_items=[NS(identifier=name) for name in ("NONE", "AUTO")])
        self.cycles = NS(emission_sampling="AUTO", bl_rna=NS(properties={"emission_sampling": enum}))

    def as_pointer(self):
        return self.pointer


class Links(list):
    def remove(self, link):
        super().remove(link)
        link.to_socket.links.remove(link)


def emission(name, color=(0, 0, 0, 1), strength=1):
    return NS(type="EMISSION", name=name, bl_idname="ShaderNodeEmission", outputs={},
        inputs={"Color": NS(identifier="Color", default_value=color, links=[]),
                "Strength": NS(identifier="Strength", default_value=strength, links=[])})


def fields(role, scale):
    rgba = np.zeros((2, 2, 4), np.float32)
    team, depth = np.zeros((2, 2), np.float32), np.ones((2, 2), np.float32)
    if role in ("core", "whole"):
        rgba[:, 0] = [1, 0, 0, 1]
        team[:, 0] = 1
    if role in ("horse", "whole"):
        rgba[:, 1] = [0, 0, 1, 1]
        depth[:, 1] = 2
    if role == "shield":
        rgba[0, 0], depth[:], team[0, 0] = [.0, .5, .0, .5], .5, .25
    elif role == "whole":
        rgba[0, 0, :3], team[0, 0] = [.5, .5, 0], .75
    if scale == 1:
        rgba = rgba.reshape(1, 2, 1, 2, 4).mean(axis=(1, 3))
        team = team.reshape(1, 2, 1, 2).mean(axis=(1, 3))
        depth = np.ones((1, 1), np.float32)
    depth[rgba[:, :, 3] == 0] = np.inf
    return dict(rgba=rgba, depth=depth, team=team, origin=(0, 0))


class Capture(CameraCapture):
    def __init__(self):
        super().__init__()
        self.s.cycles.adaptive_threshold = .01
        self.mask_mode = "native"
        self.originals = [Material("source") for _ in probe.ROLES]
        self.materials = {m.as_pointer(): Material() for m in self.originals}
        self.pbr = self.materials
        base = self.cases[probe.CASE]
        base["slots"] = {name: [m] for name, m in zip(("rider", "horse", "shield"), self.originals)}
        self.clones = {name: NS(material_slots=[NS(link="OBJECT", material=self.materials[m.as_pointer()])])
                       for name, m in zip(("rider", "horse", "shield"), self.originals)}
        self.removed, self.helper_inputs, self.bad_aov = [], [], False
        self.fail_arm, self.changed_alpha = None, False

    def copy_mask(self, material):
        assert material in self.pbr.values() and material not in self.originals
        self.helper_inputs.append(material)
        mask = Material("mask", bad_aov=self.bad_aov)
        node = emission("Helper_Created_Emission")
        link = NS(from_node=NS(name="Eligibility"), from_socket=NS(identifier="Fac"),
                  to_socket=node.inputs["Color"], to_node=node)
        node.inputs["Color"].links.append(link)
        mask.node_tree.links.append(link)
        mask.node_tree.nodes.append(node)
        mask.cycles.emission_sampling = material.cycles.emission_sampling
        return mask, dict(native_helper="fake boundary only")

    def render(self, key, face, *, whole):
        case = self.cases[key]
        for field in ("objects", "slots", "groups", "advance"):
            assert case[field] is self.cases[probe.CASE][field]
        scale = self.cam.W//2
        geometry = self.materials is not self.pbr
        recipe = next(iter(self.materials.values())).cycles.emission_sampling
        arm = "geometry_" + recipe.lower() + "2x" if geometry else "pbr"+str(scale)+"x"
        role = "whole" if whole else case["role"]
        self.calls.append((arm, role, face))
        if arm == self.fail_arm:
            raise RuntimeError("Synthetic geometry render failure")
        for name, ob in self.clones.items():
            source = case["slots"][name][0]
            ob.material_slots[0].material = self.materials[source.as_pointer()]
        record = fields(role, scale)
        if geometry:
            record["rgba"][:, :, :3] = record["rgba"][:, :, 3:4]  # Synthetic white closure; never final color.
            if self.changed_alpha:
                record["rgba"][0, 0, 3] *= .5
                record["team"][0, 0] *= .5
        packet, _ = codec.encode(record["rgba"], record["depth"], record["team"], record["origin"])
        return packet, dict(origin=[0, 0], native_AOV_coverage_max=1.), tuple(record[n] for n in ("rgba", "depth", "team"))


class HybridTests(unittest.TestCase):
    def run_probe(self, cap, directory):
        return probe.HybridComparison(cap, np, directory, native, SamplingScope, error_stats,
                                      cap.copy_mask, cap.removed.append, codec.encode).run()

    def test_material_scope_only_copies_derived_preserves_aovs_and_restores_clone_bindings(self):
        cap = Capture()
        old = [ob.material_slots[0].material for ob in cap.clones.values()]
        with probe.DerivedEmissionScope(cap, cap.copy_mask, cap.removed.append) as scope:
            self.assertIsNot(cap.materials, cap.pbr)
            self.assertEqual(len(scope.routes), 3)
            for ob, material in zip(cap.clones.values(), cap.materials.values()):
                ob.material_slots[0].material = material
        self.assertIs(cap.materials, cap.pbr)
        self.assertEqual([ob.material_slots[0].material for ob in cap.clones.values()], old)
        self.assertEqual(len(cap.removed), 3)
        self.assertTrue(all(m.kind == "pbr" for m in cap.helper_inputs))
        self.assertTrue(all(m.kind == "source" for m in cap.originals))

    def test_geometry_helper_emission_is_constant_white_without_changing_authored_graph(self):
        cap = Capture()
        with probe.DerivedEmissionScope(cap, cap.copy_mask, cap.removed.append):
            for material in cap.materials.values():
                created = next(node for node in material.node_tree.nodes if node.name == "Helper_Created_Emission")
                self.assertEqual(tuple(created.inputs["Color"].default_value), (1, 1, 1, 1))
                self.assertEqual(created.inputs["Color"].links, [])
                self.assertEqual(created.inputs["Strength"].default_value, 1)
                authored = next(node for node in material.node_tree.nodes if node.name == "Authored_Emission")
                self.assertEqual(tuple(authored.inputs["Color"].default_value), (.2, .3, .4, 1))
                self.assertEqual(authored.inputs["Strength"].default_value, .5)
        for material in cap.pbr.values():
            self.assertFalse(any(node.name == "Helper_Created_Emission" for node in material.node_tree.nodes))

    def test_auto_none_sampling_applies_only_owned_copies_with_source_shader_bookends(self):
        cap = Capture()
        for material in cap.pbr.values():
            material.cycles.emission_sampling = "NONE"
        before = {key: probe.shader_signature(material) for key, material in cap.pbr.items()}
        for recipe in probe.RECIPES:
            with probe.DerivedEmissionScope(cap, cap.copy_mask, cap.removed.append,
                                           emission_sampling=recipe) as scope:
                self.assertTrue(all(m.cycles.emission_sampling == recipe for m in cap.materials.values()))
            self.assertTrue(all(row["source_shader_before"] == row["source_shader_after"] for row in scope.routes))
        self.assertEqual({key: probe.shader_signature(material) for key, material in cap.pbr.items()}, before)
        self.assertTrue(all(m.cycles.emission_sampling == "NONE" for m in cap.pbr.values()))

    def test_missing_readonly_or_incomplete_emission_sampling_api_refuses_owned_copy(self):
        for defect in ("missing", "readonly", "enum"):
            cap = Capture()
            original_helper = cap.copy_mask
            def helper(material):
                derived, route = original_helper(material)
                if defect == "missing":
                    del derived.cycles.bl_rna.properties["emission_sampling"]
                elif defect == "readonly":
                    derived.cycles.bl_rna.properties["emission_sampling"].is_readonly = True
                else:
                    derived.cycles.bl_rna.properties["emission_sampling"].enum_items = [NS(identifier="AUTO")]
                return derived, route
            with self.subTest(defect=defect), self.assertRaisesRegex(RuntimeError, "emission_sampling RNA"):
                with probe.DerivedEmissionScope(cap, helper, cap.removed.append):
                    pass
            self.assertIs(cap.materials, cap.pbr)
            self.assertEqual(len(cap.removed), 1)

    def test_source_shader_graph_mutation_is_caught_by_scope_bookend(self):
        cap = Capture()
        original_helper = cap.copy_mask
        def helper(material):
            derived, route = original_helper(material)
            material.node_tree.nodes[-1].inputs["Color"].default_value = (.7, .7, .7, 1.)
            return derived, route
        with self.assertRaisesRegex(RuntimeError, "protected PBR shader graph changed"):
            with probe.DerivedEmissionScope(cap, helper, cap.removed.append):
                pass
        self.assertIs(cap.materials, cap.pbr)
        self.assertEqual(len(cap.removed), 1)

    def test_aov_change_or_shared_source_material_is_refused_and_lookup_preserved(self):
        cap = Capture()
        cap.bad_aov = True
        with self.assertRaisesRegex(ValueError, "AOV wiring"):
            with probe.DerivedEmissionScope(cap, cap.copy_mask, cap.removed.append):
                self.fail("changed AOV must not enter")
        self.assertIs(cap.materials, cap.pbr)
        self.assertEqual(len(cap.removed), 1)
        cap.materials[next(iter(cap.materials))] = cap.originals[0]
        with self.assertRaisesRegex(ValueError, "already-derived"):
            with probe.DerivedEmissionScope(cap, cap.copy_mask, cap.removed.append):
                pass

    def test_field_metrics_separate_raw_float_bits_half_quantization_and_depth_mm(self):
        pbr = fields("core", 2)
        geometry = {n: v.copy() if isinstance(v, np.ndarray) else v for n, v in pbr.items()}
        self.assertTrue(probe.field_equality(pbr, geometry, np)["raw_and_encoded_fields_exact"])
        geometry["depth"][0, 0] += .0001
        result = probe.field_equality(pbr, geometry, np)
        self.assertEqual(result["depth"]["changed_float32_bits"], 1)
        self.assertEqual(result["depth"]["changed_encoded_millimetre_bits"], 0)
        self.assertFalse(result["raw_and_encoded_fields_exact"])
        geometry["rgba"][0, 0, 3] = .5
        self.assertEqual(probe.field_equality(pbr, geometry, np)["alpha"]["changed_float16_bits"], 1)
        geometry["depth"][0, 0] = np.inf
        with self.assertRaisesRegex(ValueError, "finite native depth"):
            probe.field_equality(pbr, geometry, np)

    def test_nearest_uses_original1x_straight_color_with_actual2x_alpha_team_depth(self):
        low, high = fields("core", 1), fields("shield", 2)
        high["rgba"][:, :, :3] = 0
        hybrid, _ = probe.nearest_color(low, high, 4, 4, native, np)
        np.testing.assert_array_equal(hybrid["rgba"][:, :, 3], high["rgba"][:, :, 3])
        np.testing.assert_array_equal(hybrid["rgba"][0, 0], [.5, 0, 0, .5])
        self.assertIs(hybrid["team"], high["team"])
        self.assertIs(hybrid["depth"], high["depth"])
        self.assertEqual(hybrid["origin"], high["origin"])

    def test_actual_control_fourteen_renders_dual_references_cly2_and_full_restore(self):
        cap = Capture()
        original = copy.deepcopy(cap.cfg), SamplingScope(cap.s).read()
        old_bindings = [ob.material_slots[0].material for ob in cap.clones.values()]
        with tempfile.TemporaryDirectory() as directory:
            result = self.run_probe(cap, directory)
            self.assertTrue(result["complete"], result)
            self.assertTrue(result["geometry_fields_exact"], result)
            self.assertEqual(cap.calls, [(arm, role, 0) for arm in ("pbr2x", "pbr1x")
                              for role in ("whole", *probe.ROLES)] + [("geometry_"+recipe.lower()+"2x", role, 0)
                                  for recipe in probe.RECIPES for role in probe.ROLES])
            for recipe in probe.RECIPES:
                self.assertEqual(set(result["comparisons"][recipe]), {"whole1", "whole2", "composed2"})
                self.assertTrue(result["geometry_recipe_fields_exact"][recipe])
            self.assertTrue(all(row["raw_and_encoded_fields_exact"] for row in result["auto_vs_none_field_equality"].values()))
            for filename in result["partial_packets"]:
                data = (Path(directory)/filename).read_bytes()
                self.assertEqual(struct.unpack("<4s6H", data[:16])[5], 2)
                self.assertTrue(zlib.decompress(data[16:], -15))
            with np.load(Path(directory)/"hybrid_auto2x_core.npz") as hybrid, np.load(Path(directory)/"geometry_auto2x_core.npz") as geo:
                np.testing.assert_array_equal(hybrid["rgba"][:, :, 3], geo["rgba"][:, :, 3])
                np.testing.assert_array_equal(hybrid["depth"], geo["depth"])
                np.testing.assert_array_equal(hybrid["team"], geo["team"])
                self.assertGreater(hybrid["rgba"][:, :, :3].max(), 0)
        self.assertIs(cap.materials, cap.pbr)
        self.assertEqual([ob.material_slots[0].material for ob in cap.clones.values()], old_bindings)
        self.assertEqual((cap.cfg, SamplingScope(cap.s).read()), original)
        self.assertEqual(cap.cam.W, 4)
        self.assertEqual(list(cap.cases), [probe.CASE])

    def test_geometry_alpha_mismatch_is_a_recorded_failure_of_equality_not_a_quality_pass(self):
        cap = Capture()
        cap.changed_alpha = True
        with tempfile.TemporaryDirectory() as directory:
            result = self.run_probe(cap, directory)
        self.assertTrue(result["complete"], result)
        self.assertFalse(result["geometry_fields_exact"])
        self.assertGreater(result["geometry_field_equality"]["AUTO"]["core"]["alpha"]["changed_float32_bits"], 0)

    def test_failed_geometry_render_retains_eight_pbr_archives_and_restores_owned_state(self):
        cap = Capture()
        cap.fail_arm = "geometry_auto2x"
        with tempfile.TemporaryDirectory() as directory:
            result = self.run_probe(cap, directory)
            self.assertFalse(result["complete"])
            self.assertFalse(result["geometry_fields_exact"])
            self.assertEqual(len(result["renders"]), 8)
            self.assertTrue((Path(directory)/"FAILED.log").exists())
            self.assertTrue((Path(directory)/"pbr1x_whole.npz").exists())
        self.assertIs(cap.materials, cap.pbr)
        self.assertEqual(cap.cam.W, 4)
        self.assertEqual(len(cap.removed), 3)
        self.assertEqual(list(cap.cases), [probe.CASE])

    def test_second_recipe_failure_restores_source_and_preserves_first_recipe_evidence(self):
        cap = Capture()
        cap.fail_arm = "geometry_none2x"
        with tempfile.TemporaryDirectory() as directory:
            result = self.run_probe(cap, directory)
            self.assertFalse(result["complete"])
            self.assertFalse(result["geometry_fields_exact"])
            self.assertEqual(len(result["renders"]), 11)
            self.assertTrue((Path(directory)/"hybrid_auto2x_core.cly").exists())
        self.assertIs(cap.materials, cap.pbr)
        self.assertEqual(len(cap.removed), 6)
        self.assertEqual(cap.cam.W, 4)

    def test_source_guard_failure_blocks_completion(self):
        cap = Capture()
        cap.fail_guard = True
        with tempfile.TemporaryDirectory() as directory:
            result = self.run_probe(cap, directory)
        self.assertFalse(result["complete"])
        self.assertIn("source_guard_error", result)

    def test_start_gate_precedes_all_heavy_source_imports(self):
        tree = ast.parse((HERE/"hybrid_probe.py").read_text(encoding="utf-8"))
        heavy = {"bpy", "numpy", "selective", "native_scale_probe", "adaptive_probe", "native_mask", "layer_packet"}
        top = {n.module for n in tree.body if isinstance(n, ast.ImportFrom)}
        top |= {a.name for n in tree.body if isinstance(n, ast.Import) for a in n.names}
        self.assertTrue(top.isdisjoint(heavy))
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        gate = next(i for i, n in enumerate(main.body) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                    and isinstance(n.value.func, ast.Name) and n.value.func.id == "await_start")
        imports = [i for i, n in enumerate(main.body) if isinstance(n, ast.ImportFrom) and n.module in heavy
                   or isinstance(n, ast.Import) and any(a.name in heavy for a in n.names)]
        self.assertTrue(imports)
        self.assertTrue(all(gate < i for i in imports))


if __name__ == "__main__":
    unittest.main()
