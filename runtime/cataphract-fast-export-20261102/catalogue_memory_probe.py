"""Opt-in compact-load allocator observation; Root owns finite CPU execution.

Default observes only. --purge-once invokes the unchanged pinned public oneTBB
cleanup once after the actual full compact API path. No GPU query, rendering,
image eviction, decoded image getters, geometry edits or allocator mode changes.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOT = HERE.parents[1]
MAX_JOB_BYTES = 2*2**30
MAX_REPORT_BYTES = 8*2**20


def need(value, message):
    if not value:
        raise RuntimeError(message)


def publish(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False)+"\n").encode()
    need(len(raw) <= MAX_REPORT_BYTES, "Bounded compact memory report required")
    path = Path(path)
    with path.with_suffix(path.suffix+".pending").open("xb") as stream:
        stream.write(raw); stream.flush()
        import os
        os.fsync(stream.fileno())
    path.with_suffix(path.suffix+".pending").replace(path)


class MemoryProfile:
    """Bounded scalar current/peak counters; no retained native field arrays."""
    def __init__(self, sample):
        self.sample, self.rows = sample, []

    def mark(self, label):
        need(type(label) is str and len(label) <= 120 and len(self.rows) < 128,
            "Bounded compact memory stages required")
        current = dict(self.sample())
        for key in ("private_bytes", "working_set_bytes", "job_peak_commit_bytes", "job_limit_bytes"):
            need(type(current.get(key)) is int and current[key] >= 0,
                "Actual nonnegative native memory counters required")
        need(current["job_limit_bytes"] == MAX_JOB_BYTES, "Exact compact CPU2GiB hard Job required")
        row = dict(label=label, seconds=time.monotonic(), memory=current)
        self.rows.append(row)
        return row


def profiled_snapshot_type(base):
    """Observe existing Snapshot hooks without changing their native behavior."""
    class ProfiledSnapshot(base):
        def __init__(self, *arguments, memory_profile, **options):
            self.memory_profile, self.observed_verify_calls = memory_profile, 0
            memory_profile.mark("before_snapshot_constructor")
            super().__init__(*arguments, **options)
            memory_profile.mark("after_snapshot_constructor")

        def _load_stage(self, name):
            self.memory_profile.mark("load_"+name)
            return super()._load_stage(name)

        def verify(self):
            self.observed_verify_calls += 1
            number = self.observed_verify_calls
            self.memory_profile.mark("before_snapshot_verify_"+str(number))
            try:
                return super().verify()
            finally:
                self.memory_profile.mark("after_snapshot_verify_"+str(number))
    return ProfiledSnapshot


def native_state(snapshot):
    """Native identity and mutable working fields; canonical art is separate."""
    import frozen_pose as native
    snapshot.loader.owner.preflight()
    ids, rows = native._id_state(snapshot.bpy)
    aliases = {pointer: item.name for values in ids.values() for pointer, item in values.items()}
    working = {}
    for ob in snapshot.s.objects:
        value = native._object_state(ob, snapshot.np)
        value.update(data_pointer=native.pointer(ob.data),
            material_slots=[(slot.link, native.pointer(slot.material)) for slot in ob.material_slots])
        if ob.type == "MESH":
            value["data_materials"] = [native.pointer(material) for material in ob.data.materials]
        elif ob.data is not None:
            value["data_fields"] = native._data_state(ob.data, aliases)
        working[ob.name] = value
    working_fields = dict(objects=working, policy=native._policy(snapshot.s),
        world=native._data_state(snapshot.s.world, aliases),
        compositor=native._tree(snapshot.s.node_tree, aliases),
        compositor_storage={node.name: dict(format=native.scalars(node.format),
            slots=[native.scalars(slot) for slot in node.file_slots])
            for node in snapshot.s.node_tree.nodes if node.type == "OUTPUT_FILE"},
        compositor_scene_refs={node.name: native.pointer(node.scene)
            for node in snapshot.s.node_tree.nodes if node.type == "R_LAYERS"},
        active_camera=native.pointer(snapshot.s.camera))
    # Maintained Cycles getters may materialize empty property groups; capture
    # raw native identity/user storage after those reads for coherent bookends.
    ids, rows = native._id_state(snapshot.bpy)
    value = dict(rows=rows, context=native.context_state(snapshot.bpy), working=working_fields)
    return dict(sha256=hashlib.sha256(native.canonical(value).encode()).hexdigest(),
        working_fields_sha256=hashlib.sha256(native.canonical(working_fields).encode()).hexdigest(),
        counts={kind: len(values) for kind, values in ids.items()},
        canonical_materials=len(snapshot.loader.materials),
        canonical_meshes=len(snapshot.sources), coordinate_roots=len(snapshot.coordinates))


def current_delta(before, after):
    """Positive means lower current usage; peak Job cannot measure reclaim."""
    return {key: before["memory"][key]-after["memory"][key]
        for key in ("private_bytes", "working_set_bytes")}


def experiment(snapshot, allocator, profile, state_reader, publish_record, exercise, *, purge=False):
    """Same API path, one optional command, immediate counters, full bookends.

    Dependencies are explicit so pure tests control only native/lifecycle edges;
    the actual worker supplies the unchanged real compact API capture_policy.
    """
    need(type(purge) is bool and callable(exercise) and callable(state_reader)
        and callable(publish_record), "Explicit compact memory experiment required")
    result = dict(complete=False, errors=[], purge_requested=purge,
        allocator_proof=allocator.proof, command=None,
        no_render_or_gpu_query=True, image_eviction_performed=False,
        python_gc_requested=False, quality_verified=False, gpu_fit_qualified=False)
    baseline = None
    try:
        result["api_path"] = exercise()
        need(result["api_path"].get("complete") is True,
            "Actual full compact API path must close before allocator observation")
        need(result["api_path"].get("api_only") is True
            and result["api_path"].get("render_attempts") == 0
            and result["api_path"].get("render_calls") == 0
            and result["api_path"].get("metadata_views") == 592,
            "Complete no-render full592-view API path required")
        result["input_before"] = snapshot.input_proof()
        snapshot.bundle.verify_files()
        baseline = state_reader(snapshot)
        result["native_before"] = baseline
        publish_record("BEFORE_COMMAND.json", result)
        if purge:
            publish_record("CALLING_COMMAND.json", dict(command=0, parameter_is_null=True,
                once_only=True, hard_supervisor_timeout_required=True,
                source="unchanged allocator_cache.AllocatorCache public oneTBB2021.13.0"))
        before = profile.mark("before_allocator_command")
        if purge:
            result["command"] = allocator.clean()
        after = profile.mark("immediately_after_allocator_command")
        result["immediate_current_bytes_released"] = current_delta(before, after)
        result["immediate_measurement_precedes_canonical_recheck"] = True
        publish_record("AFTER_COMMAND.json", result)
    except BaseException as error:
        result["errors"].append(repr(error))
        result["traceback"] = traceback.format_exc()[-32768:]
    finally:
        try:
            result["source_after"] = snapshot.verify()
            need(result["source_after"].get("complete") is True,
                "Post-command exact canonical field proof required")
            result["input_after"] = snapshot.input_proof()
            snapshot.bundle.verify_files()
            result["native_after"] = state_reader(snapshot)
            need(baseline is not None and result["native_after"] == baseline,
                "Compact native IDs/users/incoming/context changed")
            need(result.get("input_before") == result["input_after"],
                "Protected compact input proof changed")
            profile.mark("after_full_canonical_recheck")
        except BaseException as error:
            result["errors"].append("post-command proof: "+repr(error))
            result["post_command_traceback"] = traceback.format_exc()[-32768:]
        result["allocator_final"] = dict(command_attempted=allocator.command_attempted,
            last_command=allocator.last_command)
        result["complete"] = not result["errors"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("start-token", "out", "scratch", "input"):
        parser.add_argument("--"+name, required=True, type=Path)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--purge-once", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else None)
    from hybrid_batch_probe import pin_sources, source_paths, current_memory_sampler, StageLog
    from assembly_probe import await_budget
    helpers = [HERE/name for name in ("catalogue_memory_probe.py", "allocator_cache.py",
        "catalogue_gpu_probe.py", "catalogue_pool.py", "catalogue_snapshot.py", "frozen_catalogue.py",
        "frozen_pose.py", "frozen_shader_fields.py")]
    pins = pin_sources(args.source_ref, paths=source_paths()+helpers)
    budget = await_budget(args.start_token)
    need(type(budget) is int and budget == MAX_JOB_BYTES,
        "Compact memory diagnostic requires exact2GiB hard Job")
    sample, startup = current_memory_sampler()
    profile = MemoryProfile(sample)
    profile.mark("after_start_before_native_imports")
    work = (ROOT/"_work/cataphract-fast-export-20261102").resolve()
    out, scratch, input_directory = (path.resolve() for path in (args.out, args.scratch, args.input))
    paths = (out, scratch, input_directory)
    need(all(path != work and path.is_relative_to(work) for path in paths)
        and all(not first.is_relative_to(second) for first in paths for second in paths if first != second)
        and len(set(paths)) == 3, "Separate protected input/fresh output/scratch required")
    for path in (out, scratch):
        path.mkdir(parents=True, exist_ok=True)
        need(not any(path.iterdir()), "Preserve previous compact memory evidence")
    import bpy
    import numpy as np
    from allocator_cache import AllocatorCache, WindowsModules
    from catalogue_snapshot import CatalogueSnapshot
    from catalogue_gpu_probe import capture_policy, PacketBudget
    from catalogue_pool import capture_class
    from view_batch import plan_batches
    need(bpy.app.background and bpy.app.version == (4, 4, 0) and bpy.app.build_hash == b"05377985c527",
        "Pinned background Blender4.4.0 required")
    stages = StageLog(out/"stages.jsonl", sample)
    snapshot, allocator = None, None
    result = dict(schema="cat-compact-catalogue-memory-probe/1", complete=False,
        errors=[], cleanup_errors=[], source_ref=args.source_ref, source_files=pins,
        hard_job_bytes=budget, memory_startup=startup, purge_requested=args.purge_once,
        original_actor_constructor_called=False, native_render_calls=0, gpu_query_performed=False,
        quality_verified=False, gpu_fit_qualified=False, installed=False)
    began = time.monotonic()
    try:
        snapshot = profiled_snapshot_type(CatalogueSnapshot)(bpy, np, input_directory, scratch,
            working_threads=1, memory_profile=profile)
        snapshot.load()
        profile.mark("after_full_compact_load")
        # Binary/IAT proof allocates temporary hash buffers before the paired
        # current measurements. No target DLL is loaded by this primitive.
        allocator = AllocatorCache(WindowsModules())
        def exercise():
            return capture_policy(snapshot, resident=False, out=out, np=np, stage=stages,
                budget=PacketBudget(), api_only=True, pool_factory=capture_class,
                sink_type=None, encoder=lambda *args: None, quantize=None,
                backend_factory=None, planner=plan_batches)
        result["experiment"] = experiment(snapshot, allocator, profile, native_state,
            lambda name, value: publish(out/name, value), exercise, purge=args.purge_once)
        need(result["experiment"]["complete"], "Compact allocator experiment incomplete")
        result["complete"] = True
    except BaseException as error:
        result["errors"].append(repr(error)); result["traceback"] = traceback.format_exc()[-32768:]
        result["snapshot_load_stage"] = getattr(snapshot, "load_stage", None)
    finally:
        if snapshot is not None:
            api = result.get("experiment", {}).get("api_path", {})
            if api.get("cleanup_errors"):
                result["cleanup_errors"].append("Unresolved API pool cleanup; source deletion deferred")
            else:
                try:
                    result["source_cleanup"] = snapshot.close()
                    need(result["source_cleanup"].get("complete") is True, "Compact source owner must close")
                except BaseException as error: result["cleanup_errors"].append(repr(error))
        if allocator is not None:
            result["allocator_final"] = dict(command_attempted=allocator.command_attempted,
                last_command=allocator.last_command)
        try:
            loaded = [Path(module.__file__).resolve() for module in tuple(sys.modules.values())
                if isinstance(getattr(module, "__file__", None), str)
                and Path(module.__file__).resolve().is_relative_to(ROOT)
                and Path(module.__file__).suffix == ".py"]
            pins.update(pin_sources(args.source_ref, paths=loaded))
            need(pin_sources(args.source_ref, paths=[ROOT/name for name in pins]) == pins,
                "Executed compact memory source bookend changed")
        except BaseException as error: result["errors"].append("source bookend: "+repr(error))
        try: profile.mark("after_source_close")
        except BaseException as error: result["errors"].append("final memory counter: "+repr(error))
        result.update(source_files=pins, measurements=profile.rows,
            observed_snapshot_verify_calls=getattr(snapshot, "observed_verify_calls", 0),
            stage_memory=stages.summary(), total_seconds=time.monotonic()-began,
            current_job_commit_available=False,
            timing_scope="Stage counters and inclusive guard timings; supervisor samples all peaks independently")
        result["complete"] = bool(result["complete"] and not result["errors"] and not result["cleanup_errors"])
        stages.close()
        publish(out/"CATALOGUE_MEMORY.json", result)
    need(result["complete"], "Compact memory gate incomplete; preserved evidence required")


if __name__ == "__main__":
    main()
