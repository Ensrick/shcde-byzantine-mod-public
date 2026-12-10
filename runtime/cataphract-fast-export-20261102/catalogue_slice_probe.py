"""One original phase96 catalogue film; Root-only future actor-stage probe.

No actor reconstruction, repacking, complete phase/bank or quality certificate.
Reuse the sealed CPU1/GPU2 snapshot, ordinary pool, direct reader and CLY codec.
Current tiny-only authority intentionally refuses this worker before START.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import subprocess
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT/"_work/cataphract-fast-export-20261102"
sys.path.insert(0, str(HERE))
from catalogue_gpu_probe import digest, plan_receipt, publish
from hybrid_batch_probe import PacketSink
from catalogue_film_scope import FilmScope, field_receipt
from output_census import FreshOutputCensus, OutputLimits

INPUT = WORK/"full_catalogue_20261104T201802Z/numeric"
CATALOGUE_SHA = "219fb7dea2f3bbb311dde5e179d633518f4202ce772b634504e38285d0728453"
FRAME_SHA = "559a0fd8e9ffe8140b5e9e1e7dc4ac9ea8fec1625eb969a2bd28e56d55914108"
MAX_JOB_BYTES, RESIDENT_BYTES, MAX_SECONDS = 21*2**28, 3*2**30, 300.
MAX_OUTPUT_BYTES, MAX_LOG_BYTES, REPORT_RESERVE = 64*2**20, 8*2**20, 2*2**20
GPU_NAME = "NVIDIA GeForce RTX 3080 Ti"
SMI_PATH = Path("C:/Windows/System32/nvidia-smi.exe")


def clock_info(name):
    clock = time.get_clock_info(name)
    return dict(implementation=clock.implementation, resolution=clock.resolution,
        monotonic=clock.monotonic, adjustable=clock.adjustable)


def need(value, message):
    if not value: raise RuntimeError(message)


def file_sha(path):
    result = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(2**20), b""): result.update(block)
    return result.hexdigest()


class GpuEntryDeferred(RuntimeError):
    """Bounded rejected observation; only coherent busy/headroom is recoverable."""
    def __init__(self, reason, sample, *, recoverable=False, wait_exhausted=False):
        need(type(recoverable)is bool and type(wait_exhausted)is bool,'Exact GPU entry control flags required')
        value=dict(reason=reason,sample=sample,recoverable=recoverable,wait_exhausted=wait_exhausted)
        raw=json.dumps(value,allow_nan=False,separators=(',',':')).encode()
        need(len(raw)<=16384,'Bounded GPU entry rejection required')
        self.diagnostic=json.loads(raw)
        self.reason,self.sample=reason,self.diagnostic['sample']
        self.recoverable,self.wait_exhausted=recoverable,wait_exhausted
        super().__init__('GPU entry deferred: '+reason)


def gpu_entry_check(*, timeout=3):
    """One fresh bounded query after canonical QA/staging, before rendering."""
    need(type(timeout)in(int,float)and math.isfinite(timeout)and 0<timeout<=3,'Bounded GPU entry query timeout required')
    need(SMI_PATH.is_file() and not SMI_PATH.is_symlink(), "Fixed System32 GPU query executable absent")
    binary = dict(path=str(SMI_PATH), bytes=SMI_PATH.stat().st_size, sha256=file_sha(SMI_PATH))
    began = time.perf_counter()
    try:
        query = subprocess.run([str(SMI_PATH), "--query-gpu=name,memory.total,memory.free,utilization.gpu",
            "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=timeout,
            creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    except subprocess.TimeoutExpired as error:
        def tail(value):
            if isinstance(value,bytes):return value[:1024].decode('utf8',errors='replace')
            return str(value or '')[:1024]
        raise GpuEntryDeferred('headroom-query-timeout',dict(executable=binary,timeout=timeout,
            stdout=tail(error.stdout),stderr=tail(error.stderr),seconds=time.perf_counter()-began)) from error
    valid_text=type(query.stdout)is str and type(query.stderr)is str
    stdout=query.stdout.encode() if type(query.stdout)is str else b''
    stderr=query.stderr.encode() if type(query.stderr)is str else b''
    observation=dict(executable=binary,observed_monotonic_seconds=began,
        query=dict(returncode=query.returncode,stdout=stdout[:1024].decode('utf8',errors='replace'),
            stderr=stderr[:1024].decode('utf8',errors='replace'),stdout_bytes=len(stdout),stderr_bytes=len(stderr)))
    if not valid_text or type(query.returncode)is not int or query.returncode!=0 or len(stdout)>4096 or len(stderr)>4096:
        raise GpuEntryDeferred('bounded-headroom-query-failed',observation)
    rows = [line.split(",") for line in query.stdout.splitlines() if line.strip()]
    if len(rows)!=1 or len(rows[0])!=4:raise GpuEntryDeferred('one-exact-GPU-required',observation)
    name, total, free, util = [value.strip() for value in rows[0]]
    try:total, free, util = int(total), int(free), int(util)
    except ValueError as error:raise GpuEntryDeferred('malformed-GPU-counters',observation) from error
    observation.update(name=name,totalMiB=total,freeMiB=free,utilizationPercent=util,seconds=time.perf_counter()-began)
    if file_sha(SMI_PATH)!=binary['sha256']:raise GpuEntryDeferred('GPU-query-executable-changed',observation)
    if name!=GPU_NAME:raise GpuEntryDeferred('unexpected-GPU-name',observation)
    if not(0<total and 0<=free<=total and 0<=util<=100):raise GpuEntryDeferred('incoherent-GPU-counters',observation)
    if free<8192 or util>15:
        reason='busy-and-low-headroom'if free<8192 and util>15 else'GPU-busy'if util>15 else'insufficient-VRAM-headroom'
        raise GpuEntryDeferred(reason,observation,recoverable=True)
    return dict(name=name, totalMiB=total, freeMiB=free, utilizationPercent=util,
        seconds=time.perf_counter()-began, executable=binary, queries=1,
        scope="One GPU-entry refresh after canonical QA; no continuous polling or reservation guarantee")


def check_output(out, scratch, unit, *, reserve=REPORT_RESERVE, scope=None):
    output_budget = MAX_OUTPUT_BYTES if scope is None else scope.output_budget
    scope = FilmScope.first() if scope is None else scope
    need(type(scope) is FilmScope, "Fixed film output scope required")
    need(type(unit) is int and 0 < unit <= 2**20, "Actual bounded allocation unit required")
    limits = OutputLimits(scope.file_budget, output_budget, MAX_LOG_BYTES, scope.extended)
    return FreshOutputCensus(out, scratch, unit, limits).check(reserve=reserve).allocated_bytes


def _native_film_summary(lines, device_id, nonce, *, allow_warm):
    need(type(nonce) is str and re.fullmatch(r"[0-9]+-[0-9]+", nonce), "Exact film log nonce required")
    begin, end = "CAT_CATALOGUE_FILM_BEGIN "+nonce, "CAT_CATALOGUE_FILM_END "+nonce
    need(lines.count(begin) == lines.count(end) == 1 and lines.index(begin) < lines.index(end),
        "Current single-film native log scope missing/repeated")
    scoped = "\n".join(lines[lines.index(begin)+1:lines.index(end)])
    events = re.findall(r"^Path tracing on: ([^\r\n]+)\r?$|^Rendered (\d+) samples in ([0-9.eE+-]+) seconds\s*$",
        scoped, re.MULTILINE)
    expected = GPU_NAME+" (OptiX) ["+device_id+"]"
    need(len(events) == 2 and events[0] == (expected, "", "") and events[1][0] == ""
        and events[1][1] == "64", "Exactly one actual OptiX64-sample render required")
    elapsed = float(events[1][2])
    pipeline_here = "All OptiX knobs on default." in scoped and "Buffer allocate: __sbt," in scoped
    need(math.isfinite(elapsed) and 0 < elapsed <= MAX_SECONDS and (pipeline_here or allow_warm),
        "Actual finite OptiX sampling/pipeline evidence absent")
    return expected, elapsed, pipeline_here


def parse_native_log(raw, device_id, nonce, *, prior_nonce=None):
    need(type(raw) is bytes and 0 < len(raw) <= MAX_LOG_BYTES, "Bounded current native log required")
    lines = raw.decode("utf8", errors="replace").splitlines()
    expected, elapsed, pipeline_here = _native_film_summary(lines, device_id, nonce, allow_warm=prior_nonce is not None)
    begin, end = "CAT_CATALOGUE_FILM_BEGIN "+nonce, "CAT_CATALOGUE_FILM_END "+nonce
    prior = None
    if prior_nonce is not None:
        # A depth repeat may reuse initialization, never sampling/device proof.
        # Strict recursion forbids inherited chains or a caller-supplied receipt.
        need(type(prior_nonce) is str and re.fullmatch(r"[1-9][0-9]*-[1-9][0-9]*", prior_nonce)
            and re.fullmatch(r"[1-9][0-9]*-[1-9][0-9]*", nonce)
            and prior_nonce.split('-')[0] == nonce.split('-')[0]
            and int(prior_nonce.split('-')[1]) < int(nonce.split('-')[1]),
            "Warm film requires distinct chronological nonces from the same process")
        prior = parse_native_log(raw, device_id, prior_nonce)
        prior_begin, prior_end = "CAT_CATALOGUE_FILM_BEGIN "+prior_nonce, "CAT_CATALOGUE_FILM_END "+prior_nonce
        need(lines.index(prior_end) < lines.index(begin), "Strict initialization film must finish before repeat")
        markers = [line for line in lines[lines.index(prior_begin):lines.index(end)+1]
                   if line.startswith("CAT_CATALOGUE_FILM_")]
        need(markers == [prior_begin, prior_end, begin, end], "Warm film link contains nested/interleaved/repeated markers")
    result = dict(verified=True, device=expected, samples=64, sampling_seconds=elapsed,
        log_sha256=hashlib.sha256(raw).hexdigest(), log_bytes=len(raw), nonce=nonce,
        scope="Native sampling only; other reported wall spans are nested and include QA/readback")
    if prior is not None:
        result.update(pipeline_evidence_in_current=pipeline_here, pipeline_initialization=dict(
            source="strict-earlier-film-in-same-process", prior_nonce=prior_nonce, prior=prior))
    return result


def parse_native_sequence(raw, device_id, nonces, *, expected_count=None):
    """Prove exact ordered markers and sampling for every film in one process."""
    need(type(raw) is bytes and 0 < len(raw) <= MAX_LOG_BYTES, "Bounded current native log required")
    need(type(nonces) is tuple and (2 <= len(nonces) <= 11 if expected_count is None
         else type(expected_count) is int and expected_count == 55 and len(nonces) == expected_count) and all(
        type(nonce) is str and re.fullmatch(r"[1-9][0-9]*-[1-9][0-9]*", nonce) for nonce in nonces),
        "Bounded native warm sequence nonces required")
    process = {nonce.split("-")[0] for nonce in nonces}
    times = [int(nonce.split("-")[1]) for nonce in nonces]
    need(len(process) == 1 and times == sorted(set(times)), "One process and strictly ordered films required")
    lines = raw.decode("utf8", errors="replace").splitlines()
    expected_markers = [prefix + nonce for nonce in nonces
                        for prefix in ("CAT_CATALOGUE_FILM_BEGIN ", "CAT_CATALOGUE_FILM_END ")]
    observed_markers = [line for line in lines if line.startswith("CAT_CATALOGUE_FILM_")]
    need(observed_markers == expected_markers, "Exact native sequence markers missing or interleaved")
    digest = hashlib.sha256(raw).hexdigest()
    records = []
    for index, nonce in enumerate(nonces):
        device, seconds, initialized = _native_film_summary(lines, device_id, nonce, allow_warm=index > 0)
        records.append(dict(verified=True, device=device, samples=64, sampling_seconds=seconds,
                            nonce=nonce, log_sha256=digest, log_bytes=len(raw),
                            pipeline_evidence_in_current=initialized))
    return records


class SlicePacketSink(PacketSink):
    """Keep maintained CLY validation/writes; require only exact original pairs."""
    def __init__(self, out, pairs, np, quantize):
        need(type(pairs) is tuple and 0 < len(pairs) <= 32 and len(set(pairs)) == len(pairs),
            "Explicit unique first-film case/facing pairs required")
        super().__init__(out, tuple(dict.fromkeys(case for case, _ in pairs)), 96, "film0_phase96",
            np, quantize, controls=False, mode="pbr2x")
        self.expected = set(pairs)


class CanonicalMeter:
    """Per-owned-loader forwarding only; every original full guard still runs."""
    def __init__(self, loader, stage):
        self.loader, self.stage, self.rows = loader, stage, []
        self.had_attribute, self.previous = "verify" in vars(loader), vars(loader).get("verify")
        self.original, self.forward = loader.verify, self.verify
        loader.verify = self.forward

    def verify(self, *args, **kwargs):
        ordinal, began, complete = len(self.rows)+1, time.perf_counter(), False
        self.stage("before_full_canonical_verify", ordinal=ordinal)
        try:
            proof = self.original(*args, **kwargs); complete = True
            return proof
        finally:
            row = dict(ordinal=ordinal, seconds=time.perf_counter()-began, complete=complete)
            self.rows.append(row); self.stage("after_full_canonical_verify", **row)

    def close(self):
        need(self.loader.verify is self.forward, "Canonical guard forwarding was replaced")
        if self.had_attribute: self.loader.verify = self.previous
        else: del self.loader.verify
        return dict(calls=len(self.rows), seconds=sum(row["seconds"] for row in self.rows), rows=self.rows,
            guards_skipped=0, expected_successful_calls=6, forecasting_seconds_per_call=26,
            forecast_guard_seconds=156, scope="Full immutable canonical field QA; not per-phase export cost")


class SingleFilm:
    def __init__(self, snapshot, out, np, stage, *, pool_factory, sink_type, encoder, quantize,
            backend_factory, planner, check=lambda: None, gpu_entry=None, scope=None):
        self.snapshot, self.out, self.np, self.stage = snapshot, Path(out), np, stage
        self.pool_factory, self.sink_type, self.encoder, self.quantize = pool_factory, sink_type, encoder, quantize
        self.backend_factory, self.planner, self.check = backend_factory, planner, check
        self.gpu_entry = gpu_entry_check if gpu_entry is None else gpu_entry
        self.scope = FilmScope.first() if scope is None else scope
        need(type(self.scope) is FilmScope, "Fixed reviewed film scope required")
        self.started_renders = 0
        self.cap = self.backend = None
        self.closed = False
        self.nonce = str(os.getpid())+"-"+str(time.perf_counter_ns())
        self.result = dict(schema="cat-catalogue-single-film/1", complete=False, errors=[], cleanup_errors=[],
            phase=96, selected_plan_indices=list(self.scope.indices), complete_phase=False, complete_bank=False,
            quality_equivalence_verified=False, production_csharp_manifest=False, installed=False,
            original_actor_reconstructed=False, exact_tile_materials_enabled=False, timings={}, log_nonce=self.nonce,
            render_calls=0)

    def policy(self):
        s = self.cap.s
        need(s.render.threads_mode == "FIXED" and s.render.threads == 2 and s.cycles.device == "GPU"
            and s.cycles.samples == 64 and s.cycles.seed == 0 and not s.cycles.use_animated_seed
            and not s.cycles.use_adaptive_sampling and not s.cycles.use_denoising and not s.cycles.shading_system
            and s.cycles.filter_width == .75 and s.cycles.pixel_filter_type == "BLACKMAN_HARRIS"
            and s.render.resolution_percentage == 100 and not s.render.use_motion_blur,
            "Original64-sample/filter/two-thread owned render policy changed")
        return dict(samples=64, seed=0, filter_width=.75, pixel_filter_type="BLACKMAN_HARRIS",
            supersampling=2, threads=2, denoising=False, adaptive_sampling=False)

    def plan(self):
        cap = self.cap
        need(cap.phase == 96 and len(cap.entry_views) == 592 and cap.max_contexts == 32
            and cap.max_pixels == 2**20 and cap.tile_width == 1024, "Exact complete original planner limits required")
        self.boxes = cap._boxes(list(cap.entry_views))
        plans = self.planner(self.boxes, width=1024, max_pixels=2**20, max_entries=32)
        need(len(plans) == 24 and sum(len(p.placements) for p in plans) == 592
            and {e for p in plans for e, _, _ in p.placements} == set(cap.entry_views),
            "All24 original films/592 placements required before first-film selection")
        first = plans[0]
        self.plans, self.plan_rows = plans, [plan_receipt(plan) for plan in plans]
        need(0 < len(first.placements) <= 32 and 0 < first.pixels <= 2**20, "Bounded first original film required")
        self.first = plan_receipt(first)
        self.pairs = tuple(cap.entry_views[e] for i in self.scope.indices for e, _, _ in plans[i].placements)
        need(len(set(self.pairs)) == len(self.pairs), "First-film logical views must be unique")
        pixels = sum(self.boxes[e][2]*self.boxes[e][3] for e, _, _ in first.placements)
        need(pixels <= first.pixels, "Original disjoint crop area exceeds first film")
        estimate = first.pixels*28+pixels*12+20*2**20+65536
        if self.scope.extended:
            raw_sizes = [self.boxes[e][2]*self.boxes[e][3]*12 for i in self.scope.indices for e, _, _ in plans[i].placements]
            raw_upper = self.scope.repeats*sum(size+(size >> 12)+(size >> 14)+(size >> 25)+29 for size in raw_sizes)
            estimate = (first.pixels*28 if self.scope.retains_first_hdr else 0)+self.scope.packet_budget+24*2**20+65536
            self.result["packet_budget_forecast"] = dict(actual_hard_budget_bytes=self.scope.packet_budget,
                historical592_compressed_bytes=27587759, planned_uncompressed_transport_upper_bytes=raw_upper,
                scope="32MiB compressed forecast is not a worst-case lossless guarantee; stop before any oversized packet write, never reduce quality")
        need(estimate < (self.scope.output_budget if self.scope.extended else MAX_OUTPUT_BYTES),
            "Fixed-film HDR/packets/log reservation exceeds reviewed output bound" if self.scope.extended
            else "First-film HDR/packets/log reservation exceeds64MiB")
        self.result.update(original_plan_count=24, original_views=592, original_plan_sha256=digest([plan_receipt(p) for p in plans]),
            first_plan=self.first, expected_views=len(self.pairs), estimated_peak_output_bytes=estimate)

    def guard_plan(self, index, plan, boxes):
        need(type(index) is int and index in self.scope.indices and plan_receipt(plan) == self.plan_rows[index]
            and dict(boxes) == self.boxes, "Selected native film must equal original packing without repacking"
            if self.scope.extended else "Selected native film must equal first original packing without repacking")

    def on_stage(self, name, metadata):
        pass  # Fixed first-film behavior; phase adapter records its own compact ledger.

    def stream(self, consume):
        return self.cap.stream_views(consume, mode="pbr2x", plan_indices=self.scope.indices,
            plan_validator=self.guard_plan, field_observer=self.observe)

    def observe(self, index, plan, boxes, fields):
        self.guard_plan(index, plan, boxes)
        need("raw_hdr" not in self.result, "Exactly one raw full-film observation required")
        began, np = time.perf_counter(), self.np
        values = dict(zip(("rgba", "aid", "weight", "team"), fields))
        rows = field_receipt(np, plan, fields)
        path = self.out/"FILM0_HDR.npz"
        with path.open("xb") as stream: np.savez(stream, **values)
        self.result["raw_hdr"] = dict(file=path.name, bytes=path.stat().st_size, sha256=file_sha(path), fields=rows,
            hdr_rgb_maximum=float(values["rgba"][:, :, :3].max()), top_down=True, unquantized=True)
        self.result["timings"]["raw_observer_seconds"] = time.perf_counter()-began
        self.check()

    def validate_stream_ack(self, rows, stats):
        result = self.result
        need(len(rows) == stats["views"] == len(self.pairs)*self.scope.repeats and len(stats["batches"]) == self.scope.render_count
            and self.cap._render_calls == self.backend.calls == self.scope.render_count
            and (not self.scope.retains_first_hdr or "raw_hdr" in result),
            "Exactly selected original films and all their case/facing packets required")

    def run(self):
        result, began, marked = self.result, time.perf_counter(), False
        try:
            def stage(name, **metadata):
                self.check()
                if name == "pre_render": result["render_policy"] = self.policy()
                observed = self.stage(name, **metadata)
                if name == "pre_render":
                    need(self.started_renders < self.scope.render_count, "Fixed-film render boundary cannot repeat")
                    if self.started_renders == 0:
                        need("gpu_entry" not in result, "Single-film GPU refresh cannot repeat")
                        try:
                            result["gpu_entry"] = self.gpu_entry()
                            need(result["gpu_entry"].get("queries") == 1, "One fresh GPU-entry proof required")
                        except Exception as error:
                            result["gpu_entry"] = dict(status="DEFERRED", error=repr(error))
                            result["deferred_before_gpu"] = True
                            raise
                    self.started_renders += 1
                    self.check()
                self.on_stage(name, metadata)
                return observed
            self.cap = self.pool_factory(resident=False)(self.snapshot, encoder=self.encoder, stage=stage,
                max_contexts=32, max_pixels=2**20, tile_width=1024)
            result["input_before"] = self.snapshot.input_proof()
            result["source_before"] = self.cap.verify()
            self.plan(); self.policy()
            self.check()
            sink = self.sink_type(self.out, self.pairs, self.np, self.quantize)
            packet_bytes = 0
            def consume(*arguments):
                nonlocal packet_bytes
                packet_bytes += len(arguments[2])
                need(packet_bytes <= self.scope.packet_budget, "Fixed-film CLY packet budget exceeded"
                    if self.scope.extended else "First-film CLY packet budget exceeded")
                sink(*arguments); self.check()
            print("CAT_CATALOGUE_FILM_BEGIN "+self.nonce, file=sys.stderr, flush=True); marked = True
            self.backend = self.backend_factory(self.cap, "pbr2x", self.cap.verify)
            self.backend.__enter__()
            started = time.perf_counter()
            stats = self.stream(consume)
            result["timings"]["stream_seconds"] = time.perf_counter()-started
            rows = sink.finish()
            self.validate_stream_ack(rows, stats)
            result.update(packets=rows, packet_bytes=packet_bytes, stats=stats, render_calls=self.scope.render_count, experiment_complete=True)
        except BaseException as error:
            result["errors"].append(repr(error)); result["traceback"] = traceback.format_exc()[-16384:]
        finally:
            backend_closed = self.backend is None
            if self.backend is not None:
                try:
                    result["backend"] = self.backend.close()
                    backend_closed = self.backend.closed and result["backend"].get("complete") is True
                    need(backend_closed, "Readback backend did not acknowledge cleanup")
                except BaseException as error: result["cleanup_errors"].append("backend: "+repr(error))
            if marked: print("CAT_CATALOGUE_FILM_END "+self.nonce, file=sys.stderr, flush=True)
            if self.cap is not None and backend_closed and getattr(self.cap, "render_backend", None) is None:
                try:
                    result["source_after"] = self.cap.verify()
                    result["input_after"] = self.snapshot.input_proof()
                    result["pool_cleanup"] = self.cap.close()
                    self.closed = result["pool_cleanup"].get("complete") is True and result["pool_cleanup"].get("remaining_owned_ids") == 0
                    need(self.closed, "Pool did not acknowledge complete owned-ID cleanup")
                except BaseException as error: result["cleanup_errors"].append("pool/source: "+repr(error))
            if not self.closed: result["cleanup_errors"].append("Unresolved pool/backend; source close deferred")
            result["timings"]["experiment_seconds"] = time.perf_counter()-began
            result["complete"] = bool(result.get("experiment_complete") and self.closed and not result["errors"] and not result["cleanup_errors"])
            result["experiment_complete"] = result["complete"]
        return result


def run_slice(bpy, np, out, scratch, stage, role, *, check=lambda: None, experiment_factory=SingleFilm):
    from catalogue_snapshot import CatalogueSnapshot
    from catalogue_pool import capture_class
    from native_packet import encode, quantize_depth_mm
    from pool_readback import DirectPoolReadback
    from view_batch import plan_batches
    snapshot = experiment = meter = None
    result = dict(complete=False, errors=[], cleanup_errors=[], complete_bank=False, quality_equivalence_verified=False)
    began = time.perf_counter()
    try:
        constructed = time.perf_counter()
        snapshot = CatalogueSnapshot(bpy, np, INPUT, scratch, working_threads=2, thread_role=role)
        result["snapshot_constructor_seconds"] = time.perf_counter()-constructed
        need(snapshot.bundle.manifest["catalogue_sha256"] == CATALOGUE_SHA and snapshot.bundle.frame["frame_sha256"] == FRAME_SHA,
            "Only fixed201802 canonical catalogue/frame may enter this probe")
        result["input_files_before"] = snapshot.bundle.verify_files()
        meter = CanonicalMeter(snapshot.loader, stage)
        stage("before_slice_snapshot_load"); loading = time.perf_counter(); snapshot.load()
        result["snapshot_load_seconds"] = time.perf_counter()-loading; stage("after_slice_snapshot_load")
        experiment = experiment_factory(snapshot, out, np, stage, pool_factory=capture_class, sink_type=SlicePacketSink,
            encoder=encode, quantize=quantize_depth_mm, backend_factory=DirectPoolReadback, planner=plan_batches, check=check)
        result.update(experiment.run())
    except BaseException as error:
        result["errors"].append(repr(error)); result["traceback"] = traceback.format_exc()[-16384:]
    finally:
        if snapshot is not None:
            if experiment is not None and not experiment.closed:
                result["cleanup_errors"].append("Source owner retained while pool/backend remains unresolved")
            else:
                try:
                    closing = time.perf_counter(); result["source_cleanup"] = snapshot.close()
                    result["snapshot_close_seconds"] = time.perf_counter()-closing
                    need(result["source_cleanup"].get("complete") is True, "Snapshot owner cleanup incomplete")
                except BaseException as error: result["cleanup_errors"].append("snapshot: "+repr(error))
            try: result["input_files_after"] = snapshot.bundle.verify_files()
            except BaseException as error: result["errors"].append("input file bookend: "+repr(error))
        if meter is not None:
            try: result["canonical_verification"] = meter.close()
            except BaseException as error: result["cleanup_errors"].append("guard meter restoration: "+repr(error))
        result["seconds"] = time.perf_counter()-began
        result["complete"] = bool(result["complete"] and not result["errors"] and not result["cleanup_errors"])
        result["experiment_complete"] = result["complete"]
    return result


def authorize():
    import resource_safety as safety
    hold = safety.require_released_hold()
    safety.load_work_envelope(hold).validate_pilot(Path(__file__).relative_to(ROOT).as_posix(), file_sha(__file__),
        budget=MAX_JOB_BYTES, resident=RESIDENT_BYTES, timeout=MAX_SECONDS, blender_threads=2, cycles_allocation_log=True)
    from frozen_packed_payload import FILM_PAYLOAD_MODES
    mode = hold.get("filmPayloadVerification")
    need(mode in FILM_PAYLOAD_MODES, "Independently scoped film payload read policy required")
    return mode


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ("start-token", "out", "scratch"): parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--source-ref", required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else None)
    payload_mode = authorize()  # Refuse before input/START/native work.
    split = sys.argv.index("--")
    need(sys.argv[1:split] == ["--background", "--factory-startup", "-t", "2", "--python-exit-code", "1",
        "--debug-cycles", "--verbose", "3", "--python", str(Path(__file__).resolve())],
        "Exact factory-startup/CLI2/allocation-log3 native command required")
    from hybrid_batch_probe import pin_sources, source_paths, current_memory_sampler, StageLog
    from assembly_probe import await_budget
    helpers = [HERE/name for name in ("catalogue_slice_probe.py", "output_census.py", "catalogue_gpu_probe.py", "catalogue_snapshot.py",
        "catalogue_pool.py", "catalogue_thread_role.py", "frozen_catalogue.py", "frozen_pose.py",
        "frozen_shader_fields.py", "frozen_packed_payload.py",
        "pool_readback.py", "cycles_readback.py", "cycles_callback_probe.py", "shield_frozen_render.py",
        "gpu_safety_probe.py", "resource_safety.py", "work_envelope.py", "catalogue_film_scope.py")]
    pins = pin_sources(args.source_ref, paths=source_paths()+helpers)
    budget = await_budget(args.start_token)
    need(type(budget) is int and 0 < budget <= MAX_JOB_BYTES, "Single-film hard Job exceeds5.25GiB")
    from catalogue_thread_role import Cpu1ToGpu2Role
    role = Cpu1ToGpu2Role.from_start_token(args.start_token)
    from shield_frozen_render import validate_output, DeviceScope
    from gpu_safety_probe import allocation_unit
    out, scratch = validate_output(args.out, args.scratch)
    need(all(not p.is_relative_to(INPUT) and not INPUT.is_relative_to(p) for p in (out, scratch)),
        "Protected input cannot overlap output")
    unit = allocation_unit(out)
    for path in (out, scratch): path.mkdir(parents=True, exist_ok=True)
    import bpy
    import numpy as np
    need(bpy.app.background and bpy.app.version == (4, 4, 0) and bpy.app.build_hash == b"05377985c527",
        "Pinned background Blender4.4.0 required")
    sample, startup = current_memory_sampler()
    need(sample()["job_limit_bytes"] == budget, "Actual single-film Job differs from START")
    stage, devices = StageLog(out/"stages.jsonl", sample, max_rows=256), DeviceScope(bpy, tiny=False)
    began = time.perf_counter()
    def check():
        need(time.perf_counter()-began <= MAX_SECONDS, "Single-film worker deadline reached")
        check_output(out, scratch, unit)
    result = dict(complete=False, errors=[], cleanup_errors=[], complete_bank=False, quality_equivalence_verified=False)
    try:
        selection = devices.apply()
        active = [d for d in selection["devices"] if d["use"]]
        need(len(active) == 1 and active[0]["type"] == "OPTIX" and active[0]["name"] == GPU_NAME,
            "Exactly one qualified RTX3080Ti OptiX device required")
        from frozen_packed_payload import diagnostic_payload_mode
        with diagnostic_payload_mode(payload_mode):
            result = run_slice(bpy, np, out, scratch, stage, role, check=check)
        result["gpu_selection"] = selection
        with (out.parent/"stderr.log").open("rb") as stream:
            raw = stream.read(MAX_LOG_BYTES+1)
        result["native_sampling"] = parse_native_log(raw, active[0]["id"], result["log_nonce"])
    except BaseException as error: result["errors"].append(repr(error)); result["complete"] = False
    finally:
        try: result["device_cleanup"] = devices.close()
        except BaseException as error: result["cleanup_errors"].append("device: "+repr(error))
        try:
            loaded = [Path(m.__file__).resolve() for m in tuple(sys.modules.values())
                if isinstance(getattr(m, "__file__", None), str) and Path(m.__file__).resolve().is_relative_to(ROOT)
                and Path(m.__file__).suffix == ".py"]
            pins.update(pin_sources(args.source_ref, paths=loaded))
            need(pin_sources(args.source_ref, paths=[ROOT/name for name in pins]) == pins, "Executed slice source bookend changed")
            result["output_allocated_bytes"] = check_output(out, scratch, unit)
        except BaseException as error: result["errors"].append("final source/output bookend: "+repr(error))
        result.update(source_ref=args.source_ref, source_files=pins, hard_job_bytes=budget, resident_estimate_bytes=RESIDENT_BYTES,
            film_payload_verification=payload_mode,
            memory_startup=startup, stage_memory=stage.summary(), timing_scope="Nested QA-inclusive wall spans; native_sampling alone is sampling",
            clock=dict(perf_counter=clock_info("perf_counter"), inherited_monotonic=clock_info("monotonic")))
        result["complete"] = bool(result["complete"] and not result["errors"] and not result["cleanup_errors"])
        result["experiment_complete"] = result["complete"]
        need(len(json.dumps(result, allow_nan=False).encode()) <= REPORT_RESERVE, "Slice report exceeds2MiB reservation")
        stage.close(); publish(out/"CATALOGUE_SLICE.json", result)
    need(result["complete"], "Single-film diagnostic incomplete; preserve bounded evidence")


if __name__ == "__main__": main()
