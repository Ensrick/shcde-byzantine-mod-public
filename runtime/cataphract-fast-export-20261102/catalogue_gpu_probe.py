"""Finite same-catalogue ordinary/resident comparison; Root launches only.

The API-only gate loads and closes the full catalogue without querying a GPU.
The render gate keeps the exact original films, samples, crop and CLY encoder.
Packets are inputs to the production C# compositor, not a quality certificate.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # Blender -P does not add the script directory.
ROOT = HERE.parents[1]
MAX_PACKET_BYTES = 512*2**20
MAX_REPORT_BYTES = 8*2**20
MAX_JOB_BYTES = 21*2**28  # Existing full GPU 5.25GiB cap, never enlarged here.


def need(value, message):
    if not value:
        raise RuntimeError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
        allow_nan=False).encode()).hexdigest()


def publish(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False)+"\n").encode()
    need(len(raw) <= MAX_REPORT_BYTES, "Compact comparison report exceeds8MiB")
    temporary = path.with_suffix(path.suffix+".pending")
    with temporary.open("xb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    temporary.replace(path)


class PacketBudget:
    def __init__(self, limit=MAX_PACKET_BYTES):
        need(type(limit) is int and 0 < limit <= MAX_PACKET_BYTES, "Bounded packet budget required")
        self.limit, self.bytes = limit, 0

    def reserve(self, count):
        need(type(count) is int and count > 0 and self.bytes+count <= self.limit,
            "Compact comparison packet budget exceeded")
        self.bytes += count


def output_estimate(boxes, repetitions):
    need(type(repetitions) is int and 1 <= repetitions <= 6 and len(boxes) == 592,
        "Full592-view finite comparison required")
    total = 0
    for box in boxes.values():
        need(len(box) == 4 and all(type(value) is int for value in box)
            and min(box[2:]) > 0 and box[2]*box[3] <= 2**20,
            "Bounded actual native crop required")
        raw = box[2]*box[3]*12
        total += raw+5*(raw//16383+1)+64  # Conservative raw DEFLATE overhead plus CLY header.
    return total*repetitions


def plan_receipt(plan):
    return dict(width=plan.width, height=plan.height, pixels=plan.pixels,
        placements=[list(row) for row in plan.placements])


def validate_mode(api_only, working_threads, role_enabled):
    need(type(api_only) is bool and type(working_threads) is int
        and type(role_enabled) is bool and ((api_only and working_threads == 1 and not role_enabled)
            or (not api_only and working_threads == 2 and role_enabled)),
        "API1 requires unchanged source policy; GPU2 requires the explicit reviewed CPU1-to-GPU2 role")


def native_translation_proof(cap, plans, boxes, *, translator=None, vector_type=None):
    if translator is None:
        from view_batch import tile_translation as translator
    if vector_type is None:
        from mathutils import Vector as vector_type
    need(all(isinstance(getattr(cap.cam, key), vector_type) for key in ("right", "up", "d")),
        "Original camera right/up/d must be native mathutils.Vector values")
    samples = []
    for plan, ordinal in ((plans[0], 0), (plans[-1], len(plans[-1].placements)-1)):
        entry, px, py = plan.placements[ordinal]
        translation = translator(cap.cam, boxes[entry], (px, py), (plan.width, plan.height), 100.*ordinal)
        need(isinstance(translation, vector_type) and len(translation) == 3
            and all(math.isfinite(float(value)) for value in translation),
            "Actual native tile translation must return a finite mathutils.Vector")
        samples.append(dict(entry=entry, placement=ordinal, translation=[float(value) for value in translation]))
    return dict(complete=True, native_mathutils_vectors=True, samples=samples)


def capture_policy(snapshot, *, resident, out, np, stage, budget, api_only,
                   pool_factory, sink_type, encoder, quantize, backend_factory, planner,
                   api_plan_checker=None, exact_tile_materials=False):
    """One pool lifetime; the caller owns and closes the loaded snapshot."""
    need(type(exact_tile_materials) is bool, "Explicit exact-tile-materials policy required")
    cap, result = None, dict(complete=False, errors=[], cleanup_errors=[], passes=[],
        resident=resident, api_only=api_only, phase=96, render_attempts=0, render_calls=0,
        exact_tile_materials_enabled=exact_tile_materials,
        quality_equivalence_verified=False, complete_bank=False, installed=False)
    began = time.monotonic()
    try:
        def observed_stage(name, **metadata):
            if name == "pre_render": result["render_attempts"] += 1
            return stage(name, **metadata)
        pool_options = dict(encoder=encoder, stage=observed_stage,
            max_contexts=32, max_pixels=2**20, tile_width=1024)
        if exact_tile_materials: pool_options["exact_tile_materials"] = True
        cap = pool_factory(resident=resident)(snapshot, **pool_options)
        result["entry_input_proof"] = snapshot.input_proof()
        result["source_before"] = cap.verify()
        boxes = cap._boxes(list(cap.entry_views))
        plans = planner(boxes, width=cap.tile_width, max_pixels=cap.max_pixels, max_entries=cap.max_contexts)
        expected = [plan_receipt(plan) for plan in plans]
        need(len(expected) == 24 and sum(len(row["placements"]) for row in expected) == 592,
            "Exact original full592-view/24-film plans required")
        result["plans"] = expected
        result["plan_sha256"] = digest(expected)
        if api_only:
            # Exercise full masks and actual RNA facing carriers without source
            # evaluation, native rendering or GPU device discovery.
            for face in range(8): cap._facing_matrices(face)
            result["native_translation_proof"] = (api_plan_checker or native_translation_proof)(cap, plans, boxes)
            result["metadata_views"] = len(cap.entry_views)
            result["render_catalogue"] = cap.render_catalog.report()
        else:
            need(cap.s.render.threads == 2 and cap.s.cycles.device == "GPU",
                "GPU gate requires explicit owned working-Scene GPU/two-thread policy")
            estimate = output_estimate(boxes, 3)
            need(budget.bytes+estimate <= budget.limit, "Full comparison output estimate exceeds packet budget")
            result["estimated_maximum_packet_bytes"] = estimate
            def plan_guard(index, plan, actual_boxes):
                need(plan_receipt(plan) == expected[index] and dict(actual_boxes) == boxes,
                    "Actual native film/layout differs from the sealed comparison plan")
            with backend_factory(cap, "pbr2x", cap.verify) as backend:
                result["backend"] = backend.record
                first = None
                for ordinal in range(3):
                    label = "pass"+str(ordinal)+"_phase96"
                    sink = sink_type(out, snapshot.color_case_order, 96, label, np, quantize,
                        controls=False, mode="pbr2x")
                    def consume(*arguments):
                        budget.reserve(len(arguments[2]))
                        sink(*arguments)
                    stage("before_compact_stream", resident=resident, repetition=ordinal)
                    started = time.monotonic()
                    stats = cap.stream_views(consume, mode="pbr2x", plan_validator=plan_guard)
                    rows = sink.finish()
                    need(len(rows) == stats["views"] == 592 and len(stats["batches"]) == 24,
                        "Full original592-view/24-film stream required")
                    hashes = {(row["case"], row["face"]): row["sha256"] for row in rows}
                    repeat = None if first is None else dict(compared=592,
                        changed=sum(value != first[key] for key, value in hashes.items()), exact=hashes == first)
                    if first is None: first = hashes
                    row = dict(phase=96, packets=rows, stats=stats, repetition=ordinal,
                        stream_seconds=time.monotonic()-started, repeat96=repeat)
                    result["passes"].append(row)
                result["render_calls"] = cap._render_calls
        result["source_after"] = cap.verify()
        result["exit_input_proof"] = snapshot.input_proof()
        if exact_tile_materials:
            result["exact_tile_materials"] = cap.exact_tile_material_report()
            need(result["exact_tile_materials"].get("enabled") is True
                and result["exact_tile_materials"].get("original_ids_reassigned") == 0,
                "Exact material interning must report unchanged canonical IDs")
        result["complete"] = True
    except BaseException as error:
        result["errors"].append(repr(error))
        result["traceback"] = traceback.format_exc()[-32768:]
    finally:
        if cap is not None:
            if getattr(cap, "render_backend", None) is not None:
                result["cleanup_errors"].append("Native render backend remains live; pool/source close deferred")
            else:
                try:
                    result["pool_cleanup"] = cap.close()
                    need(result["pool_cleanup"].get("complete") is True
                        and result["pool_cleanup"].get("remaining_owned_ids") == 0,
                        "Compact pool did not prove complete cleanup")
                except BaseException as error: result["cleanup_errors"].append(repr(error))
        result["seconds"] = time.monotonic()-began
        result["complete"] = bool(result["complete"] and not result["errors"] and not result["cleanup_errors"])
    return result


def run_comparison(bpy, np, input_directory, out, scratch, stage, *, api_only,
                   working_threads, policies=(False, True), thread_role=None,
                   exact_tile_materials=False):
    validate_mode(api_only, working_threads, thread_role is not None)
    need(type(exact_tile_materials) is bool, "Explicit exact-tile-materials policy required")
    from catalogue_snapshot import CatalogueSnapshot
    from catalogue_pool import capture_class
    from hybrid_batch_probe import PacketSink
    from native_packet import encode, quantize_depth_mm
    from pool_readback import DirectPoolReadback
    from view_batch import plan_batches
    need(type(policies) is tuple and policies and len(set(policies)) == len(policies)
        and all(type(policy) is bool for policy in policies), "Explicit unique comparison policies required")
    result = dict(schema="cat-compact-catalogue-comparison/1", complete=False, errors=[], cleanup_errors=[],
        phase=96, api_only=api_only, policies=[], render_attempts=0, packet_bytes=0,
        original_actor_constructor_called=False, canonical_source_threads=1, working_threads=working_threads,
        cpu1_to_gpu2_role_enabled=thread_role is not None,
        exact_tile_materials_enabled=exact_tile_materials,
        source_geometry_scope="Same sealed CPU1 pre-facing authority for both native pool policies",
        quality_equivalence_verified=False, complete_bank=False, installed=False)
    budget = PacketBudget()
    for resident in policies:
        label = "resident" if resident else "ordinary"
        directory, temporary = out/label, scratch/label
        directory.mkdir(); temporary.mkdir()
        snapshot, policy = None, None
        active_stage = "snapshot_constructor"
        try:
            stage("before_compact_snapshot_constructor", policy=label)
            snapshot = CatalogueSnapshot(bpy, np, input_directory, temporary,
                working_threads=working_threads, thread_role=thread_role)
            active_stage = "snapshot_load"
            stage("before_compact_snapshot_load", policy=label)
            snapshot.load()
            active_stage = "capture_policy"
            policy = capture_policy(snapshot, resident=resident, out=directory, np=np, stage=stage,
                budget=budget, api_only=api_only, pool_factory=capture_class, sink_type=PacketSink,
                encoder=encode, quantize=quantize_depth_mm, backend_factory=DirectPoolReadback,
                planner=plan_batches, exact_tile_materials=exact_tile_materials)
            result["policies"].append(policy)
            need(policy["complete"], "Compact "+label+" policy failed; evidence retained")
        except BaseException as error:
            result["errors"].append(repr(error))
            result["failure_stage"], result["failure_policy"] = active_stage, label
            result["snapshot_load_stage"] = getattr(snapshot, "load_stage", None)
            result["traceback"] = traceback.format_exc()[-32768:]
        finally:
            if snapshot is not None:
                if policy is not None and policy["cleanup_errors"]:
                    result["cleanup_errors"].append(label+": unresolved pool/backend; source close deferred")
                else:
                    try:
                        cleanup = snapshot.close()
                        need(cleanup.get("complete") is True, "Compact input owner did not close")
                        if policy is not None: policy["source_cleanup"] = cleanup
                    except BaseException as error: result["cleanup_errors"].append(label+": "+repr(error))
        if result["errors"] or result["cleanup_errors"]: break
    result["packet_bytes"] = budget.bytes
    result["render_attempts"] = sum(row["render_attempts"] for row in result["policies"])
    result["complete"] = len(result["policies"]) == len(policies) and not result["errors"] and not result["cleanup_errors"]
    return result


def publish_policy_reports(out, result):
    """Publish only after all source/input/owner bookends have completed."""
    for policy in result.get("policies", ()):
        directory = out/("resident" if policy["resident"] else "ordinary")
        closed = bool(result["complete"] and policy["complete"])
        errors = list(result["errors"])+list(policy["errors"])
        cleanup = list(result["cleanup_errors"])+list(policy["cleanup_errors"])
        publish(directory/"MANIFEST.json", dict(policy, complete=closed,
            errors=errors, cleanup_errors=cleanup))
        for ordinal, row in enumerate(policy["passes"]):
            # A single phase96 pass is directly accepted by the existing C#
            # compositor override validator. Early partial output is never closed.
            publish(directory/("PASS"+str(ordinal)+".json"), dict(complete=closed,
                errors=errors, cleanup_errors=cleanup, phase=96, passes=[row],
                quality_equivalence_verified=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("start-token", "out", "scratch", "input"):
        parser.add_argument("--"+name, required=True, type=Path)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--api-only", action="store_true")
    parser.add_argument("--working-threads", type=int, choices=(1, 2), default=1)
    parser.add_argument("--cpu1-to-gpu2-role", action="store_true")
    parser.add_argument("--exact-tile-materials", action="store_true",
        help="Explicit complete-record interning of owned tile copies; default off")
    parser.add_argument("--policy", choices=("ordinary", "resident", "both"), default="both")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else None)
    from hybrid_batch_probe import pin_sources, current_memory_sampler, StageLog, source_paths
    from assembly_probe import await_budget
    helpers = [HERE/name for name in ("catalogue_gpu_probe.py", "catalogue_pool.py", "catalogue_snapshot.py",
        "frozen_catalogue.py", "frozen_pose.py", "frozen_shader_fields.py", "resident_pool.py",
        "camera_geometry_keeper.py", "pool_readback.py", "cycles_readback.py", "cycles_callback_probe.py",
        "shield_frozen_render.py")]
    if args.cpu1_to_gpu2_role: helpers.append(HERE/"catalogue_thread_role.py")
    if args.exact_tile_materials: helpers.append(HERE/"exact_tile_materials.py")
    pins = pin_sources(args.source_ref, paths=source_paths()+helpers)
    budget = await_budget(args.start_token)
    need(type(budget) is int and 0 < budget <= (2*2**30 if args.api_only else MAX_JOB_BYTES),
        "Unchanged compact API/GPU hard-Job cap required")
    sample, startup = current_memory_sampler()
    need(sample()["job_limit_bytes"] == budget, "Actual compact hard Job differs from START")
    validate_mode(args.api_only, args.working_threads, args.cpu1_to_gpu2_role)
    thread_role = None
    if args.cpu1_to_gpu2_role:
        from catalogue_thread_role import Cpu1ToGpu2Role
        thread_role = Cpu1ToGpu2Role.from_start_token(args.start_token)
    work = (ROOT/"_work/cataphract-fast-export-20261102").resolve()
    out, scratch, input_directory = (path.resolve() for path in (args.out, args.scratch, args.input))
    need(all(path != work and path.is_relative_to(work) for path in (out, scratch, input_directory))
        and not out.is_relative_to(scratch) and not scratch.is_relative_to(out)
        and not input_directory.is_relative_to(out) and not out.is_relative_to(input_directory)
        and not input_directory.is_relative_to(scratch) and not scratch.is_relative_to(input_directory),
        "Separate protected input and fresh owned output/scratch required")
    for path in (out, scratch):
        path.mkdir(parents=True, exist_ok=True)
        need(not any(path.iterdir()), "Preserve previous compact comparison evidence")
    import bpy
    import numpy as np
    from shield_frozen_render import DeviceScope
    need(bpy.app.background and bpy.app.version == (4, 4, 0) and bpy.app.build_hash == b"05377985c527",
        "Pinned background Blender4.4.0 required")
    stage, devices = StageLog(out/"stages.jsonl", sample), DeviceScope(bpy, tiny=args.api_only)
    result = dict(complete=False, errors=[], cleanup_errors=[],
        exact_tile_materials_enabled=args.exact_tile_materials)
    began = time.monotonic()
    try:
        selection = devices.apply()
        policies = (False, True) if args.policy == "both" else (args.policy == "resident",)
        result = run_comparison(bpy, np, input_directory, out, scratch, stage,
            api_only=args.api_only, working_threads=args.working_threads, policies=policies,
            thread_role=thread_role, exact_tile_materials=args.exact_tile_materials)
        result["gpu_selection"] = selection
    except BaseException as error:
        result["errors"].append(repr(error)); result["traceback"] = traceback.format_exc()[-32768:]
    finally:
        try: result["device_cleanup"] = devices.close()
        except BaseException as error: result["cleanup_errors"].append(repr(error))
        try:
            loaded = [Path(module.__file__).resolve() for module in tuple(sys.modules.values())
                if isinstance(getattr(module, "__file__", None), str)
                and Path(module.__file__).resolve().is_relative_to(ROOT)
                and Path(module.__file__).suffix == ".py"]
            pins.update(pin_sources(args.source_ref, paths=loaded))
            need(pin_sources(args.source_ref, paths=[ROOT/name for name in pins]) == pins,
                "Executed compact source bookend changed")
        except BaseException as error: result["errors"].append("source bookend: "+repr(error))
        result.update(source_ref=args.source_ref, source_files=pins, hard_job_bytes=budget,
            memory_startup=startup, stage_memory=stage.summary(), total_seconds=time.monotonic()-began)
        result["complete"] = bool(result["complete"] and not result["errors"] and not result["cleanup_errors"])
        stage.close()
        publish_policy_reports(out, result)
        publish(out/"CATALOGUE_GPU.json", result)
    need(result["complete"], "Compact catalogue gate incomplete; exact evidence retained")


if __name__ == "__main__": main()
