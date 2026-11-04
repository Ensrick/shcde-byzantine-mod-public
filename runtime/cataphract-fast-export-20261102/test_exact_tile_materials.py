"""Independent exact-field/ownership controls; no Blender import or art edits."""
from copy import deepcopy
import importlib
import json
from types import SimpleNamespace
import unittest


subject = importlib.import_module("exact_tile_materials")


class Material:
    counter = 100

    def __init__(self, name, pointer=None):
        Material.counter += 1
        self.name = name
        self.pointer = Material.counter if pointer is None else pointer

    def as_pointer(self):
        return self.pointer


def field():
    # Each category is meaningful to native shader or material behavior. Two
    # originals may be aliased only when this entire recorded value is exact.
    return dict(original_recipe=dict(nodes=[dict(name="Paint", inputs=[["Color", [0.2, 0.3, 0.4, 1.0]]])]),
        settings=dict(use_nodes=True, surface_render_method="DITHERED"),
        cycles=dict(emission_sampling="AUTO", use_bump_map_correction=True),
        custom=dict(CAT_Source_Material_Name="author_paint", cycles={}),
        full_tree=dict(graph=dict(nodes=[dict(name="Paint", image="original_texture")],
            links=[["Paint", "Color", "Surface", "Base Color"]]),
            tree_fields=dict(animation_data=None), custom={}))


def fixture(records=None, **options):
    records = records or {"original_a": field(), "original_b": field(),
        "distinct": {**field(), "custom": dict(CAT_Source_Material_Name="other")}}
    materials = {name: Material(name) for name in records}
    return subject.ExactTileMaterials(records, materials, **options), records, materials


class ExactTileMaterialsTests(unittest.TestCase):
    def test_equal_complete_records_share_only_the_derived_representative(self):
        registry, records, materials = fixture()
        before = json.dumps(records, sort_keys=True)
        originals = tuple((name, id(value), value.as_pointer()) for name, value in materials.items())
        first = registry.representative(materials["original_a"])
        self.assertIs(registry.representative(materials["original_b"]), first)
        self.assertIsNot(registry.representative(materials["distinct"]), first)
        self.assertIn(first, (materials["original_a"], materials["original_b"]))
        self.assertEqual(tuple((name, id(value), value.as_pointer()) for name, value in materials.items()), originals)
        self.assertEqual(json.dumps(records, sort_keys=True), before)
        report = registry.report()
        self.assertEqual((report["source_materials"], report["unique_field_records"],
            report["aliased_source_materials"]), (3, 2, 1))
        self.assertIs(report["quality_equivalence_verified"], False)

    def test_dictionary_order_is_irrelevant_but_full_record_fields_are_not(self):
        original = field()
        reordered = json.loads(json.dumps(original, sort_keys=True))
        registry, records, materials = fixture({"a": original, "b": reordered})
        self.assertIs(registry.representative(materials["a"]), registry.representative(materials["b"]))
        for category in original:
            with self.subTest(category=category):
                changed = deepcopy(original)
                changed[category]["exact_extra_field"] = "must_not_be_pruned"
                registry, records, materials = fixture({"a": original, "b": changed})
                self.assertIsNot(registry.representative(materials["a"]), registry.representative(materials["b"]))

    def test_graph_links_image_bindings_and_custom_metadata_are_not_discarded(self):
        edits = (
            lambda record: record["full_tree"]["graph"]["links"][0].__setitem__(1, "Alpha"),
            lambda record: record["full_tree"]["graph"]["nodes"][0].__setitem__("image", "other_original_texture"),
            lambda record: record["custom"].__setitem__("CAT_Source_Material_Name", "same_shader_other_provenance"),
            lambda record: record["original_recipe"]["nodes"][0]["inputs"][0][1].__setitem__(0, 0.20000000000000004),
        )
        for index, edit in enumerate(edits):
            with self.subTest(edit=index):
                original, changed = field(), field()
                edit(changed)
                registry, records, materials = fixture({"a": original, "b": changed})
                self.assertIsNot(registry.representative(materials["a"]), registry.representative(materials["b"]))

    def test_hash_collision_never_authorizes_an_unequal_alias(self):
        registry, records, materials = fixture(digest=lambda raw: "0" * 64)
        self.assertIs(registry.representative(materials["original_a"]),
            registry.representative(materials["original_b"]))
        self.assertIsNot(registry.representative(materials["distinct"]),
            registry.representative(materials["original_a"]))
        self.assertEqual(registry.report()["unique_field_records"], 2)

    def test_numeric_and_boolean_types_and_signed_zero_remain_distinct(self):
        for first, second in ((1, 1.0), (0, False), (0.0, -0.0)):
            with self.subTest(first=repr(first), second=repr(second)):
                a, b = field(), field()
                a["custom"]["strict_value"], b["custom"]["strict_value"] = first, second
                registry, records, materials = fixture({"a": a, "b": b})
                self.assertIsNot(registry.representative(materials["a"]), registry.representative(materials["b"]))

    def test_undeclared_material_and_same_pointer_impostor_are_refused(self):
        registry, records, materials = fixture()
        for foreign in (Material("unknown"), Material("original_a"),
                        Material("original_a", materials["original_a"].as_pointer())):
            with self.subTest(pointer=foreign.as_pointer()), self.assertRaises((RuntimeError, ValueError, TypeError)):
                registry.representative(foreign)

    def test_renaming_or_changing_native_pointer_is_refused(self):
        for mutation in (lambda material: setattr(material, "name", "renamed"),
                         lambda material: setattr(material, "pointer", 999999)):
            with self.subTest(mutation=mutation):
                registry, records, materials = fixture()
                mutation(materials["original_a"])
                with self.assertRaises((RuntimeError, ValueError, TypeError)):
                    registry.representative(materials["original_a"])

    def test_bookend_verification_detects_caller_record_or_identity_mutation(self):
        for mutation in (
            lambda records, materials: records["original_b"]["custom"].__setitem__("added", 1),
            lambda records, materials: records.__delitem__("distinct"),
            lambda records, materials: materials.__setitem__("original_a", Material("original_a")),
            lambda records, materials: materials.__setitem__("extra", Material("extra")),
        ):
            with self.subTest(mutation=mutation):
                registry, records, materials = fixture()
                registry.verify_records(records, materials)
                mutation(records, materials)
                with self.assertRaises((RuntimeError, ValueError, TypeError)):
                    registry.verify_records(records, materials)

    def test_constructor_rejects_incomplete_nonfinite_and_unbounded_input(self):
        for records in ({}, {"a": {"settings": {}}}, {"a": {**field(), "custom": {"bad": float("nan")}}},
                        {"a": {**field(), "custom": {"bad": float("inf")}}},
                        {str(index): field() for index in range(513)}):
            with self.subTest(count=len(records)), self.assertRaises((RuntimeError, ValueError, TypeError)):
                subject.ExactTileMaterials(records, {name: Material(name) for name in records})

    def test_constructor_rejects_aliasing_names_or_invalid_native_identity(self):
        records = {"a": field(), "b": field()}
        repeated = Material("a")
        cases = (
            {"a": Material("a")},
            {"a": Material("a"), "b": Material("not_b")},
            {"a": repeated, "b": repeated},
            {"a": Material("a", 0), "b": Material("b")},
            {"a": Material("a", 72), "b": Material("b", 72)},
        )
        for materials in cases:
            with self.subTest(names=tuple(materials)), self.assertRaises((RuntimeError, ValueError, TypeError)):
                subject.ExactTileMaterials(records, materials)

    def test_pool_default_does_not_require_an_interner_or_new_snapshot_protocol(self):
        from test_catalogue_pool import fixture as pool_fixture
        cap, snapshot, module, material, events = pool_fixture()
        self.assertEqual(cap.exact_tile_material_report(), dict(enabled=False))
        self.assertFalse(hasattr(snapshot, "bundle"))
        cap.tile_material("entry", material)
        self.assertEqual(events, ["owned_material_copy", "authoritative_rewrite"])

    def test_pool_opt_in_dispatches_equal_originals_through_one_authoritative_owned_rewrite(self):
        from test_catalogue_pool import fixture as pool_fixture, ID
        cap, snapshot, module, material, events = pool_fixture()
        material.name = "a"
        alias = ID(name="b")
        records = {"a": field(), "b": field()}
        materials = {"a": material, "b": alias}
        snapshot.bundle = SimpleNamespace(manifest={"fields": {"materials": records}})
        snapshot.loader = SimpleNamespace(materials=materials)
        original_material = snapshot.material
        def material_lookup(value):
            self.assertIn(value, (material, alias))
            return original_material(material) if value is material else alias
        snapshot.material = material_lookup
        cap = type(cap)(snapshot, encoder=lambda *arguments: None,
            stage=lambda *arguments, **options: None, exact_tile_materials=True)
        a = cap.tile_material("a_entry", material)
        b = cap.tile_material("b_entry", alias)
        self.assertIs(a[0], b[0])
        self.assertIs(a[1], b[1])
        self.assertEqual(events, ["owned_material_copy", "authoritative_rewrite"])
        self.assertEqual(snapshot.owned, [("materials", a[0])])
        self.assertIs(materials["a"], material)
        self.assertIs(materials["b"], alias)
        self.assertEqual((material.name, alias.name), ("a", "b"))
        self.assertEqual(cap.exact_tile_material_report()["saved_derivative_copies"], 1)
        self.assertTrue(cap.verify()["complete"])
        records["b"]["custom"]["new_metadata"] = "must_be_detected"
        with self.assertRaisesRegex(RuntimeError, "record changed"):
            cap.verify()

    def test_census_counts_full_record_and_palette_cohorts_without_merging_distinct_context_visibility(self):
        records = {"a": field(), "b": field(), "c": {**field(), "custom": dict(distinct=True)}}
        def binding(material, visible=True):
            return dict(object="source_mesh", materials=[material, None], visible_camera=visible)
        report = subject.census(records, dict(A=[binding("a")], B=[binding("b")],
            C=[binding("c")], hidden=[binding("a", False)]))
        self.assertEqual((report["source_materials"], report["unique_field_records"],
            report["original_palette_cohorts"], report["interned_palette_cohorts"],
            report["unique_resolved_contexts"]), (3, 2, 3, 2, 3))
        self.assertIs(report["native_memory_measured"], False)
        self.assertIs(report["render_speed_measured"], False)


if __name__ == "__main__":
    unittest.main()
