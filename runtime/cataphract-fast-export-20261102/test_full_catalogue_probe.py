"""Full capture adapter and source-close lease controls; no Blender emulation."""
from types import SimpleNamespace as NS
import ast
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

try:
    import numpy as np
except ImportError:
    np = None  # Array controls run with the existing NumPy-equipped runtime.

import full_catalogue_probe as subject
import frozen_pose as native


class ID:
    sequence = 100

    def __init__(self, name="id", **values):
        ID.sequence += 1
        self.p, self.name = ID.sequence, name
        self.__dict__.update(values)

    def as_pointer(self):
        return self.p


def capture():
    clones = {"logical_"+str(i): ID("Snapshot_"+str(i), material_slots=[None]) for i in range(170)}
    material = ID("OriginalPBR")
    render = ID("RenderCopy")
    keys = tuple("case_"+str(i) for i in range(74))
    names = list(clones)
    roles = ["core"]*8 + ["horse"]*6 + ["shield"]*60
    cases = {}
    for i, (key, role) in enumerate(zip(keys, roles)):
        members = {names[(i*3+j) % 162] for j in range(3)}
        cases[key] = dict(role=role, objects=members, groups={name: role for name in members},
            slots={name: (material,) for name in members})
    all_cases = dict(cases)
    shadow_keys = ("shadow_lamellar_almond_kite", "shadow_lamellar_long_kite",
        "shadow_scale_almond_kite", "shadow_scale_long_kite")
    for i, key in enumerate(shadow_keys):
        primary = {names[(i*34+j) % 162] for j in range(34)}
        extra = {names[162+i*2], names[163+i*2]}
        members = primary | extra
        all_cases[key] = dict(role="core", objects=members,
            groups={name: "shield" if name in extra else "core" for name in members},
            slots={name: (material,) for name in members})
    cap = NS(full_source=True, phase=96, clones=clones, sources=dict(clones), base_cases=cases, cases=all_cases,
        s=NS(camera=ID(), world=ID()), coordinates={}, source_lights=(ID(), ID()),
        materials={material.as_pointer(): render}, masks={}, material=lambda m: render)
    return cap, keys


class Source:
    def __init__(self): self.calls = 0

    def close(self):
        self.calls += 1
        return {"complete": True}


class Borrower:
    def __init__(self): self.fail = False; self.owner = NS(closed=False)

    def close(self):
        if self.fail: raise RuntimeError("foreign owner retained")
        self.owner.closed = True
        return dict(complete=True, remaining_owned_ids=0)


class FullCatalogueTests(unittest.TestCase):
    def test_start_budget_keeps_actual_existing_cap_and_rejects_invalid_limits(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"START.json"
            path.write_text(json.dumps(dict(jobCommitLimitBytes=subject.MAX_CATALOGUE_JOB_BYTES)), encoding="utf-8")
            self.assertEqual(subject.start_budget(path), 7*2**29)
            for limit in (True, 0, -1, 3.5*2**30, subject.MAX_CATALOGUE_JOB_BYTES+1, None):
                path.write_text(json.dumps(dict(jobCommitLimitBytes=limit)), encoding="utf-8")
                with self.assertRaisesRegex(RuntimeError, "existing3.5GiB"):
                    subject.start_budget(path)
            path.write_bytes(b" "*65537)
            with self.assertRaisesRegex(RuntimeError, "Bounded"):
                subject.start_budget(path)

    def test_full_export_records_budget_before_constructing_native_borrower(self):
        # Execute the maintained run method up to a deliberately failing
        # builder constructor; no fake native geometry or fidelity claim.
        from unittest.mock import patch
        import frozen_catalogue as api
        events = []
        cap, cases = capture()
        cap.snapshot = lambda frame: events.append("snapshot")
        cap.restore_single = lambda: events.append("restore_single")
        cap.facing = lambda facing: events.append("facing_"+str(facing))
        prior_close = lambda: dict(complete=True)
        cap.close = prior_close
        cap.verify = lambda: dict(original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged=True)
        class Stage:
            def __call__(self, key): pass
            def sample(self):
                events.append("precopy_sample")
                return dict(job_limit_bytes=2*2**30, job_peak_commit_bytes=200*2**20)
        def refuse_builder(*arguments):
            events.append("native_copy_constructor")
            raise RuntimeError("bounded constructor stop")
        def frame_reference(cap, array_module, out, **metadata):
            events.append("frame_reference")
            self.assertEqual(metadata, dict(action="lance_walk", phase=96, source_frame=96, canonical_facing=3))
            return dict(file="FRAME_REFERENCE.json", bytes=1, sha256="a"*64, frame_sha256="b"*64)
        with tempfile.TemporaryDirectory() as directory, patch.dict("sys.modules", {"bpy": NS()}), \
                patch.object(api, "CatalogueBuilder", refuse_builder), \
                patch.object(subject, "write_frame_reference", side_effect=frame_reference):
            experiment = subject.CatalogueExperiment(cap, directory, cases, {96: 96}, None, None, None,
                Stage(), mode="pbr2x", expected_job_limit_bytes=2*2**30)
            result = experiment.run()
        self.assertEqual(events, ["snapshot", "restore_single", "frame_reference", "facing_3",
            "precopy_sample", "native_copy_constructor"])
        self.assertFalse(result["complete"])
        self.assertIn("bounded constructor stop", result["errors"][0])
        self.assertIs(cap.close, prior_close)
        self.assertEqual(result["cleanup_errors"], [])

    def test_actual_shape_maps_170_sources_74_colors_four_shadow_definitions(self):
        cap, keys = capture()
        before = [(key, set(case["objects"]), dict(case["slots"])) for key, case in cap.base_cases.items()]
        spec = subject.spec_from_capture(cap, keys)
        self.assertEqual((len(spec.objects), len(spec.cases)), (170, 78))
        self.assertEqual(tuple(case.key for case in spec.cases[:74]), keys)
        self.assertEqual({row.source.name for case in spec.cases for row in case.bindings},
            {ob.name for ob in cap.clones.values()})
        self.assertTrue(all(row.visible_camera for case in spec.cases for row in case.bindings))
        self.assertEqual(before, [(key, set(case["objects"]), dict(case["slots"])) for key, case in cap.base_cases.items()])
        self.assertEqual(native.MAX_OBJECTS, 128)

    def test_old_74_union_guard_fails_actual_shape_new_78_contract_preserves_all(self):
        root = Path(__file__).resolve().parents[2]
        path = "runtime/cataphract-fast-export-20261102/full_catalogue_probe.py"
        old = subprocess.check_output(["git", "-C", str(root), "show",
            "93247e5a8bf5e580a833f8fbabd80e7aa4ecd3b5:"+path], text=True)
        function = next(n for n in ast.parse(old).body if isinstance(n, ast.FunctionDef)
            and n.name == "spec_from_capture")
        namespace = dict(Counter=subject.Counter, need=subject.need)
        exec(compile(ast.Module(body=[function], type_ignores=[]), "<actual932-adapter>", "exec"), namespace)
        cap, keys = capture()
        with self.assertRaisesRegex(RuntimeError, "Color catalogue omits"):
            namespace["spec_from_capture"](cap, keys)
        spec = subject.spec_from_capture(cap, keys)
        self.assertEqual(len(spec.cases), 78)
        self.assertEqual({row.source.as_pointer() for case in spec.cases for row in case.bindings},
            {ob.as_pointer() for ob in cap.clones.values()})

    def test_actual_census_records_eight_shadow_only_parts_before_any_copy(self):
        cap, keys = capture()
        data = subject.capture_census(cap, keys)
        self.assertEqual((len(data["source_objects"]), len(data["color_union"])), (170, 162))
        self.assertEqual(len(data["color_omitted_sources"]), 8)
        self.assertEqual(len(data["noncolor_case_keys"]), 4)
        self.assertEqual(data["omitted_by_every_source_case"], [])
        self.assertTrue(all(len(row["cases"]) == 1 and row["cases"][0]["component_role"] == "shield"
            for row in data["color_omitted_sources"]))

    def test_original_shadow_tables_select_whole_assembly_even_other_roles(self):
        cap, keys = capture(); spec = subject.spec_from_capture(cap, keys)
        self.assertTrue(all(row.visible_camera for case in spec.cases[74:] for row in case.bindings))
        self.assertTrue(any(cap.cases[case.key]["groups"][name] == "shield"
            for case in spec.cases[74:] for name in cap.cases[case.key]["objects"]))

    def test_unknown_missing_or_additional_auxiliary_definitions_refuse(self):
        for edit in ("missing", "unknown", "extra"):
            cap, keys = capture()
            key = next(k for k in cap.cases if k.startswith("shadow_"))
            if edit == "missing": del cap.cases[key]
            elif edit == "unknown": cap.cases["shadow_unknown"] = cap.cases.pop(key)
            else: cap.cases["unexpected_auxiliary"] = cap.cases[key]
            with self.assertRaisesRegex(RuntimeError, "original shadow"):
                subject.spec_from_capture(cap, keys)

    def test_inventory_and_source_coverage_refuse_wrong_scope(self):
        for edit in ("phase", "case_count", "roles", "source", "coverage"):
            cap, keys = capture()
            if edit == "phase": cap.phase = None
            elif edit == "case_count": keys = keys[:-1]
            elif edit == "roles": cap.base_cases[keys[0]]["role"] = "horse"
            elif edit == "source": cap.sources.pop(next(iter(cap.sources)))
            else:
                omitted = "logical_169"
                for case in cap.cases.values(): case["objects"].discard(omitted)
            with self.assertRaises(RuntimeError): subject.spec_from_capture(cap, keys)

    def test_materials_must_be_authoritative_pbr_copies_never_masks(self):
        for edit in ("none", "unregistered", "mask", "slots", "group"):
            cap, keys = capture()
            case = cap.base_cases[keys[0]]; name = next(iter(case["objects"]))
            if edit == "none": cap.material = lambda m: None
            elif edit == "unregistered": cap.material = lambda m: ID("Foreign")
            elif edit == "mask": cap.masks[1] = next(iter(cap.materials.values()))
            elif edit == "slots": case["slots"][name] = ()
            else: case["groups"][name] = "unknown"
            with self.assertRaises(RuntimeError): subject.spec_from_capture(cap, keys)

    def test_secondary_role_is_preserved_as_camera_invisible(self):
        cap, keys = capture(); case = cap.base_cases[keys[0]]
        name = next(iter(case["objects"])); case["groups"][name] = "horse"
        spec = subject.spec_from_capture(cap, keys)
        row = next(row for row in spec.cases[0].bindings if row.source is cap.clones[name])
        self.assertFalse(row.visible_camera)

    def test_coordinate_attribute_strings_are_preserved_not_rederived_from_gpu_pointer(self):
        original, copy, frozen = ID("OriginalFrame"), ID("CaptureCopy"), ID("FrozenFrame")
        key = 123456789
        name = "CAT_Native_Coord_"+str(key)
        cap = NS(coordinates={key: (original, copy)}, materials={1: NS(node_tree=NS(nodes=[
            NS(type="ATTRIBUTE", attribute_name=name)]))})
        builder = NS(coordinates={copy.as_pointer(): frozen})
        rows = subject.coordinate_bindings(cap, builder)
        self.assertEqual(rows[0]["attribute_name"], name)
        self.assertEqual(rows[0]["prototype"], "FrozenFrame")
        self.assertNotIn(str(frozen.as_pointer()), rows[0]["attribute_name"])
        cap.materials[1].node_tree.nodes[0].attribute_name = "CAT_Native_Coord_foreign"
        with self.assertRaisesRegex(RuntimeError, "undeclared coordinate"):
            subject.coordinate_bindings(cap, builder)

    def test_live_borrower_blocks_source_close_and_restore(self):
        source, borrower = Source(), Borrower()
        lease = subject.CaptureCloseLease(source); lease.attach(borrower)
        with self.assertRaisesRegex(RuntimeError, "deferred"): source.close()
        with self.assertRaisesRegex(RuntimeError, "unresolved"): lease.restore()
        self.assertEqual(source.calls, 0)
        lease.release()
        self.assertNotIn("close", vars(source))
        source.close(); self.assertEqual(source.calls, 1)

    def test_failed_borrower_close_keeps_gate_until_actual_success(self):
        source, borrower = Source(), Borrower(); borrower.fail = True
        lease = subject.CaptureCloseLease(source); lease.attach(borrower)
        with self.assertRaisesRegex(RuntimeError, "foreign owner"): lease.release()
        with self.assertRaisesRegex(RuntimeError, "deferred"): source.close()
        self.assertEqual(source.calls, 0)
        borrower.fail = False; lease.release()
        source.close(); self.assertEqual(source.calls, 1)

    def test_previous_instance_close_is_restored_exactly(self):
        source = Source(); prior = lambda: {"sentinel": 7}; source.close = prior
        lease = subject.CaptureCloseLease(source); lease.attach(Borrower()); lease.release()
        self.assertIs(source.close, prior)
        self.assertEqual(source.close(), {"sentinel": 7})

    def test_unclosed_owner_or_replaced_gate_refuses(self):
        source = Source(); lease = subject.CaptureCloseLease(source)
        liar = NS(owner=NS(closed=False), close=lambda: {"complete": True})
        lease.attach(liar)
        with self.assertRaisesRegex(RuntimeError, "did not close"): lease.release()
        with self.assertRaisesRegex(RuntimeError, "deferred"): source.close()
        source = Source(); lease = subject.CaptureCloseLease(source)
        source.close = lambda: None
        with self.assertRaisesRegex(RuntimeError, "replaced"): lease.restore()


@unittest.skipIf(np is None, "Use the existing NumPy-equipped runtime for exact binary frame controls")
class FrameReferenceTests(unittest.TestCase):
    def frame(self):
        names = ("logical_A", "logical_B")
        identity = np.eye(4, dtype=np.float32)
        identity[0, 3] = np.nextafter(np.float32(.25), np.float32(1.))
        prototypes = {}
        for name in names:
            row = {key: (0., 0., 0.) for key in subject.FRAME_TRANSFORMS}
            row.update(rotation_mode="XYZ", rotation_quaternion=(1., 0., 0., 0.),
                rotation_axis_angle=(0., 0., 0., 1.), delta_rotation_quaternion=(1., 0., 0., 0.),
                scale=(1., 1., 1.), delta_scale=(1., 1., 1.))
            prototypes[name] = row
        camera = NS(W=768, H=768, px=384, py=128, ppm=96., pivot_check=[384.00000001, 128.00000001],
            R=np.array([1., 0., 0.]), U=np.array([0., .5, .8660254037844386]),
            D=np.array([0., .8660254037844386, -.5]),
            C=np.array([np.nextafter(1., 2.), 2., 3.]), right=(1., 0., 0.),
            up=(0., .5, .8660254037844386), d=(0., .8660254037844386, -.5),
            loc=(1., 2., 3.), ground=(0., 0., 0.))
        return NS(clones={name: object() for name in names}, phase=96, face=None,
            matrices={name: identity.copy() for name in names}, _prototypes=prototypes,
            points={names[0]: np.array([[np.nextafter(1., 2.), 0., 0.], [0., 1., 0.], [0., 0., 1.]], dtype="<f8"),
                names[1]: np.empty((0, 3), dtype="<f8")},
            triangles={names[0]: np.array([[0, 1, 2]], dtype="<i4"), names[1]: np.empty((0, 3), dtype="<i4")},
            coordinate_matrices={123456789: identity.copy()}, coordinates={123456789: (object(), object())},
            cam=camera)

    def paths(self, folder):
        here = Path(folder)/"runtime/fast"
        out = Path(folder)/"_work/cataphract-fast-export-20261102/numeric"
        out.mkdir(parents=True)
        return here, out

    def write(self, cap, out):
        return subject.write_frame_reference(cap, np, out, action="lance_walk", phase=96,
            source_frame=96, canonical_facing=3)

    def test_exact_binary_points_triangles_and_original_python_frames(self):
        cap = self.frame()
        original = {name: value.tobytes() for name, value in cap.points.items()}
        scalar = subject.frame_scalar_fields(cap)
        with tempfile.TemporaryDirectory() as folder:
            here, out = self.paths(folder)
            with patch.object(subject, "HERE", here):
                pin = self.write(cap, out)
            doc = json.loads((out/"FRAME_REFERENCE.json").read_text())
            self.assertEqual(pin["file"], "FRAME_REFERENCE.json")
            self.assertEqual(pin["sha256"], subject._frame_file_pin(out/pin["file"])["sha256"])
            unsealed = dict(doc); recorded = unsealed.pop("frame_sha256")
            self.assertEqual(subject.digest(unsealed), recorded)
            self.assertEqual(recorded, pin["frame_sha256"])
            self.assertEqual(doc["schema"], subject.FRAME_SCHEMA)
            self.assertEqual(set(doc), {"schema", "action", "phase", "source_frame", "source_facing", "canonical_facing",
                "matrices", "prototypes", "coordinate_matrices", "camera", "points_file", "point_arrays",
                "triangle_arrays", "frame_sha256"})
            self.assertIsNone(doc["source_facing"])
            self.assertEqual(doc["canonical_facing"], 3)
            self.assertEqual({key: doc[key] for key in scalar}, scalar)
            self.assertEqual(list(doc["coordinate_matrices"]), ["CAT_Native_Coord_123456789"])
            self.assertEqual(doc["camera"]["C"][0], np.nextafter(1., 2.))
            self.assertNotEqual(doc["camera"]["C"][0], float(np.float32(doc["camera"]["C"][0])))
            self.assertEqual(subject._frame_file_pin(out/"FRAME_POINTS.npz"), doc["points_file"])
            with np.load(out/"FRAME_POINTS.npz", allow_pickle=False) as arrays:
                self.assertEqual(set(arrays.files), {"p0000", "t0000", "p0001", "t0001"})
                for source, records in ((cap.points, doc["point_arrays"]), (cap.triangles, doc["triangle_arrays"])):
                    for name, row in records.items():
                        actual = arrays[row["key"]]
                        self.assertEqual(actual.tobytes(), source[name].tobytes())
                        self.assertEqual(row["dtype"], source[name].dtype.str)
                        self.assertEqual(row["sha256"], __import__("hashlib").sha256(actual.tobytes()).hexdigest())
                        self.assertEqual(set(row), {"key", "dtype", "shape", "bytes", "sha256"})
            self.assertEqual(sorted(p.name for p in out.iterdir()), ["FRAME_POINTS.npz", "FRAME_REFERENCE.json"])
        self.assertEqual(subject.frame_scalar_fields(cap), scalar)
        self.assertEqual({name: value.tobytes() for name, value in cap.points.items()}, original)
        self.assertTrue(all(value.flags.writeable for value in cap.points.values()))

    def test_capture_refuses_facing_or_incomplete_original_authority_before_io(self):
        for edit in ("facing", "matrix", "prototype", "coordinate", "camera"):
            cap = self.frame()
            if edit == "facing": cap.face = 3
            elif edit == "matrix": del cap.matrices["logical_A"]
            elif edit == "prototype": del cap._prototypes["logical_A"]["delta_scale"]
            elif edit == "coordinate": cap.coordinates = {}
            else: cap.cam.W = True
            with self.subTest(edit=edit), tempfile.TemporaryDirectory() as folder:
                here, out = self.paths(folder)
                with patch.object(subject, "HERE", here), self.assertRaises(RuntimeError):
                    self.write(cap, out)
                self.assertEqual(list(out.iterdir()), [])

    def test_exact_array_types_shapes_and_topology_are_not_recomputed(self):
        for edit in ("float32", "int64", "shape", "nonfinite", "index"):
            cap = self.frame()
            if edit == "float32": cap.points["logical_A"] = cap.points["logical_A"].astype(np.float32)
            elif edit == "int64": cap.triangles["logical_A"] = cap.triangles["logical_A"].astype(np.int64)
            elif edit == "shape": cap.points["logical_A"] = cap.points["logical_A"][:, :2]
            elif edit == "nonfinite": cap.points["logical_A"][0, 0] = np.nan
            else: cap.triangles["logical_A"][0, 2] = 3
            with self.subTest(edit=edit), tempfile.TemporaryDirectory() as folder:
                here, out = self.paths(folder)
                with patch.object(subject, "HERE", here), self.assertRaises(RuntimeError):
                    self.write(cap, out)
                self.assertEqual(list(out.iterdir()), [])

    def test_source_attribute_strings_cannot_collide_after_serialization(self):
        cap = self.frame()
        matrix = cap.coordinate_matrices[123456789]
        cap.coordinates = {1: (object(), object()), "1": (object(), object())}
        cap.coordinate_matrices = {1: matrix, "1": matrix}
        with self.assertRaisesRegex(RuntimeError, "unique coordinate"):
            subject.frame_scalar_fields(cap)

    def test_array_and_total_allocation_guards_stop_before_file_creation(self):
        for bound, limit in (("MAX_FRAME_ARRAY_BYTES", 1), ("MAX_FRAME_BYTES", 100)):
            cap = self.frame()
            with self.subTest(bound=bound), tempfile.TemporaryDirectory() as folder:
                here, out = self.paths(folder)
                with patch.object(subject, "HERE", here), patch.object(subject, bound, limit), self.assertRaises(RuntimeError):
                    self.write(cap, out)
                self.assertEqual(list(out.iterdir()), [])

    def test_existing_frame_evidence_is_not_overwritten(self):
        cap = self.frame()
        with tempfile.TemporaryDirectory() as folder:
            here, out = self.paths(folder)
            with patch.object(subject, "HERE", here):
                self.write(cap, out)
                before = {p.name: p.read_bytes() for p in out.iterdir()}
                with self.assertRaisesRegex(RuntimeError, "Preserve existing"):
                    self.write(cap, out)
            self.assertEqual({p.name: p.read_bytes() for p in out.iterdir()}, before)

    def test_corrupt_reload_does_not_publish_a_frame_authority(self):
        cap = self.frame()
        original_load = np.load
        class CorruptArchive:
            def __init__(self, *args, **options):
                self.archive = original_load(*args, **options)
                self.files = self.archive.files
            def __enter__(self): return self
            def __exit__(self, *args): self.archive.close()
            def __getitem__(self, key):
                value = self.archive[key]
                if key == "p0000": value = value.copy(); value[0, 0] += 1.
                return value
        with tempfile.TemporaryDirectory() as folder:
            here, out = self.paths(folder)
            with patch.object(subject, "HERE", here), patch.object(np, "load", CorruptArchive), \
                    self.assertRaisesRegex(RuntimeError, "exact typed/hash readback"):
                self.write(cap, out)
            self.assertFalse((out/"FRAME_REFERENCE.json").exists())
            self.assertFalse((out/"FRAME_POINTS.npz").exists())
            self.assertTrue((out/"FRAME_POINTS.npz.pending").exists())


if __name__ == "__main__": unittest.main()
