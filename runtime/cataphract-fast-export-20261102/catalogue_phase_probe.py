"""Fixed original phase96/24films/592colors; no reconstructed actor/full bank.

Reuse one snapshot, one ordinary pool and one persistent direct-readback backend.
Only first-film raw HDR is saved; later fields leave compact hashes/ranges.
Root alone may release the separate exact phase-stage authority and execute.
"""
import argparse
from copy import deepcopy
import hashlib
import json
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
from hybrid_batch_probe import PacketSink

SCOPE = FilmScope.phase()
MAX_JOB_BYTES, RESIDENT_BYTES, MAX_SECONDS = shared.MAX_JOB_BYTES, shared.RESIDENT_BYTES, shared.MAX_SECONDS
ORIGINAL_PLAN_SHA = "57f59c866306a7b86c97c0adb6400894abaadda3621c61b055dacb6ecb11a7c4"
SHADOW_REFERENCE = ROOT/"_work/cataphract-fast-export-20261102/bank_reference_lance_walk96_20261103/manifest.json"
SHADOW_REFERENCE_SHA = "6924e2031bf9aa6e647e901f976f71937cda800c96331faed45127d9e6605765"
need = shared.need


class ExactTilePoolFactory:
    """Fixed opt-in adapter; retain the existing ordinary pool and shader rewrite."""
    def __init__(self, factory, *, preserve_geometry_cohorts=False):
        need(type(preserve_geometry_cohorts) is bool, "Explicit geometry-cohort boolean required")
        self.factory, self.preserve_geometry_cohorts = factory, preserve_geometry_cohorts

    def __call__(self, *, resident):
        need(resident is False, "Exact-material phase uses only the original ordinary pool")
        capture = self.factory(resident=False)
        def construct(*args, **kwargs):
            need(not {"exact_tile_materials", "preserve_geometry_cohorts"} & kwargs.keys(),
                "Fixed exact-material adapter cannot be overridden")
            options = dict(exact_tile_materials=True)
            if self.preserve_geometry_cohorts: options["preserve_geometry_cohorts"] = True
            return capture(*args, **kwargs, **options)
        return construct


class PhaseFilms(shared.SingleFilm):
    def __init__(self, *args, sample, exact_tile_materials=False, preserve_geometry_cohorts=False, **kwargs):
        need(type(exact_tile_materials) is bool and type(preserve_geometry_cohorts) is bool,
            "Explicit exact-material/geometry-cohort booleans required")
        need(not preserve_geometry_cohorts or exact_tile_materials, "Geometry-cohort control requires exact materials")
        self.exact_tile_materials = exact_tile_materials
        self.preserve_geometry_cohorts = preserve_geometry_cohorts
        if exact_tile_materials:
            kwargs["pool_factory"] = ExactTilePoolFactory(kwargs["pool_factory"],
                preserve_geometry_cohorts=preserve_geometry_cohorts)
        self.sample, self.ledger, self.active = sample, [], None
        self.original_encoder = kwargs["encoder"]
        kwargs.update(scope=SCOPE, encoder=self.encode_timed, sink_type=self.make_sink)
        super().__init__(*args, **kwargs)
        self.result.update(schema="cat-catalogue-original-phase/1", films=self.ledger,
            exact_tile_materials_requested=exact_tile_materials,
            preserve_geometry_cohorts_requested=preserve_geometry_cohorts,
            preserve_geometry_cohorts_enabled=False,
            expected_fresh_color_packets=592, fresh_color_packets=0, fresh_shadow_packets=0,
            complete_color_phase=False, complete_phase=False,
            companion_shadow_reference=dict(file=str(SHADOW_REFERENCE), sha256=SHADOW_REFERENCE_SHA,
                required_later=48, copied_or_rendered=False),
            performance_scope="First/subsequent separate jobs; cold caches and inner-session reuse unobserved")

    def plan(self):
        super().plan()
        need(self.result["original_plan_sha256"] == ORIGINAL_PLAN_SHA,
            "Exact closed API original24-film layout SHA required before GPU")
        if self.exact_tile_materials:
            self.result["exact_tile_materials_initial"] = self.material_report()
            self.result["exact_tile_materials_enabled"] = True
        actual = getattr(self.cap, "preserve_geometry_cohorts", False)
        need(type(actual) is bool and actual is self.preserve_geometry_cohorts,
            "Actual geometry-cohort policy differs from the requested control")
        self.result["preserve_geometry_cohorts_enabled"] = actual

    def material_report(self):
        report = self.cap.exact_tile_material_report()
        need(report.get("enabled") is True and report.get("complete_field_equality") is True
            and report.get("original_ids_reassigned") == 0
            and report.get("source_materials") == len(self.snapshot.bundle.manifest["fields"]["materials"]),
            "Actual complete exact-material registry required")
        self.result["exact_tile_materials_enabled"] = True
        return report

    def verify_material_records(self):
        """Supplement unchanged native source guards; never replace their checks."""
        began = time.perf_counter()
        proof = self.cap._exact_tile_materials.verify_records(
            self.snapshot.bundle.manifest["fields"]["materials"], self.snapshot.loader.materials)
        need(proof.get("complete") is True and proof.get("original_ids_reassigned") == 0
            and proof.get("checked_materials") == len(self.snapshot.loader.materials),
            "Complete sealed-record/current canonical-ID proof required before each film")
        return dict(proof=proof, seconds=time.perf_counter()-began,
            scope="Exact interner records and live original IDs; all native canonical/source guards remain unchanged")

    def encode_timed(self, *args, **kwargs):
        need(self.active is not None, "Encode outside actual film")
        started = time.perf_counter()
        try: return self.original_encoder(*args, **kwargs)
        finally: self.active["encode_seconds"] += time.perf_counter()-started

    def make_sink(self, out, pairs, np, quantize):
        need(len(pairs) == 592 and len(set(pairs)) == 592
            and len({case for case, _ in pairs}) == 74, "Exact74case/all8 phase sink required")
        sink = PacketSink(out, tuple(dict.fromkeys(case for case, _ in pairs)), 96, "phase96",
            np, quantize, controls=False, mode="pbr2x")
        self.phase_sink = sink
        owner = self
        class TimedSink:
            def __call__(self, *arguments):
                need(owner.active is not None, "Sink outside actual film")
                started = time.perf_counter()
                sink(*arguments)
                owner.active["sink_seconds"] += time.perf_counter()-started
                owner.active["packets"] += 1; owner.active["packet_bytes"] += len(arguments[2])
            def finish(self): return sink.finish()
        return TimedSink()

    def memory(self):
        value = self.sample()
        keys = ("private_bytes", "working_set_bytes", "job_peak_commit_bytes", "job_limit_bytes")
        need(all(type(value.get(key)) is int and value[key] >= 0 for key in keys)
            and value["job_limit_bytes"] == MAX_JOB_BYTES, "Actual phase memory/Job cap proof required")
        return {key: value[key] for key in keys}

    def on_stage(self, name, metadata):
        now = time.perf_counter()
        if name == "before_pool":
            need(self.active is None and len(self.ledger) < 24, "Sequential bounded original films required")
            index = len(self.ledger)
            self.active = dict(index=index, plan=self.plan_rows[index], state="STAGING",
                job_position="first" if index == 0 else "subsequent", encode_seconds=0., sink_seconds=0.,
                packets=0, packet_bytes=0, began=now, memory_before_staging=self.memory())
            self.ledger.append(self.active)
        if self.active is None: return
        row = self.active
        if name == "after_pool":
            row["staging_seconds"] = now-row["began"]
            if self.exact_tile_materials:
                row["exact_material_records"] = self.verify_material_records()
                row["exact_tile_materials"] = self.material_report()
                row["derived_material_ids"] = len(self.cap.tile_mats)
                row["mesh_palette_cohorts"] = self.cap.stats()["owned_meshes"]
                need(row["derived_material_ids"] == row["exact_tile_materials"]["requested_derived_materials"],
                    "Actual derived material cache differs from the registry")
        if name == "pre_render":
            need(row["state"] == "STAGING", "Exactly one render boundary per original film")
            need(not self.exact_tile_materials or "exact_material_records" in row,
                "Exact-material staging proof must precede fresh GPU entry")
            row.update(state="RENDERING", render_began=now, memory_before_render=self.memory(),
                log_nonce=str(os.getpid())+"-"+str(time.perf_counter_ns()))
            print("CAT_CATALOGUE_FILM_BEGIN "+row["log_nonce"], file=sys.stderr, flush=True)
        if name == "post_render":
            need(row["state"] == "RENDERING", "Missing original render boundary")
            print("CAT_CATALOGUE_FILM_END "+row["log_nonce"], file=sys.stderr, flush=True)
            job = deepcopy(self.backend.record["last_job"])
            need(job["sequence"] == row["index"]+1 and job["render_calls"] == job["finish_calls"] == 1
                and job["errors"] == [], "Exact separate native render/finish receipt required")
            need(len(json.dumps(job, allow_nan=False).encode()) <= 16384, "Compact scalar per-film receipt required")
            row.update(state="READBACK", render_readback_wall_seconds=now-row.pop("render_began"),
                native_job=job, memory_after_render=self.memory(), field_read_began=now)
        if name == "after_pool_release":
            need(row["state"] == "OBSERVED" and row["packets"] == len(self.plans[row["index"]].placements),
                "All observed original-film packets must finish before next staging")
            row.update(state="COMPLETE", total_seconds=now-row.pop("began"),
                post_render_crop_observe_encode_sink_seconds=now-row.pop("field_read_began"),
                memory_after_release=self.memory())
            self.active = None

    def observe(self, index, plan, boxes, fields):
        self.guard_plan(index, plan, boxes)
        need(self.active is not None and self.active["index"] == index and self.active["state"] == "READBACK",
            "Actual sequential film fields must match current native job")
        started = time.perf_counter()
        if index == 0:
            super().observe(index, plan, boxes, fields)
            rows = self.result["raw_hdr"]["fields"]
        else: rows = field_receipt(self.np, plan, fields)
        self.active.update(state="OBSERVED", fields=rows, observer_seconds=time.perf_counter()-started,
            raw_retained=index == 0)

    def run(self):
        result = super().run()
        if self.exact_tile_materials and self.cap is not None:
            try:
                result["exact_tile_materials_report"] = self.material_report()
                result["exact_material_film_proofs"] = sum("exact_material_records" in row for row in self.ledger)
                if result["complete"]:
                    need(result["exact_material_film_proofs"] == 24,
                        "Every original film requires its exact-material record proof")
            except BaseException as error:
                result["errors"].append("exact materials: "+repr(error))
                result["complete"] = result["experiment_complete"] = False
        if self.preserve_geometry_cohorts:
            result["geometry_cohorts_expected_complete"] = 237
            result["geometry_cohorts_observed_peak"] = max(
                (row.get("mesh_palette_cohorts", 0) for row in self.ledger), default=0)
            result["geometry_cohorts_observed_final"] = self.ledger[-1].get("mesh_palette_cohorts", 0) if self.ledger else 0
            if result["complete"]:
                try:
                    need(result["preserve_geometry_cohorts_enabled"] is True
                        and result["geometry_cohorts_observed_peak"] == result["geometry_cohorts_observed_final"] == 237,
                        "Complete material-only control must retain all237 original geometry cohorts")
                except BaseException as error:
                    result["errors"].append("geometry cohorts: "+repr(error))
                    result["complete"] = result["experiment_complete"] = False
        result["render_calls"] = getattr(self.backend, "calls", 0)
        result["render_call_scope"] = "Actual completed direct backend render/readback calls, including partial failures"
        result["started_render_boundaries"] = self.started_renders
        if hasattr(self, "phase_sink"):
            result["packets"] = self.phase_sink.rows
            result["fresh_color_packets"] = len(self.phase_sink.rows)
        if result["complete"]:
            try:
                need(self.active is None and len(self.ledger) == 24
                    and all(row["state"] == "COMPLETE" for row in self.ledger), "All24 film ledger ACKs required")
            except BaseException as error: result["errors"].append(repr(error)); result["complete"] = result["experiment_complete"] = False
        result["memory_scope"] = "Per-boundary process observations; Job peak is cumulative lifetime highwater, not a reset per-film peak. Supervisor samples continuously."
        return result


def run_phase(bpy, np, out, scratch, stage, role, sample, *, check=lambda: None,
              exact_tile_materials=False, preserve_geometry_cohorts=False):
    need(type(exact_tile_materials) is bool and type(preserve_geometry_cohorts) is bool,
        "Explicit exact-material/geometry-cohort booleans required")
    need(not preserve_geometry_cohorts or exact_tile_materials, "Geometry-cohort control requires exact materials")
    def experiment(*args, **kwargs):
        return PhaseFilms(*args, sample=sample, exact_tile_materials=exact_tile_materials,
            preserve_geometry_cohorts=preserve_geometry_cohorts, **kwargs)
    result = shared.run_slice(bpy, np, out, scratch, stage, role, check=check, experiment_factory=experiment)
    result["exact_tile_materials_requested"] = exact_tile_materials
    result["preserve_geometry_cohorts_requested"] = preserve_geometry_cohorts
    result["complete_color_phase"] = bool(result["complete"] and result.get("render_calls") == 24
        and len(result.get("packets", ())) == 592 and len(result.get("films", ())) == 24)
    result["complete_phase"] = result["complete_bank"] = result["quality_equivalence_verified"] = False
    return result


def parse_phase_log(raw, device_id, films):
    need(type(raw) is bytes and 0 < len(raw) <= shared.MAX_LOG_BYTES, "Bounded phase native log required")
    need(len(films) == 24 and [r["index"] for r in films] == list(range(24)), "All24 ordered actual film logs required")
    nonces = [row["log_nonce"] for row in films]
    need(len(set(nonces)) == 24 and all(type(n) is str and re.fullmatch(r"[0-9]+-[0-9]+", n) for n in nonces), "Unique bounded film nonces required")
    text = raw.decode("utf8", errors="replace"); lines = text.splitlines()
    pattern = r"^Path tracing on: ([^\r\n]+)\r?$|^Rendered (\d+) samples in ([0-9.eE+-]+) seconds\s*$"
    expected = shared.GPU_NAME+" (OptiX) ["+device_id+"]"
    need("All OptiX knobs on default." in text and "Buffer allocate: __sbt," in text,
        "Phase-wide actual OptiX pipeline proof absent")
    rows, last_end = [], -1
    for index, nonce in enumerate(nonces):
        begin, end = "CAT_CATALOGUE_FILM_BEGIN "+nonce, "CAT_CATALOGUE_FILM_END "+nonce
        need(lines.count(begin) == lines.count(end) == 1, "Per-film sampling scope absent/repeated")
        left, right = lines.index(begin), lines.index(end)
        need(last_end < left < right, "Ordered nonoverlapping film sampling scopes required"); last_end = right
        events = re.findall(pattern, "\n".join(lines[left+1:right]), re.MULTILINE)
        need(len(events) == 2 and events[0] == (expected, "", "") and events[1][0] == ""
            and events[1][1] == "64", "Every film requires one actual OptiX64-sample event")
        elapsed = float(events[1][2])
        need(0 < elapsed <= MAX_SECONDS and elapsed < float("inf"), "Finite positive native sampling time required")
        rows.append(dict(index=index, verified=True, device=expected, samples=64, sampling_seconds=elapsed, nonce=nonce))
    need(len(re.findall(pattern, text, re.MULTILINE)) == 48, "Exactly24 actual phase render events required")
    return dict(verified=True, films=rows, render_calls=24, samples_per_film=64,
        total_sampling_seconds=sum(r["sampling_seconds"] for r in rows),
        log_sha256=hashlib.sha256(raw).hexdigest(), log_bytes=len(raw),
        pipeline_evidence_scope="Phase-wide knobs/SBT evidence; warm jobs need not allocate a fresh SBT",
        scope="Native sampling only; independent nested per-film wall/encode/staging spans retained")


def authorize():
    import resource_safety as safety
    need(Path(safety.__file__).resolve() == HERE/"resource_safety.py", "Expected safety helper path")
    hold = safety.require_released_hold()
    safety.load_work_envelope(hold).validate_pilot(Path(__file__).relative_to(ROOT).as_posix(), shared.file_sha(__file__),
        budget=MAX_JOB_BYTES, resident=RESIDENT_BYTES, timeout=MAX_SECONDS, blender_threads=2, cycles_allocation_log=True)
    return hold


def validate_geometry_mode(hold, preserve, exact):
    mode = hold.get("preserveGeometryCohorts", False)
    need(type(mode) is bool and type(preserve) is bool and type(exact) is bool
        and mode is preserve and (not preserve or exact),
        "Geometry-cohort CLI must match exact HOLD boolean and requires exact materials")
    if "exactTileMaterialsRequired" in hold:
        need(type(hold["exactTileMaterialsRequired"]) is bool and hold["exactTileMaterialsRequired"] is exact,
            "Exact-material CLI must match explicit HOLD authority")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ("start-token", "out", "scratch"): parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--exact-tile-materials", action="store_true")
    parser.add_argument("--preserve-geometry-cohorts", action="store_true")
    return parser.parse_args(argv)


def main():
    args = parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else None)
    validate_geometry_mode(authorize(), args.preserve_geometry_cohorts, args.exact_tile_materials)
    split = sys.argv.index("--")
    need(sys.argv[1:split] == ["--background", "--factory-startup", "-t", "2", "--python-exit-code", "1",
        "--debug-cycles", "--verbose", "3", "--python", str(Path(__file__).resolve())], "Exact original native command required")
    from hybrid_batch_probe import pin_sources, source_paths, current_memory_sampler, StageLog
    from assembly_probe import await_budget
    helpers = [HERE/name for name in ("catalogue_phase_probe.py", "catalogue_film_scope.py", "catalogue_slice_probe.py", "output_census.py",
        "catalogue_gpu_probe.py", "catalogue_snapshot.py", "catalogue_pool.py", "catalogue_thread_role.py",
        "frozen_catalogue.py", "frozen_pose.py", "frozen_shader_fields.py", "pool_readback.py", "cycles_readback.py",
        "cycles_callback_probe.py", "shield_frozen_render.py", "gpu_safety_probe.py", "resource_safety.py", "work_envelope.py",
        "exact_tile_materials.py")]
    pins = pin_sources(args.source_ref, paths=source_paths()+helpers)
    budget = await_budget(args.start_token)
    need(budget == MAX_JOB_BYTES, "Exact original5.25GiB wholeJob required")
    from catalogue_thread_role import Cpu1ToGpu2Role
    role = Cpu1ToGpu2Role.from_start_token(args.start_token)
    from shield_frozen_render import validate_output, DeviceScope
    from gpu_safety_probe import allocation_unit
    out, scratch = validate_output(args.out, args.scratch)
    need(all(not p.is_relative_to(shared.INPUT) and not shared.INPUT.is_relative_to(p) for p in (out, scratch)), "Protected catalogue/output overlap")
    unit = allocation_unit(out)
    need(unit <= 4096, "Phase96MiB allocation forecast requires at most4KiB clusters")
    for path in (out, scratch): path.mkdir(parents=True, exist_ok=True)
    import bpy
    import numpy as np
    need(bpy.app.background and bpy.app.version == (4, 4, 0) and bpy.app.build_hash == b"05377985c527", "Pinned background Blender required")
    sample, startup = current_memory_sampler()
    need(sample()["job_limit_bytes"] == budget, "Actual phase Job differs from START")
    stage, devices = StageLog(out/"stages.jsonl", sample, max_rows=256), DeviceScope(bpy, tiny=False)
    began = time.perf_counter()
    def check():
        validate_geometry_mode(authorize(), args.preserve_geometry_cohorts, args.exact_tile_materials)
        need(time.perf_counter()-began <= MAX_SECONDS, "Finite phase deadline reached")
        shared.check_output(out, scratch, unit, scope=SCOPE)
    result = dict(complete=False, errors=[], cleanup_errors=[], complete_phase=False, complete_bank=False, quality_equivalence_verified=False,
        exact_tile_materials_requested=args.exact_tile_materials, exact_tile_materials_enabled=False,
        preserve_geometry_cohorts_requested=args.preserve_geometry_cohorts, preserve_geometry_cohorts_enabled=False)
    try:
        selection = devices.apply(); active = [d for d in selection["devices"] if d["use"]]
        need(len(active) == 1 and active[0]["type"] == "OPTIX" and active[0]["name"] == shared.GPU_NAME, "Exact qualified OptiX device required")
        result = run_phase(bpy, np, out, scratch, stage, role, sample, check=check,
            exact_tile_materials=args.exact_tile_materials, preserve_geometry_cohorts=args.preserve_geometry_cohorts)
        result["gpu_selection"] = selection
        with (out.parent/"stderr.log").open("rb") as stream: raw = stream.read(shared.MAX_LOG_BYTES+1)
        result["native_sampling"] = parse_phase_log(raw, active[0]["id"], result["films"])
    except BaseException as error: result["errors"].append(repr(error)); result["complete"] = False
    finally:
        try: result["device_cleanup"] = devices.close()
        except BaseException as error: result["cleanup_errors"].append("device: "+repr(error))
        try:
            loaded = [Path(m.__file__).resolve() for m in tuple(sys.modules.values())
                if isinstance(getattr(m, "__file__", None), str) and Path(m.__file__).resolve().is_relative_to(ROOT)
                and Path(m.__file__).suffix == ".py"]
            pins.update(pin_sources(args.source_ref, paths=loaded))
            need(pin_sources(args.source_ref, paths=[ROOT/name for name in pins]) == pins, "Executed phase source bookend changed")
            result["output_allocated_bytes"] = shared.check_output(out, scratch, unit, scope=SCOPE)
        except BaseException as error: result["errors"].append("final source/output bookend: "+repr(error))
        result.update(source_ref=args.source_ref, source_files=pins, hard_job_bytes=budget, resident_estimate_bytes=RESIDENT_BYTES,
            memory_startup=startup, stage_memory=stage.summary(), clock=dict(perf_counter=shared.clock_info("perf_counter"),
                inherited_monotonic=shared.clock_info("monotonic")))
        result["complete"] = bool(result["complete"] and not result["errors"] and not result["cleanup_errors"])
        result["experiment_complete"] = result["complete"]
        result["complete_color_phase"] = bool(result["complete"] and result.get("complete_color_phase"))
        result["complete_phase"] = False
        need(len(json.dumps(result, allow_nan=False).encode()) <= shared.REPORT_RESERVE, "Bounded phase report exceeds2MiB")
        stage.close(); shared.publish(out/"CATALOGUE_PHASE.json", result)
    need(result["complete"], "Original-color phase experiment incomplete; retain partial evidence")


if __name__ == "__main__": main()
