"""Direct frozen catalogue input and owned working scene, without an actor rig.

The canonical native union stays at its recorded CPU policy. A separate Scene
and Object carriers borrow immutable Mesh/material/image roots under the SAME
strict native owner; the working render policy is explicit and independently
checked. No native import or asset load occurs at module import.
"""
from dataclasses import dataclass, field
import json
import os
import time
from pathlib import Path
import zipfile
from types import MappingProxyType

import frozen_catalogue as catalogue
import frozen_pose as native

FRAME_SCHEMA = "cat-capture-frame-reference/1"
MAX_FRAME_BYTES = 128*2**20
MAX_ARRAY_BYTES = 96*2**20
MAX_FRAME_JSON = 4*2**20
PREFIX = "CAT_Native_Coord_"
TRANSFORMS = ("rotation_mode", "location", "rotation_euler", "rotation_quaternion",
    "rotation_axis_angle", "scale", "delta_location", "delta_rotation_euler",
    "delta_rotation_quaternion", "delta_scale")


def need(value, message):
    native.require(value, message)


def pin(path):
    return dict(bytes=path.stat().st_size, sha256=native._file_sha(path))


def read_json(path, limit):
    need(path.is_file() and 0 < path.stat().st_size <= limit, "Bounded required catalogue sidecar absent")
    return json.loads(path.read_text(encoding="utf-8"))


def sealed(value, field):
    need(type(value) is dict and field in value, "Required sidecar seal absent")
    value = json.loads(native.canonical(value))
    recorded = value.pop(field)
    need(type(recorded) is str and catalogue.digest(value) == recorded, "Catalogue sidecar seal differs")
    value[field] = recorded
    return value


def finite_vector(value, length):
    import math
    return type(value) is list and len(value) == length and all(
        type(item) in (int, float) and math.isfinite(item) for item in value)


def compositor_reference(scene):
    """Read native reference identity before any self-reference guard."""
    tree = scene.node_tree
    return dict(scene=native.pointer(scene), tree=native.pointer(tree) if tree is not None else 0,
        embedded=bool(tree.is_embedded_data) if tree is not None else False,
        layers=[dict(node=native.pointer(node), owner=native.pointer(node.id_data),
            reference=native.pointer(node.scene) if node.scene is not None else 0,
            python_is_self=node.scene is scene) for node in tree.nodes if node.type == "R_LAYERS"]
            if tree is not None else [])


def require_compositor_self_reference(record):
    need(record["scene"] > 0 and record["tree"] > 0 and record["embedded"] is True
        and len(record["layers"]) == 1 and record["layers"][0]["owner"] == record["tree"]
        and record["layers"][0]["reference"] == record["scene"],
        "Exact owned compositor self-reference required")


def require_compositor_copy(source, copied):
    """Pinned native Scene.copy remaps its self-reference; do not set it again."""
    require_compositor_self_reference(source)
    require_compositor_self_reference(copied)
    need(source["scene"] != copied["scene"] and source["tree"] != copied["tree"]
        and source["layers"][0]["node"] != copied["layers"][0]["node"],
        "Scene.copy must own its independent compositor and self-reference")
    return dict(complete=True, canonical_reference="source_self", copied_reference="copy_self",
        native_reference_setters=0)


def native_output_nodes(scene):
    """File slots expose paths; actual input sockets carry their names."""
    outputs = [node for node in scene.node_tree.nodes if node.type == "OUTPUT_FILE"]
    names = [tuple(socket.name for socket in node.inputs) for node in outputs]
    need(len(outputs) == 2 and names.count(("rgba",)) == 1
        and names.count(("z", "zaid", "team", "weight")) == 1,
        "Exact original output input-socket schema required")
    return outputs[names.index(("rgba",))], outputs[names.index(("z", "zaid", "team", "weight"))]


def validate_frame(frame, bindings, *, expected_action="lance_walk", expected_phase=96):
    frame = sealed(frame, "frame_sha256")
    required = {"schema", "action", "phase", "source_frame", "source_facing", "canonical_facing",
        "matrices", "prototypes", "coordinate_matrices", "camera", "points_file", "point_arrays",
        "triangle_arrays", "frame_sha256"}
    names = set(bindings["logical_objects"])
    need(set(frame) == required and frame["schema"] == FRAME_SCHEMA
        and frame["action"] == expected_action and type(frame["phase"]) is int
        and type(frame["source_frame"]) is int and frame["phase"] == frame["source_frame"] == expected_phase
        and frame["source_facing"] is None and type(frame["canonical_facing"]) is int
        and frame["canonical_facing"] == 3,
        "Exact single-pose pre-facing authority required")
    need(all(type(frame[key]) is dict and set(frame[key]) == names
        for key in ("matrices", "prototypes", "point_arrays", "triangle_arrays")),
        "Pre-facing authority omits logical source fields")
    coordinates = {row["attribute_name"] for row in bindings["coordinates"]}
    need(set(frame["coordinate_matrices"]) == coordinates, "Pre-facing coordinate namespace differs")
    for matrix in (*frame["matrices"].values(), *frame["coordinate_matrices"].values()):
        need(type(matrix) is list and len(matrix) == 4 and all(finite_vector(row, 4) for row in matrix),
            "Exact finite native pre-facing matrix required")
    for row in frame["prototypes"].values():
        need(type(row) is dict and set(row) == set(TRANSFORMS)
            and type(row["rotation_mode"]) is str and all(finite_vector(row[key],
                4 if key in ("rotation_quaternion", "rotation_axis_angle", "delta_rotation_quaternion") else 3)
                for key in TRANSFORMS if key != "rotation_mode"), "Exact pre-facing transform fields required")
    camera = frame["camera"]
    need(type(camera) is dict and all(key in camera for key in
        ("W", "H", "px", "py", "ppm", "pivot_check", "R", "U", "D", "C", "right", "up", "d", "loc", "ground"))
        and type(camera["W"]) is int and type(camera["H"]) is int
        and camera["W"] == bindings["native_canvas"][0] and camera["H"] == bindings["native_canvas"][1]
        and camera["ppm"] == bindings["pixels_per_metre"] and finite_vector(camera["pivot_check"], 2)
        and finite_vector([camera[key] for key in ("px", "py", "ppm")], 3) and camera["ppm"] > 0
        and all(finite_vector(camera[key], 3) for key in ("R", "U", "D", "C", "right", "up", "d", "loc", "ground")),
        "Exact retained Python camera projection required")
    total, keys = 0, set()
    for field, dtype, width in (("point_arrays", "<f8", 8), ("triangle_arrays", "<i4", 4)):
        for row in frame[field].values():
            need(type(row) is dict and set(row) == {"key", "dtype", "shape", "bytes", "sha256"}
                and type(row["key"]) is str and row["key"] not in keys and row["dtype"] == dtype
                and type(row["shape"]) is list and len(row["shape"]) == 2
                and type(row["shape"][0]) is int and row["shape"][0] >= 0 and row["shape"][1] == 3
                and type(row["bytes"]) is int and row["bytes"] == row["shape"][0]*3*width
                and type(row["sha256"]) is str and len(row["sha256"]) == 64,
                "Bounded exact typed pre-facing numeric array required")
            keys.add(row["key"]); total += row["bytes"]
    need(total <= MAX_ARRAY_BYTES, "Pre-facing retained arrays exceed96MiB")
    return frame


def load_frame_arrays(path, records, np):
    """Check bounded NPY headers before allocation; return immutable buffers."""
    need(0 < len(records) <= 512 and sum(row["bytes"] for row in records.values()) <= MAX_ARRAY_BYTES,
        "Bounded explicit binary frame records required")
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        need(len(members) == len(records) and {row.filename for row in members} == {key+".npy" for key in records}
            and sum(row.file_size for row in members) <= MAX_FRAME_BYTES,
            "Bounded exact pre-facing binary members required")
        for member in members:
            row = records[member.filename[:-4]]
            need(member.compress_type == zipfile.ZIP_STORED, "Original frame binary must stay uncompressed")
            with archive.open(member) as stream:
                version = np.lib.format.read_magic(stream)
                need(version in ((1, 0), (2, 0)), "Supported bounded numeric NPY header required")
                reader = np.lib.format.read_array_header_1_0 if version == (1, 0) else np.lib.format.read_array_header_2_0
                shape, fortran, dtype = reader(stream, max_header_size=4096)
                need(list(shape) == row["shape"] and dtype.str == row["dtype"] and not fortran
                    and not dtype.hasobject and member.file_size == stream.tell()+row["bytes"],
                    "Pre-facing NPY header differs from its bounded typed recipe")
    arrays = {}
    import hashlib
    with np.load(path, allow_pickle=False) as data:
        need(set(data.files) == set(records), "Pre-facing numeric keys differ")
        for key, row in records.items():
            array = data[key]
            need(array.dtype.str == row["dtype"] and list(array.shape) == row["shape"]
                and array.nbytes == row["bytes"] and array.flags.c_contiguous
                and hashlib.sha256(array).hexdigest() == row["sha256"]
                and np.isfinite(array).all(), "Exact pre-facing binary field differs")
            arrays[key] = np.frombuffer(array.tobytes(order="C"), dtype=array.dtype).reshape(array.shape)
    return arrays


@dataclass(frozen=True)
class CatalogueBundle:
    directory: Path
    manifest: dict
    bindings: dict
    frame: dict
    result: dict
    points: dict
    triangles: dict
    input_pins: dict
    _record_seals: tuple = field(repr=False)

    @classmethod
    def read(cls, directory, np):
        directory = Path(directory).resolve()
        need(directory.is_relative_to(native.WORK_ROOT.resolve()), "Protected owned-work catalogue input required")
        manifest = catalogue.validate_manifest(read_json(directory/"CATALOGUE_INPUT.json", native.MAX_NUMERIC_BYTES))
        bindings = sealed(read_json(directory/"CAPTURE_BINDINGS.json", 2*2**20), "sha256")
        exported = read_json(directory/"FULL_CATALOGUE_EXPORT.json", 2*2**20)
        result = read_json(directory/"MANIFEST.json", 2*2**20)
        need(type(result) is dict and type(exported) is dict
            and all(result.get(key) == value for key, value in exported.items())
            and result.get("complete") is True and result.get("pool_cleanup", {}).get("complete") is True
            and result["pool_cleanup"].get("remaining_owned_ids") == 0
            and result.get("source_guard", {}).get(
                "original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged") is True
            and result["source_guard"].get("maximum_snapshot_error_m") == 0,
            "Closed complete producer source/ownership bookends required")
        need(manifest["schema"] == catalogue.RESOURCE_SCHEMA
            and manifest["fields"]["policy"]["render"]["threads"] == 1
            and bindings["schema"] == "cat-capture-catalogue-bindings/1"
            and bindings["catalogue_sha256"] == manifest["catalogue_sha256"]
            and result["complete"] is True and not result["errors"] and not result["cleanup_errors"]
            and result["render_attempts"] == 0 and result["catalogue_sha256"] == manifest["catalogue_sha256"],
            "Complete sealed CPU1 no-render producer input required")
        logical = bindings["logical_objects"]
        colors, shadows = bindings["color_case_order"], bindings["shadow_metadata_case_order"]
        need(type(logical) is dict and len(logical) == 170 and len(set(logical.values())) == 170
            and set(logical.values()) == set(manifest["object_aliases"].values())
            and len(colors) == len(set(colors)) == 74 and len(shadows) == len(set(shadows)) == 4
            and set(colors).isdisjoint(shadows) and set(colors) | set(shadows) == set(manifest["cases"]),
            "Exact170-source/74-color/four-shadow catalogue required")
        coords = bindings["coordinates"]
        need(len(coords) == 22 and len({row["attribute_name"] for row in coords}) == 22
            and all(type(row["attribute_name"]) is str and row["attribute_name"].startswith(PREFIX)
                and row["attribute_name"] != PREFIX and row["prototype"] in manifest["fields"]["objects"]
                for row in coords), "Exact retained shader coordinate strings required")
        ref = bindings.get("frame_reference")
        need(type(ref) is dict and set(ref) == {"file", "bytes", "sha256", "frame_sha256"}
            and ref["file"] == "FRAME_REFERENCE.json" and ref == result.get("frame_reference"),
            "Required sealed pre-facing reference was not produced")
        frame_path = directory/ref["file"]
        need(pin(frame_path) == {key: ref[key] for key in ("bytes", "sha256")}, "Pre-facing reference file pin differs")
        frame = validate_frame(read_json(frame_path, MAX_FRAME_JSON), bindings)
        need(frame["frame_sha256"] == ref["frame_sha256"]
            and all(frame[key] == result[key] for key in ("action", "phase", "source_frame", "canonical_facing")),
            "Producer pose identity differs from pre-facing authority")
        array_pin = frame["points_file"]
        need(type(array_pin) is dict and set(array_pin) == {"file", "bytes", "sha256"}
            and array_pin["file"] == "FRAME_POINTS.npz" and type(array_pin["bytes"]) is int
            and 0 < array_pin["bytes"] <= MAX_FRAME_BYTES,
            "Bounded pre-facing binary file required")
        array_path = directory/array_pin["file"]
        need(pin(array_path) == {key: array_pin[key] for key in ("bytes", "sha256")}, "Pre-facing binary pin differs")
        records = {row["key"]: row for group in (frame["point_arrays"], frame["triangle_arrays"]) for row in group.values()}
        arrays = load_frame_arrays(array_path, records, np)
        blend = directory/"FROZEN_FULL_CATALOGUE.blend"
        need(pin(blend) == manifest["file"], "Canonical native archive pin differs")
        paths = ("CATALOGUE_INPUT.json", "CAPTURE_BINDINGS.json", "FULL_CATALOGUE_EXPORT.json", "MANIFEST.json",
            "FRAME_REFERENCE.json", "FRAME_POINTS.npz", "FROZEN_FULL_CATALOGUE.blend")
        need(array_path.stat().st_size+frame_path.stat().st_size <= MAX_FRAME_BYTES,
            "Combined pre-facing authority exceeds128MiB")
        pins = {name: pin(directory/name) for name in paths}
        records = (manifest, bindings, frame, result, pins)
        return cls(directory, manifest, bindings, frame, result,
            MappingProxyType({name: arrays[row["key"]] for name, row in frame["point_arrays"].items()}),
            MappingProxyType({name: arrays[row["key"]] for name, row in frame["triangle_arrays"].items()}),
            pins, tuple(catalogue.digest(value) for value in records))

    def verify_records(self):
        need(tuple(catalogue.digest(value) for value in
            (self.manifest, self.bindings, self.frame, self.result, self.input_pins)) == self._record_seals,
            "Validated compact input records were mutated")
        return dict(complete=True, immutable_arrays=True, retained_record_seals_exact=True)

    def verify_files(self):
        self.verify_records()
        need(all(pin(self.directory/name) == expected for name, expected in self.input_pins.items()),
            "Protected compact catalogue inputs changed")
        return dict(complete=True, input_files=len(self.input_pins), input_pins=self.input_pins)


class VerifiedAPIBundle(CatalogueBundle):
    """Explicit asset-free fixture boundary; never a full170/74 input reader."""
    @classmethod
    def from_fixture(cls, directory, manifest, bindings, frame, points, triangles):
        import hashlib
        import numpy as np
        directory = Path(directory).resolve()
        manifest = catalogue.validate_manifest(manifest)
        bindings = sealed(bindings, "sha256")
        frame = validate_frame(frame, bindings, expected_action="synthetic-fixture", expected_phase=0)
        need(sum(value.nbytes for values in (points, triangles) for value in values.values()) <= 2**20,
            "Tiny API fixture numeric authority exceeds1MiB")
        for values, rows in ((points, frame["point_arrays"]), (triangles, frame["triangle_arrays"])):
            need(set(values) == set(rows) and all(type(array) is np.ndarray
                and array.dtype.str == rows[key]["dtype"] and list(array.shape) == rows[key]["shape"]
                and array.nbytes == rows[key]["bytes"] and array.flags.c_contiguous
                and hashlib.sha256(array).hexdigest() == rows[key]["sha256"]
                for key, array in values.items()), "Exact typed original API fixture arrays required")
        rows = {row["key"]: row for group in (frame["point_arrays"], frame["triangle_arrays"]) for row in group.values()}
        arrays = load_frame_arrays(directory/"FRAME_POINTS.npz", rows, np)
        immutable = lambda records: MappingProxyType({key: arrays[row["key"]] for key, row in records.items()})
        result = dict(schema="cat-verified-snapshot-api-input/1", api_fixture_only=True,
            source_actor_constructed=False, catalogue_sha256=manifest["catalogue_sha256"])
        paths = ("CATALOGUE_INPUT.json", "CAPTURE_BINDINGS.json", "FRAME_REFERENCE.json",
            "FRAME_POINTS.npz", "FROZEN_FULL_CATALOGUE.blend")
        pins = {name: pin(directory/name) for name in paths}
        records = (manifest, bindings, frame, result, pins)
        value = cls(directory, manifest, bindings, frame, result, immutable(frame["point_arrays"]), immutable(frame["triangle_arrays"]),
            pins, tuple(catalogue.digest(record) for record in records))
        value.verify_fixture()
        return value

    def verify_fixture(self):
        import hashlib
        import numpy as np
        self.verify_records()
        need(self.directory.is_relative_to(native.WORK_ROOT.resolve())
            and self.result["schema"] == "cat-verified-snapshot-api-input/1"
            and self.result["api_fixture_only"] is True
            and self.bindings["schema"] == "cat-capture-catalogue-bindings-api/1"
            and self.bindings["catalogue_sha256"] == self.manifest["catalogue_sha256"]
            and self.manifest["fields"]["policy"]["render"]["threads"] == 1
            and len(self.manifest["object_aliases"]) == 3 and set(self.manifest["cases"]) == set("ABC")
            and len(self.manifest["material_names"]) == 4 and len(self.manifest["fields"]["images"]) == 1
            and len(self.bindings["logical_objects"]) == 3
            and set(self.bindings["logical_objects"].values()) == set(self.manifest["object_aliases"].values())
            and self.bindings["color_case_order"] == list("ABC") and len(self.bindings["coordinates"]) == 1,
            "Exact explicitly labelled three-object native API fixture required")
        validate_frame(self.frame, self.bindings, expected_action="synthetic-fixture", expected_phase=0)
        for values, rows in ((self.points, self.frame["point_arrays"]), (self.triangles, self.frame["triangle_arrays"])):
            need(set(values) == set(rows) and all(array.dtype.str == rows[key]["dtype"]
                and list(array.shape) == rows[key]["shape"] and array.nbytes == rows[key]["bytes"]
                and not array.flags.writeable and np.isfinite(array).all()
                and hashlib.sha256(array).hexdigest() == rows[key]["sha256"]
                for key, array in values.items()), "Exact immutable API frame numeric authority required")
        self.verify_files()
        need(self.input_pins["FROZEN_FULL_CATALOGUE.blend"] == self.manifest["file"],
            "Native API fixture archive pin differs")
        need(self.input_pins["FRAME_POINTS.npz"] == {key: self.frame["points_file"][key] for key in ("bytes", "sha256")}
            and read_json(self.directory/"CATALOGUE_INPUT.json", native.MAX_NUMERIC_BYTES) == self.manifest
            and read_json(self.directory/"CAPTURE_BINDINGS.json", MAX_FRAME_JSON) == self.bindings
            and read_json(self.directory/"FRAME_REFERENCE.json", MAX_FRAME_JSON) == self.frame,
            "API fixture physical sidecars differ from validated records")
        return True


@dataclass(frozen=True)
class CaseBinding:
    logical_name: str
    prototype: object
    materials: tuple
    camera_visible: bool


class ProjectionCamera:
    """The original Camera.to_px calculation with retained Python vectors."""
    def __init__(self, np, camera, record, *, vector_factory=None):
        if vector_factory is None:
            from mathutils import Vector
            vector_factory = Vector
        self.np, self.cam = np, camera
        for key, value in record.items():
            if key in ("R", "U", "D", "C"): value = np.array(value)
            elif key in ("right", "up", "d", "loc", "ground"): value = vector_factory(value)
            setattr(self, key, value)

    def to_px(self, points):
        relative = points-self.C
        x = self.W/2+(relative@self.R)*self.ppm
        y = self.H-(self.H/2+(relative@self.U)*self.ppm)
        return self.np.stack([x, y], axis=1)


class CatalogueSnapshot:
    """One loaded pose with distinct immutable and mutable native roots."""
    full_source = True
    mask_mode = "native"

    def __init__(self, bpy, np, input_directory, scratch, *, working_threads=1, thread_role=None):
        self._check_scratch(scratch)
        bundle = CatalogueBundle.read(input_directory, np)
        self._initialize(bpy, np, bundle, scratch, working_threads=working_threads, thread_role=thread_role)

    @staticmethod
    def _check_scratch(scratch):
        scratch = Path(scratch).resolve()
        need(scratch.is_relative_to(native.WORK_ROOT.resolve()) and scratch.is_dir()
            and not any(scratch.glob("current_*.exr")), "Fresh owned compact GPU scratch required")
        return scratch

    @classmethod
    def from_verified_api_bundle(cls, bpy, np, bundle, scratch):
        need(cls is CatalogueSnapshot and type(bundle) is VerifiedAPIBundle and bundle.verify_fixture() is True,
            "Explicit verified native API bundle required; full input guards are unchanged")
        value = cls.__new__(cls)
        value._initialize(bpy, np, bundle, scratch, working_threads=1, thread_role=None)
        return value

    def _initialize(self, bpy, np, bundle, scratch, *, working_threads, thread_role):
        self.bpy, self.np = bpy, np
        need(type(working_threads) is int and working_threads in (1, 2), "Explicit compact working thread policy required")
        self.working_threads = working_threads
        self.thread_role = thread_role
        self.scratch = self._check_scratch(scratch)
        self.bundle = bundle
        options = {} if thread_role is None else dict(thread_role=thread_role)
        self.loader = catalogue.CatalogueLoader(bpy, np,
            self.bundle.directory/"FROZEN_FULL_CATALOGUE.blend", self.bundle.manifest, **options)
        self.loaded = self.closed = False
        self.load_stage, self.load_stages = "initialized", []
        self.s = None
        self.working_ids = {kind: {} for kind in native.KINDS}

    def own(self, kind, value):
        need(not self.closed, "Closed compact snapshot cannot own IDs")
        result = self.loader.owner.add(kind, value)
        self.working_ids[kind][native.pointer(value)] = value
        return result

    def retire_deleted(self, removed, receipt):
        """Retire only explicit already-deleted client IDs after native proof."""
        need(type(receipt) is dict and receipt.get("complete") is True
            and receipt.get("remaining_owned_ids", 0) == 0, "Complete pool retirement receipt required")
        need(type(removed) is dict and set(removed) <= set(native.KINDS), "Typed explicit retired IDs required")
        now = native._main_ids(self.bpy.data)
        retire = {kind: set(removed.get(kind, ())) for kind in native.KINDS}
        owner = self.loader.owner
        need(all(retire[kind] <= set(self.working_ids[kind])
            and not (retire[kind] & set(now[kind]))
            and set(now[kind]) == set(owner.before[kind]) | (set(owner.owned[kind])-retire[kind])
            for kind in native.KINDS), "Retirement must prove exact absent owned client IDs and Main population")
        for kind in native.KINDS:
            for pointer in retire[kind]:
                self.working_ids[kind].pop(pointer); owner.owned[kind].pop(pointer)
        owner.preflight()
        return dict(complete=True, retired={kind: len(ids) for kind, ids in retire.items() if ids})

    def material(self, source):
        need(source is not None and self.material_by_pointer.get(native.pointer(source)) is source,
            "Only exact canonical PBR+AOV material roots are accepted")
        return source

    def copy_material(self, source):
        return self.own("materials", self.material(source).copy())

    def _record_compositor_reference(self, stage, record):
        """Keep actual full-input pointers durable even when the guard refuses."""
        path = self.scratch/("COMPOSITOR_REFERENCE_"+stage+".json")
        raw = (native.canonical(record)+"\n").encode()
        need(len(raw) <= 8192 and not path.exists(), "Fresh bounded compositor-reference evidence required")
        with path.open("xb") as stream:
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())

    def _load_stage(self, name):
        self.load_stage = name
        self.load_stages.append(dict(stage=name, seconds=time.monotonic()))
        need(len(self.load_stages) <= 24, "Bounded cold-load stage journal required")
        raw = (native.canonical(self.load_stages)+"\n").encode()
        with (self.scratch/"SNAPSHOT_LOAD_STAGES.json").open("wb") as stream:
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())

    def guard_derived_meshes(self, mapping):
        """Read-only endpoint admission; borrowed canonical data always refuses."""
        need(self.loaded and not self.closed and type(mapping) is dict and 0 < len(mapping) <= 512
            and all(type(key) is str and key for key in mapping), "Explicit owned derived-mesh cohort mapping required")
        owner = self.loader.owner
        owner.preflight()
        meshes = {native.pointer(mesh): mesh for mesh in mapping.values()}
        need(len(meshes) == len(mapping) and all(self.working_ids["meshes"].get(pointer) is mesh
            and owner.owned["meshes"].get(pointer) is mesh and not mesh.use_fake_user and not mesh.use_extra_user
            for pointer, mesh in meshes.items()), "Pose endpoint cannot mutate canonical, duplicate or foreign meshes")
        users = {pointer: [] for pointer in meshes}
        for ob in self.bpy.data.objects:
            data = getattr(ob, "data", None)
            pointer = native.pointer(data) if data is not None else 0
            if pointer in users: users[pointer].append(ob)
        need(all(mesh.users == len(users[pointer]) and all(
            self.working_ids["objects"].get(native.pointer(ob)) is ob for ob in users[pointer])
            for pointer, mesh in meshes.items()), "Derived pose mesh has undeclared native users")
        return True

    def load(self):
        need(not self.loaded and not self.closed, "One compact snapshot load required")
        from mathutils import Matrix
        bundle, bpy = self.bundle, self.bpy
        bundle.verify_records()
        self._load_stage("canonical_append")
        self.canonical_scene = self.loader.load()
        self._load_stage("canonical_verify")
        self.canonical_fields = self.loader.verify()
        source = self.canonical_scene
        self._load_stage("canonical_compositor_reference")
        source_reference = compositor_reference(source)
        self._record_compositor_reference("SOURCE", source_reference)
        require_compositor_self_reference(source_reference)
        self._load_stage("working_scene_copy")
        self.s = self.own("scenes", source.copy())
        copied_reference = compositor_reference(self.s)
        self._record_compositor_reference("COPY", copied_reference)
        self.compositor_copy_proof = require_compositor_copy(source_reference, copied_reference)
        native.clear_owned_sequencer(self.s, source)
        for child in tuple(self.s.collection.children): self.s.collection.children.unlink(child)
        for ob in tuple(self.s.collection.objects): self.s.collection.objects.unlink(ob)
        self._load_stage("working_object_carriers")
        self.sources = {name: source.objects[alias] for name, alias in bundle.bindings["logical_objects"].items()}
        self.clones = {}
        for name, original in self.sources.items():
            ob = self.own("objects", original.copy())
            self.s.collection.objects.link(ob)
            self.clones[name] = ob
        self._load_stage("working_coordinate_carriers")
        self.coordinates, self.coordinate_by_copy, self.coordinate_matrices = {}, {}, {}
        for row in bundle.bindings["coordinates"]:
            original = source.objects[row["prototype"]]
            ob = self.own("objects", original.copy()); self.s.collection.objects.link(ob)
            key = row["attribute_name"][len(PREFIX):]
            self.coordinates[key] = (original, ob)
            for value in (original, ob): self.coordinate_by_copy[native.pointer(value)] = key
            self.coordinate_matrices[key] = Matrix(bundle.frame["coordinate_matrices"][row["attribute_name"]])
        self._load_stage("working_lights_camera")
        self.source_lights = []
        lights = [ob for ob in source.objects if ob.type == "LIGHT"]
        need(len(lights) == 2, "Exact two original native lights required")
        for original in lights:
            ob = self.own("objects", original.copy())
            ob.data = self.own("lights", original.data.copy())
            self.s.collection.objects.link(ob); self.source_lights.append(ob)
        self.source_light_matrices = [light.matrix_world.copy() for light in self.source_lights]
        camera = self.own("objects", source.camera.copy())
        camera.data = self.own("cameras", source.camera.data.copy())
        self.s.collection.objects.link(camera); self.s.camera = camera
        self.cam = ProjectionCamera(self.np, camera, bundle.frame["camera"])
        self._load_stage("working_output_socket_schema")
        self.out, self.fields = native_output_nodes(self.s)
        for node in (self.out, self.fields): node.base_path = str(self.scratch)
        self._load_stage("working_material_frame_bindings")
        self.material_by_pointer = {native.pointer(value): value for value in self.loader.materials.values()}
        self.materials = dict(self.material_by_pointer)
        self.matrices = {name: Matrix(value) for name, value in bundle.frame["matrices"].items()}
        self.points, self.triangles = bundle.points, bundle.triangles
        self._prototypes = {name: {key: row[key] for key in TRANSFORMS}
            for name, row in bundle.frame["prototypes"].items()}
        self.prototypes = self._prototypes
        self.phase, self.source_frame, self.face = bundle.frame["phase"], bundle.frame["source_frame"], None
        self.native_cfg = json.loads(native.canonical(bundle.bindings["native_source_config"]))
        self.cfg = json.loads(native.canonical(self.native_cfg))
        self.cfg["px_per_m"] = self.cam.ppm
        self.cfg["canvas"].update(width=self.cam.W, height=self.cam.H, pivot_px=[self.cam.px, self.cam.py])
        self.color_case_order = tuple(bundle.bindings["color_case_order"])
        reverse = {alias: name for name, alias in bundle.bindings["logical_objects"].items()}
        self.case_bindings = MappingProxyType({key: tuple(CaseBinding(reverse[row["object"]], self.clones[reverse[row["object"]]],
            tuple(self.loader.materials[name] if name is not None else None for name in row["materials"]),
            row["visible_camera"]) for row in rows) for key, rows in bundle.manifest["cases"].items()})
        self.case_primary_names = MappingProxyType({key: tuple(row.logical_name for row in rows if row.camera_visible)
            for key, rows in self.case_bindings.items()})
        # Source policy is verified first and never edited. This is an explicit
        # render-role policy on the distinct owned working Scene only.
        self.s.render.threads_mode = "FIXED"; self.s.render.threads = self.working_threads
        self.s.cycles.device = "GPU"
        need(self.s.render.threads == self.working_threads and self.s.cycles.device == "GPU"
            and source.render.threads == (1 if self.thread_role is None else 2),
            "Canonical recorded CPU1 / explicit owned GPU role policy did not read back")
        self.loaded = True
        self._load_stage("working_source_bookend")
        self.verify()
        self._load_stage("complete")
        return self

    def facing(self, face):
        need(self.loaded and not self.closed and type(face) is int and 0 <= face < 8,
            "Exact native facing in a loaded compact pose required")
        if self.face == face: return
        import math
        from mathutils import Matrix
        rotation = Matrix.Rotation(math.radians((3-face)*45), 4, "Z")
        for name, ob in self.clones.items(): ob.matrix_world = rotation@self.matrices[name]
        for key, (_, ob) in self.coordinates.items(): ob.matrix_world = rotation@self.coordinate_matrices[key]
        self.face = face
        with self.bpy.context.temp_override(scene=self.s, view_layer=self.s.view_layers[0]):
            self.bpy.context.view_layer.update()

    def input_proof(self):
        need(self.loaded and not self.closed, "Loaded compact input proof required")
        self.bundle.verify_records()
        return dict(complete=True, catalogue_sha256=self.bundle.manifest["catalogue_sha256"],
            frame_sha256=self.bundle.frame["frame_sha256"], input_pins=self.bundle.input_pins,
            source_actor_constructed=False, canonical_source_threads=1,
            canonical_effective_threads=self.canonical_scene.render.threads,
            owned_working_threads=self.working_threads,
            quality_equivalence_verified=False)

    def verify(self):
        need(self.loaded and not self.closed and self.s.render.threads == self.working_threads
            and self.s.cycles.device == "GPU", "Working role policy changed")
        self.bundle.verify_records()
        result = self.loader.verify()
        return dict(complete=True, canonical_union=result, source_actor_constructed=False,
            canonical_source_threads=1, canonical_effective_threads=self.canonical_scene.render.threads,
            owned_working_threads=self.working_threads, quality_equivalence_verified=False)

    def close(self):
        if self.closed: return dict(complete=True, already_closed=True, remaining_owned_ids=0)
        result = self.loader.close()
        self.closed = True
        return dict(complete=True, native_owner=result, remaining_owned_ids=0,
            source_actor_constructed=False, quality_equivalence_verified=False)
