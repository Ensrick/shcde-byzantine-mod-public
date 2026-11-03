"""Finite 32/63-context experiment on one immutable native pose snapshot.

Legacy CLY1 packets are evidence, never a bank or installation. Boundary views
also get singleton references. Those references change film coordinates and
sampling, so numerical differences are diagnostics, not a fidelity verdict.
The owning supervisor supplies actual process/Job/host memory measurements.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FROZEN = ROOT / "art/cataphract/production/full_variants_20261028"
FILM_PIXELS, OUTPUT_PIXELS, REFERENCE_PIXELS = 4*1024*1024, 8*1024*1024, 2*1024*1024
CAPACITIES = (32, 63)
DEFAULT_CASES = tuple("core_"+armor+"_"+finish+black
    for armor in ("lamellar", "scale") for finish in ("steel", "fire_gilded")
    for black in ("", "_black")) + ("horse_Bay", "horse_White")
HELPERS = tuple(HERE/name for name in ("capacity_probe.py", "view_batch.py", "selective.py",
    "snapshot.py", "buffers.py", "source_refs.py", "prepared_refs.py", "material_probe.py",
    "view_probe.py", "samefilm_probe.py")) + tuple(
    HERE.parent/"cataphract-export-speed-20261029"/name for name in
    ("system_probe.py", "efficient_capture.py", "redundant_writes.py", "speed_capture.py")) + tuple(
    HERE.parent/"cataphract-low-memory-pilot-20261029"/name for name in ("cache_capture.py", "policy.py"))


def pin_sources(source_ref):
    """Pin worker and inherited runtime adapters; preparation pins art inputs."""
    hashes = {}
    for path in HELPERS:
        relative = path.relative_to(ROOT).as_posix()
        canonical = subprocess.check_output(["git", "-C", str(ROOT), "show", source_ref+":"+relative],
            creationflags=subprocess.CREATE_NO_WINDOW)
        raw = path.read_bytes()
        if raw.replace(b"\r\n", b"\n") != canonical:
            raise RuntimeError("Uncommitted capacity helper differs: "+relative)
        hashes[relative] = hashlib.sha256(raw).hexdigest()
    return hashes


def source_hashes():
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in HELPERS}


def preflight(capture, planner):
    """Plan actual native crops, with fixed film/output/reference limits."""
    entries = list(capture.entry_views)
    expected = {(case, face) for case in capture.base_cases for face in range(8)}
    if not 1 <= len(capture.base_cases) <= 10 or set(capture.entry_views.values()) != expected:
        raise ValueError("One to ten cases and every native facing must be staged exactly once")
    if len(entries) != len(expected):
        raise ValueError("Duplicate staged native case/facing")
    if capture.max_pixels != FILM_PIXELS or capture.max_output_pixels != OUTPUT_PIXELS:
        raise ValueError("Capacity experiment has fixed four/eight-megapixel bounds")
    boxes = capture._boxes(entries)
    pixels = sum(w*h for _, _, w, h in boxes.values())
    if set(boxes) != set(entries) or pixels > OUTPUT_PIXELS:
        raise ValueError("Actual requested native crops exceed retained-pixel coverage/bound")
    plans = {cap: planner(boxes, width=capture.tile_width, max_pixels=FILM_PIXELS, max_entries=cap)
             for cap in CAPACITIES}
    # First/last views of every real group exercise near/far context boundaries.
    references = list(dict.fromkeys(entry for cap in CAPACITIES for plan in plans[cap]
        for entry in (plan.placements[0][0], plan.placements[-1][0])))
    if len(references) > 10 or sum(boxes[e][2]*boxes[e][3] for e in references) > REFERENCE_PIXELS:
        raise ValueError("Boundary references exceed ten views/two-megapixel evidence bound")
    return boxes, plans, references


def checked_coverage(rendered, expected):
    """Every actual packet must have nonzero alpha and finite covered depth."""
    import numpy as np
    if set(rendered) != set(expected):
        raise RuntimeError("Actual packet coverage differs from requested native views")
    rows = []
    for pair, (packet, info, arrays) in sorted(rendered.items()):
        rgba, depth, team = arrays
        if (rgba.ndim != 3 or rgba.shape[2] != 4 or depth.shape != rgba.shape[:2]
                or team.shape != depth.shape or any(a.dtype != np.float32 for a in arrays)):
            raise RuntimeError("Native crop field layout changed")
        if info.get("case") != pair[0] or info.get("facing") != pair[1]:
            raise RuntimeError("Native packet identity differs from its returned view")
        covered = rgba[:, :, 3] > 0
        if (not packet or not np.any(covered) or not np.isfinite(rgba).all()
                or not np.isfinite(team).all() or not np.isfinite(depth[covered]).all()
                or np.any(depth[covered] <= 0) or np.any(depth[covered] >= 65.534)):
            raise RuntimeError("Empty/invalid native coverage: "+str(pair))
        rows.append(dict(case=pair[0], face=pair[1], covered_pixels=int(covered.sum()),
                         width=rgba.shape[1], height=rgba.shape[0], bytes=len(packet)))
    return rows


def staged_allocations(capture, data):
    """Real RNA ownership counts; these are not memory or kernel-set counts."""
    contexts = []
    for entry, lights in sorted(capture.tile_lights.items()):
        collection = capture.tile_collections[entry]
        contexts.append(dict(entry=entry, objects=len(capture.tiles[entry]),
            collection=collection.name, collection_objects=len(collection.objects),
            lights=[dict(name=light.name, hidden=bool(light.hide_render),
                receiver=(light.light_linking.receiver_collection.name
                          if light.light_linking.receiver_collection else None),
                blocker=(light.light_linking.blocker_collection.name
                         if light.light_linking.blocker_collection else None)) for light in lights]))
    return dict(blender_datablocks={name: len(getattr(data, name)) for name in
        ("objects", "meshes", "materials", "lights", "collections", "images")},
        cloned_objects=len(capture.clones), shared_pose_meshes=len(capture.tile_geometry),
        staged_contexts=len(contexts), staged_light_objects=sum(len(v) for v in capture.tile_lights.values()),
        contexts=contexts, kernel_receiver_blocker_set_counts="Not exposed by this RNA receipt")


def scan_logs(paths):
    """Bounded in-flight scan; native stdio may flush again after this returns."""
    rows = []
    for path in paths:
        if not path.exists():
            rows.append(dict(path=str(path), exists=False)); continue
        size = path.stat().st_size
        if size > 16*1024*1024:
            raise RuntimeError("Pilot log exceeds bounded warning-scan size")
        raw = path.read_bytes()
        matches = [line for line in raw.decode("utf-8", errors="replace").splitlines()
            if any(word in line.lower() for word in
                ("warning", "error", "too many", "overflow", "light linking", "light-link"))]
        rows.append(dict(path=str(path), exists=True, bytes=len(raw),
            sha256=hashlib.sha256(raw).hexdigest(), matching_lines=matches))
    return dict(logs=rows, in_flight_only=True, postexit_full_log_scan_required=True,
                zero_link_set_loss_qualified=False)


def run_capacities(capture, out, planner, compare, *, allocation=lambda: {}):
    """Use one existing snapshot; restore caller capacity even on render failure."""
    import numpy as np
    boxes, plans, references = preflight(capture, planner)
    expected = set(capture.entry_views.values())
    ref_pairs = {capture.entry_views[e] for e in references}
    paths, passes, comparisons = {}, [], []
    original_capacity = capture.max_contexts
    try:
        for cap in CAPACITIES:
            capture.max_contexts = cap
            started, calls = time.monotonic(), capture.diagnostics()["render_calls"]
            rendered = capture.batch_faces()
            try:
                batched = time.monotonic()
                coverage = checked_coverage(rendered, expected)
                diagnostics = copy.deepcopy(capture.diagnostics())
                actual = diagnostics["last_batches"]
                planned = [[list(p) for p in plan.placements] for plan in plans[cap]]
                if [row["placements"] for row in actual] != planned:
                    raise RuntimeError("Actual native groups differ from preflight plan")
                packets = []
                for pair, (packet, info, arrays) in sorted(rendered.items()):
                    stem = "capacity_"+str(cap)+"_"+pair[0]+"_f"+str(pair[1])
                    filename = stem+".cly"
                    with (out/filename).open("xb") as stream: stream.write(packet)
                    packets.append(dict(file=filename, sha256=hashlib.sha256(packet).hexdigest(),
                        bytes=len(packet), case=pair[0], face=pair[1], info=info))
                    if pair in ref_pairs:
                        path = out/(stem+".npz")
                        with path.open("xb") as stream:
                            np.savez(stream, rgba=arrays[0], depth=arrays[1], team=arrays[2])
                        paths[cap, pair] = path
                passes.append(dict(capacity=cap, batch_seconds=batched-started,
                    write_seconds=time.monotonic()-batched, coverage=coverage, packets=packets,
                    numpy_returned_bytes=sum(a.nbytes for _, _, arrays in rendered.values() for a in arrays),
                    encoded_bytes=sum(len(p) for p, _, _ in rendered.values()),
                    actual_render_calls=diagnostics["render_calls"]-calls,
                    maximum_reader_numpy_bound_bytes=max(r["width"]*r["height"]*44 for r in actual),
                    batches=actual, allocations=allocation()))
            finally:
                rendered.clear()
                # Loop locals otherwise keep the last crop alive across passes.
                if "arrays" in locals(): del arrays
        # Each reference is an actual singleton render of the SAME snapshot.
        # Load at most one previously written boundary crop at a time.
        for entry in references:
            pair = capture.entry_views[entry]
            capture.max_contexts = 32
            started, calls = time.monotonic(), capture.diagnostics()["render_calls"]
            rendered = capture.batch_faces([pair])
            try:
                coverage = checked_coverage(rendered, {pair})
                reference = rendered[pair][2]
                controls = []
                for cap in CAPACITIES:
                    with np.load(paths[cap, pair], allow_pickle=False) as archive:
                        arrays = tuple(archive[name] for name in ("rgba", "depth", "team"))
                        controls.append(dict(capacity=cap, raw_file=paths[cap, pair].name,
                            fields=compare(arrays, reference)))
                    del arrays
                comparisons.append(dict(entry=entry, case=pair[0], face=pair[1],
                    seconds=time.monotonic()-started, coverage=coverage, controls=controls,
                    actual_render_calls=capture.diagnostics()["render_calls"]-calls,
                    singleton_batches=copy.deepcopy(capture.diagnostics()["last_batches"]),
                    same_film=False, limits="Singleton relocation changes film/sampling; diagnostic only"))
            finally:
                rendered.clear()
                if "reference" in locals(): del reference
    finally:
        capture.max_contexts = original_capacity
    return dict(passes=passes, boundary_references=comparisons,
        selected_reference_pixels=sum(boxes[e][2]*boxes[e][3] for e in references),
        restored_capacity=capture.max_contexts, actual_render_calls=sum(p["actual_render_calls"] for p in passes),
        independent_reference_render_calls=sum(r["actual_render_calls"] for r in comparisons),
        whole_process_metrics="External supervisor receipt: working set/private/Job/host are separate from NumPy bounds",
        pixel_quality_qualified=False, native_capacity_qualified=False)


def main():
    parser = argparse.ArgumentParser()
    for name in ("start-token", "out", "scratch"):
        parser.add_argument("--"+name, required=True, type=Path)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--cache", type=Path,
        default=ROOT/"_work/cataphract-fast-export-20261102/prepared/references.cpr")
    parser.add_argument("--cases", nargs="+", default=list(DEFAULT_CASES))
    parser.add_argument("--action", default="lance_walk")
    parser.add_argument("--phase", type=int, default=96)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0, str(HERE))
    from material_probe import await_start
    await_start(args.start_token)
    budget = json.loads(args.start_token.read_text(encoding="utf-8"))["jobCommitLimitBytes"]
    if budget > int(5.5*2**30):
        raise RuntimeError("Capacity pilot requires at most a 5.5-GiB hard whole-Job limit")
    if (not re.fullmatch("[0-9a-f]{40}", args.source_ref) or not 1 <= len(args.cases) <= 10
            or len(set(args.cases)) != len(args.cases) or any(k not in DEFAULT_CASES for k in args.cases)
            or args.action != "lance_walk" or args.phase != 96):
        raise ValueError("Explicit committed source and finite retained phase96/native contexts required")
    out, scratch, cache = args.out.resolve(), args.scratch.resolve(), args.cache.resolve()
    work = (ROOT/"_work").resolve()
    native_work = work/"cataphract-full-variants-20261028"
    if (out == work or not out.is_relative_to(work) or scratch == native_work
            or not scratch.is_relative_to(native_work) or out == scratch
            or out.is_relative_to(scratch) or scratch.is_relative_to(out)
            or not cache.is_relative_to(work/"cataphract-fast-export-20261102")):
        raise ValueError("Separate owned numeric output/native scratch and prepared cache required")
    for path in (out, scratch):
        if path.exists() and any(path.iterdir()):
            raise ValueError("Retain previous evidence; use empty owned output/scratch")
        path.mkdir(parents=True, exist_ok=True)
    source_files = pin_sources(args.source_ref)
    # No asset/Blender/NumPy import or preparation precedes the hard-Job gate.
    import bpy
    from view_batch import FaceBatchCapture, plan_batches
    from source_refs import load_prepared
    from view_probe import verified_preparation
    from samefilm_probe import array_comparison, geometry_receipt
    loadout = sys.modules["loadout"]
    if Path(loadout.__file__).resolve() != FROZEN/"loadout.py":
        raise RuntimeError("Actual retained native loadout module required")
    began = time.monotonic()
    identity = lambda: (bpy.data.filepath, tuple((s.name, s.as_pointer()) for s in bpy.data.scenes))
    prepared, preparation = verified_preparation(load_prepared, cache, ROOT, loadout, identity)
    item = next(x for x in json.loads((FROZEN/"inputs.json").read_text(encoding="utf-8"))["actions"]
                if x["action"] == args.action)
    constructed = time.monotonic()
    capture = FaceBatchCapture(item, scratch, selected=args.cases, faces=range(8),
        max_pixels=FILM_PIXELS, max_output_pixels=OUTPUT_PIXELS, prepared=prepared)
    construction_seconds = time.monotonic()-constructed
    guard_before = capture.verify()
    started = time.monotonic()
    capture.snapshot(item["frames"][args.phase])
    snapshot_seconds = time.monotonic()-started
    geometry = geometry_receipt(capture)
    try:
        result = run_capacities(capture, out, plan_batches, array_comparison,
            allocation=lambda: staged_allocations(capture, bpy.data))
        if geometry_receipt(capture) != geometry:
            raise RuntimeError("Capacity experiment changed the immutable posed actor")
        guard_end = capture.verify()
        if source_hashes() != source_files:
            raise RuntimeError("Executed capacity worker/helper bytes changed")
    except BaseException as exc:
        failure = dict(error=repr(exc), capacity_after_failure=capture.max_contexts,
            source_ref=args.source_ref, source_files=source_files, native_capacity_qualified=False)
        try: failure["source_guard_after_failure"] = capture.verify()
        except BaseException as guard_error: failure["source_guard_error"] = repr(guard_error)
        (out/"FAILURE.json").write_text(json.dumps(failure, indent=2), encoding="utf-8")
        raise
    sys.stdout.flush()
    sys.stderr.flush()
    logs = scan_logs([args.start_token.parent/"stdout.log", args.start_token.parent/"stderr.log"])
    result.update(schema="cat-fast-capacity-probe/1", source_ref=args.source_ref,
        source_files=source_files, preparation=preparation, action=args.action, phase=args.phase,
        source_frame=item["frames"][args.phase], selected_cases=args.cases, facings=list(range(8)),
        geometry=geometry, source_guard_before=guard_before, source_guard_after=guard_end,
        construction_seconds=construction_seconds, snapshot_seconds=snapshot_seconds,
        total_seconds=time.monotonic()-began, hard_job_limit_bytes=budget, warnings=logs,
        settings=dict(samples=capture.s.cycles.samples, supersampling=2, threads=capture.s.render.threads),
        complete_bank=False, installed=False, full_budget_qualified=False)
    (out/"MANIFEST.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(dict(manifest=str(out/"MANIFEST.json"), passes=[
        dict(capacity=p["capacity"], views=len(p["coverage"]), calls=p["actual_render_calls"],
             seconds=p["batch_seconds"]) for p in result["passes"]],
        references=len(result["boundary_references"]), restored_capacity=result["restored_capacity"])), flush=True)


if __name__ == "__main__":
    main()
