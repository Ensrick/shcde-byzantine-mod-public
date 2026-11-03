"""Finite constructor-only allocator experiment; no rendering or saved assets.

Default observes only. --image-residency inactive explicitly releases eligible
image buffers; --purge explicitly calls the pinned public oneTBB cleanup once.
The supervisor owns the hard Job, finite timeout, storage and process lifetime.
"""
import argparse
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MAX_JOB = 4*1024**3
SOURCE_OK = "original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged"


def publish(path, result):
    payload = json.dumps(result, indent=2, allow_nan=False)
    if len(payload.encode("utf-8")) > 8*1024*1024:
        raise RuntimeError("Allocator probe evidence exceeds8MiB bound")
    Path(path).write_text(payload, encoding="utf-8")


def measure(sample, label, rows):
    current = dict(sample())
    row = dict(label=label, seconds=time.monotonic(), **current)
    rows.append(row)
    return row


def experiment(cap, allocator, images, sample, out, *, purge=False, image_mode="observe"):
    """Explicit injected native boundary; always attempt source/image bookends."""
    if type(purge) is not bool or image_mode not in ("observe", "inactive"):
        raise ValueError("Explicit bounded allocator/image modes required")
    out, started = Path(out), time.monotonic()
    result = dict(complete=False, purge_requested=purge, image_mode=image_mode, measurements=[], errors=[],
                  allocator_proof=allocator.proof, no_render_or_snapshot=True)
    begun = False
    try:
        result["source_guard_before"] = cap.verify()
        if result["source_guard_before"].get(SOURCE_OK) is not True:
            raise RuntimeError("Original source guard did not establish preservation")
        result["bookend_before"] = images.begin_bookend()
        begun = True
        measure(sample, "before_image_policy", result["measurements"])
        result["image_policy"] = images.capture("after_constructor", evict=image_mode == "inactive")
        measure(sample, "after_image_policy", result["measurements"])
        publish(out/"BEFORE_COMMAND.json", result)
        if purge:
            # Durable breadcrumb before a public native command with no timeout.
            publish(out/"CALLING_COMMAND.json", dict(command=0, parameter_is_null=True,
                source="oneTBB2021.13.0 public scalable_allocation_command", hard_supervisor_timeout_required=True))
            result["command"] = allocator.clean()
        else:
            result["command"] = dict(called=False, default_off=True)
        measure(sample, "after_allocator_policy", result["measurements"])
    except Exception as error:
        result["errors"].append(repr(error))
    finally:
        if allocator.last_command is not None:
            result["command"] = allocator.last_command
        try:
            result["source_guard_after"] = cap.verify()
            if result["source_guard_after"].get(SOURCE_OK) is not True:
                raise RuntimeError("Original source guard did not establish preservation")
        except Exception as error:
            result["errors"].append("source bookend: "+repr(error))
        if begun:
            try:
                result["bookend_after"] = images.finish_bookend()
                if result["bookend_after"].get("preserved") is not True:
                    raise RuntimeError("Protected image/packed/node bookend failed")
            except Exception as error:
                result["errors"].append("image bookend: "+repr(error))
        else:
            result["errors"].append("Image bookend did not begin; preservation unverified")
        result.update(complete=not result["errors"], experiment_seconds=time.monotonic()-started,
            quality_verified=False, no_gpu_fields_compared=True, installed=False, production_policy=False,
            limits=["One full constructor only; no pixel/animation or GPU-overlap qualification",
                "Metadata/hash bookends allocate temporary memory; purge savings can include that instrumentation",
                "Cleanup has no internal deadline; owned supervisor timeout is required",
                "Only the default oneTBB allocator; no claim about every process heap or return of all unused memory"])
        publish(out/"EXPERIMENT.json", result)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start-token", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--cache", type=Path, default=ROOT/"_work/cataphract-fast-export-20261102/prepared/references.cpr")
    parser.add_argument("--purge", action="store_true")
    parser.add_argument("--image-residency", choices=("observe", "inactive"), default="observe")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0, str(HERE))
    from hybrid_batch_probe import (current_memory_sampler, failure_traceback, pin_sources,
                                    validate_paths)
    from material_probe import await_start
    out, scratch, cache = validate_paths(args.out, args.scratch, args.cache)
    pins = pin_sources(args.source_ref)
    pins.update(pin_sources(args.source_ref, paths=[HERE/"allocator_cache.py", Path(__file__)]))
    await_start(args.start_token)
    budget = json.loads(args.start_token.read_text(encoding="utf-8"))["jobCommitLimitBytes"]
    if type(budget) is not int or not 0 < budget <= MAX_JOB:
        raise RuntimeError("Allocator constructor probe requires at most4GiB hard whole-Job commit")
    out.mkdir(parents=True, exist_ok=True)
    sample, memory_capability = current_memory_sampler()
    result = dict(complete=False, source_ref=args.source_ref, source_files=pins, hard_job_limit_bytes=budget,
                  memory_capability=memory_capability, stages=[])
    started = time.monotonic()
    cap, allocator = None, None
    try:
        measure(sample, "before_native_imports", result["stages"])
        import bpy
        from allocator_cache import AllocatorCache, WindowsModules
        from assembly_probe import full_capture_class
        from image_residency import ImageResidency
        from selective import staged
        from source_refs import load_prepared
        from view_probe import verified_preparation
        if tuple(bpy.app.version) != (4, 4, 0):
            raise RuntimeError("Exact Blender4.4.0 allocator ABI probe required")
        allocator = AllocatorCache(WindowsModules())
        result["allocator_proof"] = allocator.proof
        result["blender"] = dict(version=bpy.app.version_string, build_hash=bpy.app.build_hash.decode("ascii"))
        loadout = sys.modules["loadout"]
        frozen = HERE.parents[1]/"art/cataphract/production/full_variants_20261028"
        if Path(loadout.__file__).resolve() != frozen/"loadout.py":
            raise RuntimeError("Original retained native loadout module required")
        identity = lambda: (bpy.data.filepath, tuple((scene.name, scene.as_pointer()) for scene in bpy.data.scenes))
        def cached_only(path, root, native_loadout, **kwargs):
            def refuse_discovery():
                raise RuntimeError("Existing verified full native prepared cache hit required")
            return load_prepared(path, root, native_loadout,
                discovery_context_factory=kwargs.get("discovery_context_factory", refuse_discovery))
        prepared, preparation = verified_preparation(cached_only, cache, ROOT, loadout, identity)
        if preparation["first"]["hit"] is not True:
            raise RuntimeError("Existing verified full native prepared cache hit required")
        catalog = json.loads((frozen/"inputs.json").read_text(encoding="utf-8"))
        item = next(row for row in catalog["actions"] if row["action"] == "lance_walk")
        loaded_paths = lambda: [Path(module.__file__) for module in list(sys.modules.values())
            if isinstance(getattr(module, "__file__", None), str)
            and Path(module.__file__).is_relative_to(ROOT) and Path(module.__file__).suffix == ".py"]
        pins.update(pin_sources(args.source_ref, paths=loaded_paths()))
        measure(sample, "before_constructor", result["stages"])
        before = time.monotonic()
        cap = full_capture_class(staged)(item, scratch, prepared=prepared)
        result["constructor_seconds"] = time.monotonic()-before
        measure(sample, "after_constructor", result["stages"])
        if len(cap.sources) != 170 or len(cap.cases) != 78:
            raise RuntimeError("Exact full170-source/78-case constructor required")
        images = ImageResidency(lambda: bpy.data.images, lambda: cap.images.keys,
            lambda: bpy.context.scene, materials_getter=lambda: bpy.data.materials, main_identity=identity)
        result["experiment"] = experiment(cap, allocator, images, sample, out,
            purge=args.purge, image_mode=args.image_residency)
        result["preparation"] = preparation
        pins.update(pin_sources(args.source_ref, paths=loaded_paths()))
        if pin_sources(args.source_ref, paths=[ROOT/path for path in pins]) != pins:
            raise RuntimeError("Committed allocator probe/helper sources changed during experiment")
        result["complete"] = result["experiment"]["complete"]
    except Exception as error:
        result.update(complete=False, error=repr(error))
        try:
            failure_traceback(out, error)
        except Exception as log_error:
            result["traceback_error"] = repr(log_error)
    finally:
        if cap is not None and "experiment" not in result:
            result["pre_experiment_failure"] = dict(packed_image_bookend_unverified=True,
                cleanup_not_attempted=not (allocator and allocator.command_attempted),
                note="Constructor returned but no complete experiment receipt is available; inspect command breadcrumb and final allocator status.")
            try:
                result["source_guard_after_failure"] = cap.verify()
                if result["source_guard_after_failure"].get(SOURCE_OK) is not True:
                    raise RuntimeError("Original source guard did not establish preservation")
            except Exception as error:
                result["source_guard_after_failure_error"] = repr(error)
        if allocator is not None:
            result["allocator_final"] = dict(command_attempted=allocator.command_attempted,
                                             last_command=allocator.last_command)
        result.update(schema="cat-allocator-cache-probe/1", source_files=pins,
            total_seconds=time.monotonic()-started, installed=False, no_render_or_snapshot=True,
            quality_verified=False, full_budget_qualified=False)
        publish(out/"RESULT.json", result)
    if not result["complete"]:
        raise RuntimeError("Allocator constructor experiment incomplete; inspect preserved RESULT/EXPERIMENT")
    print(json.dumps(dict(result=str(out/"RESULT.json"), seconds=result["total_seconds"])), flush=True)


if __name__ == "__main__":
    main()
