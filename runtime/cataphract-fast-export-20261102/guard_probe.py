"""One native actor, two complete source guards, no snapshot or GPU draw.

The candidate memo lives only around one synchronous read-only verify call.
Every logical check and the original decoded-buffer eviction scope remain.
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
FROZEN = ROOT/"art/cataphract/production/full_variants_20261028"
GUARD_REF = "37e1a8dd3"
EXPECTED_IMAGE_CHECKS = 246


def split_guard(result):
    """Exclude only the known changing diagnostic; compare every source field."""
    result = copy.deepcopy(result)
    diagnostics = result.pop("cache_only_candidate")
    if not isinstance(diagnostics, dict) or not diagnostics.get("image_scopes"):
        raise RuntimeError("Existing native guard eviction diagnostics are required")
    return result, diagnostics


def measure_guards(capture, native, scope_class, scene_identity):
    original, scene = native.sha_image, scene_identity()
    start = time.monotonic()
    baseline, baseline_diagnostics = split_guard(capture.verify())
    baseline_seconds = time.monotonic()-start
    if native.sha_image is not original or scene_identity() != scene:
        raise RuntimeError("Original guard changed hash adapter or Main/scene identity")
    memo = scope_class(native, scene_identity=scene_identity)
    start = time.monotonic()
    with memo:
        candidate, candidate_diagnostics = split_guard(capture.verify())
    candidate_seconds = time.monotonic()-start
    report = memo.report()
    baseline_scope = baseline_diagnostics["image_scopes"][-1]
    candidate_scope = candidate_diagnostics["image_scopes"][-1]
    counts = [baseline_scope["original_hash_calls"], candidate_scope["original_hash_calls"],
              report["logical_hash_calls"]]
    checks = dict(source_guard_keys_exact=set(baseline) == set(candidate),
        source_guard_values_exact=baseline == candidate,
        every_logical_image_check_preserved=all(n == EXPECTED_IMAGE_CHECKS for n in counts),
        original_hash_adapter_restored=native.sha_image is original,
        main_scene_identity_unchanged=scene_identity() == scene,
        memo_references_released=report["retained_image_references"] == 0,
        no_cross_phase_cache=report["cross_phase_cache"] is False,
        original_checks_not_skipped=report["original_hash_calls"]+report["reused_hash_calls"]
            == report["logical_hash_calls"],
        no_render_rows=len(capture.rows) == 0)
    return dict(checks=checks, passed=all(checks.values()), baseline=baseline, candidate=candidate,
        baseline_diagnostics=baseline_diagnostics, candidate_diagnostics=candidate_diagnostics,
        baseline_seconds=baseline_seconds, candidate_seconds=candidate_seconds,
        elapsed_ratio=baseline_seconds/candidate_seconds if candidate_seconds else None,
        expected_logical_image_checks=EXPECTED_IMAGE_CHECKS, guard_scope=report,
        native_performance_measured=True, quality_or_full_budget_qualified=False)


def pin_file(path, source_ref):
    canonical = subprocess.check_output(["git", "-C", str(ROOT), "show", source_ref+":"+
        path.relative_to(ROOT).as_posix()], creationflags=subprocess.CREATE_NO_WINDOW)
    data = path.read_bytes()
    if data.replace(b"\r\n", b"\n") != canonical:
        raise RuntimeError("Guard pilot source differs from its committed pin: "+path.name)
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    for name in ("start-token", "out", "scratch"):
        parser.add_argument("--"+name, required=True, type=Path)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--cache", type=Path,
                        default=ROOT/"_work/cataphract-fast-export-20261102/prepared/references.cpr")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0, str(HERE))
    from material_probe import await_start
    await_start(args.start_token)
    import bpy
    from selective import SelectiveCapture
    from source_refs import load_prepared
    from guard_cache import ReadOnlyImageHashScope
    from view_probe import committed_helpers, helper_hashes, verified_preparation
    out, scratch, cache = args.out.resolve(), args.scratch.resolve(), args.cache.resolve()
    work, fast = (ROOT/"_work").resolve(), (ROOT/"_work/cataphract-fast-export-20261102").resolve()
    native_work = (work/"cataphract-full-variants-20261028").resolve()
    if (out == work or not out.is_relative_to(work) or scratch == native_work
            or not scratch.is_relative_to(native_work) or out == scratch
            or out.is_relative_to(scratch) or scratch.is_relative_to(out) or not cache.is_relative_to(fast)):
        raise ValueError("Separate owned project output/native scratch and prepared cache required")
    if not re.fullmatch("[0-9a-f]{40}", args.source_ref):
        raise ValueError("Full committed worker/helper source reference required")
    for path in (out, scratch):
        if path.exists() and any(path.iterdir()):
            raise ValueError("Retain prior evidence; use empty owned output and scratch")
        path.mkdir(parents=True, exist_ok=True)
    own_sha = pin_file(Path(__file__).resolve(), args.source_ref)
    guard_path = HERE/"guard_cache.py"
    guard_sha = pin_file(guard_path, GUARD_REF)
    if pin_file(guard_path, args.source_ref) != guard_sha:
        raise RuntimeError("Declared source does not contain the approved guard helper")
    helpers = committed_helpers(args.source_ref)
    loadout = sys.modules["loadout"]
    if Path(loadout.__file__).resolve() != FROZEN/"loadout.py":
        raise RuntimeError("Actual registered native loadout required")
    began = time.monotonic()
    identity = lambda: (bpy.data.filepath, tuple((s.name, s.as_pointer()) for s in bpy.data.scenes))
    prepared, preparation = verified_preparation(load_prepared, cache, ROOT, loadout, identity)
    item = next(x for x in json.loads((FROZEN/"inputs.json").read_text(encoding="utf-8"))["actions"]
                if x["action"] == "lance_walk")
    construction = time.monotonic()
    capture = SelectiveCapture(item, scratch, selected=["horse_Bay"], prepared=prepared)
    construction_seconds = time.monotonic()-construction
    if capture.rows or capture.tiles or capture.clones:
        raise RuntimeError("Guard-only control must not snapshot, stage tiles or draw")
    measured = measure_guards(capture, loadout.n, ReadOnlyImageHashScope, identity)
    if (helper_hashes() != helpers or pin_file(Path(__file__).resolve(), args.source_ref) != own_sha
            or pin_file(guard_path, GUARD_REF) != guard_sha):
        raise RuntimeError("Executed guard pilot inputs changed")
    result = dict(schema="cat-fast-native-guard-probe/1", source_ref=args.source_ref,
        source_files=helpers, worker_sha256=own_sha, guard_helper_ref=GUARD_REF,
        guard_helper_sha256=guard_sha, selected_cases=["horse_Bay"], action="lance_walk",
        preparation=preparation, construction_seconds=construction_seconds,
        total_seconds=time.monotonic()-began, measurement=measured,
        original_guard_entry="Unchanged capture.verify, including existing ScopedImageBuffers",
        candidate_guard_entry="ReadOnlyImageHashScope outside unchanged capture.verify",
        snapshots=0, render_calls=0, installed=False, complete_bank=False,
        limits="One no-render actor/source guard. Does not establish native sprite fidelity, all-action lifetime behavior or45-minute full export.")
    (out/"GUARD.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(dict(guard=str(out/"GUARD.json"), checks=measured["checks"],
        baseline_seconds=measured["baseline_seconds"], candidate_seconds=measured["candidate_seconds"],
        image_checks=measured["guard_scope"])), flush=True)
    if not measured["passed"]:
        raise RuntimeError("Guard pilot failed; inspect preserved GUARD.json")


if __name__ == "__main__": main()
