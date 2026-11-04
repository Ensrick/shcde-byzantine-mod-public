"""Plain-data contracts and real catalogue helpers; native RNA remains Root's gate."""
from copy import deepcopy
from dataclasses import FrozenInstanceError
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import frozen_catalogue as subject
import frozen_pose as native
import variant_materials

MIB = 2**20
GIB = 2**30


def scene_budget(*, limit=2*GIB, peak=200*MIB):
    return subject.SceneMemoryBudget.from_sample(expected_job_limit_bytes=limit,
        sample=dict(job_limit_bytes=limit, job_peak_commit_bytes=peak))


def resource_manifest():
    value = manifest()
    value.pop("catalogue_sha256")
    for row in value["fields"]["objects"].values():
        # Twelve descriptor records represent144MiB logical geometry. No large
        # arrays are allocated: this tests the dimensional admission contract.
        row["mesh"] = {"fixture_numeric_fields": [dict(count=2**20, width=3, dtype="float32")
            for _ in range(4)]}
    estimate = subject.resource_estimate(value["fields"], len(value["material_names"]),
        len(value["fields"]["objects"]))
    value.pop("conservative_input_bytes")
    value.update(schema=subject.RESOURCE_SCHEMA,
        resources=dict(estimate=estimate, admission=scene_budget().admit(estimate["scene_bytes_estimate"]),
            native_file_limit_bytes=native.MAX_INPUT_BYTES))
    return subject.seal(value)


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


class SceneMemoryBudgetTests(unittest.TestCase):
    def writer(self, write):
        value = resource_manifest()
        builder = subject.CatalogueBuilder.__new__(subject.CatalogueBuilder)
        sources = tuple(ID("original_"+key) for key in "ABC")
        builder.built = True
        builder.scene = ID("Catalogue", objects=tuple(ID("mesh_"+key) for key in "ABC"))
        builder.materials = {i: ID(name) for i, name in enumerate(value["material_names"])}
        builder.objects = {source.as_pointer(): obj for source, obj in zip(sources, builder.scene.objects)}
        builder.spec = NS(objects=sources)
        builder.owner = NS(preflight=lambda: None)
        builder.cases = value["cases"]
        builder.native = value["native"]
        builder.bpy = NS(data=NS(libraries=NS(write=write)))
        builder.np = None
        return builder, value["fields"]

    def test_conservative_scene_estimate_is_not_a_serialized_file_size(self):
        admission = scene_budget().admit(600*MIB)
        self.assertEqual(admission, dict(expected_job_limit_bytes=2*GIB, actual_job_limit_bytes=2*GIB,
            baseline_job_peak_commit_bytes=200*MIB, scene_bytes_estimate=600*MIB,
            projected_job_peak_commit_bytes=800*MIB))
        value = resource_manifest()
        self.assertGreater(value["resources"]["estimate"]["scene_bytes_estimate"], native.MAX_INPUT_BYTES)
        self.assertNotIn("conservative_input_bytes", value)
        self.assertEqual(subject.validate_manifest(value), value)
        self.assertEqual(value["file"]["bytes"], 512)

    def test_v1_estimate_limit_remains_512_mib(self):
        value = manifest()
        value["conservative_input_bytes"] = native.MAX_INPUT_BYTES+1
        with self.assertRaises(RuntimeError):
            subject.validate_manifest(reseal(value))
        self.assertEqual(subject.validate_manifest(manifest())["schema"], subject.SCHEMA)

    def test_actual_serialized_file_limit_is_independent_for_both_schemas(self):
        for value in (manifest(), resource_manifest()):
            value["file"]["bytes"] = native.MAX_INPUT_BYTES+1
            with self.assertRaises(RuntimeError):
                subject.validate_manifest(reseal(value))

    def test_actual_job_limit_must_match_the_start_limit(self):
        for actual in (GIB, 3*GIB, True, -1, 0, 2.*GIB):
            with self.subTest(actual=actual), self.assertRaises(RuntimeError):
                subject.SceneMemoryBudget.from_sample(expected_job_limit_bytes=2*GIB,
                    sample=dict(job_limit_bytes=actual, job_peak_commit_bytes=200*MIB))

    def test_invalid_or_absent_native_resource_samples_are_refused(self):
        for sample in ({}, {"job_limit_bytes": 2*GIB},
                {"job_limit_bytes": 2*GIB, "job_peak_commit_bytes": None},
                *[dict(job_limit_bytes=2*GIB, job_peak_commit_bytes=v)
                    for v in (False, True, -1, 0, 2*GIB+1, 200.*MIB)]):
            with self.subTest(sample=sample), self.assertRaises(RuntimeError):
                subject.SceneMemoryBudget.from_sample(expected_job_limit_bytes=2*GIB, sample=sample)
        for expected in (True, False, -1, 0, 2.*GIB):
            with self.subTest(expected=expected), self.assertRaises(RuntimeError):
                subject.SceneMemoryBudget.from_sample(expected_job_limit_bytes=expected,
                    sample=dict(job_limit_bytes=2*GIB, job_peak_commit_bytes=200*MIB))

    def test_over_budget_and_invalid_scene_estimates_are_refused(self):
        budget = scene_budget()
        for estimate in (False, True, -1, 0, 600.*MIB, 2*GIB-200*MIB+1):
            with self.subTest(estimate=estimate), self.assertRaises(RuntimeError):
                budget.admit(estimate)
        # Equality is valid: the exact hard Job cap remains the independent
        # allocator bound, with unchanged host reserves owned by the launcher.
        self.assertEqual(budget.admit(2*GIB-200*MIB)["projected_job_peak_commit_bytes"], 2*GIB)

    def test_resealed_underreporting_does_not_bypass_computed_scene_resources(self):
        for edit in ("estimate", "admission", "conservative", "file_limit", "job_limit", "extra"):
            value = resource_manifest()
            if edit == "estimate":
                value["resources"]["estimate"]["scene_bytes_estimate"] -= 1
            elif edit == "admission":
                value["resources"]["admission"]["scene_bytes_estimate"] -= 1
                value["resources"]["admission"]["projected_job_peak_commit_bytes"] -= 1
            elif edit == "conservative":
                value["conservative_input_bytes"] = value["resources"]["estimate"]["scene_bytes_estimate"]
            elif edit == "file_limit":
                value["resources"]["native_file_limit_bytes"] *= 2
            elif edit == "job_limit":
                value["resources"]["admission"]["actual_job_limit_bytes"] += 1
            else:
                value["resources"]["foreign"] = 1
            with self.subTest(edit=edit), self.assertRaises(RuntimeError):
                subject.validate_manifest(reseal(value))

    def test_resource_estimate_rejects_invalid_dimensions(self):
        fields = manifest()["fields"]
        for materials, objects in ((True, 3), (-1, 3), (0, 3), (4, True), (4, 0), (4, -1)):
            with self.subTest(materials=materials, objects=objects), self.assertRaises(RuntimeError):
                subject.resource_estimate(fields, materials, objects)

    def test_estimate_receipt_is_flushed_before_atomic_publication(self):
        import frozen_catalogue_probe as probe
        estimate = dict(scene_bytes_estimate=600*MIB, geometry_bytes=144*MIB)
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)/"SCENE_RESOURCE_ESTIMATE.json"
            replace = Path.replace
            observations = []
            with patch.object(probe.os, "fsync", wraps=probe.os.fsync) as sync:
                def published(source, destination):
                    observations.append(sync.call_count)
                    return replace(source, destination)
                with patch.object(Path, "replace", published):
                    probe.publish(target, estimate)
            self.assertEqual(observations, [1])
            self.assertEqual(__import__("json").loads(target.read_text()), estimate)
            self.assertFalse(target.with_suffix(target.suffix+".pending").exists())

    def test_actual_writer_preserves_v1_refusal_and_v2_admission(self):
        writes = []
        def write(path, roots, **flags):
            writes.append((path, flags))
            Path(path).write_bytes(b"synthetic native boundary")
        builder, fields = self.writer(write)
        with tempfile.TemporaryDirectory() as folder, patch.object(native, "WORK_ROOT", Path(folder)), \
                patch.object(subject, "catalogue_fields", return_value=fields):
            old = Path(folder)/"old.blend"
            with self.assertRaisesRegex(RuntimeError, "512MiB"):
                builder.write(old)
            self.assertFalse(old.exists())
            self.assertEqual(writes, [])
            candidate = Path(folder)/"v2.blend"
            receipts = []
            result = builder.write(candidate, memory_budget=scene_budget(), estimate_callback=receipts.append)
            self.assertEqual(result["schema"], subject.RESOURCE_SCHEMA)
            self.assertEqual(len(writes), 1)
            self.assertEqual(len(receipts), 1)
            self.assertEqual(receipts[0], result["resources"])
            self.assertGreater(receipts[0]["estimate"]["scene_bytes_estimate"], native.MAX_INPUT_BYTES)
            self.assertEqual(writes[0][1], dict(fake_user=False, compress=True, path_remap="NONE"))

    def test_over_budget_estimate_is_durable_before_actual_writer_refuses(self):
        import frozen_catalogue_probe as probe
        writes = []
        builder, fields = self.writer(lambda *a, **k: writes.append(a))
        with tempfile.TemporaryDirectory() as folder, patch.object(native, "WORK_ROOT", Path(folder)), \
                patch.object(subject, "catalogue_fields", return_value=fields):
            target = Path(folder)/"refused.blend"
            report = Path(folder)/"SCENE_RESOURCE_ESTIMATE.json"
            def observer(value):
                probe.publish(report, value)
                # The callback receives detached data. Mutating the observer's
                # copy must neither under-report nor bypass the real admission.
                value["estimate"]["scene_bytes_estimate"] = 1
                value["admission"]["scene_bytes_estimate"] = 1
                value["admission"]["projected_job_peak_commit_bytes"] = 1
            with self.assertRaisesRegex(RuntimeError, "whole-Job headroom"):
                builder.write(target, memory_budget=scene_budget(peak=3*GIB//2), estimate_callback=observer)
            self.assertEqual(writes, [])
            self.assertFalse(target.exists())
            receipt = __import__("json").loads(report.read_text())
            self.assertEqual(receipt["estimate"], subject.resource_estimate(fields, 4, 3))
            self.assertGreater(receipt["admission"]["projected_job_peak_commit_bytes"],
                receipt["admission"]["actual_job_limit_bytes"])
            self.assertNotIn("admitted", receipt["admission"])

    def test_actual_serialized_output_guard_still_runs_after_scene_admission(self):
        writes = []
        def write(path, roots, **flags):
            writes.append(path)
            Path(path).write_bytes(b"x"*129)
        builder, fields = self.writer(write)
        with tempfile.TemporaryDirectory() as folder, patch.object(native, "WORK_ROOT", Path(folder)), \
                patch.object(native, "MAX_INPUT_BYTES", 128), \
                patch.object(subject, "catalogue_fields", return_value=fields):
            receipts = []
            with self.assertRaisesRegex(RuntimeError, "output absent or exceeds512MiB"):
                builder.write(Path(folder)/"oversized.blend", memory_budget=scene_budget(),
                    estimate_callback=receipts.append)
            self.assertEqual(len(writes), 1)
            self.assertEqual(receipts[0]["native_file_limit_bytes"], 128)
            self.assertLess(receipts[0]["admission"]["projected_job_peak_commit_bytes"], 2*GIB)
        self.assertEqual(native.MAX_INPUT_BYTES, 512*MIB)

    def test_duplicate_receipt_and_image_signatures_are_diagnostic_not_deduplicated(self):
        fields = manifest()["fields"]
        record = dict(count=4, width=2, dtype="float32", sha256="c"*64)
        fields["objects"]["mesh_A"]["mesh"] = dict(uv=deepcopy(record),
            attributes={"UVMap": dict(vector=deepcopy(record))})
        fields["images"] = {key: dict(bytes=64, sha256="d"*64) for key in ("image_A", "image_B")}
        estimate = subject.resource_estimate(fields, 4, 3)
        self.assertEqual(estimate["components"]["geometry_numeric_field_bytes"], 64)
        self.assertEqual(estimate["components"]["geometry_allocation_bytes"], 256)
        self.assertEqual(estimate["components"]["packed_image_payload_bytes"], 128)
        duplicate = estimate["duplicate_field_diagnostics"]
        self.assertEqual(duplicate["groups"], 1)
        self.assertEqual(duplicate["repeated_witness_bytes"], 32)
        self.assertFalse(duplicate["estimate_deduplication_performed"])
        images = estimate["packed_image_diagnostics"]
        self.assertEqual(images["unique_payload_signatures"], 1)
        self.assertEqual(images["unique_signature_bytes"], 64)
        self.assertEqual(images["duplicate_payload_groups"],
            [dict(bytes=64, sha256="d"*64, images=["image_A", "image_B"])])
        self.assertFalse(images["native_id_deduplication_performed"])

    def test_resource_receipt_numeric_types_cannot_be_resealed_as_float_or_bool(self):
        for edit in ("multiplier_float", "image_count_bool", "admission_scene_float"):
            value = resource_manifest()
            if edit == "multiplier_float":
                value["resources"]["estimate"]["components"]["geometry_allocation_multiplier"] = 4.
            elif edit == "image_count_bool":
                value["resources"]["estimate"]["packed_image_count"] = True
            else:
                admission = value["resources"]["admission"]
                admission["scene_bytes_estimate"] = float(admission["scene_bytes_estimate"])
            with self.subTest(edit=edit), self.assertRaises(RuntimeError):
                subject.validate_manifest(reseal(value))


if __name__ == "__main__": unittest.main()
