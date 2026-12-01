"""Finite streamed native-pool experiment; no bank, installation or qualification.

The default is original PBR2x fields. Approximate PBR1x colour is an explicit
experiment. Pixel arrays live in the adapter's current pool or a few named
controls, never a retained dictionary of every case/facing.
"""
from git_batch_reader import GitBatchReader
import argparse
from contextlib import ExitStack,nullcontext
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace
import zlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FROZEN = ROOT / "art/cataphract/production/full_variants_20261028"
MAX_JOB_BYTES, MAX_PIXELS, MAX_CONTEXTS = 11 * 2**29, 2**20, 8
PRESSURE_JOB_BYTES = 21 * 2**28  # New finite policy never inherits the historical5.5GiB allowance.
CORE, HORSES = "core_scale_steel", ("horse_Bay", "horse_White")
CONTROL_CASES = (CORE, *HORSES)
RUNTIME_HELPERS = ("hybrid_batch_probe.py", "git_batch_reader.py", "hybrid_batch.py", "hybrid_probe.py",
    "render_catalog.py",
    "native_packet.py", "native_scale_probe.py", "adaptive_probe.py", "view_batch.py",
    "selective.py", "snapshot.py", "buffers.py", "guard_cache.py", "source_refs.py",
    "prepared_refs.py", "material_probe.py", "view_probe.py", "assembly_probe.py", "samefilm_probe.py",
    "image_residency.py", "metadata_option.py", "native_image_metadata.py",
    "image_headers.py", "execution_inputs.py")


def source_paths():
    paths = [HERE / name for name in RUNTIME_HELPERS]
    paths += [HERE.parent / "cataphract-export-speed-20261029" / name for name in
              ("system_probe.py", "efficient_capture.py", "redundant_writes.py", "speed_capture.py", "shadow_union.py")]
    paths += [HERE.parent / "cataphract-low-memory-pilot-20261029" / name for name in
              ("cache_capture.py", "policy.py", "supervise.py", "reference.py")]
    return paths + sorted(FROZEN.glob("*.py")) + [FROZEN / "inputs.json",
        FROZEN.parents[1] / "review/variant_fit_finish_r114/shield_exception_receipt_C.json"]


def pin_sources(source_ref, paths=None, *, root=ROOT, read_git=None):
    """Refuse dirty executed helpers before assets; normalize checkout newlines."""
    if not re.fullmatch("[0-9a-f]{40}", source_ref):
        raise ValueError("A complete committed source reference is required")
    if read_git is None:
        paths=list(source_paths() if paths is None else paths)
        with GitBatchReader(root,source_ref,paths) as reader:return pin_sources(source_ref,paths,root=root,read_git=reader)
    def canonical(relative):
        return subprocess.check_output(["git", "-C", str(root), "show", source_ref + ":" + relative],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=20)
    read_git = read_git or canonical
    result = {}
    for path in sorted(set(source_paths() if paths is None else paths), key=str):
        relative = path.relative_to(root).as_posix()
        raw = path.read_bytes()
        if raw.replace(b"\r\n", b"\n") != read_git(relative):
            raise RuntimeError("Uncommitted streamed-pool helper: " + relative)
        result[relative] = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    return result


def validate_paths(out, scratch, cache, *, root=ROOT):
    out, scratch, cache = (Path(p).resolve() for p in (out, scratch, cache))
    work = (root / "_work").resolve()
    native = (work / "cataphract-full-variants-20261028").resolve()
    prepared = (work / "cataphract-fast-export-20261102/prepared").resolve()
    if (out == work or not out.is_relative_to(work) or scratch == native
            or not scratch.is_relative_to(native) or out == scratch
            or out.is_relative_to(scratch) or scratch.is_relative_to(out)
            or cache == prepared or not cache.is_relative_to(prepared)
            or cache.is_relative_to(out) or cache.is_relative_to(scratch)):
        raise ValueError("Separate owned output, native scratch and existing prepared cache required")
    if not cache.is_file():
        raise ValueError("An existing verified preparation cache is required")
    for path in (out, scratch):
        if path.exists() and (not path.is_dir() or any(path.iterdir())):
            raise ValueError("Retain prior evidence; select fresh owned output and scratch")
    return out, scratch, cache


class StageLog:
    """Bounded stage samples from existing read-only process/Job APIs."""
    def __init__(self, path, sample, *, max_rows=8192, max_pixels=MAX_PIXELS):
        if type(max_pixels)is not int or max_pixels not in (MAX_PIXELS,2*MAX_PIXELS):
            raise ValueError("Explicit default1Mi or original-film2Mi stage bound required")
        self.max_pixels=max_pixels
        self.path, self.sample, self.max_rows = Path(path), sample, max_rows
        self.rows, self.started = 0, time.monotonic()
        self.peak_private = self.peak_ws = self.peak_job = 0
        self.file = self.path.open("x", encoding="utf-8")

    def __call__(self, name, **metadata):
        if self.rows >= self.max_rows or not isinstance(name, str) or len(name) > 120:
            raise RuntimeError("Bounded stage evidence capacity exceeded")
        if "width" in metadata and "height" in metadata:
            width, height = metadata["width"], metadata["height"]
            if type(width) is not int or type(height) is not int or min(width, height) < 1 or width * height > self.max_pixels:
                raise RuntimeError("Stage film exceeds hard one-megapixel bound" if self.max_pixels==MAX_PIXELS
                    else "Stage film exceeds hard two-megapixel bound")
        sample = self.sample()
        for name_, key in (("peak_private", "private_bytes"), ("peak_ws", "working_set_bytes"),
                           ("peak_job", "job_peak_commit_bytes")):
            value = sample[key]
            if type(value) is not int or value < 0:
                raise RuntimeError("Actual nonnegative native memory counter required")
            setattr(self, name_, max(getattr(self, name_), value))
        row = dict(stage=name, sequence=self.rows, seconds=time.monotonic() - self.started,
                   memory=sample, details=metadata)
        raw = json.dumps(row, allow_nan=False)
        if len(raw.encode("utf-8")) > 16384:
            raise RuntimeError("Stage metadata must be compact; pixel arrays are forbidden")
        self.file.write(raw + "\n")
        self.file.flush()
        self.rows += 1

    def close(self):
        self.file.close()

    def summary(self):
        return dict(rows=self.rows, maximum_observed_private_bytes=self.peak_private,
            maximum_observed_working_set_bytes=self.peak_ws, maximum_observed_job_peak_commit_bytes=self.peak_job,
            current_job_commit_available=False,
            scope="Stage observations; supervisor owns continuous sampling. GPU/driver memory is not included.")


class ResidencyEvidence:
    """Optional image policy with bounded inventory and once-only source proof."""
    def __init__(self, manager, original_stage, stages, path, mode, *, max_rows=4096,
                 max_row_bytes=4*2**20, max_bytes=64*2**20):
        if mode not in ("observe", "inactive"):
            raise ValueError("Residency evidence must be explicitly enabled")
        self.manager, self.original, self.stages, self.mode = manager, original_stage, stages, mode
        self.path, self.max_rows, self.max_row_bytes, self.max_bytes = Path(path), max_rows, max_row_bytes, max_bytes
        self.rows = self.bytes = self.released = 0
        self.policy_seconds, self.begin = 0., None
        self.constructor = None
        self.file = self.path.open("xb")

    def start(self):
        self.stages("before_image_bookend", policy=self.mode)
        self.begin = self.manager.begin_bookend()
        if not isinstance(self.begin, dict):
            raise RuntimeError("Image bookend must provide primitive proof metadata")
        self.stages("after_image_bookend", policy=self.mode)
        self.constructor = self.capture("constructor_pre_gpu", evict=False)

    def capture(self, label, *, evict):
        if self.rows >= self.max_rows:
            raise RuntimeError("Bounded image inventory row capacity exceeded")
        self.stages("before_image_residency", label=label, policy=self.mode, evict=evict)
        data = self.manager.capture(label, evict=evict)
        summary, timings = data["summary"], data["timings"]
        if (len(data["images"]) > 8192 or len(data["protected_image_ids"]) > 8192
                or len(data["released_image_ids"]) > 8192
                or (not evict and (summary["released_count"] or data["released_image_ids"]))):
            raise RuntimeError("Image inventory/release contract exceeded")
        # Only primitive scalar summaries enter the16KiB stage records. Full
        # IDs, unknown graph notes and image rows have their own bounded file.
        if (any(type(value) not in (bool, int, float, type(None)) for value in summary.values())
                or any(type(value) not in (int, float) or value < 0 for value in timings.values())):
            raise RuntimeError("Compact primitive image summary/timings required")
        raw = (json.dumps(data, allow_nan=False) + "\n").encode("utf-8")
        if len(raw) > self.max_row_bytes or self.bytes + len(raw) > self.max_bytes:
            raise RuntimeError("Bounded image inventory byte capacity exceeded")
        self.file.write(raw)
        self.file.flush()
        self.rows, self.bytes = self.rows+1, self.bytes+len(raw)
        self.released += summary["released_count"]
        self.policy_seconds += timings["total_seconds"]
        self.stages("after_image_residency", label=label, policy=self.mode, evict=evict,
                    image_summary=summary, image_timings=timings)
        return dict(summary=summary, timings=timings)

    def __call__(self, name, **metadata):
        self.original(name, **metadata)  # Always preserve the original adapter event.
        if name in ("pre_render", "after_field_read"):
            self.capture(name + "_" + str(self.rows), evict=self.mode == "inactive")

    def finish(self):
        result = dict(mode=self.mode, enabled=True, inventories=self.rows, inventory_bytes=self.bytes,
            released_image_events=self.released, policy_seconds=self.policy_seconds,
            constructor_pre_gpu=self.constructor, bookend_before=self.begin,
            current_job_commit_available=False,
            limits="Host image buffers and GPU image cache may be released; renderer memory and decoded byte estimates are separate")
        monitor_errors = []
        try:
            try:
                self.stages("before_final_image_bookend", policy=self.mode)
            except Exception as error:
                monitor_errors.append(repr(error))
            try:
                result["bookend_after"] = self.manager.finish_bookend()
            except Exception as error:
                result["bookend_after"] = dict(preserved=False, error=repr(error))
            try:
                self.stages("after_final_image_bookend", policy=self.mode)
            except Exception as error:
                monitor_errors.append(repr(error))
        finally:
            self.file.close()
        result["monitor_errors"] = monitor_errors
        return result


class AllocatorEvidence:
    """One explicit public cleanup, after the forwarded inactive image sweep."""
    def __init__(self, allocator, original_stage, stages, path):
        self.allocator, self.original, self.stages, self.path = allocator, original_stage, stages, Path(path)
        self.entered, self.seconds, self.errors, self.state = False, 0., [], "WAITING"

    def summary(self):
        return dict(mode="purge-once", enabled=True, boundary_entered=self.entered,
            command_attempted=self.allocator.command_attempted, command=self.allocator.last_command,
            policy_seconds=self.seconds, errors=self.errors, state=self.state, proof=self.allocator.proof,
            limits="At most one cleanup attempt per worker, after first pre_render inactive sweep; no RAM/quality/full-bank claim")

    def write(self):
        raw = json.dumps(self.summary(), indent=2, allow_nan=False)
        if len(raw.encode("utf-8")) > 64*1024:
            raise RuntimeError("Allocator boundary proof exceeds64KiB")
        self.path.write_text(raw, encoding="utf-8")

    def __call__(self, name, **metadata):
        self.original(name, **metadata)  # Includes the complete inactive-image sweep.
        if name != "pre_render" or self.entered:
            return
        self.entered = True  # No retry, including a failed monitor or proof write.
        began, failures = time.monotonic(), []
        try:
            self.stages("before_allocator_cache", policy="purge-once")
            self.state = "CALLING"  # Durable breadcrumb; result is not yet available.
            self.write()
            self.allocator.clean()
        except Exception as error:
            failures.append(error)
        try:
            self.stages("after_allocator_cache", policy="purge-once",
                command_attempted=self.allocator.command_attempted, command=self.allocator.last_command)
        except Exception as error:
            failures.append(error)
        self.seconds = time.monotonic()-began
        self.errors, self.state = [repr(error) for error in failures], "FAILED" if failures else "COMPLETE"
        try:
            self.write()
        except Exception as error:
            failures.append(error)
            self.errors, self.state = [repr(error) for error in failures], "FAILED"
        if failures:
            raise ExceptionGroup("Allocator boundary failed", failures)


class AllocatorPressureEvidence:
    """Default-off finite cache cleanup, only after a raster group is released.

    Private commit is a trigger, never a replacement for the enforced whole-Job
    cap. Cleanup may return NO_EFFECT; this policy makes no RAM or speed claim.
    """
    def __init__(self, allocator, original_stage, stages, path, *, job_limit_bytes):
        if type(job_limit_bytes) is not int or not 0 < job_limit_bytes <= PRESSURE_JOB_BYTES:
            raise ValueError("Pressure cleanup requires at most5.25GiB whole-Job commit")
        self.allocator, self.original, self.stages, self.path = allocator, original_stage, stages, Path(path)
        self.job_limit_bytes = job_limit_bytes
        self.entered, self.seconds, self.errors, self.state = False, 0., [], "WAITING"
        self.groups, self.skipped, self.attempts = 0, 0, []

    def memory(self):
        sample = self.stages.sample()
        result = {}
        for key in ("private_bytes", "working_set_bytes", "job_peak_commit_bytes", "job_limit_bytes"):
            value = sample[key]
            if type(value) is not int or value < 0:
                raise RuntimeError("Pressure cleanup requires actual nonnegative integer memory counters")
            result[key] = value
        if result["job_limit_bytes"] != self.job_limit_bytes:
            raise RuntimeError("Pressure cleanup whole-Job cap changed or mismatched START")
        return result

    def summary(self):
        return dict(mode="pressure-released", enabled=True, boundary_entered=self.entered,
            command_attempted=self.allocator.command_attempted, command=self.allocator.last_command,
            threshold_private_bytes=self.allocator.threshold_bytes, maximum_cleanup_calls=self.allocator.max_calls,
            cleanup_calls=self.allocator.calls, released_groups=self.groups, skipped_groups=self.skipped,
            maximum_released_groups=592, hard_job_limit_bytes=self.job_limit_bytes,
            attempts=self.attempts, policy_seconds=self.seconds, errors=self.errors, state=self.state,
            proof=self.allocator.proof,
            limits="One full-inventory PBR2x pose only; after released groups, private commit trigger only; no RAM/quality/time/full-bank claim")

    def write(self):
        raw = json.dumps(self.summary(), indent=2, allow_nan=False)
        if len(raw.encode("utf-8")) > 256*1024:
            raise RuntimeError("Allocator pressure proof exceeds256KiB")
        self.path.write_text(raw, encoding="utf-8")

    def __call__(self, name, **metadata):
        self.original(name, **metadata)  # Preserve the complete adapter/image stage before inspection.
        if name != "after_pool_release":
            return
        if self.state == "FAILED":
            raise RuntimeError("Allocator pressure policy is terminal after failure")
        began, failures, row = time.monotonic(), [], None
        try:
            if metadata.get("released_rasters") is not True:
                raise RuntimeError("Allocator pressure boundary requires explicit released_rasters=True")
            self.entered = True
            if self.groups >= 592:
                raise RuntimeError("Finite one-pose allocator release-group capacity exceeded")
            self.groups += 1
            before = self.memory()
            if self.allocator.needs_cleanup(before["private_bytes"], released_rasters=True):
                row = dict(sequence=len(self.attempts)+1, released_group=self.groups,
                    before=before, after=None, command_attempted=False, command=None, seconds=None)
                self.attempts.append(row)
                self.stages("before_allocator_pressure", policy="pressure-released", attempt=row["sequence"])
                self.state = "CALLING"
                self.write()  # Flush the pre-call breadcrumb before entering native code.
                prior_calls = self.allocator.calls
                try:
                    self.allocator.clean_released_group(before["private_bytes"], released_rasters=True)
                finally:
                    row["command_attempted"] = self.allocator.calls > prior_calls
                    row["command"] = self.allocator.last_command
            else:
                self.skipped += 1
        except Exception as error:
            failures.append(error)
        if row is not None and row["command_attempted"]:
            try:
                row["after"] = self.memory()
                self.stages("after_allocator_pressure", policy="pressure-released", attempt=row["sequence"],
                    command_attempted=True, command=row["command"])
            except Exception as error:
                failures.append(error)
        elapsed = time.monotonic()-began
        self.seconds += elapsed
        if row is not None:
            row["seconds"] = elapsed
            row["errors"] = [repr(error) for error in failures]
        self.errors, self.state = [repr(error) for error in failures], "FAILED" if failures else "ACTIVE"
        try:
            self.write()
        except Exception as error:
            failures.append(error)
            self.errors, self.state = [repr(error) for error in failures], "FAILED"
        if failures:
            raise ExceptionGroup("Allocator pressure boundary failed", failures)


def current_memory_sampler(*, max_job_bytes=None):
    """Read-only own-process counters; an explicit scope never grants a Job cap."""
    if max_job_bytes is not None and (type(max_job_bytes) is not int or not 0 < max_job_bytes <= 6*2**30):
        raise ValueError("Explicit read-only sampler scope must be integer bytes within6GiB")
    speed = HERE.parent / "cataphract-export-speed-20261029/system_probe.py"
    spec = importlib.util.spec_from_file_location("cat_stream_worker_memory", speed)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    old = HERE.parent / "cataphract-low-memory-pilot-20261029/supervise.py"
    spec = importlib.util.spec_from_file_location("cat_stream_worker_counters", old)
    counters = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(counters)
    probe, windows = module.MemoryProbe(), counters.Windows()
    job = probe.startup["currentJob"]
    if max_job_bytes is None:
        if not job.get("jobMemoryLimitEnabled") or not 0 < job["jobMemoryLimit"] <= MAX_JOB_BYTES:
            raise RuntimeError("Actual whole-Job memory cap must be at most5.5GiB")
    elif (not job.get("jobMemoryLimitEnabled") or type(job.get("jobMemoryLimit")) is not int
            or not 0 < job["jobMemoryLimit"] <= max_job_bytes):
        raise RuntimeError("Actual whole-Job memory cap exceeds explicit read-only sampler scope")
    own = SimpleNamespace(_handle=probe._api.kernel.GetCurrentProcess(), poll=lambda: None)
    def sample():
        process, host, current = windows.counters(own), probe.snapshot(), probe._api.current_job()
        if not current.get("jobMemoryLimitEnabled") or current["jobMemoryLimit"] != job["jobMemoryLimit"]:
            raise RuntimeError("Worker whole-Job cap changed")
        if max_job_bytes is not None and type(current.get("jobMemoryLimit")) is not int:
            raise RuntimeError("Worker whole-Job cap changed")
        return dict(private_bytes=process["private"], working_set_bytes=process["ws"],
            process_peak_working_set_bytes=process["peak_ws"], process_peak_commit_bytes=process["peak_commit"],
            job_peak_commit_bytes=current["peakJobMemory"], job_limit_bytes=current["jobMemoryLimit"],
            current_job_commit_bytes=None, current_job_commit_available=False,
            available_physical_bytes=host["availablePhysical"], caller_available_commit_bytes=host["processAvailableCommit"],
            system_available_commit_bytes=host["systemAvailableCommit"])
    return sample, probe.startup


def record(fields, origin):
    return dict(zip(("rgba", "depth", "team", "origin"), (*fields, tuple(origin))))


def failure_traceback(out, error):
    """Preserve the causal traceback tail, without locals, in at most64KiB."""
    path, limit = Path(out) / "FAILED.log", 65536
    tail = b""
    if path.exists():
        with path.open("rb") as stream:
            stream.seek(max(0, path.stat().st_size-limit))
            tail = stream.read(limit)
    detail = traceback.TracebackException.from_exception(error, limit=40, capture_locals=False)
    for chunk in detail.format():
        tail = (tail + chunk.encode("utf-8", errors="replace"))[-limit:]
    path.write_text(tail.decode("utf-8", errors="ignore"), encoding="utf-8", newline="")


def cleanup_diagnostic(error, *, maximum_bytes=256*1024):
    """Detached primitive telemetry; never replace the original close failure."""
    try:
        value=getattr(error,"diagnostic",None)
        if value is None:return None
        encoded=json.dumps(value,allow_nan=False,separators=(",",":"))
        if len(encoded.encode("utf-8"))>maximum_bytes:raise ValueError("Cleanup diagnostic byte limit exceeded")
        return json.loads(encoded)
    except BaseException as diagnostic_error:
        return dict(unavailable=type(diagnostic_error).__name__[:96])


def validate_fields(fields, np):
    rgba, depth, team = fields
    if (rgba.ndim != 3 or rgba.shape[2] != 4 or depth.shape != rgba.shape[:2] or team.shape != depth.shape
            or any(a.dtype != np.float32 for a in fields) or rgba.shape[0] * rgba.shape[1] > MAX_PIXELS
            or not np.isfinite(rgba).all() or not np.isfinite(team).all()
            or (rgba < 0).any() or rgba[:, :, :3].max() > 64 or rgba[:, :, 3].max() > 1.001
            or (team < 0).any() or (team - rgba[:, :, 3]).max() > .002):
        raise RuntimeError("Invalid actual native float32 field layout/range")
    active = rgba[:, :, 3] > 0
    if not active.any() or not np.isfinite(depth[active]).all() or not (depth[active] > 0).all() or not (depth[active] < 65.534).all():
        raise RuntimeError("Actual finite covered depth and nonempty native alpha required")
    return active


def verify_packet(packet, fields, origin, np, quantize):
    """Check bounded original CLY1 half fields and corrected millimetres."""
    active = validate_fields(fields, np)
    if not isinstance(packet, bytes) or len(packet) < 17:
        raise RuntimeError("Missing native packet")
    magic, width, height, x, y, scale, reserved = struct.unpack("<4s6H", packet[:16])
    yy, xx = np.nonzero(active)
    left, top, right, bottom = int(xx.min()), int(yy.min()), int(xx.max()+1), int(yy.max()+1)
    expected = (b"CLY1", right-left, bottom-top, origin[0]+left, origin[1]+top, 2, 0)
    if ((magic, width, height, x, y, scale, reserved) != expected or width*height > MAX_PIXELS
            or max(width, height) > 2048 or x+width > 4096 or y+height > 4096):
        raise RuntimeError("CLY1 packet header differs from actual2x crop")
    reader = zlib.decompressobj(-15)
    raw = reader.decompress(packet[16:], width*height*12+1)
    if len(raw) != width*height*12 or not reader.eof or reader.unused_data or reader.unconsumed_tail:
        raise RuntimeError("Invalid bounded CLY1 payload extent")
    pixels = np.frombuffer(raw, dtype=np.dtype([("fields", "<f2", (5,)), ("depth", "<u2")])).reshape(height, width)
    rgba, depth, team = fields
    colours = rgba[top:bottom, left:right]
    packed = np.empty((height, width, 5), "<f2")
    packed[:, :, :4] = colours
    packed[:, :, 4] = np.minimum(team[top:bottom, left:right], colours[:, :, 3])
    codes = np.full((height, width), 65535, np.uint16)
    covered = colours[:, :, 3] > 0
    codes[covered] = quantize(depth[top:bottom, left:right][covered])
    if pixels["fields"].tobytes() != packed.tobytes() or not np.array_equal(pixels["depth"], codes):
        raise RuntimeError("CLY1 payload differs from actual half fields/correctly rounded native depth")
    return dict(width=width, height=height, origin=[x, y], scale=scale, covered_pixels=int(active.sum()))


class PacketSink:
    """Consume one live adapter callback; keep only compact identity/hash rows."""
    def __init__(self, out, cases, phase, label, np, quantize, *, controls=False, mode="pbr2x"):
        self.out, self.np, self.quantize = Path(out), np, quantize
        self.expected = {(case, face) for case in cases for face in range(8)}
        self.phase, self.label, self.mode, self.controls = phase, label, mode, controls
        self.rows, self.seen, self.control_paths = [], set(), {}
        self.directory = self.out / label
        self.directory.mkdir(exist_ok=False)

    def __call__(self, case, face, packet, info, fields, extras):
        pair = (case, face)
        if (pair not in self.expected or pair in self.seen or type(face) is not int
                or not re.fullmatch("[a-zA-Z0-9_]+", case)):
            raise RuntimeError("Duplicate/unexpected streamed native view")
        if info.get("case", case) != case or info.get("facing", face) != face:
            raise RuntimeError("Streamed packet identity mismatch")
        if extras.get("representation") != self.mode:
            raise RuntimeError("Streamed representation differs from explicit selected mode")
        origin = tuple(info["origin"])
        if len(origin) != 2 or any(type(v) is not int or v < 0 for v in origin):
            raise RuntimeError("Actual native crop origin required")
        checked = verify_packet(packet, fields, origin, self.np, self.quantize)
        filename = "p" + str(self.phase) + "_f" + str(face) + "_" + case + ".cly"
        path = self.directory / filename
        with path.open("xb") as stream:
            stream.write(packet)
        if self.controls and case in CONTROL_CASES and face == 0:
            values = record(fields, origin)
            for kind in ("color", "geometry"):
                native = extras[kind]
                values[kind+"_rgba"], values[kind+"_origin"] = native["rgba"], native["origin"]
                for key in ("depth", "team"):
                    if key in native:
                        values[kind+"_"+key] = native[key]
            control = self.directory / (case + "_control.npz")
            self.np.savez_compressed(control, **values)
            self.control_paths[case] = control
        self.rows.append(dict(case=case, face=face, file=str(path.relative_to(self.out)), phase=self.phase,
            bytes=len(packet), sha256=hashlib.sha256(packet).hexdigest(), **checked))
        self.seen.add(pair)

    def finish(self):
        if self.seen != self.expected:
            raise RuntimeError("Stream omitted requested native case/facing views")
        return self.rows


def compare_records(candidate, reference, width, height, native, np, quantize):
    """Align real origins before comparing bits; never loosen a field threshold."""
    left, ld = native.field_canvas(candidate, width, height, np)
    right, rd = native.field_canvas(reference, width, height, np)
    active = (left[:, :, 3] > 0) | (right[:, :, 3] > 0)
    common = (left[:, :, 3] > 0) & (right[:, :, 3] > 0)
    def stats(a, b, mask):
        aa, bb = a[mask].astype(np.float32), b[mask].astype(np.float32)
        delta = np.abs(aa.astype(np.float64) - bb)
        return dict(values=int(aa.size), changed_float32_bits=int((aa.view(np.uint32) != bb.view(np.uint32)).sum()),
            changed_float16_bits=int((aa.astype(np.float16).view(np.uint16) != bb.astype(np.float16).view(np.uint16)).sum()),
            maximum_absolute=float(delta.max()) if delta.size else None)
    result = {name: stats(left[:, :, index], right[:, :, index], active) for name, index in
              (("rgb", slice(0, 3)), ("alpha", 3), ("team", 4))}
    result["occupancy_changes"] = int(((left[:, :, 3] > 0) != (right[:, :, 3] > 0)).sum())
    result["depth"] = stats(ld, rd, common)
    result["depth"]["corrected_mm_changes"] = int((quantize(ld[common]) != quantize(rd[common])).sum())
    result["depth"]["unpaired_covered_pixels"] = int((active & ~common).sum())
    result["fields_exact"] = (result["occupancy_changes"] == 0 and
        all(row["changed_float32_bits"] == 0 for row in (result["rgb"], result["alpha"], result["team"], result["depth"]))
        and result["depth"]["corrected_mm_changes"] == 0)
    result["scope"] = "Different film coordinates/contexts may change Monte Carlo samples; every measured difference is retained"
    return result


class PoolExperiment:
    def __init__(self, capture, out, cases, frames, np, native, quantize, stage, *, mode="pbr2x",
                 reuse_cycle=False, geometry_controls=False, backend_scope_factory=None, backend_pre_close=None,
                 backend_scope_lifetime="phase",backend_entry_policy=None):
        self.cap, self.out, self.cases, self.frames = capture, Path(out), tuple(cases), frames
        self.np, self.native, self.quantize, self.stage = np, native, quantize, stage
        self.mode, self.reuse, self.geometry_controls = mode, reuse_cycle, geometry_controls
        if backend_scope_factory is not None and (not callable(backend_scope_factory) or not callable(backend_pre_close) or mode!="pbr2x"):
            raise ValueError("PBR2x backend scope requires its pre-close guard")
        self.backend_scope_factory,self.backend_pre_close=backend_scope_factory,backend_pre_close
        if backend_scope_lifetime not in ("phase","action") or (backend_scope_lifetime=="action" and
            (backend_scope_factory is None or not isinstance(backend_entry_policy,dict))):
            raise ValueError("Explicit action backend requires worker entry policy")
        self.backend_lifetime,self.backend_entry_policy=backend_scope_lifetime,backend_entry_policy

    def run(self):
        cap, np = self.cap, self.np
        passes, controls, direct, errors = [], {}, {}, []
        first_hashes, active_sink, partial = None, None, None
        backend_scopes=[]
        try:
            with ExitStack() as action_stack:
                action_scope=None
                for index, phase in enumerate((96, 97, 96) if self.reuse else (96,)):
                    label = "pass" + str(index) + "_phase" + str(phase)
                    self.stage("before_snapshot", phase=phase)
                    began = time.monotonic()
                    cap.snapshot(self.frames[phase])
                    self.stage("after_snapshot", phase=phase)
                    sink = PacketSink(self.out, self.cases, phase, label, np, self.quantize,
                                      controls=index == 0, mode=self.mode)
                    active_sink = sink
                    started = time.monotonic()
                    if self.backend_lifetime=="action" and action_scope is None:
                        action_scope=self.backend_scope_factory(cap,self.mode,self.backend_pre_close,self.backend_entry_policy)
                        backend_scopes.append(action_scope.record)
                        action_stack.enter_context(action_scope)
                    scope=(self.backend_scope_factory(cap,self.mode,self.backend_pre_close)
                           if self.backend_scope_factory is not None and self.backend_lifetime=="phase" else None)
                    if scope is not None:backend_scopes.append(scope.record)
                    has_backend=scope is not None or action_scope is not None
                    with scope if scope is not None else nullcontext():
                        stream_started=time.monotonic() if has_backend else None
                        stats = cap.stream_views(sink, mode=self.mode)
                        pure_stream_seconds=time.monotonic()-stream_started if has_backend else None
                    scope_seconds=time.monotonic()-started if scope is not None else None
                    rows = sink.finish()
                    hashes = {(row["case"], row["face"]): row["sha256"] for row in rows}
                    repeat = None if index < 2 else dict(compared=len(hashes), changed=sum(
                        hashes[key] != first_hashes[key] for key in hashes), exact=hashes == first_hashes)
                    if index == 0:
                        first_hashes, controls = hashes, sink.control_paths
                    passes.append(dict(phase=phase, snapshot_and_stream_seconds=time.monotonic()-began,
                        stream_seconds=pure_stream_seconds if has_backend else time.monotonic()-started,
                        backend_scope_total_seconds=scope_seconds,backend_lifetime=self.backend_lifetime,
                        packets=rows, stats=stats, repeat96=repeat))
                    active_sink = None
                    del sink
            direct = self.run_controls(controls)
        except Exception as error:
            errors.append(repr(error))
            try:
                failure_traceback(self.out, error)
            except Exception as log_error:
                errors.append("failure traceback: " + repr(log_error))
            if active_sink is not None:
                partial = dict(phase=active_sink.phase, label=active_sink.label, packets=active_sink.rows,
                    missing_views=len(active_sink.expected-active_sink.seen))
        result = dict(passes=passes, controls=direct, errors=errors,
            render_backends=backend_scopes,
            complete=len(passes) == (3 if self.reuse else 1) and bool(direct) and not errors,
            representation=self.mode, reuse_cycle_measured=self.reuse, partial_pass=partial,
            quality_equivalence_verified=False, complete_bank=False, installed=False,
            limits=["One action/phase (optional96->97->96 reuse), not a full export or45-minute projection",
                "Process success and coverage are separate from native field equality and visual acceptance",
                "Fresh native1x whole actor is a separate diagnostic, not accepted first-test byte evidence",
                "No shadow, all-animation, runtime, install or launch qualification"])
        try:
            result["source_guard"] = cap.verify()
        except Exception as error:
            result["source_guard_error"], result["complete"] = repr(error), False
        try:
            result["adapter_stats"] = cap.stats()
        except Exception as error:
            result["stats_error"], result["complete"] = repr(error), False
        return result

    def run_controls(self, controls):
        cap, np, native = self.cap, self.np, self.native
        missing = set(CONTROL_CASES) - controls.keys()
        if missing:
            raise RuntimeError("Selected diagnostic controls absent: " + repr(sorted(missing)))
        # Reuse proof may end on96; explicitly restore the same source snapshot.
        # No new pose is needed after the normal single-phase pass.
        directory = self.out / "direct_controls"
        directory.mkdir(exist_ok=False)
        paths, comparisons, rows = {}, {}, []
        canvas = cap.native_cfg["canvas"]
        for case in CONTROL_CASES:
            for scale in (1, 2):
                for role in (("whole", "core", "horse", "shield") if case == CORE else (None,)):
                    name = case + "_" + str(scale) + "x_" + (role or "component")
                    self.stage("before_direct_control", case=case, scale=scale, role=role)
                    began = time.monotonic()
                    _, info, fields = cap.direct_reference(case, 0, scale, whole=role == "whole",
                                                          role=None if role == "whole" else role)
                    validate_fields(fields, np)
                    actual = record(fields, info["origin"])
                    path = directory / (name + ".npz")
                    np.savez_compressed(path, **actual)
                    paths[case, scale, role] = path
                    rows.append(dict(case=case, scale=scale, role=role, seconds=time.monotonic()-began,
                        file=str(path.relative_to(self.out))))
                    if scale == 2 and role in ("core", None):
                        with np.load(controls[case], allow_pickle=False) as saved:
                            candidate = {key: saved[key] for key in ("rgba", "depth", "team", "origin")}
                            comparisons[case] = compare_records(candidate, actual, canvas["width"]*2,
                                canvas["height"]*2, native, np, self.quantize)
                    del fields, actual
                    self.stage("after_direct_control", case=case, scale=scale, role=role)
        contacts = {}
        for scale in (1, 2):
            records = []
            for role in ("core", "horse", "shield"):
                with np.load(paths[CORE, scale, role], allow_pickle=False) as saved:
                    records.append({key: saved[key] for key in ("rgba", "depth", "team", "origin")})
            width, height = canvas["width"]*scale, canvas["height"]*scale
            composed, alphas = native.compose(records, width, height, np)
            with np.load(paths[CORE, scale, "whole"], allow_pickle=False) as saved:
                whole = native.field_canvas({key: saved[key] for key in ("rgba", "depth", "team", "origin")}, width, height, np)[0]
            whole, composed = (native.native_grid(v, scale, np) for v in (whole, composed))
            alphas = np.stack([native.native_grid(v, scale, np) for v in alphas])
            contacts[str(scale)] = native.contact_metrics(whole, composed, alphas, np)
            del records, whole, composed, alphas
        geometry = {}
        if self.geometry_controls:
            if self.mode != "hybrid1x":
                raise ValueError("White geometry controls belong only to the explicit hybrid1x experiment")
            for case in CONTROL_CASES:
                _, info, fields = cap.direct_reference(case, 0, 2, geometry=True)
                validate_fields(fields, np)
                with np.load(controls[case], allow_pickle=False) as saved:
                    actual = {key: saved["geometry_"+key] for key in ("rgba", "depth", "team", "origin")}
                    geometry[case] = compare_records(actual, record(fields, info["origin"]),
                        canvas["width"]*2, canvas["height"]*2, native, np, self.quantize)
                del fields
        return dict(direct_renders=rows, streamed_vs_fresh2x=comparisons, geometry_vs_fresh2x=geometry,
            fresh_core_whole_vs_three_role_composition=contacts,
            scope="Fresh whole1x/2x references are diagnostic; component comparisons do not establish complete streamed actor fidelity",
            exact_default_control_fields=(self.mode == "pbr2x" and all(row["fields_exact"] for row in comparisons.values())))


def main(*, catalog_factory=None, extra_sources=(), backend_scope_factory=None,backend_scope_lifetime="phase",experiment_factory=None,capture_factory=None):
    """Shared finite runner; explicit catalogs do not replace loading/cleanup code."""
    if capture_factory is not None and not callable(capture_factory):
        raise ValueError("Optional capture factory must be callable")
    if experiment_factory is not None and not callable(experiment_factory):
        raise ValueError("Optional experiment factory must be callable")
    if catalog_factory is not None and not callable(catalog_factory):
        raise ValueError("Optional render catalog factory must be callable")
    if backend_scope_factory is not None and not callable(backend_scope_factory):
        raise ValueError("Optional backend scope factory must be callable")
    if backend_scope_lifetime not in ("phase","action") or (backend_scope_lifetime=="action" and backend_scope_factory is None):
        raise ValueError("Explicit action backend factory required")
    extra_sources = tuple(Path(path).resolve() for path in extra_sources)
    if len(extra_sources) > 16 or any(not path.is_relative_to(ROOT) or path.suffix != ".py" for path in extra_sources):
        raise ValueError("At most16 explicit repository Python helper paths required")
    parser = argparse.ArgumentParser()
    for name in ("start-token", "out", "scratch"):
        parser.add_argument("--"+name, required=True, type=Path)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--cache", type=Path, default=ROOT/"_work/cataphract-fast-export-20261102/prepared/references.cpr")
    parser.add_argument("--full-inventory", action="store_true")
    parser.add_argument("--hybrid1x", action="store_true")
    parser.add_argument("--reuse-cycle", action="store_true")
    parser.add_argument("--geometry-controls", action="store_true")
    parser.add_argument("--max-contexts", type=int, choices=(8, 16, 32), default=MAX_CONTEXTS)
    parser.add_argument("--image-residency", choices=("off", "observe", "inactive"), default="off")
    parser.add_argument("--shield-library-cache", choices=("off", "pristine"), default="off")
    parser.add_argument("--allocator-cache", choices=("off", "purge-once", "pressure-released"), default="off")
    parser.add_argument("--metadata-oracle", type=Path, default=None)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if backend_scope_factory is not None and (args.hybrid1x or args.image_residency=="off"):
        raise ValueError("Direct backend requires PBR2x and existing image residency bookends")
    if catalog_factory is not None and (not args.full_inventory or args.hybrid1x):
        raise ValueError("Explicit derived catalog requires full-inventory PBR2x")
    if (args.full_inventory and args.reuse_cycle) or (args.geometry_controls and not args.hybrid1x):
        raise ValueError("Full inventory is onephase only; white controls require explicit hybrid1x")
    if args.allocator_cache != "off" and args.image_residency != "inactive":
        raise ValueError("Allocator cleanup requires explicit inactive image residency")
    if args.allocator_cache == "pressure-released" and (not args.full_inventory or args.hybrid1x or args.reuse_cycle):
        raise ValueError("Allocator pressure trial requires full-inventory one-pose PBR2x")
    if args.shield_library_cache == "pristine" and (not args.full_inventory or args.image_residency == "off"):
        raise ValueError("Pristine shield cache requires full-inventory and observed packed image/node bookends")
    out, scratch, cache = validate_paths(args.out, args.scratch, args.cache)
    pins = pin_sources(args.source_ref, paths=source_paths()+list(extra_sources))
    if args.allocator_cache != "off":
        pins.update(pin_sources(args.source_ref, paths=[HERE/"allocator_cache.py"]))
    if args.shield_library_cache == "pristine":
        pins.update(pin_sources(args.source_ref, paths=[HERE/"shield_pool.py", HERE/"shield_library_cache.py"]))
    sys.path.insert(0, str(HERE))
    from material_probe import await_start
    await_start(args.start_token)
    budget = json.loads(args.start_token.read_text(encoding="utf-8"))["jobCommitLimitBytes"]
    if type(budget) is not int or not 0 < budget <= MAX_JOB_BYTES:
        raise RuntimeError("Worker requires at most5.5GiB hard whole-Job commit")
    if args.allocator_cache == "pressure-released" and budget > PRESSURE_JOB_BYTES:
        raise RuntimeError("Allocator pressure trial requires at most5.25GiB hard whole-Job commit")
    out.mkdir(parents=True, exist_ok=True)
    sample, startup = current_memory_sampler()
    if args.allocator_cache == "pressure-released":
        actual_budget = sample()["job_limit_bytes"]
        if type(actual_budget) is not int or actual_budget != budget:
            raise RuntimeError("Allocator pressure actual whole-Job cap must match START")
    stages = StageLog(out/"stages.jsonl", sample)
    result = dict(complete=False, source_ref=args.source_ref, source_files=pins)
    residency, original_stage, cap, allocator_boundary = None, None, None, None
    metadata_option, execution = None, None
    shield_constructor = None
    began = time.monotonic()
    try:
        from execution_inputs import ExecutionInputs
        from metadata_option import MetadataOption
        execution = ExecutionInputs(ROOT, args.source_ref, "lance_walk")
        metadata_option = MetadataOption(args.metadata_oracle, work_root=ROOT/"_work")
        result["qualified_metadata"] = metadata_option.report()
        metadata_option.publish(out/"metadata.json")
        stages("before_source_imports")
        import bpy
        import numpy as np
        import hybrid_batch
        import native_scale_probe as native
        from native_packet import encode, quantize_depth_mm
        from source_refs import load_prepared
        from view_probe import verified_preparation
        loadout = sys.modules["loadout"]
        if Path(loadout.__file__).resolve() != FROZEN/"loadout.py":
            raise RuntimeError("Actual retained native loadout module required")
        loaded = [Path(module.__file__) for module in list(sys.modules.values())
                  if isinstance(getattr(module, "__file__", None), str)
                  and Path(module.__file__).is_relative_to(ROOT) and Path(module.__file__).suffix == ".py"]
        pins.update(pin_sources(args.source_ref, paths=loaded))
        identity = lambda: (bpy.data.filepath, tuple((scene.name, scene.as_pointer()) for scene in bpy.data.scenes))
        def cached_only(path, root, loadout, **kwargs):
            def refuse_discovery():
                raise RuntimeError("This finite pool pilot requires an existing valid prepared cache hit")
            return load_prepared(path, root, loadout,
                discovery_context_factory=kwargs.get("discovery_context_factory", refuse_discovery))
        prepared, preparation = verified_preparation(cached_only, cache, ROOT, loadout, identity)
        if preparation["first"]["hit"] is not True:
            raise RuntimeError("Existing verified prepared cache hit required")
        catalog = json.loads((FROZEN/"inputs.json").read_text(encoding="utf-8"))
        item = next(row for row in catalog["actions"] if row["action"] == "lance_walk")
        cases = tuple(hybrid_batch.inventory_cases() if args.full_inventory else hybrid_batch.DEFAULT_CASES)
        if len(cases) != (74 if args.full_inventory else 10) or len(set(cases)) != len(cases):
            raise RuntimeError("Exact finite10/74 native context inventory required")
        if metadata_option.enabled:
            image_class = hybrid_batch.staged.efficient.speed_capture.cache.Images
            metadata_option.activate(loadout.n, image_class, identity=identity,
                decoder=(bpy.app.version_string, bpy.app.build_hash.hex()),
                native_path=ROOT/"art/cataphract/review/relaxed_idle_r109/native.py",
                image_path=FROZEN/"image_reuse.py")
        stages("before_constructor", cases=len(cases))
        catalog_options = {} if catalog_factory is None else dict(catalog_factory=catalog_factory)
        if args.shield_library_cache == "pristine":
            from shield_pool import create_capture as create_shield_capture
            cap = (capture_factory or create_shield_capture)(item, scratch, enabled=True,
                selected=None, full_inventory=True, prepared=prepared, max_contexts=args.max_contexts,
                max_pixels=MAX_PIXELS, tile_width=1024, encoder=encode, stage=stages, verify_reuse=args.reuse_cycle,
                **catalog_options)
            shield_constructor = cap.shield_library_status()
        else:
            cap = (capture_factory or hybrid_batch.create_capture)(item, scratch, selected=None if args.full_inventory else cases,
                full_inventory=args.full_inventory, prepared=prepared, max_contexts=args.max_contexts,
                max_pixels=MAX_PIXELS, tile_width=1024, encoder=encode, stage=stages, verify_reuse=args.reuse_cycle,
                **catalog_options)
        stages("after_constructor", cases=len(cases))
        if args.image_residency != "off":
            from image_residency import ImageResidency
            graph_options = {"max_trees": 4096} if args.shield_library_cache == "pristine" else {}
            manager = ImageResidency(lambda: bpy.data.images, lambda: cap.images.keys,
                lambda: bpy.context.scene, materials_getter=lambda: bpy.data.materials, main_identity=identity,
                **graph_options)
            original_stage = cap.stage
            residency = ResidencyEvidence(manager, original_stage, stages, out/"images.jsonl", args.image_residency)
            residency.start()
            cap.stage = residency
        before_guard = cap.verify()
        if args.allocator_cache == "purge-once":
            from allocator_cache import AllocatorCache, WindowsModules
            allocator_boundary = AllocatorEvidence(AllocatorCache(WindowsModules()), cap.stage, stages,
                                                   out/"allocator_policy.json")
        elif args.allocator_cache == "pressure-released":
            from allocator_cache import PressureAllocatorCache, WindowsModules
            allocator_boundary = AllocatorPressureEvidence(PressureAllocatorCache(WindowsModules()), cap.stage, stages,
                out/"allocator_policy.json", job_limit_bytes=budget)
        if allocator_boundary is not None:
            cap.stage = allocator_boundary
        mode = "hybrid1x" if args.hybrid1x else "pbr2x"
        def backend_pre_close():
            source_proof=cap.verify()
            execution_proof=execution.verify("before_direct_backend_release")
            proof=residency.manager.finish_bookend()
            if proof.get("preserved") is not True:
                raise RuntimeError("Protected image/node/payload pre-close bookend failed")
            return dict(source_guard=source_proof,execution_inputs=execution_proof,image_bookend=proof)
        backend_options={} if backend_scope_factory is None else dict(
            backend_scope_factory=backend_scope_factory,backend_pre_close=backend_pre_close)
        if backend_scope_lifetime=="action":backend_options.update(backend_scope_lifetime="action",
            backend_entry_policy=dict(source_guard=before_guard,image_bookend=residency.begin,
                execution_inputs=execution.receipt(),source_ref=args.source_ref,action=item["action"],main_identity=identity()))
        if experiment_factory is not None and "backend_pre_close" not in backend_options:
            backend_options["backend_pre_close"] = backend_pre_close
        result = (experiment_factory or PoolExperiment)(cap, out, cases, item["frames"], np, native, quantize_depth_mm, stages,
            mode=mode, reuse_cycle=args.reuse_cycle, geometry_controls=args.geometry_controls,**backend_options).run()
        result.update(source_ref=args.source_ref, source_files=pins)
        result.update(source_ref=args.source_ref, source_files=pins, preparation=preparation,
            source_guard_before=before_guard, selected_cases=list(cases), facings=list(range(8)),
            hard_job_limit_bytes=budget, memory_startup=startup, action="lance_walk", phase=96,
            source_frame=item["frames"][96], full_inventory_measured=args.full_inventory)
    except Exception as error:
        result["complete"], result["worker_error"] = False, repr(error)
        try:
            failure_traceback(out, error)
        except Exception as log_error:
            result["failure_traceback_error"] = repr(log_error)
    finally:
        result["shield_library_cache"] = dict(mode=args.shield_library_cache,
            enabled=args.shield_library_cache == "pristine", experimental=args.shield_library_cache == "pristine",
            packed_bookend_required=args.shield_library_cache == "pristine", constructor=shield_constructor,
            graph_tree_budget=4096 if args.shield_library_cache == "pristine" else 2000,
            quality_equivalence_verified=False)
        try:
            if allocator_boundary is not None:
                cap.stage = allocator_boundary.original
                result["allocator_cache"] = allocator_boundary.summary()
                if (allocator_boundary.errors or not allocator_boundary.entered or
                        (args.allocator_cache == "purge-once" and not allocator_boundary.allocator.command_attempted)):
                    result["complete"] = False
            else:
                result["allocator_cache"] = dict(mode=args.allocator_cache, enabled=args.allocator_cache != "off",
                                                boundary_entered=False, command_attempted=False)
            if residency is not None:
                cap.stage = original_stage
                try:
                    result["image_residency"] = residency.finish()
                    if result["image_residency"]["bookend_after"].get("preserved") is not True:
                        raise RuntimeError("Protected packed image/node binding bookend failed; inspect image_residency proof")
                    if result["image_residency"]["monitor_errors"]:
                        raise RuntimeError("Final image-residency memory observation failed; inspect monitor_errors")
                except Exception as error:
                    result["complete"], result["image_residency_error"] = False, repr(error)
                    try:
                        failure_traceback(out, error)
                    except Exception as log_error:
                        result["failure_traceback_error"] = repr(log_error)
            else:
                result["image_residency"] = dict(mode=args.image_residency, enabled=False, bookend_performed=False)
            if cap is not None:
                if args.shield_library_cache == "pristine":
                    try:
                        result["shield_library_cache"]["before_close"] = cap.shield_library_status()
                    except Exception as error:
                        result["complete"] = False
                        result["shield_library_cache"]["before_close_error"] = repr(error)
                close_monitor_errors = []
                try:
                    stages("before_pool_close")
                except Exception as error:
                    close_monitor_errors.append(repr(error))
                try:
                    result["pool_cleanup"] = cap.close()
                    if result["pool_cleanup"].get("complete") is not True:
                        raise RuntimeError("Pool close did not establish complete owned-ID release")
                except Exception as error:
                    result["complete"] = False
                    result["pool_cleanup"] = dict(complete=False, error=repr(error))
                    detail=cleanup_diagnostic(error)
                    if detail is not None:result["pool_cleanup_diagnostic"]=detail
                    try:
                        failure_traceback(out, error)
                    except Exception as log_error:
                        result["pool_cleanup"]["traceback_error"] = repr(log_error)
                try:
                    stages("after_pool_close", **result["pool_cleanup"])
                except Exception as error:
                    close_monitor_errors.append(repr(error))
                if close_monitor_errors:
                    result["complete"] = False
                    result["pool_cleanup"]["monitor_errors"] = close_monitor_errors
                if args.shield_library_cache == "pristine":
                    try:
                        result["shield_library_cache"]["after_close"] = cap.shield_library_status()
                    except Exception as error:
                        result["complete"] = False
                        result["shield_library_cache"]["after_close_error"] = repr(error)
            else:
                result["pool_cleanup"] = dict(complete=False, skipped="constructor did not return a capture")
            if execution is not None:
                try:
                    execution.verify("after_pool_source_and_image_bookends")
                finally:
                    result["execution_inputs"] = execution.receipt()
        except Exception as error:
            result["complete"], result["cleanup_or_execution_error"] = False, repr(error)
        finally:
            try:
                if metadata_option is not None:
                    metadata_option.finish()
            except Exception as error:
                result["complete"], result["qualified_metadata_error"] = False, repr(error)
                try:
                    failure_traceback(out, error)
                except Exception as log_error:
                    result["failure_traceback_error"] = repr(log_error)
            finally:
                if metadata_option is not None:
                    try:
                        result["qualified_metadata"] = metadata_option.report()
                        metadata_option.publish(out/"metadata.json")
                    except Exception as error:
                        result["complete"], result["qualified_metadata_receipt_error"] = False, repr(error)
        try:
            if pin_sources(args.source_ref, paths=[ROOT/path for path in pins]) != pins:
                raise RuntimeError("Executed worker/helper sources changed during experiment")
        except Exception as error:
            result["complete"], result["source_files_error"] = False, repr(error)
        try:
            stages("worker_complete", complete=result["complete"])
        except Exception as error:
            result["complete"], result["stage_error"] = False, repr(error)
        stages.close()
        result.update(schema="cat-native-bounded-pool-probe/1", stage_memory=stages.summary(),
            total_seconds=time.monotonic()-began, quality_equivalence_verified=False,
            complete_bank=False, installed=False, full_budget_qualified=False,
            fixed_pool_bounds=dict(contexts=args.max_contexts, film_pixels=MAX_PIXELS, tile_width=1024))
        (out/"MANIFEST.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    if not result["complete"]:
        raise RuntimeError("Bounded pool experiment incomplete; inspect preserved manifest/stages")
    print(json.dumps(dict(manifest=str(out/"MANIFEST.json"), seconds=result["total_seconds"],
                         views=sum(len(row["packets"]) for row in result["passes"]))), flush=True)


if __name__ == "__main__":
    main()
