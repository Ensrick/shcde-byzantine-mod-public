"""Finite fresh-clone full-inventory profiling, never a persistent pose cache.

Only stdlib loads before committed-source and hard-Job START gates. Root owns
native execution. Six exact staged snapshots reuse one original full Session;
all numeric/profiler receipts precede their safe owned-clone cleanup.
"""
import argparse
from collections import Counter
import cProfile
import hashlib
import json
from pathlib import Path
import pstats
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MAX_JOB_BYTES = 4 * 2**30
MAX_PROFILE_BYTES = 16 * 2**20
MAX_JSON_BYTES = 8 * 2**20
PHASES = (96, 97, 96)
FIELDS = ("points", "triangles", "stored_matrix", "clone_matrix", "clone_points", "clone_triangles")


def sha_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        while chunk := stream.read(2**20): digest.update(chunk)
    return digest.hexdigest()


def write_json(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False)+"\n").encode("utf-8")
    if len(raw) > MAX_JSON_BYTES: raise RuntimeError("Profiler JSON exceeds8MiB bound")
    with Path(path).open("xb") as stream: stream.write(raw)


def committed_sources(source_ref):
    # assembly_probe performs the full existing source-closure gate, stdlib only.
    sys.path.insert(0, str(HERE))
    import assembly_probe
    result = assembly_probe.committed_sources(source_ref)
    for path in (Path(__file__).resolve(), HERE/"native_geometry.py"):
        relative = path.relative_to(ROOT).as_posix()
        raw = path.read_bytes()
        canonical = subprocess.check_output(["git", "-C", str(ROOT), "show", source_ref+":"+relative],
            creationflags=subprocess.CREATE_NO_WINDOW)
        if raw.replace(b"\r\n", b"\n") != canonical:
            raise RuntimeError("Uncommitted profiler helper: "+relative)
        result[relative] = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                               canonical_sha256=hashlib.sha256(canonical).hexdigest())
    return result


def validate_budget(value):
    if type(value) is not int or not 0 < value <= MAX_JOB_BYTES:
        raise RuntimeError("Snapshot profiler requires a positive hard Job cap at most4GiB")
    return value


def code_key(function):
    code = getattr(function, "__code__", None)
    if code is None: raise RuntimeError("Exact Python source-code identity required")
    return (code.co_filename, code.co_firstlineno, code.co_name)


def callback_expectations(capture):
    counts = Counter(code_key(case["advance"]) for case in capture.cases.values() if case["advance"])
    return dict(callbacks=sum(counts.values()), code_counts=counts,
                session_update=code_key(capture.session.update))


def _function_row(key, value):
    primitive, calls, self_seconds, cumulative_seconds, _ = value
    filename, line, function = key
    try: filename = Path(filename).resolve().relative_to(ROOT).as_posix()
    except ValueError: pass
    return dict(file=filename, line=line, function=function, primitive_calls=primitive,
                calls=calls, self_seconds=self_seconds, cumulative_seconds=cumulative_seconds)


def profile_report(profile, path, *, callbacks, geometry_key, boundary_key=None):
    if Path(path).exists(): raise FileExistsError(path)
    profile.dump_stats(str(path))
    size = Path(path).stat().st_size
    if size > MAX_PROFILE_BYTES: raise RuntimeError("Raw profiler evidence exceeds16MiB bound")
    stats = pstats.Stats(profile).stats
    rows = [_function_row(key, value) for key, value in stats.items()]
    order = lambda field: sorted(rows, key=lambda r:(-r[field], r["file"], r["line"], r["function"]))[:30]
    observed_callbacks = [dict(code=_function_row(key, stats.get(key, (0, 0, 0., 0., {}))),
        expected=0 if boundary_key else expected, observed=stats[key][1] if key in stats else 0)
        for key, expected in sorted(callbacks["code_counts"].items())]
    operations = {}
    for label in ("new_from_object", "evaluated_get", "evaluated_depsgraph_get", "to_mesh",
                  "to_mesh_clear", "foreach_get", "calc_loop_triangles", "update", "remove"):
        # RNA callables are not necessarily visible to cProfile. Absence is
        # UNKNOWN, never evidence that the operation ran zero times.
        matches = [row for row in rows if row["file"] == "~" and label in row["function"]
                   and (label != "to_mesh" or "to_mesh_clear" not in row["function"])]
        qualified = [row for row in matches if re.search(
            r"(?<!\w)(?:bpy[.]|_bpy[.]|bpy_struct\b|bpy_prop_\w*\b)", row["function"])]
        operations[label] = dict(visible=bool(qualified),
            calls=sum(r["calls"] for r in qualified) if qualified else None,
            qualified_RNA_entries=qualified[:16],
            unqualified_builtin_name_candidates=[r for r in matches if r not in qualified][:16],
            qualification="Only an explicit bpy/_bpy module or bpy_struct/bpy_prop owner qualifies; names alone are unknown")
    known = lambda key: _function_row(key, stats[key]) if key in stats else None
    return dict(archive=dict(file=Path(path).name, bytes=size, sha256=sha_file(path)),
        functions=len(rows), top30_self=order("self_seconds"), top30_cumulative=order("cumulative_seconds"),
        carrier_callbacks=dict(expected=0 if boundary_key else callbacks["callbacks"], observed=sum(r["observed"] for r in observed_callbacks),
            exact_code_identity_counts=observed_callbacks), session_update=known(callbacks["session_update"]),
        source_field_counts=dict(world_geometry=known(geometry_key), RNA_operations=operations),
        boundary_checks=known(boundary_key) if boundary_key else None,
        limits="cProfile includes profiler overhead; unobserved RNA entries are unknown. RNA update labels can cover multiple owners. Cleanup is a separate profile.")


def describe_numeric(capture, world_geometry):
    """Read only stored arrays and live clone RNA; no evaluated source access."""
    import numpy as np
    names = set(capture.sources)
    if any(set(getattr(capture, field)) != names for field in ("clones", "points", "triangles", "matrices")):
        raise RuntimeError("Snapshot does not cover its full source inventory")
    arrays, objects = {}, []
    for name in sorted(names):
        clone = capture.clones[name]
        clone_points, clone_triangles = world_geometry(clone.data, clone.matrix_world)
        values = dict(points=capture.points[name], triangles=capture.triangles[name],
            stored_matrix=np.array(capture.matrices[name]), clone_matrix=np.array(clone.matrix_world),
            clone_points=clone_points, clone_triangles=clone_triangles)
        arrays[name] = {field:np.array(value, copy=True) for field, value in values.items()}
        if any(v.dtype.hasobject or not np.isfinite(v).all() for v in arrays[name].values()):
            raise RuntimeError("Nonfinite or nonnumeric snapshot field")
        if any(not (arrays[name][a].shape == arrays[name][b].shape
                    and arrays[name][a].dtype == arrays[name][b].dtype
                    and arrays[name][a].tobytes() == arrays[name][b].tobytes()) for a, b in
               (("points", "clone_points"), ("triangles", "clone_triangles"), ("stored_matrix", "clone_matrix"))):
            raise RuntimeError("Published fields differ from actual clone RNA geometry")
        objects.append(dict(name=name, fields={field:dict(shape=list(v.shape), dtype=v.dtype.str,
            sha256=hashlib.sha256(v.tobytes(order="C")).hexdigest()) for field, v in arrays[name].items()}))
    return dict(arrays=arrays, receipt=dict(source_objects=len(names), contexts=len(capture.cases),
        fields_per_source=len(FIELDS), objects=objects, actual_clone_RNA_matches_published_fields=True,
        late_evaluated_source_reads=False, cumulative_maximum_snapshot_error_m=capture.maximum))


def compare_numeric(left, right):
    import numpy as np
    if set(left["arrays"]) != set(right["arrays"]): raise RuntimeError("Numeric comparison source inventory changed")
    fields = {}
    for field in FIELDS:
        equal, shapes, dtypes, maximum = 0, 0, 0, 0.
        for name, values in left["arrays"].items():
            a, b = values[field], right["arrays"][name][field]
            shape, dtype = a.shape == b.shape, a.dtype == b.dtype
            shapes += shape; dtypes += dtype
            equal += bool(shape and dtype and a.tobytes() == b.tobytes())
            if not shape: maximum = None
            elif maximum is not None and a.size:
                maximum = max(maximum, float(np.max(np.abs(a.astype(np.float64)-b.astype(np.float64)))))
        fields[field] = dict(objects=len(left["arrays"]), shape_equal=shapes, dtype_equal=dtypes,
                             byte_equal=equal, maximum_abs_difference=maximum)
    return dict(fields=fields, all_numeric_bytes_equal=all(r["byte_equal"] == r["objects"] for r in fields.values()),
                tolerance_acceptance=False)


def compare_receipts(left, right):
    return dict(exact_numeric_receipts_equal=left["objects"] == right["objects"],
                sources_equal=left["source_objects"] == right["source_objects"],
                contexts_equal=left["contexts"] == right["contexts"],
                cumulative_error_counter_compared=False, maximum_difference_not_available_without_arrays=True)


def geometry_capture_class(full, *, native_float, mixin=None):
    if not native_float: return full
    if mixin is None: raise RuntimeError("Explicit native float geometry mixin required")
    class NativeFloatFull(mixin, full):
        pass
    return NativeFloatFull


def audit_facings(capture, *, original_geometry, candidate_geometry=None):
    """Actual native facing/RNA readbacks; only immutable numeric data escapes."""
    import numpy as np
    faces = []
    for face in range(8):
        capture.facing(face)
        digests = {field:hashlib.sha256() for field in ("clone_matrix", "clone_points", "clone_triangles")}
        exact, maximum = True, 0.
        for name in sorted(capture.sources):
            clone = capture.clones[name]
            matrix = clone.matrix_world.copy()
            old_points, old_triangles = original_geometry(clone.data, matrix)
            if candidate_geometry:
                points, triangles = candidate_geometry(clone.data, matrix)
                same_shape = points.shape == old_points.shape
                exact &= (same_shape and points.dtype == old_points.dtype and points.tobytes() == old_points.tobytes()
                    and triangles.shape == old_triangles.shape and triangles.dtype == old_triangles.dtype
                    and triangles.tobytes() == old_triangles.tobytes())
                if not same_shape: maximum = None
                elif maximum is not None and points.size:
                    maximum = max(maximum, float(np.max(np.abs(points.astype(np.float64)-old_points.astype(np.float64)))))
            else: points, triangles = old_points, old_triangles
            for field, value in (("clone_matrix",np.array(matrix)), ("clone_points",points), ("clone_triangles",triangles)):
                if value.dtype.hasobject or not np.isfinite(value).all():
                    raise RuntimeError("Nonnumeric or nonfinite actual facing geometry")
                digests[field].update(json.dumps((name,value.dtype.str,value.shape),separators=(",",":")).encode("utf-8"))
                digests[field].update(value.tobytes(order="C"))
        faces.append(dict(face=face, source_objects=len(capture.sources),
            fields={field:digest.hexdigest() for field,digest in digests.items()},
            candidate_bytes_equal_to_original=bool(exact) if candidate_geometry else None,
            maximum_candidate_point_difference=maximum if candidate_geometry else None))
    return dict(faces=faces, native_facing_method_used=True, actual_clone_RNA_readback=True,
        candidate_comparison_executed=candidate_geometry is not None,
        all_candidate_bytes_equal_to_original=all(r["candidate_bytes_equal_to_original"] for r in faces) if candidate_geometry else None,
        late_evaluated_source_reads=False, inside_snapshot_timer=False)


def facing_fingerprints(receipt):
    return [(r["face"],r["source_objects"],r["fields"]) for r in receipt["faces"]]


def enable_existing_bulk(capture, boundary):
    """Seed the unchanged production cleanup before its first owned snapshot."""
    if capture.clones or capture.tiles or capture.tile_geometry or any(
            hasattr(capture, field) for field in ("_speed_original_objects", "_speed_original_meshes")):
        raise RuntimeError("Enable existing bulk cleanup exactly once before the first snapshot")
    capture.bulk_cleanup = True
    capture._speed_original_objects = set(boundary["objects"])
    capture._speed_original_meshes = set(boundary["meshes"])


def clear_existing_bulk(capture, boundary, *, method, objects, meshes, check_boundary):
    """Adapt exact speed_capture.clear_tiles; do not copy its ownership logic."""
    check_boundary(capture, boundary)
    if (not getattr(capture, "bulk_cleanup", False) or
            capture._speed_original_objects != set(boundary["objects"]) or
            capture._speed_original_meshes != set(boundary["meshes"])):
        raise RuntimeError("Existing bulk cleanup lost its frozen original ID sets")
    names = set(capture.clones)
    if capture.tiles or capture.tile_geometry or (names and names != set(capture.sources)) or any(
            set(getattr(capture, field)) != names for field in ("matrices", "points", "triangles")):
        raise RuntimeError("Untiled full snapshot required before existing bulk cleanup")
    before_objects = {value.as_pointer() for value in objects}
    before_meshes = {value.as_pointer() for value in meshes}
    owned_objects = {value.as_pointer() for value in capture.clones.values()}
    owned_meshes = {value.data.as_pointer() for value in capture.clones.values()}
    # This is the unchanged, source-pinned production method. It preflights
    # every object/mesh, deletes objects, proves users0, then deletes meshes.
    method(capture)
    if ({value.as_pointer() for value in objects} != before_objects-owned_objects or
            {value.as_pointer() for value in meshes} != before_meshes-owned_meshes or capture.clones):
        raise RuntimeError("Existing bulk cleanup did not remove exactly the owned IDs")
    capture.matrices = {}; capture.points = {}; capture.triangles = {}
    capture.coordinate_matrices = {}; capture.phase = None; capture.face = None
    check_boundary(capture, boundary)
    return dict(removed_objects=len(owned_objects), removed_meshes=len(owned_meshes),
        strategy="existing_speed_capture.clear_tiles", original_method_reused=True,
        exact_remaining_object_and_mesh_ids_checked=True, same_full_inventory_and_session=True,
        tiled_objects_present=False)


class SnapshotProfiler:
    """One bounded six-arm transaction on one full native capture."""
    def __init__(self, capture, out, *, item, source_ref, source_files, snapshot,
                 boundary, check_boundary, cleanup, describe, verify, callbacks,
                 geometry_key, boundary_key, expected_sources=170, expected_contexts=78,
                 clock=time.monotonic, profiler_factory=cProfile.Profile, native_execution=False,
                 cleanup_strategy="assembly_individual_control", geometry_strategy="original_float64_read",
                 facing_audit=None):
        self.capture, self.out, self.item = capture, Path(out), item
        self.source_ref, self.source_files, self.snapshot = source_ref, source_files, snapshot
        self.boundary, self.check, self.cleanup, self.describe, self.verify = boundary, check_boundary, cleanup, describe, verify
        self.callbacks, self.geometry_key, self.boundary_key = callbacks, geometry_key, boundary_key
        self.expected_sources, self.expected_contexts = expected_sources, expected_contexts
        self.clock, self.profiler_factory = clock, profiler_factory
        self.native_execution, self.stage = native_execution, "initialization"
        self.cleanup_strategy = cleanup_strategy
        self.geometry_strategy, self.facing_audit = geometry_strategy, facing_audit

    def _identity(self):
        self.check(self.capture, self.boundary)
        if (len(self.capture.sources), len(self.capture.cases)) != (self.expected_sources, self.expected_contexts):
            raise RuntimeError("Exact full source/context inventory required")

    def run(self):
        try:
            return self._run()
        except BaseException as error:
            failure = dict(stage=self.stage, error=repr(error)[:4096], native_execution=self.native_execution)
            try:
                if self.capture.clones: failure["owned_cleanup"] = self.cleanup(self.capture, self.boundary)
            except BaseException as cleanup_error:
                failure["cleanup_error"] = repr(cleanup_error)[:4096]
            try: write_json(self.out/"FAILURE.json", failure)
            except BaseException as receipt_error:
                if hasattr(error, "add_note"): error.add_note("Profiler failure receipt: "+repr(receipt_error))
            raise

    def _run(self):
        arms, pairs, repeated, facing_arms, facing_pairs, repeated_facings = [], [], {}, [], [], {}
        for occurrence, phase in enumerate(PHASES):
            frame = self.item["frames"][phase]
            bare = None
            for mode in ("bare", "profiled"):
                self._identity()
                if self.capture.clones: raise RuntimeError("Fresh empty clone inventory required before every arm")
                index = len(arms); stem = "arm_"+str(index).zfill(2)+"_"+mode
                self.stage = stem+"_snapshot"
                profiler = self.profiler_factory() if mode == "profiled" else None
                began = self.clock()
                if profiler is None: self.snapshot(self.capture, frame)
                else: profiler.runcall(self.snapshot, self.capture, frame)
                elapsed = self.clock()-began
                self._identity()
                numeric = self.describe(self.capture)
                row = dict(index=index, occurrence=occurrence, mode=mode, phase=phase, source_frame=frame,
                    source_ref=self.source_ref, source_files=self.source_files, snapshot_wall_seconds=elapsed,
                    includes_profiler_overhead=profiler is not None, cleanup_and_guard_in_snapshot_timer=False,
                    numeric=numeric["receipt"], native_execution=self.native_execution)
                row["geometry_strategy"] = self.geometry_strategy
                row["actual_geometry_function"] = {key:value for key,value in
                    _function_row(self.geometry_key,(0,0,0.,0.,{})).items() if key in ("file","line","function")}
                if self.facing_audit: row["facings_file"] = stem+"_facings.json"
                if profiler is not None:
                    row["profile"] = profile_report(profiler, self.out/(stem+"_snapshot.pstats"),
                        callbacks=self.callbacks, geometry_key=self.geometry_key)
                    pairs.append(dict(occurrence=occurrence, phase=phase, source_frame=frame,
                        bare_seconds=arms[-1]["snapshot_wall_seconds"], profiled_wall_seconds=elapsed,
                        numeric=compare_numeric(bare, numeric)))
                    row["same_phase_pair_comparison"] = pairs[-1]
                else: bare = numeric
                if occurrence == 0: repeated[mode] = numeric["receipt"]
                elif occurrence == 2: row["phase96_repeat"] = compare_receipts(repeated[mode], numeric["receipt"])
                # Numeric/profile evidence is durable before any removal, final
                # source guard or later phase can fail. No raw geometry archive.
                write_json(self.out/(stem+".json"), row)
                arms.append(row)
                if self.facing_audit:
                    self.stage = stem+"_facings"
                    facings = self.facing_audit(self.capture)
                    write_json(self.out/row["facings_file"], facings)
                    facing_row = dict(arm=index, phase=phase, mode=mode, file=row["facings_file"],
                        sha256=sha_file(self.out/row["facings_file"]), receipt=facings)
                    facing_arms.append(facing_row)
                    if occurrence == 0: repeated_facings[mode] = facing_fingerprints(facings)
                    elif occurrence == 2: facing_row["phase96_repeat_exact"] = repeated_facings[mode] == facing_fingerprints(facings)
                    if mode == "bare": bare_facings = facing_fingerprints(facings)
                    else: facing_pairs.append(dict(occurrence=occurrence, phase=phase,
                        exact_all8_facing_numeric_fingerprints_equal=bare_facings == facing_fingerprints(facings)))
                    if facings["all_candidate_bytes_equal_to_original"] is False:
                        raise RuntimeError("Native float geometry differs from original at an actual facing")
                self.stage = stem+"_cleanup"
                cleanup_profile = self.profiler_factory() if mode == "profiled" else None
                cleanup_began = self.clock()
                if cleanup_profile is None: removed = self.cleanup(self.capture, self.boundary)
                else: removed = cleanup_profile.runcall(self.cleanup, self.capture, self.boundary)
                cleanup_seconds = self.clock()-cleanup_began
                cleanup_row = dict(arm=index, phase=phase, mode=mode, seconds=cleanup_seconds,
                    strategy=self.cleanup_strategy,
                    includes_profiler_overhead=cleanup_profile is not None, owned_cleanup=removed,
                    snapshot_profiler_includes_cleanup=False)
                if cleanup_profile is not None:
                    cleanup_row["profile"] = profile_report(cleanup_profile, self.out/(stem+"_cleanup.pstats"),
                        callbacks=self.callbacks, geometry_key=self.geometry_key, boundary_key=self.boundary_key)
                write_json(self.out/(stem+"_cleanup.json"), cleanup_row)
                row["cleanup"] = cleanup_row
                del numeric
            del bare
        self._identity()
        self.stage = "final_source_guard"
        began = self.clock(); guard = self.verify(self.capture); guard_seconds = self.clock()-began
        result = dict(schema="cat-full-staged-snapshot-profile/1", source_ref=self.source_ref,
            source_files=self.source_files, phases=list(PHASES), snapshot_calls=len(arms),
            source_objects=self.expected_sources, contexts=self.expected_contexts,
            single_full_constructor_and_session=True, arms=arms, pairs=pairs,
            final_source_guard=guard, final_source_guard_seconds=guard_seconds,
            cleanup_strategy=self.cleanup_strategy,
            geometry_strategy=self.geometry_strategy, facing_arms=facing_arms, facing_pairs=facing_pairs,
            final_clones_empty=not self.capture.clones, rgb_rendered=False, source_saved=False,
            persistent_cache=False, installed=False, complete_bank=False,
            native_execution=self.native_execution, pixel_fidelity_qualified=False,
            limits="Six snapshots only. Profiled timings include instrumentation; bare timings do not. Constructor and final guard are separate. Cumulative source-error counter is not a staged-only measurement.")
        write_json(self.out/"PROFILE.json", result)
        return result


def main():
    parser = argparse.ArgumentParser()
    for key in ("start-token", "out", "scratch"): parser.add_argument("--"+key, required=True, type=Path)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--bulk-cleanup", action="store_true")
    parser.add_argument("--native-float-geometry", action="store_true")
    parser.add_argument("--cache", type=Path, default=ROOT/"_work/cataphract-fast-export-20261102/prepared/references.cpr")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sources = committed_sources(args.source_ref)
    import assembly_probe as assembly
    budget = validate_budget(assembly.await_budget(args.start_token))
    import bpy
    import selective
    from guard_cache import ReadOnlyImageHashScope
    from source_refs import load_prepared
    out, scratch = args.out.resolve(), args.scratch.resolve()
    if (not out.is_relative_to((ROOT/"_work/cataphract-fast-export-20261102").resolve())
            or out == (ROOT/"_work/cataphract-fast-export-20261102").resolve()
            or not scratch.is_relative_to((ROOT/"_work/cataphract-full-variants-20261028").resolve())
            or scratch == (ROOT/"_work/cataphract-full-variants-20261028").resolve()
            or not args.cache.resolve().is_relative_to((ROOT/"_work/cataphract-fast-export-20261102").resolve())):
        raise ValueError("Owned profiler output/scratch/preparation paths required")
    for directory in (out, scratch):
        directory.mkdir(parents=True, exist_ok=True)
        if any(directory.iterdir()): raise ValueError("Retain previous evidence; choose empty profiler directories")
    staged, loadout = selective.staged, sys.modules["loadout"]
    if Path(loadout.__file__).resolve() != (assembly.FROZEN/"loadout.py").resolve():
        raise RuntimeError("Original registered full constructor loadout required")
    item = next(x for x in json.loads((assembly.FROZEN/"inputs.json").read_text(encoding="utf-8"))["actions"] if x["action"] == "lance_walk")
    def refuse_discovery(): raise RuntimeError("Profiler requires an existing verified prepared-reference cache HIT")
    began = time.monotonic()
    prepared, preparation = load_prepared(args.cache, ROOT, loadout, discovery_context_factory=refuse_discovery)
    if preparation["hit"] is not True: raise RuntimeError("Prepared-reference cache HIT required")
    preparation_seconds = time.monotonic()-began
    Full = assembly.full_capture_class(staged)
    geometry = staged._world_geometry
    if args.native_float_geometry:
        from native_geometry import NativeFloatGeometrySnapshot, world_geometry
        Full = geometry_capture_class(Full, native_float=True, mixin=NativeFloatGeometrySnapshot)
        geometry = world_geometry
    began = time.monotonic(); capture = Full(item, scratch/"full", prepared=prepared)
    constructor_seconds = time.monotonic()-began
    identity = lambda:(bpy.data.filepath, tuple((s.name, s.as_pointer()) for s in bpy.data.scenes))
    boundary = assembly.freeze_snapshot_boundary(capture, objects=bpy.data.objects, meshes=bpy.data.meshes, main_identity=identity)
    callbacks = callback_expectations(capture)
    if callbacks["callbacks"] != 64: raise RuntimeError("Expected exactly64 native lance-walk carrier callbacks")
    write_json(out/"CONSTRUCTION.json", dict(source_ref=args.source_ref, source_files=sources,
        preparation=preparation, preparation_seconds=preparation_seconds, constructor_seconds=constructor_seconds,
        original_full_constructor=True, session_verify_inside_constructor=True, separate_initial_guard_called=False,
        source_objects=len(capture.sources), contexts=len(capture.cases), carrier_callbacks=callbacks["callbacks"],
        job_commit_limit_bytes=budget, no_render_called=True))
    def check(c, b): assembly.assert_snapshot_boundary(c, b, identity)
    if args.bulk_cleanup:
        enable_existing_bulk(capture, boundary)
        production_cleanup = staged.efficient.speed_capture.LowMemoryCapture.clear_tiles
        def cleanup(c, b): return clear_existing_bulk(c, b, method=production_cleanup,
            objects=bpy.data.objects, meshes=bpy.data.meshes, check_boundary=check)
    else:
        def cleanup(c, b): return assembly.clear_owned_snapshot(c, b,
            objects=bpy.data.objects, meshes=bpy.data.meshes, main_identity=identity)
    def verify(c):
        with ReadOnlyImageHashScope(loadout.n, scene_identity=identity) as scope: result = c.verify()
        return dict(result=result, memo_enabled=True, memo=scope.report())
    runner = SnapshotProfiler(capture, out, item=item, source_ref=args.source_ref, source_files=sources,
        snapshot=staged.StagedNativeCapture.snapshot, boundary=boundary, check_boundary=check, cleanup=cleanup,
        describe=lambda c:describe_numeric(c, staged._world_geometry), verify=verify, callbacks=callbacks,
        geometry_key=code_key(geometry), boundary_key=code_key(assembly.assert_snapshot_boundary),
        native_execution=True, cleanup_strategy="existing_speed_capture_bulk" if args.bulk_cleanup else "assembly_individual_control",
        geometry_strategy="native_float32_read_promote_float64" if args.native_float_geometry else "original_float64_read",
        facing_audit=lambda c:audit_facings(c, original_geometry=staged._world_geometry,
            candidate_geometry=geometry if args.native_float_geometry else None))
    result = runner.run()
    if committed_sources(args.source_ref) != sources: raise RuntimeError("Profiler source inputs changed during run")
    write_json(out/"NATIVE_COMPLETE.json", dict(schema="cat-full-staged-snapshot-profile-native/1",
        profile="PROFILE.json", sha256=sha_file(out/"PROFILE.json"), native_execution=True,
        job_commit_limit_bytes=budget, snapshot_calls=result["snapshot_calls"], source_ref=args.source_ref,
        source_files=sources, source_guard_passed=True, helper_inputs_unchanged=True,
        cleanup_strategy=result["cleanup_strategy"],
        geometry_strategy=result["geometry_strategy"],
        all8_facing_native_float_bit_gate=(len(result["facing_arms"]) == 6 and all(
            row["receipt"]["all_candidate_bytes_equal_to_original"] for row in result["facing_arms"])) if args.native_float_geometry else None,
        rgb_rendered=False, persistent_cache=False, installed=False))
    print(json.dumps(dict(out=str(out), snapshot_calls=result["snapshot_calls"], native_execution=True,
                         rgb_rendered=False, persistent_cache=False)), flush=True)


if __name__ == "__main__": main()
