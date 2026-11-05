"""Finite real170-source/237-cohort CPU96/97/96 gate; Root launches only.

Reuse the maintained full-source runner and prepared cache. No rendering,
shadows, installed assets or per-pose Blender archives. Extra native replicas
and fresh-cohort copies are QA work, never production-export speed evidence.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
MAX_JOB_BYTES = 7*2**29
MAX_REPORT_BYTES = 8*2**20


def need(value, message):
    if not value: raise RuntimeError(message)


def publish(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False)+"\n").encode()
    need(len(raw) <= MAX_REPORT_BYTES, "Real pose field gate exceeds8MiB report bound")
    temporary = path.with_suffix(path.suffix+".pending")
    with temporary.open("wb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    temporary.replace(path)


def start_budget(path):
    path = Path(path)
    need(path.is_file() and 0 < path.stat().st_size <= 65536, "Validated bounded START required")
    value = json.loads(path.read_text(encoding="utf8"))
    limit = value.get("jobCommitLimitBytes") if type(value) is dict else None
    need(type(limit) is int and 0 < limit <= MAX_JOB_BYTES, "Real CPU field gate preserves3.5GiB hard Job cap")
    return limit


def source_roots(cap, cases):
    """Stable original case/material/coordinate semantics, excluding pose data."""
    from pose_update_channel import digest
    rows = []
    for key in cases:
        case = cap.base_cases[key]
        rows.append([key, case["role"], sorted(case["objects"]), sorted(case["groups"].items()),
            [(name, [m.name if m is not None else None for m in case["slots"][name]])
                for name in sorted(case["objects"])]])
    coordinates = sorted("CAT_Native_Coord_"+str(key) for key in cap.coordinates)
    return digest(["cat-real-field-fanout/1", rows, coordinates])


class RealPoseExperiment:
    def __init__(self, cap, out, cases, frames, np, native, quantize, stage, *, mode,
                 reuse_cycle=False, geometry_controls=False, backend_scope_factory=None,
                 backend_pre_close=None, expected_job_bytes=None, **options):
        need(mode == "pbr2x" and cap.full_source and len(cases) == 74 and len(cap.sources) == 170
            and len(cap.cases) == 78 and not reuse_cycle and not geometry_controls
            and backend_scope_factory is None and not options, "Exact full-source no-render field gate required")
        need(type(expected_job_bytes) is int and 0 < expected_job_bytes <= MAX_JOB_BYTES,
            "Validated actual CPU field Job cap required")
        self.cap, self.out, self.cases, self.frames = cap, Path(out), tuple(cases), frames
        self.np, self.stage = np, stage

    def run(self):
        import bpy
        from full_catalogue_probe import CaptureCloseLease
        from pose_fanout import CohortPlan, FanoutArena, auxiliary_receipt, cohort_material_roots
        from pose_update_channel import digest
        cap = self.cap
        result = dict(schema="cat-real-pose-field-fanout/1", complete=False, errors=[], cleanup_errors=[],
            poses=[], passes=[], render_calls=0, render_attempts=0, shadows=False,
            quality_equivalence_verified=False, complete_bank=False, installed=False,
            scope="lance_walk96/97/96 numeric Mesh fields only; no original Object/carrier/render integration")
        arena = plan = None
        lease = CaptureCloseLease(cap)
        first_schema = first_digest = first_aux = first_seals = None
        material_roots = None
        reference_ids = cohort_ids = None
        roots = source_roots(cap, self.cases)
        began = time.perf_counter()
        try:
            for index, phase in enumerate((96, 97, 96)):
                row = dict(phase=phase, source_frame=self.frames[phase], complete=False)
                result["poses"].append(row)
                self.stage("before_real_source_snapshot", phase=phase)
                snapshot_began = time.perf_counter()
                cap.snapshot(self.frames[phase])
                row["snapshot_seconds"] = time.perf_counter()-snapshot_began
                need(cap.face is None and source_roots(cap, self.cases) == roots,
                    "Source case/material/coordinate roots changed before field extraction")
                aux = auxiliary_receipt(cap, self.np)
                row["auxiliary"] = aux
                if plan is None:
                    plan = CohortPlan(cap, self.cases)
                    census = plan.semantic_record()
                    publish(self.out/"COHORT_CENSUS.json", census)
                    need(len(plan.sources) == 170 and len(plan.cohorts) == 237
                        and len(plan.covered) == 162 and len(plan.source_only) == 8,
                        "Actual source/cohort census differs from170/237/162/eight")
                    arena = FanoutArena(cap, bpy, self.np, plan, roots)
                    lease.attach(arena)
                row["cohort_census"] = plan.validate_current(cap)
                current_roots = cohort_material_roots(cap, plan)
                if material_roots is None: material_roots = current_roots
                need(current_roots == material_roots, "Original cohort shader/image roots changed across source phases")
                row["material_roots_before"] = current_roots
                reader = arena.reader()
                field_began = time.perf_counter(); frame = reader.frame()
                row["source_field_seconds"] = time.perf_counter()-field_began
                row["field_inventory"] = dict(fields=len(frame.specs), numeric_bytes=sum(s.bytes for s in frame.specs),
                    extraction_peak_bound=reader.frame_peak_bound, schema=frame.schema, digest=frame.digest,
                    bound_scope="Per-operation numeric extraction only; not total process/native memory")
                field_census = dict(schema="cat-native-source-field-census/1", phase=phase,
                    source_frame=self.frames[phase], native_mesh_metadata=reader.metadata,
                    field_specs=[spec.record() for spec in frame.specs], roots=frame.roots,
                    pose_schema=frame.schema, pose_digest=frame.digest,
                    field_seals=dict(frame.seals))
                census_name = "SOURCE_FIELDS_"+str(index)+"_"+str(phase)+".json"
                publish(self.out/census_name, field_census)
                row["field_census"] = dict(file=census_name, semantic_sha256=digest(field_census))
                del field_census
                row["source_before_update"] = cap.verify()
                need(row["source_before_update"].get("original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged") is True,
                    "Original source preservation proof failed before native updates")
                delta = ack = None
                expected_digest = frame.digest
                if index == 0:
                    first_schema, first_digest, first_aux, first_seals = frame.schema, frame.digest, aux["sha256"], dict(frame.seals)
                    arena.prepare_references(frame)
                    reference_ids = {name: (mesh.as_pointer(), mesh.session_uid) for name, mesh in arena.references.items()}
                else:
                    need(frame.schema == first_schema, "Actual topology/domain/type/schema changed; explicit rebuild required")
                    if phase == 96:
                        mismatches = [name for name in first_seals if frame.seals[name] != first_seals[name]]
                        row["repeat96_changed_fields"] = mismatches[:32]
                        need(frame.digest == first_digest and aux["sha256"] == first_aux,
                            "Actual original96 numeric fields/CPU frames did not recover exactly")
                    delta, ack = arena.update_references(frame, phase)
                    row["reference_delta"] = dict(changed_fields=len(delta.changes), bytes=delta.bytes,
                        source_sequence=delta.sequence, sender_acknowledged=False)
                field_count = len(frame.specs)
                del frame  # Reference sender keeps hashes plus changed blocks, not a second complete outer frame.
                self.stage("before_real_cohort_update", phase=phase, fields=field_count)
                row["cohorts"] = arena.refresh_cohorts(phase)
                need({name: (mesh.as_pointer(), mesh.session_uid) for name, mesh in arena.references.items()} == reference_ids,
                    "Owned reference Mesh IDs changed across poses")
                current_cohorts = {key: (mesh.as_pointer(), mesh.session_uid) for key, mesh in arena.cohorts.items()}
                if cohort_ids is None: cohort_ids = current_cohorts
                need(current_cohorts == cohort_ids, "Owned cohort Mesh IDs changed across poses")
                need(reader.frame().digest == expected_digest and auxiliary_receipt(cap, self.np) == aux,
                    "Native fan-out changed its current source fields or original CPU frames")
                row["source_after_update"] = cap.verify()
                need(row["source_after_update"].get("original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged") is True,
                    "Original source preservation proof failed after native fan-out")
                row["cohort_census_after"] = plan.validate_current(cap)
                row["material_roots_after"] = cohort_material_roots(cap, plan)
                need(row["material_roots_after"] == material_roots,
                    "Owned fan-out changed exact cohort material/image roots")
                if delta is not None:
                    arena.acknowledge_phase(delta, ack)
                    row["reference_delta"]["sender_acknowledged"] = True
                row["complete"] = True
                row["owned_native_meshes"] = len(arena.owned)
                row["timings_cumulative"] = dict(arena.timings)
                self.stage("after_real_cohort_update", phase=phase, owned_meshes=len(arena.owned))
                publish(self.out/"REAL_POSE_FANOUT.json", result)
                del reader, aux, delta, ack
            result["complete"] = len(result["poses"]) == 3 and all(row["complete"] for row in result["poses"])
        except BaseException as error:
            result["errors"].append(repr(error)); result["traceback"] = traceback.format_exc()[-32768:]
        finally:
            if arena is not None:
                result["timings"] = dict(arena.timings)
                result["reference_guard_profile"] = dict(arena.reference_endpoint.profile) if arena.reference_endpoint else None
                try:
                    self.stage("before_real_fanout_close")
                    def cleanup_progress(receipt):
                        result["fanout_cleanup"] = receipt
                        self.stage("real_fanout_cleanup", removed_meshes=receipt["removed_meshes"],
                            remaining_owned_ids=receipt["remaining_owned_ids"], cleanup_stage=receipt["stage"])
                        publish(self.out/"REAL_POSE_FANOUT.json", dict(result, complete=False))
                    arena.cleanup_checkpoint = cleanup_progress
                    arena.cleanup_deadline = time.monotonic()+30.
                    result["fanout_cleanup"] = lease.release()
                    result["timings_after_cleanup"] = dict(arena.timings)
                except BaseException as error:
                    if arena.cleanup_receipt is not None:
                        result["fanout_cleanup"] = arena.cleanup_receipt
                    result["cleanup_errors"].append(repr(error))
                    result["source_cleanup_deferred"] = "Owned fan-out borrower did not close; source-close gate retained"
            else:
                lease.restore()
            try:
                result["source_guard"] = cap.verify()
                need(result["source_guard"].get("original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged") is True,
                    "Final original source proof failed")
            except BaseException as error: result["errors"].append("final source proof: "+repr(error))
            result["seconds"] = time.perf_counter()-began
            result["timing_scope"] = "Inclusive nested spans; QA native-copy/complete-witness costs are not export throughput"
            result["complete"] = bool(result["complete"] and not result["errors"] and not result["cleanup_errors"])
            result["limits"] = ["Native replicas170 + render cohorts237 are diagnostic-owned, not an installed render design",
                "Fresh cohort copy/complete witness costs are QA only and excluded from production-export projections",
                "Object transforms and original CPU frames are witnessed separately, not applied atomically to a renderer",
                "All17 actions, raster/finalpixels, game launch and the45-minute goal remain unverified"]
            publish(self.out/"REAL_POSE_FANOUT.json", result)
        return result


def main():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--full-inventory", action="store_true")
    parser.add_argument("--start-token", type=Path, required=True)
    parser.add_argument("--allocator-cache", default="off")
    for name in ("hybrid1x", "reuse-cycle", "geometry-controls"):
        parser.add_argument("--"+name, action="store_true")
    args, _ = parser.parse_known_args(sys.argv[sys.argv.index("--")+1:])
    need(args.full_inventory and args.allocator_cache == "off" and not args.hybrid1x
        and not args.reuse_cycle and not args.geometry_controls, "Exact no-render CPU full-inventory field gate required")
    from hybrid_batch_probe import main as shared_main, current_memory_sampler

    def capture_factory(*positional, **options):
        # The maintained runner already validated START and imported helpers,
        # but has not entered the original actor constructor at this seam.
        limit = start_budget(args.start_token)
        sample, _ = current_memory_sampler()
        need(sample()["job_limit_bytes"] == limit, "Actual full-field hard Job differs from validated START")
        import bpy
        need(bpy.app.background and bpy.app.version == (4, 4, 0) and bpy.app.build_hash == b"05377985c527"
            and bpy.context.scene.render.threads == 1, "Pinned background CPU1 source field gate required")
        if options.pop("enabled", False):
            from shield_pool import create_capture
            return create_capture(*positional, enabled=True, **options)
        from hybrid_batch import create_capture
        return create_capture(*positional, **options)

    def factory(*positional, **options):
        return RealPoseExperiment(*positional, expected_job_bytes=start_budget(args.start_token), **options)
    return shared_main(capture_factory=capture_factory, experiment_factory=factory,
        extra_sources=tuple(HERE/name for name in ("pose_fanout_probe.py", "pose_fanout.py",
            "bounded_mesh_cleanup.py", "mesh_ownership_probe.py",
            "pose_mesh_fields.py", "pose_update_channel.py", "full_catalogue_probe.py",
            "frozen_pose.py", "frozen_shader_fields.py", "variant_field_probe.py")))


if __name__ == "__main__": main()
