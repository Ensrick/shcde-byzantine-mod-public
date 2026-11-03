"""One saved lance-walk Scene contract; no constructor, snapshot or renderer.

The isolated process owns the loaded Main until exit. File bytes are bookended;
no claim of a returned factory Main or a live post-constructor Scene is made.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
INPUTS = ROOT / "art/cataphract/production/full_variants_20261028/inputs.json"
MAX_JOB_BYTES = 2 * 2**30
AUDIT_PATHS = ("art/cataphract/production/first_test_20261022/source_fit.py",
    "art/cataphract/production/full_variants_20261028/loadout.py",
    "art/cataphract/production/full_variants_20261028/capture.py",
    "art/hoplite/sprites/render_sprites.py")


def need(value, message):
    if not value: raise RuntimeError(message)


def file_signature(path):
    digest = hashlib.sha256()
    before = path.stat()
    with path.open("rb") as stream:
        for value in iter(lambda: stream.read(2**20), b""): digest.update(value)
    after = path.stat()
    need((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns),
        "Saved source changed while hashing")
    return dict(bytes=after.st_size, sha256=digest.hexdigest())


def source_item():
    row = next(row for row in json.loads(INPUTS.read_text(encoding="utf-8"))["actions"] if row["action"] == "lance_walk")
    relative = PurePosixPath(row["scene"])
    need(not relative.is_absolute() and ".." not in relative.parts and str(relative).startswith("art/cataphract/"),
        "Exact committed lance-walk source path required")
    return row, (ROOT / str(relative)).resolve()


def inspect_saved_scene(bpy, path, item, stage):
    from shield_frozen_extract import scene_contract
    need(bpy.app.background and bpy.app.version == (4, 4, 0) and bpy.app.build_hash == b"05377985c527",
        "Exact background Blender4.4.0/05377985c527 required")
    before = file_signature(path)
    need(before == dict(bytes=item["source_bytes"], sha256=item["sha256"]), "Saved scene bytes/SHA differ from committed input")
    stage("before_saved_scene_open", source_bytes=before["bytes"])
    # Background file open restores its saved active Scene. Disable embedded
    # script execution; no frame_set/depsgraph/update/evaluation is requested.
    bpy.ops.wm.open_mainfile(filepath=str(path), use_scripts=False)
    stage("after_saved_scene_open")
    need(Path(bpy.data.filepath).resolve() == path.resolve(), "Native opened source filepath differs")
    contract = scene_contract(bpy.context.scene)
    counts = {name: len(getattr(bpy.data, name)) for name in
        ("scenes", "objects", "meshes", "materials", "images", "armatures", "actions", "libraries", "collections")}
    after = file_signature(path)
    need(after == before, "Original saved scene file changed")
    return dict(complete=True, source_file_before=before, source_file_after=after, original_file_unchanged=True,
        saved_active_scene_contract=contract, loaded_data_counts=counts,
        loaded_object_types=dict(Counter(ob.type for ob in bpy.data.objects)),
        source_actor_loaded_without_constructor=True,
        constructor_live_scene_verified=False, factory_main_return_claimed=False,
        explicit_evaluation_calls=0, snapshots=0, render_attempts=0, saves=0,
        load_options=dict(use_scripts=False, load_ui="Blender default; saved active Scene"),
        scope="Saved active Scene only; native file-open internals may update data. No explicit evaluation or constructor.")


def main():
    parser = argparse.ArgumentParser()
    for name in ("out", "start-token"): parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--source-ref", required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    from hybrid_batch_probe import pin_sources, source_paths, current_memory_sampler, StageLog
    from execution_inputs import ExecutionInputs
    from material_probe import await_start
    paths = source_paths() + [Path(__file__), HERE / "shield_frozen_extract.py", *(ROOT / name for name in AUDIT_PATHS)]
    pins = pin_sources(args.source_ref, paths=paths)
    execution = ExecutionInputs(ROOT, args.source_ref, "lance_walk")
    await_start(args.start_token)
    budget = json.loads(args.start_token.read_text(encoding="utf-8"))["jobCommitLimitBytes"]
    need(type(budget) is int and 0 < budget <= MAX_JOB_BYTES, "Saved-scene probe requires at most2GiB hard Job")
    sample, startup = current_memory_sampler()
    need(sample()["job_limit_bytes"] == budget, "Actual saved-scene Job differs from START")
    out = args.out.resolve(); work = (ROOT / "_work/cataphract-fast-export-20261102").resolve()
    need(out != work and out.is_relative_to(work), "Owned saved-scene output required")
    out.mkdir(parents=True, exist_ok=True)
    need(not any(out.iterdir()), "Preserve prior saved-scene evidence")
    item, path = source_item()
    import bpy
    stages = StageLog(out / "stages.jsonl", sample)
    result = dict(schema="cat-saved-scene-contract/1", complete=False, errors=[], source_ref=args.source_ref,
        action="lance_walk", source_path=str(path), hard_job_bytes=budget, memory_startup=startup,
        runtime=dict(version=list(bpy.app.version), build_hash=bpy.app.build_hash.decode("ascii")),
        source_actor_loaded_without_constructor=False, promoted=False, quality_equivalence_verified=False)
    began = time.monotonic()
    try: result.update(inspect_saved_scene(bpy, path, item, stages))
    except BaseException as error:
        result["errors"].append(repr(error)); result["traceback"] = traceback.format_exc()[-16384:]
    finally:
        try:
            result["file_final"] = file_signature(path)
            need(result["file_final"] == dict(bytes=item["source_bytes"], sha256=item["sha256"]), "Saved source final SHA differs")
            execution.verify("saved-scene-final")
            need(pin_sources(args.source_ref, paths=paths) == pins, "Saved-scene code pins changed")
        except BaseException as error:
            result["complete"] = False; result["errors"].append("bookend: " + repr(error))
        result.update(source_files=pins, execution_inputs=execution.receipt(), total_seconds=time.monotonic() - began,
            stage_memory=stages.summary(), process_lifetime_scope="Loaded Main retained until isolated process exit")
        stages.close()
        raw = json.dumps(result, indent=2, allow_nan=False).encode("utf-8")
        need(len(raw) <= 512 * 1024, "Saved-scene receipt exceeds512KiB")
        (out / "SOURCE_SCENE.json").write_bytes(raw + b"\n")
    need(result["complete"], "Saved-scene inspection failed; inspect SOURCE_SCENE.json")


if __name__ == "__main__": main()
