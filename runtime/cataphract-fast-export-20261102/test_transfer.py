"""Pure array/fake-node controls, not Blender target-render qualification."""
import ast
from dataclasses import replace
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("fast_transfer", HERE / "transfer.py")
t = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = t
spec.loader.exec_module(t)


def field(values, shape=(3, 4)):
    a = np.asarray(values, dtype=np.float32)
    return np.broadcast_to(a, (*shape, *a.shape)).copy()


def frame(*, alpha=.4, coverage=.7, direct=.8, indirect=.2, color=.3, specular=.05):
    a, c = field(alpha), field(coverage)
    return t.AovFrame(a, c, field((color,) * 3) * c[..., None],
                      field((direct,) * 3) * c[..., None],
                      field((indirect,) * 3) * c[..., None],
                      specular=field((specular,) * 3) * a[..., None])


class ReconstructionTests(unittest.TestCase):
    def test_weighted_albedo_uses_coverage_and_output_preserves_beauty_alpha(self):
        f = frame()
        target = field((.6, .5, .4)) * f.coverage[..., None]
        r = t.DiffuseTransfer().reconstruct(f, target)
        np.testing.assert_allclose(r.rgba[..., :3], field((.26, .22, .18)), atol=4e-8)
        np.testing.assert_array_equal(r.rgba[..., 3], f.alpha)
        self.assertTrue(r.native_target_validation_required)
        self.assertFalse(r.indirect_transport_recomputed)

    def test_all_associations_are_explicit_and_equivalent(self):
        for association in t.Association:
            f = frame()
            weight = 1 if association == t.Association.STRAIGHT else (
                f.coverage[..., None] if association == t.Association.COVERAGE_WEIGHTED else f.alpha[..., None])
            f = replace(f, albedo=field((.3,) * 3) * weight,
                        direct=field((.8,) * 3) * weight, indirect=field((.2,) * 3) * weight,
                        specular=field((.05,) * 3) * weight,
                        albedo_association=association, direct_association=association,
                        indirect_association=association, specular_association=association)
            r = t.DiffuseTransfer().reconstruct(f, field((.6,) * 3) * weight,
                                               target_association=association)
            np.testing.assert_allclose(r.rgba[..., :3], .26, atol=4e-8)

    def test_combined_residual_reference_is_flagged_as_algebraic(self):
        f = frame()
        combined = field((.17, .15, .13, .4))
        f = replace(f, specular=None, combined=combined)
        r = t.DiffuseTransfer().reconstruct(f, f.albedo)
        np.testing.assert_allclose(r.rgba, combined, atol=3e-8)
        self.assertTrue(r.reference_residual_by_construction)
        self.assertFalse(r.indirect_transport_recomputed)

    def test_combined_residual_does_not_clip_negative_candidate(self):
        f = replace(frame(), specular=None, combined=field((.01, .01, .01, .4)))
        r = t.DiffuseTransfer().reconstruct(f, field((0., 0., 0.)))
        self.assertLess(r.minimum_rgb, 0)
        self.assertTrue(np.all(r.rgba[..., :3] < 0))

    def test_zero_alpha_and_coverage_divide_without_nan(self):
        f = frame(alpha=0, coverage=0)
        r = t.DiffuseTransfer().reconstruct(f, f.albedo)
        np.testing.assert_array_equal(r.rgba, np.zeros_like(r.rgba))

    def test_covered_pixel_with_missing_aov_coverage_refuses(self):
        with self.assertRaisesRegex(ValueError, "no actual AOV coverage"):
            t.DiffuseTransfer().reconstruct(frame(coverage=0), field((0., 0., 0.)))

    def test_combined_alpha_mismatch_refuses(self):
        f = replace(frame(), specular=None, combined=field((.1, .1, .1, .8)))
        with self.assertRaisesRegex(ValueError, "Combined alpha"):
            t.DiffuseTransfer().reconstruct(f, f.albedo)

    def test_actual_specular_pass_lobe_composition(self):
        f = frame()
        r = t.combine_lobe(f.albedo, f.direct, f.indirect, f.alpha, f.coverage)
        np.testing.assert_allclose(r.rgba[..., :3], .12, atol=2e-8)
        self.assertFalse(r.reference_residual_by_construction)

    def test_rows_are_bounded_and_inputs_read_only_unchanged(self):
        f = frame()
        copies = []
        for a in (f.alpha, f.coverage, f.albedo, f.direct, f.indirect, f.specular):
            copies.append(a.copy())
            a.flags.writeable = False
        r = t.DiffuseTransfer(t.TransferBudget(chunk_rows=1)).reconstruct(f, f.albedo)
        self.assertEqual(r.maximum_scratch_pixels, 4)
        for a, original in zip((f.alpha, f.coverage, f.albedo, f.direct, f.indirect, f.specular), copies):
            np.testing.assert_array_equal(a, original)

    def test_input_backing_store_is_charged_not_rgb_view_length(self):
        f = frame()
        huge = np.zeros((2000, 4), dtype=np.float32)
        target = huge[:12, :3].reshape(3, 4, 3)
        with self.assertRaisesRegex(ValueError, "backing stores"):
            t.DiffuseTransfer(t.TransferBudget(maximum_resident_bytes=16000)).reconstruct(f, target)

    def test_large_external_bytes_owner_is_charged(self):
        f = frame()
        owner = bytes(40000)
        target = np.frombuffer(owner, dtype=np.float32, count=36).reshape(3, 4, 3)
        with self.assertRaisesRegex(ValueError, "backing stores"):
            t.DiffuseTransfer(t.TransferBudget(maximum_resident_bytes=16000)).reconstruct(f, target)

    def test_unknown_association_bad_dtype_nonfinite_or_shape_refuses(self):
        f = frame()
        for change in (dict(direct=f.direct.astype(np.float64)),
                       dict(coverage=np.full_like(f.coverage, np.nan)),
                       dict(alpha=np.full_like(f.alpha, 2)),
                       dict(indirect=f.indirect[:1]),
                       dict(specular=f.specular, combined=field((0., 0., 0.)))):
            with self.subTest(change=list(change)), self.assertRaises(ValueError):
                t.DiffuseTransfer().reconstruct(replace(f, **change), f.albedo)
        with self.assertRaises(ValueError):
            t.DiffuseTransfer().reconstruct(f, f.albedo, target_association="guess")

    def test_input_radiance_bounds_and_budgets_refuse(self):
        f = frame()
        for v in (-1, 65, np.inf):
            with self.subTest(value=v), self.assertRaises(ValueError):
                t.DiffuseTransfer().reconstruct(f, field((v, v, v)))
        for budget in (t.TransferBudget(maximum_pixels=1), t.TransferBudget(maximum_resident_bytes=1)):
            with self.assertRaises(ValueError):
                t.DiffuseTransfer(budget).reconstruct(f, f.albedo)
        for budget in (t.TransferBudget(chunk_rows=0), t.TransferBudget(maximum_pixels=True)):
            with self.assertRaises(ValueError):
                t.DiffuseTransfer(budget)


class Sockets(list):
    def __getitem__(self, key):
        return next(v for v in self if v.name == key) if isinstance(key, str) else super().__getitem__(key)

    def get(self, key):
        return next((v for v in self if v.name == key), None)


class Socket:
    def __init__(self, name, value=None):
        self.name = self.identifier = name
        self.default_value, self.links = value, []

    @property
    def is_linked(self):
        return bool(self.links)


class Node:
    def __init__(self, kind, inputs=(), outputs=()):
        self.type, self.inputs, self.outputs = kind, Sockets(inputs), Sockets(outputs)
        self.mute = False
        self.bl_rna = NS(properties=[])

    def as_pointer(self):
        return id(self)


def material():
    values = {"Base Color": (.2, .3, .4, 1.), "Metallic": 0., "Subsurface Weight": 0.,
              "Transmission Weight": 0., "Coat Weight": 0., "Sheen Weight": 0.,
              "Emission Strength": 1., "Emission Color": (0., 0., 0., 1.), "Alpha": 1.,
              "Specular Tint": (1., 1., 1., 1.), "Specular IOR Level": .5,
              "Roughness": .6, "Normal": (0., 0., 0.)}
    bsdf = Node("BSDF_PRINCIPLED", [Socket(k, v) for k, v in values.items()], [Socket("BSDF")])
    output = Node("OUTPUT_MATERIAL", [Socket(n) for n in ("Surface", "Volume", "Displacement")])
    output.is_active_output = True
    output.inputs["Surface"].links = [NS(from_node=bsdf, from_socket=bsdf.outputs[0])]
    return NS(use_nodes=True, node_tree=NS(nodes=[bsdf, output]), surface_render_method="DITHERED",
              use_backface_culling=False), bsdf


class MaterialTests(unittest.TestCase):
    def capture(self, value):
        return t.MaterialSignature.capture(value)

    def test_identical_actual_surface_structure_and_base_only_change(self):
        a, an = material()
        b, bn = material()
        self.assertEqual(t.classify(self.capture(a), self.capture(b)).mode, "identical_material")
        bn.inputs["Base Color"].default_value = (.5, .2, .1, 1.)
        decision = t.classify(self.capture(a), self.capture(b))
        self.assertEqual(decision.mode, "diffuse_transfer_pilot")
        self.assertFalse(decision.lossless_material_change_proven)
        self.assertTrue(decision.native_validation_required)

    def test_roughness_normal_or_black_horse_specular_change_separates(self):
        for socket, value in (("Roughness", .2), ("Normal", (1., 0., 0.)), ("Specular IOR Level", .175)):
            a, _ = material()
            b, n = material()
            n.inputs[socket].default_value = value
            self.assertEqual(t.classify(self.capture(a), self.capture(b)).mode, "separate_context")

    def test_metal_transmission_opacity_subsurface_emission_refuse(self):
        for socket, value in (("Metallic", 1.), ("Alpha", .5), ("Transmission Weight", .2),
                              ("Subsurface Weight", .2), ("Coat Weight", .2),
                              ("Emission Color", (1., 0., 0., 1.))):
            m, n = material()
            n.inputs[socket].default_value = value
            self.assertTrue(self.capture(m).issues, socket)

    def test_cycles_and_material_output_semantics_are_part_of_closure(self):
        for owner in ("cycles", "output"):
            mats = []
            for value in (False, True):
                m, _ = material()
                settings = NS(bl_rna=NS(properties=[NS(identifier="use_bump_map_correction", type="BOOLEAN")]),
                              use_bump_map_correction=value)
                if owner == "cycles":
                    m.cycles = settings
                else:
                    output = m.node_tree.nodes[1]
                    output.bl_rna = settings.bl_rna
                    output.use_bump_map_correction = value
                mats.append(self.capture(m))
            self.assertEqual(t.classify(*mats).mode, "separate_context")

    def test_rgb_constant_output_is_part_of_albedo_fingerprint(self):
        captures = []
        for color in ((.2, .3, .4, 1.), (.4, .2, .3, 1.)):
            m, n = material()
            rgb = Node("RGB", outputs=[Socket("Color", color)])
            n.inputs["Base Color"].links = [NS(from_node=rgb, from_socket=rgb.outputs[0])]
            m.node_tree.nodes.append(rgb)
            captures.append(self.capture(m))
        self.assertNotEqual(captures[0].albedo, captures[1].albedo)
        self.assertEqual(t.classify(*captures).mode, "diffuse_transfer_pilot")

    def test_unknown_group_mixed_surface_volume_and_cycles_refuse(self):
        for kind in ("GROUP", "BSDF_DIFFUSE", "MIX_SHADER"):
            m, n = material()
            unknown = Node(kind, outputs=[Socket("Color")])
            n.inputs["Base Color"].links = [NS(from_node=unknown, from_socket=unknown.outputs[0])]
            self.assertTrue(self.capture(m).issues)
        m, _ = material()
        out = m.node_tree.nodes[1]
        out.inputs["Volume"].links = [object()]
        self.assertTrue(self.capture(m).issues)
        m, n = material()
        n.inputs["Base Color"].links = [NS(from_node=n, from_socket=n.outputs[0])]
        self.assertTrue(self.capture(m).issues)

    def test_real_source_recipe_black_specular_exception_is_recorded(self):
        source = HERE.parents[1] / "art/horse/kenchoo_coats/apply_coat.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        assignments = {node.targets[0].id: ast.literal_eval(node.value)
                       for node in tree.body if isinstance(node, ast.Assign)
                       and isinstance(node.targets[0], ast.Name)
                       and node.targets[0].id in {"BLACK_SPECULAR_GAIN", "BLACK_COAT_GAIN"}}
        self.assertEqual(assignments["BLACK_SPECULAR_GAIN"], .35)
        self.assertEqual(assignments["BLACK_COAT_GAIN"], .15)
        self.assertIn("Black", t.RECIPE_GROUPS["horse_uv_coats"]["excludes"])

    def test_dirty_packed_image_refuses_and_clean_image_content_changes_identity(self):
        signatures = []
        for data in (b"one", b"two"):
            m, n = material()
            tex = Node("TEX_IMAGE", outputs=[Socket("Color")])
            tex.image = NS(source="FILE", is_dirty=False, packed_file=NS(size=len(data), data=data),
                           colorspace_settings=NS(name="sRGB"), alpha_mode="CHANNEL_PACKED", size=(2, 2))
            n.inputs["Base Color"].links = [NS(from_node=tex, from_socket=tex.outputs[0])]
            signatures.append(self.capture(m))
            tex.image.is_dirty = True
            self.assertTrue(self.capture(m).issues)
        self.assertNotEqual(signatures[0].albedo, signatures[1].albedo)


if __name__ == "__main__":
    unittest.main()
