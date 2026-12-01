"""Finite original-full versus selected numeric assembly and shadow inputs.

No RGB renders, scene saves, production-bank writes or installation. Import only
stdlib before committed-source and hard-Job START checks. Root owns execution,
native fidelity interpretation and the complete delivery budget.
"""
import argparse
import copy
import gc
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FROZEN = ROOT / "art/cataphract/production/full_variants_20261028"
sys.path.insert(0, str(HERE))
MAX_JOB_BYTES = 11 * 2**29
MAX_ARRAY_BYTES = 128 * 2**20
SELECTED = ("horse_Bay", "horse_White")
HELPERS = ("assembly_probe.py", "selective.py", "snapshot.py", "guard_cache.py",
           "source_refs.py", "prepared_refs.py", "material_probe.py", "view_probe.py")
SPEED_HELPERS = ("shadow_union.py", "efficient_capture.py", "speed_capture.py", "redundant_writes.py", "system_probe.py")
OLD_HELPERS = ("cache_capture.py", "policy.py")


def sha_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        while block := stream.read(2**20): digest.update(block)
    return digest.hexdigest()


def committed_sources(source_ref):
    if not re.fullmatch("[0-9a-f]{40}", source_ref):
        raise ValueError("A complete committed source reference is required")
    paths = [HERE/name for name in HELPERS]
    paths += [HERE.parent/"cataphract-export-speed-20261029"/name for name in SPEED_HELPERS]
    paths += [HERE.parent/"cataphract-low-memory-pilot-20261029"/name for name in OLD_HELPERS]
    paths += sorted(FROZEN.glob("*.py")) + [FROZEN/"inputs.json"]
    result = {}
    for path in paths:
        relative = path.relative_to(ROOT).as_posix()
        raw = path.read_bytes()
        canonical = subprocess.check_output(["git", "-C", str(ROOT), "show", source_ref+":"+relative],
            creationflags=subprocess.CREATE_NO_WINDOW)
        if raw.replace(b"\r\n", b"\n") != canonical:
            raise RuntimeError("Uncommitted assembly helper: " + relative)
        result[relative] = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                                canonical_sha256=hashlib.sha256(canonical).hexdigest())
    return result


def await_budget(token_path):
    from material_probe import await_start, validate_start
    await_start(token_path)
    probe_path = HERE.parent/"cataphract-export-speed-20261029/system_probe.py"
    spec = importlib.util.spec_from_file_location("cat_assembly_budget_probe", probe_path)
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    token = json.loads(token_path.read_text(encoding="utf-8"))
    budget = validate_start(token, os.getpid(), os.getppid(),
        probe.MemoryProbe().startup["currentJob"], time.time())
    return validate_budget(budget)


def validate_budget(budget):
    if type(budget) is not int or not 0 < budget <= MAX_JOB_BYTES:
        raise RuntimeError("Numeric assembly worker requires a hard Job cap at most5.5GiB")
    return budget


def shadow_catalog():
    extra, shadows = {}, {}
    for style in ("lamellar", "scale"):
        for shape, shield in (("almond_kite", "almond_kite/chevrons_white"),
                              ("sentinel_round", None), ("long_kite", "long_kite/chevrons_white")):
            key = "shadow_"+style+"_"+shape
            if shield: extra[key] = dict(style=style, shield=shield)
            shadows[key] = key if shield else "core_"+style+"_steel"
    return extra, shadows


def full_capture_class(staged, *, memo_guard_images=False):
    """Call the original constructor AND original snapshot, never tiled staging."""
    if type(memo_guard_images) is not bool:
        raise TypeError("Explicit boolean image-guard reuse policy required")
    from guard_cache import ReadOnlyImageHashScope
    native = staged.native
    cache = staged.efficient.speed_capture.cache
    n = cache.frozen.n

    def image_identity():
        return (n.bpy.data.filepath,
            tuple((scene.name, scene.as_pointer()) for scene in n.bpy.data.scenes))

    class ConstructorSession:
        """Borrow the original Session only until its native constructor returns.

        The exact synchronous Session.verify boundary is read-only. Selection,
        library loading, material copies and every other constructor operation
        retain their original path outside the hash memo. The original Session
        is published back on the capture even when construction fails.
        """
        def __init__(self, session, reports):
            self.session, self.reports = session, reports

        def __getattr__(self, name):
            if self.session is None:
                raise RuntimeError("Constructor Session adapter has closed")
            return getattr(self.session, name)

        def verify(self):
            if self.session is None:
                raise RuntimeError("Constructor Session adapter has closed")
            with ReadOnlyImageHashScope(n, scene_identity=image_identity) as memo:
                with cache.policy.ScopedImageBuffers(n, cache.Images) as scope:
                    result = self.session.verify()
            self.reports.append(dict(stage="construction-source-guard", **scope.report(),
                image_hash_memo=memo.report()))
            return result

        def detach(self):
            session, self.session = self.session, None
            self.reports = None
            return session

    class ConstructorLoadout:
        """Private function dependency, never a replacement module binding."""
        def __init__(self, loadout, reports):
            self.loadout, self.reports, self.adapter = loadout, reports, None

        def __getattr__(self, name):
            return getattr(self.loadout, name)

        def Session(self, *args, **kwargs):
            self.adapter = ConstructorSession(self.loadout.Session(*args, **kwargs), self.reports)
            return self.adapter

        def detach(self, capture):
            if self.adapter is not None:
                session = self.adapter.detach()
                if getattr(capture, "session", None) is self.adapter:
                    capture.session = session
            self.adapter = self.loadout = self.reports = None

    class FullInventoryCapture(staged.StagedNativeCapture):
        def __init__(self, item, scratch, *, prepared):
            self._image_reports = []
            extra, _ = shadow_catalog()
            with cache.policy.ScopedImageBuffers(n, cache.Images) as scope:
                if not memo_guard_images:
                    native.__init__(self, item, scratch, extra=extra, mask_mode="native", **prepared)
                else:
                    # Keep the frozen constructor's code/defaults/closure and
                    # every dependency except its private loadout facade. No
                    # global Session/delegate changes can escape or affect a
                    # second consumer. In particular, never memoize the whole
                    # constructor: it opens a new Main and imports new images.
                    from types import FunctionType
                    original = native.__init__
                    loadout = ConstructorLoadout(original.__globals__["loadout"], self._image_reports)
                    constructor = FunctionType(original.__code__, dict(original.__globals__, loadout=loadout),
                        original.__name__, original.__defaults__, original.__closure__)
                    constructor.__kwdefaults__ = original.__kwdefaults__
                    try:
                        constructor(self, item, scratch, extra=extra, mask_mode="native", **prepared)
                    finally:
                        loadout.detach(self)
            self._image_reports.append(dict(stage="construction", **scope.report()))
            self.tiles, self.tile_geometry = {}, {}

        def snapshot(self, frame):
            # This is the original post-clone-RNA authority, not Staged.snapshot.
            return native.snapshot(self, frame)

        def verify(self):
            if not memo_guard_images:
                with cache.policy.ScopedImageBuffers(n, cache.Images) as scope:
                    result = native.verify(self)
                self._image_reports.append(dict(stage="source-close", **scope.report()))
                return result
            # Only the production pool opts in. Standalone probes retain their
            # existing external memo scopes and the factory's original default.
            identity = lambda: (n.bpy.data.filepath,
                tuple((scene.name, scene.as_pointer()) for scene in n.bpy.data.scenes))
            with ReadOnlyImageHashScope(n, scene_identity=identity) as memo:
                with cache.policy.ScopedImageBuffers(n, cache.Images) as scope:
                    result = native.verify(self)
            self._image_reports.append(dict(stage="source-close", **scope.report(),
                image_hash_memo=memo.report()))
            return result

    return FullInventoryCapture


def inventory_identity(capture):
    """Plain identities of the full Session and protected assembly, not RNA refs."""
    def data_pointer(obj):
        data = getattr(obj, "data", None)
        return data.as_pointer() if data is not None else None
    return dict(session=id(capture.session), scene=capture.s.as_pointer(),
        source_dictionary=id(capture.sources), case_dictionary=id(capture.cases),
        sources=tuple((name, obj.as_pointer(), data_pointer(obj))
                      for name, obj in sorted(capture.sources.items())),
        cases=tuple((name, id(case), tuple(sorted(case["objects"])), id(case["advance"]))
                    for name, case in sorted(capture.cases.items())),
        coordinates=tuple((key, source.as_pointer(), data_pointer(source),
                           clone.as_pointer(), data_pointer(clone))
                          for key, (source, clone) in sorted(capture.coordinates.items())))


def freeze_snapshot_boundary(capture, *, objects, meshes, main_identity):
    """Freeze all pre-snapshot IDs before the original snapshot creates clones."""
    if capture.clones or capture.tiles or capture.tile_geometry:
        raise RuntimeError("An empty untiled capture is required before ownership freezing")
    return dict(main=main_identity(), inventory=inventory_identity(capture),
        objects=frozenset(obj.as_pointer() for obj in objects),
        meshes=frozenset(mesh.as_pointer() for mesh in meshes))


def assert_snapshot_boundary(capture, boundary, main_identity):
    if main_identity() != boundary["main"] or inventory_identity(capture) != boundary["inventory"]:
        raise RuntimeError("Full snapshot Main, Session or protected inventory identity changed")
    if capture.tiles or capture.tile_geometry:
        raise RuntimeError("Full numeric snapshot cleanup cannot own tiled objects")


def clear_owned_snapshot(capture, boundary, *, objects, meshes, main_identity):
    """Preflight every new clone/unique mesh before deleting any derived RNA.

    This synchronous worker owns only the original snapshot's new clones. It
    never deletes source IDs, coordinate frames, preexisting IDs or shared mesh
    data. Successful empty cleanup is idempotent; partial cleanup failure stops
    the probe instead of attempting a broad recovery or orphan purge.
    """
    assert_snapshot_boundary(capture, boundary, main_identity)
    names = set(capture.clones)
    if names and names != set(capture.sources):
        raise RuntimeError("Owned snapshot does not cover the entire source inventory")
    if any(set(getattr(capture, field)) != names for field in ("matrices", "points", "triangles")):
        raise RuntimeError("Owned snapshot geometry dictionaries are inconsistent")
    current_objects = {obj.as_pointer() for obj in objects}
    current_meshes = {mesh.as_pointer() for mesh in meshes}
    protected_objects, protected_meshes = set(boundary["objects"]), set(boundary["meshes"])
    # Include current source and coordinate data even if an advance callback
    # created additional IDs after the original pre-snapshot boundary.
    protected = list(capture.sources.values())
    protected += [obj for pair in capture.coordinates.values() for obj in pair]
    for obj in protected:
        protected_objects.add(obj.as_pointer())
        data = getattr(obj, "data", None)
        if data is not None: protected_meshes.add(data.as_pointer())
    entries, owned_objects, owned_meshes = [], set(), set()
    for name, clone in capture.clones.items():
        pointer = clone.as_pointer()
        mesh = clone.data
        mesh_pointer = mesh.as_pointer()
        if (pointer in protected_objects or mesh_pointer in protected_meshes
                or pointer in owned_objects or mesh_pointer in owned_meshes
                or pointer not in current_objects or mesh_pointer not in current_meshes
                or mesh.users != 1):
            raise RuntimeError("Refuse cleanup of protected, reused or externally used snapshot ID: " + name)
        owned_objects.add(pointer); owned_meshes.add(mesh_pointer)
        entries.append((clone, mesh))
    # Only after the complete inventory passes does the first removal occur.
    for clone, mesh in entries:
        objects.remove(clone, do_unlink=True)
        if mesh.users != 0:
            raise RuntimeError("Snapshot mesh retained an external user after owned clone removal")
        meshes.remove(mesh)
    capture.clones = {}; capture.matrices = {}; capture.points = {}; capture.triangles = {}
    capture.coordinate_matrices = {}; capture.phase = None; capture.face = None
    assert_snapshot_boundary(capture, boundary, main_identity)
    return dict(removed_objects=len(entries), removed_meshes=len(entries),
        preexisting_object_ids_protected=len(boundary["objects"]),
        preexisting_mesh_ids_protected=len(boundary["meshes"]),
        all_mesh_users_one_before_removal=True, all_mesh_users_zero_before_mesh_removal=True,
        source_objects=len(capture.sources), same_full_inventory_and_session=True,
        tiled_objects_present=False)


def restage_full(capture, frame, boundary, *, staged, main_identity):
    """Invoke the exact staged method on the existing full capture, no ctor."""
    assert_snapshot_boundary(capture, boundary, main_identity)
    began = time.monotonic()
    staged.StagedNativeCapture.snapshot(capture, frame)
    seconds = time.monotonic()-began
    assert_snapshot_boundary(capture, boundary, main_identity)
    return dict(same_full_inventory_and_session=True, source_objects=len(capture.sources),
        exact_method="StagedNativeCapture.snapshot", exact_method_seconds=seconds,
        inventory_before=boundary["inventory"], inventory_after=inventory_identity(capture),
        full_constructor_repeated=False)


def require_complete_inventory(record):
    metadata = record["metadata"]
    names = [row["name"] for row in metadata["objects"]]
    if (len(names) != len(set(names)) or len(names) != metadata["source_union_count"]
            or metadata["selected_case_count"] != metadata["full_case_count"]
            or len(metadata["cases"]) != metadata["full_case_count"]):
        raise RuntimeError("Full staged comparison requires a complete source/context inventory")


def describe_capture(capture, cases, *, world_geometry, material_graph):
    """Plain arrays and values only; no evaluated-graph accesses after snapshot."""
    import numpy as np
    if set(cases)-capture.cases.keys():
        raise RuntimeError("Requested native contexts are absent")
    names = sorted({name for key in cases for name in capture.cases[key]["objects"]})
    arrays, materials, memberships, objects = {}, {}, {}, []
    for key in cases:
        case = capture.cases[key]
        memberships[key] = dict(role=case["role"], objects=sorted(case["objects"]),
            groups=dict(sorted(case["groups"].items())), slots={})
        for name, slots in sorted(case["slots"].items()):
            row = []
            for material in slots:
                if material is None: row.append(None); continue
                pointer = material.as_pointer()
                if pointer not in materials:
                    materials[pointer] = dict(name=material.name, graph_sha256=material_graph(material))
                row.append(dict(materials[pointer]))
            memberships[key]["slots"][name] = row
    for index, name in enumerate(names):
        clone = capture.clones[name]
        clone_points, clone_triangles = world_geometry(clone.data, clone.matrix_world)
        values = dict(points=capture.points[name], triangles=capture.triangles[name],
            stored_matrix=np.array(capture.matrices[name]), clone_matrix=np.array(clone.matrix_world),
            clone_points=clone_points, clone_triangles=clone_triangles)
        keys = {}
        for field, value in values.items():
            key = "source_"+str(index).zfill(4)+"_"+field
            array = np.array(value, copy=True)
            if array.dtype.hasobject or not np.isfinite(array).all():
                raise RuntimeError("Non-numeric/nonfinite native assembly value")
            arrays[key] = array
            keys[field] = key
        objects.append(dict(name=name, arrays=keys))
    return dict(arrays=arrays, metadata=dict(objects=objects, cases=memberships,
        source_union_count=len(capture.sources), full_case_count=len(capture.cases),
        selected_case_count=len(cases), source_frame=capture.phase,
        late_evaluated_graph_reads=False))


def write_arrays(path, arrays, *, maximum_file_bytes=MAX_ARRAY_BYTES):
    import numpy as np
    if not arrays or len(arrays) > 1024 or any(a.dtype.hasobject for a in arrays.values()):
        raise ValueError("Bounded numeric arrays required")
    raw_bytes = sum(a.nbytes for a in arrays.values())
    if raw_bytes > MAX_ARRAY_BYTES:
        raise ValueError("Numeric assembly arrays exceed128MiB")
    with Path(path).open("xb") as stream: np.savez_compressed(stream, **arrays)
    size = Path(path).stat().st_size
    if size > maximum_file_bytes:
        raise ValueError("Compressed numeric evidence exceeds its bound")
    return dict(file=Path(path).name, bytes=size, sha256=sha_file(path), array_bytes=raw_bytes,
        arrays={key:dict(shape=list(a.shape), dtype=a.dtype.str,
                        sha256=hashlib.sha256(a.tobytes(order="C")).hexdigest()) for key, a in arrays.items()})


def compare_assemblies(full, selected):
    import numpy as np
    left = {v["name"]:v for v in full["metadata"]["objects"]}
    right = {v["name"]:v for v in selected["metadata"]["objects"]}
    rows = []
    for name in sorted(left.keys() & right.keys()):
        fields = {}
        for field in ("points", "triangles", "stored_matrix", "clone_matrix", "clone_points", "clone_triangles"):
            a, b = full["arrays"][left[name]["arrays"][field]], selected["arrays"][right[name]["arrays"][field]]
            shape = a.shape == b.shape
            fields[field] = dict(shape_equal=shape, dtype_equal=a.dtype==b.dtype,
                byte_equal=shape and a.dtype==b.dtype and a.tobytes()==b.tobytes(),
                maximum_abs_difference=float(np.max(np.abs(a.astype(np.float64)-b.astype(np.float64))))
                    if shape and a.size else (0. if shape else None))
        rows.append(dict(name=name, fields=fields))
    missing = dict(full_only=sorted(left.keys()-right.keys()), selected_only=sorted(right.keys()-left.keys()))
    return dict(shared_objects=len(rows), missing=missing, objects=rows,
        all_numeric_bytes_equal=not any(missing.values()) and all(
            f["byte_equal"] for row in rows for f in row["fields"].values()),
        case_memberships_and_material_graphs_equal=full["metadata"]["cases"]==selected["metadata"]["cases"],
        interpretation="Exact stored geometry and actual clone-RNA readback are reported separately; no tolerance silently accepts differences")


def run_numeric(out, *, item, prepared, full_factory, selected_factory, describe, verify,
                project, native_cases, same_prepared, source_ref, source_files, native_execution=False,
                compare_full_staged=False, freeze_full=None, clear_full=None, stage_full=None, describe_full=None):
    """Actual control flow; tests replace constructors/native reads explicitly."""
    import numpy as np
    if tuple(native_cases) != tuple(shadow_catalog()[1].values()):
        raise RuntimeError("The exact original six-case shadow order is required")
    if compare_full_staged and not all(callable(fn) for fn in (freeze_full, clear_full, stage_full, describe_full)):
        raise RuntimeError("Full staged comparison requires explicit ownership, staging and complete description adapters")
    before = copy.deepcopy(prepared)
    began = time.monotonic()
    full = full_factory(prepared)
    full_constructed = time.monotonic()
    boundary = freeze_full(full) if compare_full_staged else None
    snapshot_began = time.monotonic()
    full.snapshot(item["frames"][96])
    full_snapshot = time.monotonic()
    full_guard = verify(full)
    full_record = describe(full)
    full_record["metadata"]["archive"] = write_arrays(out/"full_geometry.npz", full_record["arrays"])
    width, height, groups, stats = project(full, 0)
    if (type(width) is not int or type(height) is not int or not 1 <= width <= 2048
            or not 1 <= height <= 2048 or len({mask for mask, _, _ in groups}) != len(groups)):
        raise RuntimeError("Original shadow dimensions or membership identities are invalid")
    shadow_arrays = dict(width=np.array(width, dtype="<i4"), height=np.array(height, dtype="<i4"),
        memberships=np.array([mask for mask, _, _ in groups], dtype="<i4"))
    for membership, points, triangles in groups:
        if not 1 <= membership <= 63 or points.dtype.str != "<i4" or triangles.dtype.str != "<i4":
            raise RuntimeError("Original shadow projection returned an unexpected native format")
        shadow_arrays["group_"+str(membership)+"_pts32"] = points
        shadow_arrays["group_"+str(membership)+"_triangles"] = triangles
    shadow = dict(schema="cat-native-shadow-group-inputs/1", source_ref=source_ref,
        source_files=source_files, action=item["action"], phase=96, source_frame=item["frames"][96],
        face=0, native_case_order=list(native_cases), stats=stats,
        archive=write_arrays(out/"shadow_groups_face0.npz", shadow_arrays, maximum_file_bytes=32*2**20),
        rasterized=False, original_projector=bool(native_execution))
    (out/"SHADOW_GROUPS.json").write_text(json.dumps(shadow, indent=2), encoding="utf-8")
    del groups, shadow_arrays  # Persisted numeric inputs need not survive the second full snapshot.
    extra, extra_timings = dict(full_staged_control=dict(enabled=False)), {}
    if compare_full_staged:
        original_inventory = describe_full(full)
        require_complete_inventory(original_inventory)
        original_inventory["metadata"]["archive"] = write_arrays(
            out/"full_inventory_original_geometry.npz", original_inventory["arrays"])
        (out/"FULL_INVENTORY_ORIGINAL.json").write_text(json.dumps(dict(
            schema="cat-native-full-original-inventory/1", source_ref=source_ref, source_files=source_files,
            action=item["action"], phase=96, source_frame=item["frames"][96],
            snapshot_seconds=full_snapshot-snapshot_began, original=original_inventory["metadata"],
            source_guard=full_guard, native_assembly_executed=bool(native_execution),
            rgb_rendered=False), indent=2), encoding="utf-8")
        cleanup_began = time.monotonic()
        cleanup = clear_full(full, boundary)
        staged_began = time.monotonic()
        staged_proof = stage_full(full, item["frames"][96], boundary)
        staged_done = time.monotonic()
        staged_guard = verify(full)
        staged_inventory = describe_full(full)
        require_complete_inventory(staged_inventory)
        staged_inventory["metadata"]["archive"] = write_arrays(
            out/"full_staged_geometry.npz", staged_inventory["arrays"])
        extra = dict(full_inventory_original=original_inventory["metadata"],
            full_staged=staged_inventory["metadata"], full_staged_guard=staged_guard,
            full_staged_comparison=compare_assemblies(original_inventory, staged_inventory),
            full_staged_control=dict(enabled=True, cleanup=cleanup, staging=staged_proof,
                full_source_objects=len(original_inventory["metadata"]["objects"]),
                full_contexts=len(original_inventory["metadata"]["cases"]),
                original_authority="NativeCapture.snapshot", candidate="StagedNativeCapture.snapshot",
                same_constructor_instance=True, source_inventory_subset_used_for_timing=False))
        extra_timings = dict(full_owned_snapshot_cleanup=staged_began-cleanup_began,
            full_staged_snapshot=staged_proof["exact_method_seconds"],
            full_staged_snapshot_with_boundary_checks=staged_done-staged_began)
        # Retain the full control's receipts and bare method time even if the
        # later selected constructor or comparison fails after replacing Main.
        (out/"FULL_INVENTORY_STAGED.json").write_text(json.dumps(dict(
            schema="cat-native-full-staged-inventory/1", source_ref=source_ref, source_files=source_files,
            action=item["action"], phase=96, source_frame=item["frames"][96],
            timings=dict(full_original_snapshot=full_snapshot-snapshot_began, **extra_timings),
            native_assembly_executed=bool(native_execution), rgb_rendered=False, **extra),
            indent=2), encoding="utf-8")
        del original_inventory, staged_inventory
    del full
    gc.collect()  # Only plain data remains when the selected constructor replaces Main.
    released = time.monotonic()
    if not same_prepared(before, prepared):
        raise RuntimeError("Full assembly changed the prepared plain reference values")
    selected = selected_factory(prepared)
    selected_constructed = time.monotonic()
    selected.snapshot(item["frames"][96])
    selected_snapshot = time.monotonic()
    selected_guard = verify(selected)
    selected_record = describe(selected)
    selected_record["metadata"]["archive"] = write_arrays(out/"selected_geometry.npz", selected_record["arrays"])
    if not same_prepared(before, prepared):
        raise RuntimeError("Selected assembly changed the prepared plain reference values")
    comparison = compare_assemblies(full_record, selected_record)
    result = dict(schema="cat-native-assembly-comparison/1", source_ref=source_ref,
        source_files=source_files, action=item["action"], phase=96, source_frame=item["frames"][96],
        selected_cases=list(SELECTED), full_original=full_record["metadata"], selected_staged=selected_record["metadata"],
        comparison=comparison, full_guard=full_guard, selected_guard=selected_guard,
        prepared_values_unchanged=True, full_capture_reference_released_before_selected_constructor=True,
        timings=dict(full_constructor=full_constructed-began, full_original_snapshot=full_snapshot-snapshot_began,
            full_guard_description_shadow_and_release=released-full_snapshot,
            selected_constructor=selected_constructed-released, selected_snapshot=selected_snapshot-selected_constructed,
            total_seconds=time.monotonic()-began),
        rgb_rendered=False, source_saved=False, complete_bank=False, installed=False,
        native_assembly_executed=bool(native_execution),
        native_pixel_fidelity_qualified=False,
        limits="One phase; two shared contexts for selected comparison, optional complete full-context numeric comparison, face0 shadow inputs only. All-action callbacks, RGB, mask compositing and native game routing are not qualified")
    result.update(extra)
    result["timings"].update(extra_timings)
    (out/"MANIFEST.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser()
    for key in ("start-token", "out", "scratch"): parser.add_argument("--"+key, required=True, type=Path)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--cache", type=Path, default=ROOT/"_work/cataphract-fast-export-20261102/prepared/references.cpr")
    parser.add_argument("--memo-guards", action="store_true")
    parser.add_argument("--compare-full-staged", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sources = committed_sources(args.source_ref)
    budget = await_budget(args.start_token)
    # No Blender, NumPy or source actor import may move above these gates.
    import bpy
    import selective
    from guard_cache import ReadOnlyImageHashScope
    from source_refs import load_prepared
    from view_probe import same_typed
    out, scratch = args.out.resolve(), args.scratch.resolve()
    if (not out.is_relative_to((ROOT/"_work/cataphract-fast-export-20261102").resolve())
            or not scratch.is_relative_to((ROOT/"_work/cataphract-full-variants-20261028").resolve())
            or not args.cache.resolve().is_relative_to((ROOT/"_work/cataphract-fast-export-20261102").resolve())):
        raise ValueError("Owned assembly output/scratch/preparation paths required")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()): raise ValueError("Retain previous numeric evidence; choose an empty output")
    staged = selective.staged
    loadout = sys.modules["loadout"]
    if Path(loadout.__file__).resolve() != (FROZEN/"loadout.py").resolve():
        raise RuntimeError("Original registered source preparation is required")
    item = next(x for x in json.loads((FROZEN/"inputs.json").read_text(encoding="utf-8"))["actions"] if x["action"]=="lance_walk")
    preparation_start = time.monotonic()
    prepared, preparation = load_prepared(args.cache, ROOT, loadout)
    preparation_seconds = time.monotonic()-preparation_start
    Full = full_capture_class(staged)
    identity = lambda: (bpy.data.filepath, tuple((s.name, s.as_pointer()) for s in bpy.data.scenes))
    def verify(capture):
        if not args.memo_guards: return dict(result=capture.verify(), memo_enabled=False)
        with ReadOnlyImageHashScope(loadout.n, scene_identity=identity) as scope:
            result = capture.verify()
        return dict(result=result, memo_enabled=True, memo=scope.report())
    cache = staged.efficient.speed_capture.cache
    def describe(capture):
        with cache.policy.ScopedImageBuffers(loadout.n, cache.Images):
            return describe_capture(capture, SELECTED, world_geometry=staged._world_geometry,
                                    material_graph=loadout.n.graph)
    def describe_all(capture):
        with cache.policy.ScopedImageBuffers(loadout.n, cache.Images):
            return describe_capture(capture, tuple(capture.cases), world_geometry=staged._world_geometry,
                                    material_graph=loadout.n.graph)
    shadow_path = HERE.parent/"cataphract-export-speed-20261029/shadow_union.py"
    spec = importlib.util.spec_from_file_location("cat_assembly_original_shadow_projection", shadow_path)
    shadows = importlib.util.module_from_spec(spec); spec.loader.exec_module(shadows)
    result = run_numeric(out, item=item, prepared=prepared,
        full_factory=lambda p: Full(item, scratch/"full", prepared=p),
        selected_factory=lambda p: selective.SelectiveCapture(item, scratch/"selected", selected=SELECTED, prepared=p),
        describe=describe, verify=verify, project=shadows.project_groups, native_cases=shadows.NATIVE_CASES,
        same_prepared=lambda a,b:same_typed(a,b,matrix_type=loadout.sf.Matrix),
        source_ref=args.source_ref, source_files=sources, native_execution=True,
        compare_full_staged=args.compare_full_staged,
        freeze_full=lambda c:freeze_snapshot_boundary(c, objects=bpy.data.objects, meshes=bpy.data.meshes,
                                                    main_identity=identity),
        clear_full=lambda c,b:clear_owned_snapshot(c, b, objects=bpy.data.objects, meshes=bpy.data.meshes,
                                                 main_identity=identity),
        stage_full=lambda c,f,b:restage_full(c, f, b, staged=staged, main_identity=identity),
        describe_full=describe_all)
    if committed_sources(args.source_ref) != sources:
        raise RuntimeError("Executed assembly helpers changed during inspection")
    result.update(job_commit_limit_bytes=budget, preparation=preparation,
                  preparation_seconds=preparation_seconds, native_assembly_executed=True)
    (out/"MANIFEST.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(dict(manifest=str(out/"MANIFEST.json"), comparison=result["comparison"],
                         rgb_rendered=False, complete_bank=False)), flush=True)


if __name__ == "__main__": main()
