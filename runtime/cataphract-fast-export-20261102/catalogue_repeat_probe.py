"""One staged original film8, two separate official direct readback jobs.

Only jobA is cropped/encoded by the unchanged pool. JobB is observed in memory
before any crop/encoding/release. This is a diagnostic, never quality acceptance.
"""
import argparse
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOT = HERE.parents[1]
import catalogue_slice_probe as shared
from catalogue_film_scope import FilmScope, field_receipt
from catalogue_transport_control import PLAN_SHA, POINTS, compare_fields, point_values

SCOPE = FilmScope.repeat_control()
MAX_JOB_BYTES, RESIDENT_BYTES, MAX_SECONDS = shared.MAX_JOB_BYTES, shared.RESIDENT_BYTES, shared.MAX_SECONDS
need = shared.need


@dataclass(frozen=True)
class StagedInputWitness:
    """Immutable passive observation, never proof of all evaluated inputs."""
    MAX_BYTES, MAX_CHANGES, MAX_DIFF_BYTES = 2*2**20, 64, 64*2**10
    raw: bytes
    populations: tuple
    max_bytes: int

    @staticmethod
    def validate_max_bytes(max_bytes):
        need(type(max_bytes) is int and max_bytes in (2*2**20, 4*2**20),
             "Exact witness max_bytes must be 2MiB or 4MiB")

    def __init__(self, value, populations, *, max_bytes=2*2**20):
        self.validate_max_bytes(max_bytes)
        raw = json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()
        need(len(raw) <= max_bytes, "Staged scalar/binding witness exceeds"+str(max_bytes//2**20)+"MiB")
        object.__setattr__(self, "raw", raw)
        object.__setattr__(self, "populations", tuple(sorted(populations.items())))
        object.__setattr__(self, "max_bytes", max_bytes)

    def record(self):
        return dict(sha256=hashlib.sha256(self.raw).hexdigest(), bytes=len(self.raw),
            **dict(self.populations), full_geometry_or_evaluated_inputs_proven=False)

    @staticmethod
    def _display(value):
        raw = json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()
        if len(raw) <= 256: return dict(value=value)
        return dict(json_bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
            utf8_prefix=raw[:256].decode("utf8", errors="replace"))

    def compare(self, other):
        need(type(other) is StagedInputWitness, "Actual bounded staged witness required")
        changes, count, report_bytes = [], 0, 2
        def walk(left, right, path):
            if type(left) is type(right) and isinstance(left, dict):
                for key in sorted(left.keys() | right.keys()):
                    route = path+"/"+key.replace("~", "~0").replace("/", "~1")
                    if key not in left: emit(route, None, right[key], "added")
                    elif key not in right: emit(route, left[key], None, "removed")
                    else: walk(left[key], right[key], route)
            elif type(left) is type(right) and isinstance(left, list):
                for index in range(max(len(left), len(right))):
                    route = path+"/"+str(index)
                    if index >= len(left): emit(route, None, right[index], "added")
                    elif index >= len(right): emit(route, left[index], None, "removed")
                    else: walk(left[index], right[index], route)
            elif type(left) is not type(right) or json.dumps(left) != json.dumps(right):
                emit(path, left, right, "changed")
        def emit(path, left, right, kind):
            nonlocal count, report_bytes
            count += 1
            if len(changes) >= self.MAX_CHANGES: return
            row = dict(path=self._display(path), kind=kind,
                before=self._display(left), after=self._display(right))
            size = len(json.dumps(row, allow_nan=False).encode())+2
            if report_bytes+size <= self.MAX_DIFF_BYTES-1024:
                changes.append(row)
                report_bytes += size
        walk(json.loads(self.raw), json.loads(other.raw), "")
        result = dict(observed_equal=self.raw == other.raw, changed_fields=count,
            changes=changes, changes_truncated=count > len(changes),
            scope="Passive scalar/binding metadata only; changes are observations, not quality acceptance or complete evaluated-input identity.")
        need(len(json.dumps(result, allow_nan=False).encode()) <= self.MAX_DIFF_BYTES,
             "Bounded staged difference report exceeds64KiB")
        return result


def staged_input_witness(cap, *, max_bytes=2*2**20):
    """Passive binding/scalar receipt, NOT full derived/evaluated geometry proof."""
    StagedInputWitness.validate_max_bytes(max_bytes)
    def identity(value):
        if value is None: return None
        return [int(value.as_pointer()), int(getattr(value, "session_uid", 0))]
    def matrix(value): return [[float(cell) for cell in row] for row in value]
    def tree(value):
        return None if value is None else dict(identity=identity(value), nodes=len(value.nodes), links=len(value.links))
    s = cap.s
    objects, materials, meshes, lights = [], {}, set(), 0
    current = list(s.objects)
    need(0 < len(current) <= 8192, "Bounded staged object receipt required")
    for ob in sorted(current, key=lambda value: value.as_pointer()):
        data = ob.data
        slots = []
        need(len(ob.material_slots) <= 64, "Bounded staged material slots required")
        for slot in ob.material_slots:
            material = slot.material
            slots.append([slot.link, identity(material)])
            if material is not None: materials[material.as_pointer()] = dict(identity=identity(material),
                use_nodes=material.use_nodes, tree=tree(material.node_tree))
        row = dict(identity=identity(ob), name=ob.name, type=ob.type, data=identity(data),
            matrix=matrix(ob.matrix_world), parent=identity(ob.parent), constraints=len(ob.constraints), modifiers=len(ob.modifiers),
            flags={key:getattr(ob, key) for key in ("hide_render", "hide_viewport", "visible_camera", "visible_shadow",
                "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter", "pass_index",
                "is_holdout", "is_shadow_catcher")}, color=list(ob.color), slots=slots)
        if ob.type == "MESH":
            meshes.add(data.as_pointer())
            row["mesh_counts"] = [len(getattr(data, key)) for key in ("vertices", "edges", "loops", "polygons")]
            row["mesh_materials"] = [identity(material) for material in data.materials]
        elif ob.type == "LIGHT":
            lights += 1
            row["light"] = dict(type=data.type, energy=float(data.energy), color=list(data.color),
                size=getattr(data, "size", None), size_y=getattr(data, "size_y", None),
                shape=getattr(data, "shape", None), use_nodes=data.use_nodes, tree=tree(data.node_tree))
        objects.append(row)
    r, c, camera = s.render, s.cycles, s.camera
    need(camera is not None, "Actual staged camera required")
    value = dict(scene=identity(s), layer=int(s.view_layers[0].as_pointer()), frame=[s.frame_current, s.frame_subframe],
        camera=dict(identity=identity(camera), data=identity(camera.data),
            projection={key:getattr(camera.data,key) for key in ("type", "ortho_scale", "clip_start", "clip_end",
                "lens", "sensor_fit", "sensor_width", "sensor_height", "shift_x", "shift_y")},
            dof={key:getattr(camera.data.dof,key) for key in ("use_dof", "focus_distance", "aperture_fstop",
                "aperture_blades", "aperture_rotation", "aperture_ratio")}, focus_object=identity(camera.data.dof.focus_object)),
        render={key:getattr(r,key) for key in ("engine", "resolution_x", "resolution_y", "resolution_percentage",
            "use_border", "use_crop_to_border", "threads_mode", "threads", "use_compositing", "use_sequencer", "use_persistent_data",
            "film_transparent", "use_motion_blur")},
        cycles={key:getattr(c,key) for key in ("device", "samples", "seed", "use_animated_seed", "use_adaptive_sampling",
            "use_denoising", "shading_system", "filter_width", "pixel_filter_type")},
        world=dict(identity=identity(s.world), use_nodes=s.world.use_nodes, color=list(s.world.color), tree=tree(s.world.node_tree)), objects=objects,
        materials=[materials[key] for key in sorted(materials)])
    return StagedInputWitness(value, dict(objects=len(objects), meshes=len(meshes),
        materials=len(materials), lights=lights), max_bytes=max_bytes)


def job_receipt(value, sequence, *, diagnostic_compositor=False):
    need(type(value) is dict and value.get("sequence") == sequence
        and value.get("render_calls") == value.get("finish_calls") == 1 and value.get("errors") == []
        and value.get("diagnostic_compositor") is diagnostic_compositor, "Actual separate native job compositor receipt required")
    need(len(json.dumps(value, allow_nan=False).encode()) <= 16384, "Bounded actual native job receipt required")
    return deepcopy(value)


class RepeatFilm(shared.SingleFilm):
    def __init__(self, *args, sample, split_aov_stock=False, postprocess_capability=None, **kwargs):
        need(type(split_aov_stock) is bool, "Exact split-AOV diagnostic bool required")
        self.split_aov_stock = split_aov_stock
        if split_aov_stock:
            need(postprocess_capability is not None, "Qualified postprocess evidence required for split stock mode")
            from actor_split_aov import SplitPoolFactory
            kwargs["pool_factory"] = SplitPoolFactory(kwargs["pool_factory"], args[2], args[1], kwargs["check"])
            original_backend = kwargs["backend_factory"]
            def backend(*values):
                return original_backend(*values, diagnostic_compositor=True, postprocess_capability=postprocess_capability)
            kwargs["backend_factory"] = backend
        else:
            need(postprocess_capability is None, "Ordinary mode must not receive split capability")
        self.sample, self.films, self.active, self.jobs = sample, [], None, []
        self.observations = 0
        kwargs["scope"] = SCOPE
        super().__init__(*args, **kwargs)
        self.result.update(schema="cat-same-staged-repeat-control/1", films=self.films,
            first_render_CLYs_only=True, second_render_CLYs_encoded=False, raw_full_films_saved=False,
            complete_color_phase=False, scheduled_pool_batches=1,
            counter_scope="Inherited render_calls/cap actual_render_calls count one scheduled arm; actual BPy jobs are separately acknowledged as two backend/manager jobs.",
            split_aov_stock=split_aov_stock, stock_IO_between_jobs=split_aov_stock)

    def plan(self):
        super().plan()
        need(self.result["original_plan_sha256"] == PLAN_SHA and len(self.pairs) == 32,
             "Literal original film8/32 placements required")
        selected = self.plans[8]
        self.first = self.plan_rows[8]
        self.result.update(first_plan=self.first, selected_plan=self.first,
            estimated_peak_output_bytes=self.scope.packet_budget+24*2**20+65536,
            pair_retained_field_bytes=selected.pixels*56,
            pair_conservative_readback_array_bytes=selected.pixels*72,
            memory_forecast_scope="Two28B/px fields plus existing conservative44B/px readback peak; GPU/driver/crops/allocator additional, actual fit unqualified.")
        if self.split_aov_stock:
            peak=max(selected.pixels*64+26*2**20,selected.pixels*40+50*2**20)+2*2**20
            need(peak < self.scope.output_budget,"Split stock/archive forecast exceeds existing96MiB census")
            self.result.update(estimated_peak_output_bytes=peak,
                split_numpy_peak_forecast=selected.pixels*104+2*2**20,
                split_forecast_scope="Includes first scalar archive/current stock files or both scalar archives/CLYs plus logs/report; native compositor/driver memory remains unqualified.")

    def memory(self):
        value = self.sample()
        need(value["job_limit_bytes"] == MAX_JOB_BYTES, "Actual repeat Job differs")
        return {key:value[key] for key in ("private_bytes", "working_set_bytes", "job_peak_commit_bytes", "job_limit_bytes")}

    def on_stage(self, name, metadata):
        if name == "before_pool":
            need(self.active is None and not self.films, "Exactly one staged pool batch required")
            self.active = dict(index=8, state="STAGING", memory_before=self.memory(), plan=self.plan_rows[8])
            self.films.append(self.active)
        if self.active is None: return
        row = self.active
        if name == "pre_render":
            need(row["state"] == "STAGING", "Original film8 stages only once")
            self.witness_a = staged_input_witness(self.cap)
            row["staged_before_job1"] = self.witness_a.record()
            row["nonce_a"] = str(os.getpid())+"-"+str(time.perf_counter_ns())
            row["state"] = "RENDERING_A"
            print("CAT_CATALOGUE_FILM_BEGIN "+row["nonce_a"], file=sys.stderr, flush=True)
        if name == "post_render":
            need(row["state"] == "RENDERING_A", "First ordinary backend job order differs")
            print("CAT_CATALOGUE_FILM_END "+row["nonce_a"], file=sys.stderr, flush=True)
            first = job_receipt(self.backend.record["last_job"], 1, diagnostic_compositor=self.split_aov_stock)
            self.jobs.append(dict(nonce=row["nonce_a"], receipt=first))
            row["state"] = "A_COMPLETE"
        if name == "after_pool_release":
            need(row["state"] == "OBSERVED" and self.observations == 1, "Paired observation must precede pool release")
            row.update(state="COMPLETE", memory_after=self.memory()); self.active = None

    def observe(self, index, plan, boxes, first):
        self.guard_plan(index, plan, boxes)
        row = self.active
        need(row is not None and index == 8 and row["state"] == "A_COMPLETE" and self.observations == 0,
             "One observer inside the still-staged original film8 required")
        if self.split_aov_stock:
            row["split_stock_job1"] = self.cap.split_aov_scope.read_job(1, plan, first)
        witness_b = staged_input_witness(self.cap)
        row["staged_before_job2"] = witness_b.record()
        row["staged_changes_after_job1"] = self.witness_a.compare(witness_b)
        self.witness_a = None
        self.policy()
        nonce = str(os.getpid())+"-"+str(time.perf_counter_ns())
        second = None
        print("CAT_CATALOGUE_FILM_BEGIN "+nonce, file=sys.stderr, flush=True)
        try:
            second, receipt = self.backend.render("pbr2x", (plan.width, plan.height))
        finally:
            print("CAT_CATALOGUE_FILM_END "+nonce, file=sys.stderr, flush=True)
        try:
            self.jobs.append(dict(nonce=nonce, receipt=job_receipt(receipt, 2, diagnostic_compositor=self.split_aov_stock)))
            if self.split_aov_stock:
                row["split_stock_job2"] = self.cap.split_aov_scope.read_job(2, plan, second)
            witness_c = staged_input_witness(self.cap)
            row["staged_after_job2"] = witness_c.record()
            row["staged_changes_during_job2"] = witness_b.compare(witness_c)
            self.policy()
            row["field_observations"] = [field_receipt(self.np, plan, values) for values in (first, second)]
            row["full_field_differences"] = compare_fields(self.np, first, second)
            row["full_fields_bit_identical"] = all(value["bit_changes"] == 0 for value in row["full_field_differences"].values())
            placements = {entry:(x,y) for entry,x,y in plan.placements}
            points = []
            for entry, coordinates in POINTS.items():
                if entry not in placements: continue
                px,py = placements[entry]; left,top,_,_ = boxes[entry]
                for x,y in coordinates:
                    fx,fy = px+x-left, py+y-top
                    need(0 <= fx < plan.width and 0 <= fy < plan.height, "Known point outside fixed original film8")
                    points.append(dict(entry=entry, packed=[fx,fy], first=point_values(self.np,first,fx,fy),
                        second=point_values(self.np,second,fx,fy)))
            need(points, "Actual original-film8 known covered points required")
            row.update(known_points=points, state="OBSERVED", memory_after_pair=self.memory())
            self.observations += 1
        finally:
            del second
        self.check()

    def validate_stream_ack(self, rows, stats):
        need(len(rows) == stats["views"] == len(self.pairs) == 32 and len(stats["batches"]) == 1
            and self.cap._render_calls == self.started_renders == 1 and self.backend.calls == 2
            and self.observations == 1 and self.active is None and len(self.films) == 1
            and self.films[0]["state"] == "COMPLETE" and len(self.jobs) == 2,
            "One scheduled batch/32 first CLYs/two real backend jobs ACK required")
        native = self.backend.manager.stats()
        need(native["native_renders"] == native["official_finishes"] == 2
            and native["cleanup_errors"] == [] and len(native["recent_jobs"]) == 2,
            "Two actual official native render/finish callbacks required")
        for sequence, (row, actual) in enumerate(zip(self.jobs, native["recent_jobs"]), 1):
            need(row["receipt"] == job_receipt(actual, sequence, diagnostic_compositor=self.split_aov_stock), "Actual manager job receipt changed")

    def run(self):
        result = super().run()
        result["native_jobs"] = self.jobs
        result["scheduled_arm_dispatches"] = self.cap._render_calls if self.cap is not None else 0
        result["backend_render_calls"] = getattr(self.backend, "calls", 0)
        result["started_render_boundaries"] = self.started_renders
        try:
            result["actual_bpy_jobs"] = self.backend.manager.stats()["native_renders"] if self.backend is not None else 0
        except BaseException as error:
            result["errors"].append("final native telemetry: "+repr(error)); result["complete"] = False
        result["experiment_complete"] = result["complete"]
        result["full_fields_bit_identical"] = bool(self.films and self.films[0].get("full_fields_bit_identical"))
        if self.split_aov_stock and self.cap is not None:
            result["split_aov_cleanup"] = getattr(self.cap,"split_aov_cleanup",None)
            result["split_aov_rows"] = self.cap.split_aov_scope.rows
            if not result["split_aov_cleanup"] or result["split_aov_cleanup"].get("complete") is not True:
                result["errors"].append("Split owned cleanup not acknowledged");result["complete"]=False
            result["experiment_complete"]=result["complete"]
        comparisons = [self.films[0].get(key) for key in ("staged_changes_after_job1", "staged_changes_during_job2")] if self.films else []
        result["observed_staged_metadata_equal"] = all(row["observed_equal"] for row in comparisons) if comparisons and all(comparisons) else None
        result["limits"] = "Diagnostic only:32 jobA CLYs/two raw observations. Passive metadata drift is retained as observation, not an identity gate; no complete derived/evaluated input identity, quality, bank or inner-session reuse claim. Only explicit pool restaging is excluded."
        return result


def run_control(bpy, np, out, scratch, stage, role, sample, *, check=lambda: None,
                split_aov_stock=False, postprocess_capability=None):
    need(type(split_aov_stock) is bool, "Exact split-AOV diagnostic bool required")
    need(split_aov_stock is (postprocess_capability is not None), "Split mode/capability disagreement")
    def experiment(*args, **kwargs):
        if split_aov_stock:
            kwargs.update(split_aov_stock=True, postprocess_capability=postprocess_capability)
        return RepeatFilm(*args, sample=sample, **kwargs)
    result = shared.run_slice(bpy, np, out, scratch, stage, role, check=check, experiment_factory=experiment)
    if result["complete"]:
        try:
            proof = result["canonical_verification"]
            need(proof["calls"] == 6 and proof["guards_skipped"] == 0 and all(row["complete"] for row in proof["rows"]),
                 "All six unchanged canonical source guards required")
        except BaseException as error:
            result["errors"].append("canonical ACK: "+repr(error)); result["complete"] = False
    result["experiment_complete"] = result["complete"]
    return result


def parse_logs(raw, device_id, jobs):
    need(type(raw) is bytes and 0 < len(raw) <= shared.MAX_LOG_BYTES and len(jobs) == 2, "Bounded two-job native log required")
    text = raw.decode("utf8", errors="replace"); lines = text.splitlines()
    pattern = r"^Path tracing on: ([^\r\n]+)\r?$|^Rendered (\d+) samples in ([0-9.eE+-]+) seconds\s*$"
    expected = shared.GPU_NAME+" (OptiX) ["+device_id+"]"
    need("All OptiX knobs on default." in text and "Buffer allocate: __sbt," in text, "Actual default OptiX pipeline proof required")
    previous, rows = -1, []
    for ordinal, job in enumerate(jobs):
        nonce = job["nonce"]; need(re.fullmatch(r"[0-9]+-[0-9]+", nonce) is not None, "Exact native job nonce required")
        begin,end = "CAT_CATALOGUE_FILM_BEGIN "+nonce, "CAT_CATALOGUE_FILM_END "+nonce
        need(lines.count(begin) == lines.count(end) == 1, "Unique two-job log scopes required")
        left,right = lines.index(begin),lines.index(end); need(previous < left < right, "Ordered separate job log scopes required"); previous=right
        events = re.findall(pattern, "\n".join(lines[left+1:right]), re.MULTILINE)
        need(len(events) == 2 and events[0] == (expected,"","") and events[1][0] == "" and events[1][1] == "64",
             "Exactly one actual OptiX64 render per job required")
        seconds = float(events[1][2]); need(math.isfinite(seconds) and 0 < seconds <= MAX_SECONDS, "Finite native sampling time required")
        rows.append(dict(sequence=ordinal+1, samples=64, sampling_seconds=seconds))
    need(len(re.findall(pattern,text,re.MULTILINE)) == 4, "Exactly two actual native jobs required")
    return dict(verified=True, render_calls=2, samples_per_job=64, jobs=rows, log_bytes=len(raw), log_sha256=hashlib.sha256(raw).hexdigest())


def validate_split_mode(hold, requested, helper_path):
    need(type(requested) is bool and type(hold.get("splitAOVStock", False)) is bool
         and hold.get("splitAOVStock", False) is requested, "Split CLI/HOLD bool disagreement")
    if requested:
        expected = hold.get("splitAOVHelperSha256")
        need(type(expected) is str and re.fullmatch(r"[0-9a-f]{64}", expected) is not None
             and helper_path.is_file() and 0 < helper_path.stat().st_size <= 65536
             and shared.file_sha(helper_path) == expected, "Exact split helper SHA authority required")


def authorize(split_aov_stock=False):
    import resource_safety as safety
    hold = safety.require_released_hold()
    validate_split_mode(hold, split_aov_stock, HERE/"actor_split_aov.py")
    safety.load_work_envelope(hold).validate_pilot(Path(__file__).relative_to(ROOT).as_posix(), shared.file_sha(__file__),
        budget=MAX_JOB_BYTES, resident=RESIDENT_BYTES, timeout=MAX_SECONDS, blender_threads=2, cycles_allocation_log=True)
    return hold


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ("start-token", "out", "scratch"): parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--split-aov-stock", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else None)
    hold = authorize(args.split_aov_stock); split = sys.argv.index("--")
    need(sys.argv[1:split] == ["--background", "--factory-startup", "-t", "2", "--python-exit-code", "1",
        "--debug-cycles", "--verbose", "3", "--python", str(Path(__file__).resolve())], "Exact factory CPU2/allocation-log3 command required")
    from assembly_probe import await_budget
    budget = await_budget(args.start_token)
    need(budget == MAX_JOB_BYTES, "Exact repeat5.25GiB Job required")
    hold = authorize(args.split_aov_stock)  # Renew exact mode/helper/worker authority after START.
    from hybrid_batch_probe import pin_sources, source_paths, current_memory_sampler, StageLog
    from catalogue_thread_role import Cpu1ToGpu2Role
    helpers = [HERE/name for name in ("catalogue_repeat_probe.py", "catalogue_transport_control.py", "catalogue_film_scope.py",
        "catalogue_slice_probe.py", "output_census.py", "catalogue_gpu_probe.py", "catalogue_snapshot.py", "catalogue_pool.py",
        "catalogue_thread_role.py", "frozen_catalogue.py", "frozen_pose.py", "frozen_shader_fields.py", "pool_readback.py",
        "cycles_readback.py", "cycles_callback_probe.py", "shield_frozen_render.py", "gpu_safety_probe.py", "resource_safety.py", "work_envelope.py")]
    if args.split_aov_stock:
        helpers += [HERE/name for name in ("actor_split_aov.py", "aov_split_probe.py", "postprocess_capability.py")]
    pins = pin_sources(args.source_ref, paths=source_paths()+helpers)
    role = Cpu1ToGpu2Role.from_start_token(args.start_token)
    from shield_frozen_render import validate_output, DeviceScope
    from gpu_safety_probe import allocation_unit
    out,scratch = validate_output(args.out,args.scratch)
    need(all(not p.is_relative_to(shared.INPUT) and not shared.INPUT.is_relative_to(p) for p in (out,scratch)), "Protected catalogue/output overlap")
    unit = allocation_unit(out); need(unit <= 4096, "Repeat output forecast requires <=4KiB clusters")
    for path in (out,scratch): path.mkdir(parents=True, exist_ok=True)
    import bpy
    import numpy as np
    need(bpy.app.background and bpy.app.version == (4,4,0) and bpy.app.build_hash == b"05377985c527", "Pinned background Blender required")
    capability = None
    if args.split_aov_stock:
        import cycles
        from catalogue_transport_control import early_postprocess
        from postprocess_capability import load_postprocess_capability
        from cycles_readback import diagnostic_postprocess_proof
        proof = early_postprocess(bpy, cycles)
        capability = load_postprocess_capability(hold, proof["stock_signature"])
        need(diagnostic_postprocess_proof(cycles, postprocess_capability=capability).get("qualified"),
             "Qualified public postprocess flag required before heavy input/GPU")
    sample,startup = current_memory_sampler(); need(sample()["job_limit_bytes"] == budget, "Actual repeat Job differs")
    stage = StageLog(out/"stages.jsonl", sample, max_rows=256); devices = DeviceScope(bpy,tiny=False); began = time.perf_counter()
    result = dict(complete=False, errors=[], cleanup_errors=[], quality_equivalence_verified=False, complete_phase=False, complete_bank=False)
    def check():
        need(time.perf_counter()-began <= MAX_SECONDS, "Finite repeat deadline reached")
        shared.check_output(out,scratch,unit,scope=SCOPE)
    try:
        selection = devices.apply(); active = [d for d in selection["devices"] if d["use"]]
        need(len(active) == 1 and active[0]["type"] == "OPTIX" and active[0]["name"] == shared.GPU_NAME, "Exactly one qualified OptiX device required")
        result = run_control(bpy,np,out,scratch,stage,role,sample,check=check, split_aov_stock=args.split_aov_stock, postprocess_capability=capability); result["gpu_selection"] = selection
        if result["complete"]:
            with (out.parent/"stderr.log").open("rb") as stream: raw = stream.read(shared.MAX_LOG_BYTES+1)
            result["native_sampling"] = parse_logs(raw,active[0]["id"],result["native_jobs"])
    except BaseException as error: result["errors"].append(repr(error)); result["complete"] = False
    finally:
        try: result["device_cleanup"] = devices.close()
        except BaseException as error: result["cleanup_errors"].append("device: "+repr(error))
        try:
            loaded = [Path(m.__file__).resolve() for m in tuple(sys.modules.values())
                if isinstance(getattr(m,"__file__",None),str) and Path(m.__file__).resolve().is_relative_to(ROOT) and Path(m.__file__).suffix == ".py"]
            pins.update(pin_sources(args.source_ref,paths=loaded))
            need(pin_sources(args.source_ref,paths=[ROOT/name for name in pins]) == pins, "Executed repeat sources changed")
            result["output_allocated_bytes"] = shared.check_output(out,scratch,unit,scope=SCOPE)
        except BaseException as error: result["errors"].append("final source/output: "+repr(error))
        result.update(source_ref=args.source_ref, source_files=pins, hard_job_bytes=budget, resident_estimate_bytes=RESIDENT_BYTES,
            memory_startup=startup, stage_memory=stage.summary(), experiment_complete=False)
        result["complete"] = bool(result["complete"] and not result["errors"] and not result["cleanup_errors"])
        result["experiment_complete"] = result["complete"]
        need(len(json.dumps(result,allow_nan=False).encode()) <= shared.REPORT_RESERVE, "Bounded repeat report required")
        stage.close(); shared.publish(out/"CATALOGUE_REPEAT.json",result)
    need(result["complete"], "Same-staged repeat diagnostic incomplete; retain partial evidence")


if __name__ == "__main__": main()
