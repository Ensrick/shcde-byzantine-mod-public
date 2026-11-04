"""Frame/source/ownership contract controls; no Blender emulation or launch."""
import ast
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
import tempfile
import subprocess
import zipfile
from unittest.mock import patch

import catalogue_snapshot as subject
import frozen_catalogue as catalogue
import frozen_pose as native

try:
    import numpy as np
except ImportError:
    np = None


def frame_fixture():
    names = ("body", "occluder")
    transform = {key: "XYZ" if key == "rotation_mode" else [0.]*
        (4 if key in ("rotation_quaternion", "rotation_axis_angle", "delta_rotation_quaternion") else 3)
        for key in subject.TRANSFORMS}
    matrix = [[float(i == j) for j in range(4)] for i in range(4)]
    coordinates = [dict(attribute_name="CAT_Native_Coord_987654321", prototype="coord_0")]
    bindings = dict(logical_objects={name: "frozen_"+name for name in names}, coordinates=coordinates,
        native_canvas=[768, 768], pixels_per_metre=114.74)
    records = lambda prefix, dtype: {name: dict(key=prefix+str(i), dtype=dtype,
        shape=[0, 3], bytes=0, sha256=hashlib.sha256(b"").hexdigest()) for i, name in enumerate(names)}
    frame = dict(schema=subject.FRAME_SCHEMA, action="lance_walk", phase=96, source_frame=96,
        source_facing=None, canonical_facing=3, matrices={name: matrix for name in names},
        prototypes={name: deepcopy(transform) for name in names},
        coordinate_matrices={coordinates[0]["attribute_name"]: matrix},
        camera=dict(W=768, H=768, px=384, py=288, ppm=114.74, pivot_check=[384., 288.],
            R=[1., 0., 0.], U=[0., .5, .866], D=[0., .866, -.5], C=[0., -26., 16.],
            right=[1., 0., 0.], up=[0., .5, .866], d=[0., .866, -.5], loc=[0., -26., 16.], ground=[0., 0., -.004]),
        points_file=dict(file="FRAME_POINTS.npz", bytes=100, sha256="b"*64),
        point_arrays=records("p", "<f8"), triangle_arrays=records("t", "<i4"))
    frame["frame_sha256"] = catalogue.digest(frame)
    return frame, bindings


def reseal(value):
    value = deepcopy(value)
    value.pop("frame_sha256")
    value["frame_sha256"] = catalogue.digest(value)
    return value


class FrameContractTests(unittest.TestCase):
    def test_exact_original_frames_accept_empty_numeric_fields_and_detach_records(self):
        frame, bindings = frame_fixture()
        result = subject.validate_frame(frame, bindings)
        self.assertEqual(frame, result)
        result["matrices"]["body"][0][0] = 99.
        self.assertEqual(frame["matrices"]["body"][0][0], 1.)

    def test_changed_precise_frame_data_requires_fresh_seal(self):
        frame, bindings = frame_fixture()
        frame["matrices"]["body"][0][3] = 1e-8
        with self.assertRaisesRegex(RuntimeError, "seal differs"):
            subject.validate_frame(frame, bindings)

    def test_wrong_pose_or_missing_prefacing_authority_refuses_even_resealed(self):
        for field, value in (("phase", 97), ("phase", 96.), ("canonical_facing", 3.),
                ("source_frame", 97), ("source_facing", 3), ("action", "other")):
            frame, bindings = frame_fixture(); frame[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(RuntimeError):
                subject.validate_frame(reseal(frame), bindings)
        for field in ("matrices", "prototypes", "point_arrays", "triangle_arrays"):
            frame, bindings = frame_fixture(); frame[field].pop("occluder")
            with self.subTest(field=field), self.assertRaises(RuntimeError):
                subject.validate_frame(reseal(frame), bindings)

    def test_saved_coordinate_attribute_is_semantics_not_new_object_address(self):
        frame, bindings = frame_fixture()
        row = next(iter(frame["coordinate_matrices"].values()))
        frame["coordinate_matrices"] = {"CAT_Native_Coord_coord_0": row}
        with self.assertRaisesRegex(RuntimeError, "namespace"):
            subject.validate_frame(reseal(frame), bindings)

    def test_array_type_extent_bounds_and_unique_binary_keys_refuse(self):
        for change in ("dtype", "width", "bytes", "repeat", "bound"):
            frame, bindings = frame_fixture()
            row = frame["point_arrays"]["body"]
            if change == "dtype": row["dtype"] = "<f4"
            elif change == "width": row["shape"] = [0, 4]
            elif change == "bytes": row["bytes"] = 1
            elif change == "repeat": frame["point_arrays"]["occluder"]["key"] = row["key"]
            else:
                row["shape"] = [subject.MAX_ARRAY_BYTES//24+1, 3]
                row["bytes"] = row["shape"][0]*24
            with self.subTest(change=change), self.assertRaises(RuntimeError):
                subject.validate_frame(reseal(frame), bindings)

    def test_camera_projection_metadata_is_required_without_reconstruction(self):
        for change in ("missing", "nonfinite", "canvas", "density"):
            frame, bindings = frame_fixture()
            if change == "missing": frame["camera"].pop("C")
            elif change == "nonfinite": frame["camera"]["R"][0] = "nan"
            elif change == "canvas": frame["camera"]["W"] = 384
            else: frame["camera"]["ppm"] = 57.37
            with self.subTest(change=change), self.assertRaises(RuntimeError):
                subject.validate_frame(reseal(frame), bindings)

    @unittest.skipIf(np is None, "Use existing bundled numpy runtime")
    def test_projection_matches_actual_original_method_bit_for_bit(self):
        root = Path(__file__).resolve().parents[2]
        path = root/"art/hoplite/sprites/render_sprites.py"
        camera = next(node for node in ast.parse(path.read_text()).body
            if isinstance(node, ast.ClassDef) and node.name == "Camera")
        method = next(node for node in camera.body if isinstance(node, ast.FunctionDef) and node.name == "to_px")
        namespace = dict(np=np)
        exec(compile(ast.Module(body=[method], type_ignores=[]), str(path), "exec"), namespace)
        frame, _ = frame_fixture()
        record = frame["camera"]
        projection = subject.ProjectionCamera(np, object(), record, vector_factory=tuple)
        points = np.array([[0., 0., 0.], [.0123456789, 17.2, -3.4], [-5e-6, 8.9, 21.]], np.float64)
        actual = projection.to_px(points)
        expected = namespace["to_px"](projection, points)
        self.assertEqual(actual.dtype, np.float64)
        self.assertEqual(actual.tobytes(), expected.tobytes())

    @unittest.skipIf(np is None, "Use existing bundled numpy runtime")
    def test_actual_translation_helper_receives_native_vector_factory_values(self):
        # The controlled factory proves the type boundary only. Actual native
        # mathutils arithmetic/rounding is reserved for Root's Blender API gate.
        class VectorBoundary:
            def __init__(self, values): self.values = tuple(values)
            def __mul__(self, scalar): return type(self)(value*scalar for value in self.values)
            def __sub__(self, other): return type(self)(a-b for a, b in zip(self.values, other.values))
            def __add__(self, other): return type(self)(a+b for a, b in zip(self.values, other.values))
        root = Path(__file__).resolve().parents[2]
        path = root/"runtime/cataphract-fast-export-20261102/view_batch.py"
        function = next(node for node in ast.parse(path.read_text()).body
            if isinstance(node, ast.FunctionDef) and node.name == "tile_translation")
        namespace = {}
        exec(compile(ast.Module(body=[function], type_ignores=[]), str(path), "exec"), namespace)
        frame, _ = frame_fixture()
        camera = subject.ProjectionCamera(np, object(), frame["camera"], vector_factory=VectorBoundary)
        for key in ("right", "up", "d", "loc", "ground"):
            self.assertIsInstance(getattr(camera, key), VectorBoundary)
            self.assertEqual(getattr(camera, key).values, tuple(frame["camera"][key]))
        self.assertIsInstance(namespace["tile_translation"](camera,
            (10, 20, 30, 40), (4, 4), (1024, 800), 100.), VectorBoundary)


class OwnerRetirementTests(unittest.TestCase):
    def test_pose_endpoint_admits_only_registered_derived_mesh_with_exact_users(self):
        class ID:
            def __init__(self, pointer, **fields): self.pointer = pointer; self.__dict__.update(fields)
            def as_pointer(self): return self.pointer
        for fault in (None, "canonical", "foreign_user", "extra", "count", "duplicate"):
            mesh = ID(2, users=1, use_fake_user=False, use_extra_user=False)
            ob = ID(3, data=mesh)
            owner = NS(preflight=lambda: None, owned={"meshes": {2: mesh}})
            snapshot = subject.CatalogueSnapshot.__new__(subject.CatalogueSnapshot)
            snapshot.loaded, snapshot.closed = True, False
            snapshot.loader = NS(owner=owner)
            snapshot.bpy = NS(data=NS(objects=[ob]))
            snapshot.working_ids = {"meshes": {2: mesh}, "objects": {3: ob}}
            mapping = {"body:steel": mesh}
            if fault == "canonical": snapshot.working_ids["meshes"].clear()
            elif fault == "foreign_user": snapshot.working_ids["objects"].clear()
            elif fault == "extra": mesh.use_extra_user = True
            elif fault == "count": mesh.users = 2
            elif fault == "duplicate": mapping["body:gold"] = mesh
            with self.subTest(fault=fault):
                if fault is None: self.assertIs(snapshot.guard_derived_meshes(mapping), True)
                else:
                    with self.assertRaises(RuntimeError): snapshot.guard_derived_meshes(mapping)

    def make_snapshot(self):
        snapshot = subject.CatalogueSnapshot.__new__(subject.CatalogueSnapshot)
        snapshot.bpy = NS(data=object())
        snapshot.working_ids = {kind: {} for kind in native.KINDS}
        owner = NS(before={kind: {} for kind in native.KINDS},
            owned={kind: {} for kind in native.KINDS}, checks=0)
        def preflight(): owner.checks += 1
        owner.preflight = preflight
        snapshot.loader = NS(owner=owner)
        canonical, client = object(), object()
        owner.owned["meshes"] = {1: canonical, 2: client}
        snapshot.working_ids["meshes"] = {2: client}
        now = {kind: dict(rows) for kind, rows in owner.owned.items()}
        now["meshes"].pop(2)
        return snapshot, owner, now

    def test_precise_already_deleted_client_retirement_keeps_canonical_owner(self):
        snapshot, owner, now = self.make_snapshot()
        with patch.object(native, "_main_ids", return_value=now):
            result = snapshot.retire_deleted({"meshes": {2}}, dict(complete=True, remaining_owned_ids=0))
        self.assertTrue(result["complete"])
        self.assertEqual(set(owner.owned["meshes"]), {1})
        self.assertEqual(owner.checks, 1)

    def test_live_unknown_canonical_or_unproven_retirement_is_atomic_refusal(self):
        for failure in ("live", "foreign", "canonical", "incomplete", "remaining"):
            snapshot, owner, now = self.make_snapshot()
            retired, receipt = {"meshes": {2}}, dict(complete=True, remaining_owned_ids=0)
            if failure == "live": now["meshes"][2] = owner.owned["meshes"][2]
            elif failure == "foreign": now["meshes"][99] = object()
            elif failure == "canonical": retired = {"meshes": {1}}
            elif failure == "incomplete": receipt["complete"] = False
            else: receipt["remaining_owned_ids"] = 1
            with self.subTest(failure=failure), patch.object(native, "_main_ids", return_value=now), \
                    self.assertRaises(RuntimeError):
                snapshot.retire_deleted(retired, receipt)
            self.assertEqual(set(owner.owned["meshes"]), {1, 2})
            self.assertEqual(owner.checks, 0)


@unittest.skipIf(np is None, "Use existing bundled numpy runtime")
class BinaryAuthorityTests(unittest.TestCase):
    def test_float64_bits_and_empty_arrays_have_immutable_backing(self):
        source = dict(p0000=np.array([[np.nextafter(1., 2.), -0., 123.]], np.float64),
            t0000=np.empty((0, 3), np.int32))
        records = {key: dict(dtype=value.dtype.str, shape=list(value.shape), bytes=value.nbytes,
            sha256=hashlib.sha256(value).hexdigest()) for key, value in source.items()}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"points.npz"
            np.savez(path, **source)
            result = subject.load_frame_arrays(path, records, np)
        for key, value in result.items():
            self.assertEqual(value.tobytes(), source[key].tobytes())
            self.assertFalse(value.flags.writeable)
            with self.assertRaises(ValueError): value.flags.writeable = True
        self.assertEqual(result["p0000"].view(np.uint64)[0, 1], 1 << 63)

    def test_untrusted_npy_header_is_rejected_before_numpy_allocation(self):
        record = dict(dtype="<f8", shape=[1, 3], bytes=24, sha256="a"*64)
        for dtype, shape, fortran in (("<f8", (2**40, 3), False), ("|O", (1, 3), False),
                ("<f8", (1, 3), True)):
            header = io.BytesIO()
            np.lib.format.write_array_header_1_0(header,
                dict(descr=dtype, fortran_order=fortran, shape=shape))
            with self.subTest(dtype=dtype, shape=shape), tempfile.TemporaryDirectory() as directory:
                path = Path(directory)/"points.npz"
                with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as archive:
                    archive.writestr("p0000.npy", header.getvalue()+b"x"*24)
                with patch.object(np, "load", side_effect=AssertionError("allocation must not run")), \
                        self.assertRaisesRegex(RuntimeError, "header differs"):
                    subject.load_frame_arrays(path, {"p0000": record}, np)

    def test_compressed_or_extra_binary_members_refuse_before_allocation(self):
        array = np.zeros((1, 3), np.float64)
        record = dict(dtype="<f8", shape=[1, 3], bytes=24, sha256=hashlib.sha256(array).hexdigest())
        for fault in ("compressed", "extra"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as directory:
                path = Path(directory)/"points.npz"
                if fault == "compressed": np.savez_compressed(path, p0000=array)
                else: np.savez(path, p0000=array, extra=array)
                with patch.object(np, "load", side_effect=AssertionError("allocation must not run")), \
                        self.assertRaises(RuntimeError):
                    subject.load_frame_arrays(path, {"p0000": record}, np)


class RetainedRecordTests(unittest.TestCase):
    def test_nested_record_or_pin_mutation_refuses_at_use_boundary(self):
        values = ({"nested": {"value": 1}}, {"case": ["A"]}, {"phase": 96},
            {"complete": True}, {"file": {"sha256": "a"*64}})
        for index in range(len(values)):
            records = deepcopy(values)
            bundle = subject.CatalogueBundle(Path("."), *records[:4], {}, {}, records[4],
                tuple(catalogue.digest(value) for value in records))
            self.assertTrue(bundle.verify_records()["complete"])
            records[index]["unexpected"] = True
            with self.subTest(index=index), self.assertRaisesRegex(RuntimeError, "were mutated"):
                bundle.verify_records()


class CompositorCopyTests(unittest.TestCase):
    def actual_native_records(self):
        # Exact pointer/ownership subset of Root's closed native204747 proof.
        # The numeric addresses are diagnostic identity, never renderer data.
        return dict(scene=2560461963400, tree=2560461171720, embedded=True,
            layers=[dict(node=2560461317768, owner=2560461171720,
                reference=2560461963400, python_is_self=True)]), \
            dict(scene=2560460398664, tree=2560461164040, embedded=True,
                layers=[dict(node=2560461317000, owner=2560461164040,
                    reference=2560460398664, python_is_self=True)])

    def test_actual_628_guard_rejects_native_self_remap_correct_contract_accepts_it(self):
        root = Path(__file__).resolve().parents[2]
        path = "runtime/cataphract-fast-export-20261102/catalogue_snapshot.py"
        raw = subprocess.check_output(["git", "-C", str(root), "show",
            "628b519ec9d2c25b634059bca6c8c7abce8e19c4:"+path], text=True)
        old = next(node for node in ast.walk(ast.parse(raw)) if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name) and node.func.id == "need" and len(node.args) == 2
            and isinstance(node.args[1], ast.Constant)
            and node.args[1].value == "Exact canonical compositor Scene reference required")
        source, copied = self.actual_native_records()
        source_identity, copy_identity = object(), object()
        with self.assertRaisesRegex(RuntimeError, "Exact canonical compositor Scene"):
            exec(compile(ast.fix_missing_locations(ast.Module(body=[ast.Expr(value=old)], type_ignores=[])),
                "<actual628-guard>", "exec"),
                dict(need=subject.need, source=source_identity, layers=[NS(scene=copy_identity)]))
        before = deepcopy((source, copied))
        proof = subject.require_compositor_copy(source, copied)
        self.assertEqual(proof["native_reference_setters"], 0)
        self.assertEqual((source, copied), before)

    def test_only_independent_exact_self_references_are_accepted(self):
        for fault in ("canonical_none", "copied_none", "copied_source", "foreign", "shared_tree", "node_owner"):
            source, copied = self.actual_native_records()
            if fault == "canonical_none": source["layers"][0]["reference"] = 0
            elif fault == "copied_none": copied["layers"][0]["reference"] = 0
            elif fault == "copied_source": copied["layers"][0]["reference"] = source["scene"]
            elif fault == "foreign": copied["layers"][0]["reference"] = 123
            elif fault == "shared_tree": copied["tree"] = source["tree"]
            else: copied["layers"][0]["owner"] = source["tree"]
            with self.subTest(fault=fault), self.assertRaises(RuntimeError):
                subject.require_compositor_copy(source, copied)

    def test_native_pointer_identity_is_required_python_wrapper_identity_is_diagnostic(self):
        source, copied = self.actual_native_records()
        source["layers"][0]["python_is_self"] = False
        copied["layers"][0]["python_is_self"] = False
        self.assertTrue(subject.require_compositor_copy(source, copied)["complete"])

    def test_actual_load_writes_source_reference_before_refusing_and_never_copies(self):
        class ID:
            def __init__(self, value, **fields): self.value = value; self.__dict__.update(fields)
            def as_pointer(self): return self.value
        tree = ID(20, is_embedded_data=True)
        node = ID(30, type="R_LAYERS", id_data=tree, scene=None)
        tree.nodes = [node]
        source = ID(10, node_tree=tree, copy=lambda: self.fail("Invalid source must refuse before native copy"))
        snapshot = subject.CatalogueSnapshot.__new__(subject.CatalogueSnapshot)
        snapshot.loaded = snapshot.closed = False
        snapshot.load_stage, snapshot.load_stages = "initialized", []
        snapshot.bpy = NS()
        snapshot.bundle = NS(verify_records=lambda: None)
        snapshot.loader = NS(load=lambda: source, verify=lambda: dict(complete=True))
        with tempfile.TemporaryDirectory() as directory, patch.dict("sys.modules", {"mathutils": NS(Matrix=object)}):
            snapshot.scratch = Path(directory)
            with self.assertRaisesRegex(RuntimeError, "self-reference"):
                snapshot.load()
            record = json.loads((snapshot.scratch/"COMPOSITOR_REFERENCE_SOURCE.json").read_text())
            self.assertEqual(record["layers"][0]["reference"], 0)
            self.assertFalse((snapshot.scratch/"COMPOSITOR_REFERENCE_COPY.json").exists())


class WholeLoadBoundaryTests(unittest.TestCase):
    def test_actual_6a7_file_slot_name_assumption_red_input_socket_schema_green(self):
        root = Path(__file__).resolve().parents[2]
        path = "runtime/cataphract-fast-export-20261102/catalogue_snapshot.py"
        raw = subprocess.check_output(["git", "-C", str(root), "show",
            "6a7cdc1c173a0f92fb454ef6bb44feb2890b47e6:"+path], text=True)
        assignment = next(node for node in ast.walk(ast.parse(raw)) if isinstance(node, ast.Assign)
            and len(node.targets) == 1 and isinstance(node.targets[0], ast.Tuple)
            and len(node.targets[0].elts) == 1 and isinstance(node.targets[0].elts[0], ast.Attribute)
            and node.targets[0].elts[0].attr == "out")
        def output(names):
            return NS(type="OUTPUT_FILE", inputs=[NS(name=name) for name in names],
                file_slots=[NS(path=name) for name in names])
        rgba, fields = output(["rgba"]), output(["z", "zaid", "team", "weight"])
        with self.assertRaisesRegex(AttributeError, "name"):
            exec(compile(ast.Module(body=[assignment], type_ignores=[]), "<actual6a7-output-guard>", "exec"),
                dict(self=NS(), outputs=[rgba, fields]))
        self.assertEqual(subject.native_output_nodes(NS(node_tree=NS(nodes=[rgba, fields]))), (rgba, fields))

    def test_unknown_duplicate_or_incomplete_output_sockets_refuse(self):
        for names in (["zaid", "team", "weight"], ["z", "zaid", "team", "foreign"], ["rgba"]):
            nodes = [NS(type="OUTPUT_FILE", inputs=[NS(name="rgba")]),
                NS(type="OUTPUT_FILE", inputs=[NS(name=name) for name in names])]
            with self.subTest(names=names), self.assertRaises(RuntimeError):
                subject.native_output_nodes(NS(node_tree=NS(nodes=nodes)))

    def test_tiny_verified_bundle_route_is_explicit_and_uses_same_initializer(self):
        tiny = object.__new__(subject.VerifiedAPIBundle)
        calls = []
        def initialize(instance, *arguments, **options): calls.append((instance, arguments, options))
        with patch.object(subject.VerifiedAPIBundle, "verify_fixture", return_value=True), \
                patch.object(subject.CatalogueSnapshot, "_initialize", initialize), \
                patch.object(subject.CatalogueBundle, "read", side_effect=AssertionError("No full reader bypass by flag")):
            value = subject.CatalogueSnapshot.from_verified_api_bundle("bpy", "numpy", tiny, "scratch")
        self.assertIs(type(value), subject.CatalogueSnapshot)
        self.assertEqual(calls[0][1], ("bpy", "numpy", tiny, "scratch"))
        self.assertEqual(calls[0][2], dict(working_threads=1, thread_role=None))
        with self.assertRaisesRegex(RuntimeError, "Explicit verified"):
            subject.CatalogueSnapshot.from_verified_api_bundle(None, None, NS(verify_fixture=lambda: True), ".")

    def test_full_frame_defaults_still_refuse_synthetic_phase(self):
        frame, bindings = frame_fixture()
        frame.update(action="synthetic-fixture", phase=0, source_frame=0)
        with self.assertRaisesRegex(RuntimeError, "single-pose"):
            subject.validate_frame(reseal(frame), bindings)
        self.assertEqual(subject.validate_frame(reseal(frame), bindings,
            expected_action="synthetic-fixture", expected_phase=0)["phase"], 0)


if __name__ == "__main__": unittest.main()
