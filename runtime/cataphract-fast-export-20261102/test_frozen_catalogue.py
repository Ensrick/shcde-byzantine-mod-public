"""Plain-data contracts and real catalogue helpers; native RNA remains Root's gate."""
from copy import deepcopy
from dataclasses import FrozenInstanceError
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import frozen_catalogue as subject
import frozen_pose as native
import variant_materials


class ID:
    counter = 100

    def __init__(self, name="id", **values):
        ID.counter += 1
        self.p, self.name = ID.counter, name
        self.__dict__.update(values)

    def as_pointer(self):
        return self.p


def manifest():
    materials = {"mat_A": {}, "mat_B": {}, "mat_C": {}, "unused": {"sentinel": 7}}
    objects = {key: dict(type="MESH", flags=dict(hide_render=True, visible_camera=False),
        slots=[["DATA", "mat_"+key[-1]]]) for key in ("mesh_A", "mesh_B", "mesh_C")}
    return subject.seal(dict(schema=subject.SCHEMA, native=dict(version=[4, 4, 0]), scene_name="Catalogue",
        file=dict(bytes=512, sha256="a"*64), fields=dict(objects=objects, materials=materials,
            images={"shared": dict(bytes=64, sha256="b"*64)}),
        cases={key: [dict(object="mesh_"+key, materials=["mat_"+key], visible_camera=True)]
            for key in ("A", "B", "C")},
        object_aliases={"original_"+key: "mesh_"+key for key in ("A", "B", "C")},
        material_names=sorted(materials), conservative_input_bytes=4096,
        quality_equivalence_verified=False, complete_bank=False, installed=False))


def reseal(value):
    value = deepcopy(value)
    value.pop("catalogue_sha256")
    return subject.seal(value)


class CatalogueTests(unittest.TestCase):
    def test_three_cases_one_shared_witness_and_unused_root(self):
        value = manifest()
        self.assertEqual(subject.validate_manifest(value), value)
        self.assertNotIn("case_fields", value)
        self.assertEqual(len(value["cases"]), 3)
        self.assertIn("unused", value["fields"]["materials"])

    def test_seal_detects_any_changed_case_or_witness(self):
        for field in ("cases", "fields"):
            value = manifest()
            if field == "cases": value[field]["A"][0]["visible_camera"] = False
            else: value[field]["materials"]["unused"]["sentinel"] = 8
            with self.assertRaisesRegex(RuntimeError, "seal differs"):
                subject.validate_manifest(value)

    def test_case_unknown_material_and_slot_count_rejected(self):
        for materials in (["foreign"], [], ["mat_A", "mat_B"]):
            value = manifest(); value["cases"]["A"][0]["materials"] = materials
            with self.assertRaisesRegex(RuntimeError, "material slots"):
                subject.validate_manifest(reseal(value))

    def test_case_repeated_unknown_and_omitted_meshes_rejected(self):
        for edit in ("duplicate", "unknown", "omitted"):
            value = manifest()
            if edit == "duplicate": value["cases"]["A"] *= 2
            elif edit == "unknown": value["cases"]["A"][0]["object"] = "foreign"
            else: del value["cases"]["C"]
            with self.assertRaises(RuntimeError): subject.validate_manifest(reseal(value))

    def test_canonical_prototypes_and_aliases_are_strict(self):
        for edit in ("hide", "camera", "slot", "alias"):
            value = manifest(); ob = value["fields"]["objects"]["mesh_A"]
            if edit == "hide": ob["flags"]["hide_render"] = False
            elif edit == "camera": ob["flags"]["visible_camera"] = True
            elif edit == "slot": ob["slots"][0][0] = "OBJECT"
            else: value["object_aliases"]["original_A"] = "mesh_B"
            with self.assertRaises(RuntimeError): subject.validate_manifest(reseal(value))

    def test_no_spurious_promotion_or_unbounded_file(self):
        for edit in ("promotion", "file", "extra"):
            value = manifest()
            if edit == "promotion": value["quality_equivalence_verified"] = True
            elif edit == "file": value["file"]["bytes"] = native.MAX_INPUT_BYTES+1
            else: value["case_fields"] = {}
            with self.assertRaises(RuntimeError): subject.validate_manifest(reseal(value))

    def test_validate_returns_detached_owned_data(self):
        original = manifest(); result = subject.validate_manifest(original)
        result["cases"]["A"][0]["visible_camera"] = False
        self.assertTrue(original["cases"]["A"][0]["visible_camera"])

    def test_case_bindings_do_not_activate_or_scan_scene(self):
        binding = subject.CatalogBinding("source", object(), (object(),), True)
        loader = subject.CatalogueLoader.__new__(subject.CatalogueLoader)
        loader._bindings = {"A": (binding,), "B": (), "C": ()}
        loader.owner = NS(closed=False)
        for key in ("A", "B", "C", "B", "A"):
            self.assertIs(loader.bindings(key), loader._bindings[key])
        with self.assertRaises(FrozenInstanceError): binding.visible_camera = False
        with self.assertRaisesRegex(RuntimeError, "activation is forbidden"): loader.activate("A")
        loader.owner.closed = True
        with self.assertRaises(RuntimeError): loader.bindings("A")

    def test_170_object_union_does_not_widen_old_native_limits(self):
        scene = NS(camera=ID(), world=ID())
        objects = tuple(ID("source_"+str(i), material_slots=[None]) for i in range(170))
        cases = tuple(native.FrozenCase(str(i), tuple(native.FrozenBinding(ob, (None,))
            for ob in objects[i*34:(i+1)*34])) for i in range(5))
        spec = subject.CatalogueSpec(scene, objects, cases, lights=(ID(),))
        self.assertIs(spec.validate(), spec)
        self.assertEqual(native.MAX_OBJECTS, 128)
        with self.assertRaisesRegex(RuntimeError, "omit|cover"):
            subject.CatalogueSpec(scene, objects, cases[:-1], lights=(ID(),)).validate()

    def test_declared_roots_add_unused_material_without_rescanning_bound_material(self):
        image = ID("shared")
        bound = ID("bound", node_tree=NS(nodes=[NS(image=image)]), cycles=NS())
        extra = ID("extra", node_tree=NS(nodes=[NS(image=image)]), cycles=NS())
        scene = NS(objects=[], world=NS(node_tree=NS(nodes=[])))
        baseline = dict(materials={"bound": {"sentinel": 3}}, images={"shared": {"sha256": "b"*64}})
        with patch.object(native, "scene_fields", return_value=deepcopy(baseline)) as scan, \
                patch.object(native, "image_state") as image_scan, \
                patch.object(native, "_normal", side_effect=lambda v, a: v), \
                patch.object(native, "scalars", return_value={}), \
                patch.object(native, "_custom", return_value={}), \
                patch.object(native, "_tree", return_value={}), \
                patch.object(variant_materials, "material_state", side_effect=lambda m: {"name": m.name}) as recipe:
            value = subject.catalogue_fields(None, None, scene, (bound, extra))
        scan.assert_called_once(); image_scan.assert_not_called()
        self.assertEqual(recipe.call_count, 1)
        self.assertEqual(value["materials"]["bound"], baseline["materials"]["bound"])
        self.assertEqual(value["materials"]["extra"]["original_recipe"], {"name": "extra"})
        self.assertEqual(value["images"], baseline["images"])

    def test_image_used_only_by_unbound_root_is_retained_once(self):
        image = ID("otherwise_unseen")
        bound = ID("bound", node_tree=NS(nodes=[]), cycles=NS())
        extra = ID("extra", node_tree=NS(nodes=[NS(image=image), NS(image=image)]), cycles=NS())
        scene = NS(objects=[], world=NS(node_tree=NS(nodes=[])))
        baseline = dict(materials={"bound": {}}, images={})
        with patch.object(native, "scene_fields", return_value=deepcopy(baseline)), \
                patch.object(native, "image_state", return_value={"sha256": "b"*64}) as image_scan, \
                patch.object(native, "_normal", side_effect=lambda v, a: v), \
                patch.object(native, "scalars", return_value={}), \
                patch.object(native, "_custom", return_value={}), \
                patch.object(native, "_tree", return_value={}), \
                patch.object(variant_materials, "material_state", return_value={}):
            value = subject.catalogue_fields(None, None, scene, (bound, extra))
        image_scan.assert_called_once_with(image)
        self.assertEqual(value["images"], {"otherwise_unseen": {"sha256": "b"*64}})

    def test_native_backend_projection_has_only_one_unchanged_union_state(self):
        value = manifest(); recorded = {}
        def backend(loader, bpy, np, path, expected):
            recorded.update(expected)
        with patch.object(native.FrozenPoseLoader, "__init__", backend):
            subject.CatalogueLoader(None, None, "synthetic.blend", value)
        self.assertEqual(recorded["file"], value["file"])
        self.assertEqual(recorded["material_names"], value["material_names"])
        self.assertEqual(recorded["case_fields"], {subject.CATALOGUE_CASE: value["fields"]})
        self.assertEqual(recorded["fields"], value["fields"])
        self.assertEqual(value, manifest())

    def test_builder_case_hook_performs_no_native_activation(self):
        builder = subject.CatalogueBuilder.__new__(subject.CatalogueBuilder)
        builder.built, builder.cases = True, {"A": [], "B": [], "C": []}
        for key in ("A", "B", "C", "B", "A"):
            self.assertEqual(builder.activate(key), subject.CATALOGUE_CASE)
            self.assertEqual(builder.active_case, subject.CATALOGUE_CASE)
        with self.assertRaises(RuntimeError): builder.activate("foreign")
        self.assertNotIn("GROUP", native.SHADER_NODES)


if __name__ == "__main__": unittest.main()
