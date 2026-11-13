"""Default-off raw-diagnostic seam; stdlib-only until the existing START gate.

No supervisor, native API, scene construction or normal export credit lives here.
Only an exact separately released scope may select this mode. The caller owns
START, source verification, metadata finally and actual retained Job closure.
"""
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import stat
import time

GIB = 2**30
SPEC_KEYS = {"schema", "sourceRef", "captureLabel", "expectedPlanSha256", "expectedTargetStates", "authority", "priorClosedProof"}


def need(value, message):
    if not value:
        raise RuntimeError(message)


def _unique(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "Duplicate raw-mode JSON field")
        result[key] = value
    return result


def read_regular(path, maximum):
    path = Path(path)
    need(path.is_absolute() and path.resolve() == path and not path.is_symlink(), "Exact raw-mode path")
    before = path.lstat()
    def identity(value):
        need(stat.S_ISREG(value.st_mode) and not getattr(value, "st_file_attributes", 0) & 0x400,
             "Regular non-reparse raw-mode file required")
        return value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns
    mark = identity(before)
    need(0 < before.st_size <= maximum, "Raw-mode input byte bound")
    with path.open("rb") as stream:
        need(identity(os.fstat(stream.fileno())) == mark, "Raw-mode open identity changed")
        raw = stream.read(maximum + 1)
        need(identity(os.fstat(stream.fileno())) == mark, "Raw-mode handle changed")
    need(identity(path.lstat()) == mark and len(raw) == before.st_size, "Raw-mode input changed")
    return raw


def pin(path, maximum=2 * 1024 * 1024):
    path = Path(path).resolve()
    raw = read_regular(path, maximum)
    return dict(path=str(path), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def pinned(record, maximum=2 * 1024 * 1024):
    need(type(record) is dict and set(record) == {"path", "bytes", "sha256"}
         and type(record["bytes"]) is int and 0 < record["bytes"] <= maximum
         and type(record["sha256"]) is str and len(record["sha256"]) == 64, "Exact raw-mode pin")
    raw = read_regular(record["path"], maximum)
    need(len(raw) == record["bytes"] and hashlib.sha256(raw).hexdigest() == record["sha256"], "Raw-mode pin changed")
    return raw


def parsed(raw):
    return json.loads(raw, object_pairs_hook=_unique,
        parse_constant=lambda value: (_ for _ in ()).throw(ValueError("Nonfinite raw-mode JSON")))


def load_pinned_module(record, name):
    raw = pinned(record, 256 * 1024)
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader=None))
    module.__file__ = record["path"]
    # Execute exactly authenticated source, without reading a timestamp pyc.
    exec(compile(raw, record["path"], "exec"), module.__dict__)
    return module


def authorize_spec(path, safety, source_ref):
    safety.require_released_hold()  # Before reading optional files or importing helpers.
    work = Path(safety.HOLD_PATH).resolve().parents[2] / "_work"
    need(Path(path).is_absolute() and Path(path).resolve().is_relative_to(work)
         and Path(path).resolve() != work, "Raw spec must belong to an owned project work directory")
    raw = read_regular(path, 32 * 1024)
    spec = parsed(raw)
    need(type(spec) is dict and set(spec) == SPEC_KEYS
         and spec["schema"] == "cat-raw-float-native-caller-spec/1"
         and type(source_ref) is str and spec["sourceRef"] == source_ref
         and len(source_ref) == 40 and all(c in "0123456789abcdef" for c in source_ref), "Exact raw-mode source/spec")
    need(spec["captureLabel"] in ("A0", "A1"), "Only A0/A1 raw captures")
    if spec["captureLabel"] == "A0":
        need(spec["expectedPlanSha256"] is None and spec["priorClosedProof"] is None
             and spec["expectedTargetStates"] is None, "Fresh A0 only")
    else:
        prior = parsed(pinned(spec["priorClosedProof"]))
        need(prior["schema"] == "cat-raw-float-parent-closed/1" and prior["captureLabel"] == "A0"
             and prior["sourceRef"] == source_ref and prior["processAndJobClosed"] is True
             and prior["planSha256"] == spec["expectedPlanSha256"]
             and prior["targetStates"] == spec["expectedTargetStates"], "A1 requires exact parent-closed A0")
    caller = load_pinned_module(spec["authority"]["caller"], "cat_raw_float_caller")
    hold_sha = caller.authorize(safety, spec)
    return spec, caller, hold_sha, pin(path, 32 * 1024)


class WorkerMode:
    def __init__(self, path, safety, source_ref):
        self.spec, self.caller, self.hold_sha, self.spec_pin = authorize_spec(path, safety, source_ref)
        self.path, self.safety, self.source_ref = Path(self.spec_pin["path"]), safety, source_ref
        self.witness = None

    def bookend(self):
        spec, _, hold_sha, current = authorize_spec(self.path, self.safety, self.source_ref)
        need(current == self.spec_pin and spec == self.spec and hold_sha == self.hold_sha,
             "Raw-mode source/spec/authority changed")

    def phase_factory(self, encoder, *, source_guard_validator):
        self.bookend()
        # Called only after normal START and actor imports. Keep this lazy.
        import functools
        import numpy as np
        from native_packet import encode, quantize_depth_mm
        from native_packet_read import decode
        from packet_pipeline import PacketEncodePipeline
        from raw_depth_probe import render_state
        self.witness = load_pinned_module(self.spec["authority"]["witness"], "cat_raw_float_witness")
        return functools.partial(self.caller.RawFloatPhase, encoder=encoder, spec=self.spec,
            resource_safety=self.safety, witness_module=self.witness, np=np,
            encode_function=encode, quantize_function=quantize_depth_mm, decode_function=decode,
            pipeline_type=PacketEncodePipeline, render_state=render_state,
            source_guard_validator=source_guard_validator)

    def recorded(self, error):
        return type(error) is self.caller.RawCaptureRecorded

    def finish_worker(self, error, driver, start_token, verify_zero_prefix):
        need(self.recorded(error), "Only exact typed diagnostic completion")
        self.bookend()
        raw_pin = dict(error.record)
        raw = parsed(pinned(raw_pin))
        attempt = driver.attempt.resolve()
        need(Path(raw_pin["path"]).parent == attempt and raw["complete"] is True
             and raw["schema"] == "cat-raw-float-witness/1" and raw["films"] == 24 and raw["views"] == 592
             and raw["capture_label"] == self.spec["captureLabel"] and raw["export_phase_committed"] is False
             and raw["caller_resources_closed"] is False and raw["hold_sha256"] == self.hold_sha,
             "Exact provisional raw capture required")
        end_pin = pin(attempt / "END.json")
        end = parsed(pinned(end_pin))
        need(end["complete"] is False and end["error"] == repr(error)
             and type(end["phase_begin"]) is int and end["phase_begin"] == 0
             and type(end["phase_end"]) is int and end["phase_end"] == 0
             and end["cleanup_errors"] == [] and end["source_ref"] == self.source_ref
             and end["action"] == "lance_walk" and end.get("provisional_phases", []) == []
             and end.get("final_source_witness", {}).get("complete") is True,
             "Incomplete export with completely successful original finally required")
        readback = end.get("action_readback", {})
        cleanup = readback.get("manager_cleanup", {})
        stats = cleanup.get("stats", {})
        need(readback.get("complete") is True and readback.get("pre_close_guard_passed") is True
             and cleanup.get("complete") is True and cleanup.get("caller_pre_close_guard_checked") is True
             and cleanup.get("scene_flags_restored") is True and cleanup.get("stock_registration_preserved") is True
             and cleanup.get("owned_class_unregistered") is True and stats.get("closed") is True
             and stats.get("cleanup_errors") == [] and stats.get("live_outer_session_handles") == [],
             "Actual readback/source/native-manager cleanup proof required")
        need(end.get("qualified_metadata_images", {}).get("preserved") is True
             and end.get("qualified_metadata", {}).get("enabled") is True
             and end["qualified_metadata"].get("scope", {}).get("active") is False
             and end["qualified_metadata"]["scope"].get("helpers_restored") is True,
             "Original metadata finally must finish before raw acknowledgement")
        need(not driver.lock.exists() and not (driver.folder / "progress.json").exists(), "No lock or phase credit")
        need(callable(verify_zero_prefix) and Path(verify_zero_prefix.__code__.co_filename).resolve()
             == Path(self.spec["authority"]["worker"]["path"]).resolve(), "Actual worker prefix verifier")
        verify_zero_prefix(driver.folder, driver.keys, 0, strict=True)
        start = parsed(read_regular(start_token, 16 * 1024))
        need(start["pid"] == os.getpid(), "Own current START identity required")
        certificate = dict(schema="cat-raw-float-worker-cleaned/1", captureLabel=self.spec["captureLabel"],
            sourceRef=self.source_ref, pid=os.getpid(), spec=self.spec_pin, start=pin(start_token, 16 * 1024),
            raw=raw_pin, end=end_pin, planSha256=raw["plan_sha256"],
            targetStates=raw["target_film_state"], workerResourcesClosed=True,
            processAndJobClosed=False, parentCompletionRequired=True,
            exportPhaseCommitted=False, qualityCredit=False, full45minuteQualified=False)
        authority=getattr(self.safety,"authority",None)
        if authority is not None:
            certificate["rawA0Authority"]=authority.retire_receipt()
        destination = attempt / "RAW_WORKER_CLEANED.json"
        publish(destination, certificate)
        return pin(destination)


def publish(path, value):
    path = Path(path)
    raw = json.dumps(value, allow_nan=False, sort_keys=True, separators=(",", ":")).encode() + b"\r\n"
    need(len(raw) <= 2 * 1024 * 1024 and not path.exists() and path.parent.is_dir()
         and not path.parent.is_symlink() and path.resolve().parent == path.parent,
         "Fresh bounded owned raw certificate path")
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def closed_a0_for_repeat(prior_pin, root_pin, source_ref):
    """Authenticate one completed A0 through its independent Root closure.

    This reads bounded immutable certificates only; it never reopens a process
    or Job. A1 has a fresh one-use authority and may not turn an incomplete,
    different-source or diagnostic-only worker record into an accepted A0.
    """
    need(type(source_ref) is str and len(source_ref) == 40
         and all(c in "0123456789abcdef" for c in source_ref), "Exact paired source reference required")
    prior = parsed(pinned(prior_pin))
    need(prior["schema"] == "cat-raw-float-parent-closed/1" and prior["captureLabel"] == "A0"
         and prior["sourceRef"] == source_ref and prior["processAndJobClosed"] is True
         and prior["exportPhaseCommitted"] is False and prior["qualityCredit"] is False
         and prior["full45minuteQualified"] is False, "Exact same-source closed A0 required")
    need(type(prior["planSha256"]) is str and len(prior["planSha256"]) == 64
         and all(c in "0123456789abcdef" for c in prior["planSha256"])
         and type(prior["targetStates"]) is list and len(prior["targetStates"]) == 2
         and [row.get("planIndex") for row in prior["targetStates"]] == [2, 10],
         "Exact complete A0 full-plan digest and two target film states required")
    need(len(json.dumps(prior["targetStates"], allow_nan=False, separators=(",", ":")).encode()) <= 64 * 1024,
         "Bounded finite A0 target state required")
    closure = prior["closure"]
    need(all(closure.get(key) is True for key in ("processHandleSignalled", "jobMembersAbsent",
         "gpuMonitorJoined", "sourcePinsUnchanged")), "Positive previous A0 owned closure required")
    root = parsed(pinned(root_pin))
    need(root["schema"] == "apishared_guarded_test/1" and root["passed"] is True
         and type(root["exitCode"]) is int and root["exitCode"] == 0
         and all(root.get(key) is True for key in ("nativeRootClosureComplete", "pathUnchanged", "ownedTempRemoved"))
         and root["failure"] is None, "Positive previous Root completion required")
    books = root["nativeSourceAndHoldBookends"]
    empty, job, terminal = (root[key] for key in
        ("nativeRootJobEmptyBeforeClose", "nativeRootJobClose", "nativeRootWorkerTerminal"))
    need(books["unchanged"] is True and books["errors"] == []
         and empty["complete"] is True and empty["empty"] is True and empty["pids"] == []
         and all(job.get(key) is True for key in ("closeAttempted", "closeSucceeded", "originalHandleInvalidated"))
         and job["duplicateJobHandleCreated"] is False
         and all(terminal.get(key) is True for key in ("identityExact", "signaled", "handleClosed", "handleCloseAttempted"))
         and type(terminal["exitCode"]) is int and terminal["exitCode"] == 0,
         "Previous Root source/Job/process proofs must all be positive")
    def same_pin(left, right):
        return (Path(left["path"]).resolve() == Path(right["path"]).resolve()
                and all(left[key] == right[key] for key in ("bytes", "sha256")))
    capture = root["realA0Capture"]
    need(capture["rootClosureProven"] is True and capture["rootClosureStillRequired"] is False
         and same_pin(capture["rawClosed"], prior_pin), "Root must certify this exact closed A0")
    result_pin = pin(capture["path"], 128 * 1024)
    need(result_pin["sha256"] == capture["sha256"], "Previous Root A0 result changed")
    result = parsed(pinned(result_pin, 128 * 1024))
    need(result["schema"] == "cat-real-a0-root-result/1" and result["complete"] is True
         and result["sourceRef"] == source_ref and same_pin(result["rawClosed"], prior_pin)
         and result["oneNativeCapture"] is True and result["parentHandlesClosed"] is True
         and result["sourceAndHoldAndPrerequisiteBookends"] is True
         and result["canonicalHoldChanged"] is False and result["qualityCredit"] is False
         and result["full45minuteQualified"] is False, "Exact positive previous A0 parent result required")
    return prior


class PairController:
    """Finite selection/postcondition state, not another process supervisor.

    Existing controller/Supervisor owns every launch, guard and retained handle.
    It calls begin once per label and close only AFTER independent owned closure.
    No retries, time loop or native/process API is implemented here.
    """
    def __init__(self, source_ref, authority):
        self.source_ref, self.authority = source_ref, authority
        self.started, self.closed = [], []
        self.failed = False

    def adopt_closed_a0(self, prior_pin, root_pin):
        """Seed exactly one prior A0 for a separately admitted one-capture A1.

        The old in-process A0->A1 sequence is unchanged. Adoption is allowed only
        on a fresh controller, authenticates Root closure, and retains pins and
        scalar certificate values; it grants no process or capture permission.
        """
        need(not self.failed and not self.started and not self.closed,
             "A prior A0 may seed a fresh pair controller only once")
        prior = closed_a0_for_repeat(prior_pin, root_pin, self.source_ref)
        worker = parsed(pinned(prior["worker"]))
        spec_pin = worker["spec"]
        spec = parsed(pinned(spec_pin, 32 * 1024))
        need(worker["schema"] == "cat-raw-float-worker-cleaned/1" and worker["captureLabel"] == "A0"
             and worker["sourceRef"] == self.source_ref and worker["workerResourcesClosed"] is True
             and spec["captureLabel"] == "A0" and spec["sourceRef"] == self.source_ref
             and spec["authority"] == self.authority and spec["priorClosedProof"] is None,
             "Previous A0 must use the same exact raw source authority")
        self.started.append(("A0", dict(spec_pin)))
        self.closed.append(dict(prior_pin))

    def begin(self, label, spec_pin):
        need(not self.failed and len(self.started) == len(self.closed) and len(self.started) < 2
             and label == ("A0", "A1")[len(self.started)], "At most A0 then closed A1; no retry")
        spec = parsed(pinned(spec_pin, 32 * 1024))
        need(spec["sourceRef"] == self.source_ref and spec["authority"] == self.authority
             and spec["captureLabel"] == label, "Exact controller source/scope/spec")
        if label == "A1":
            prior = parsed(pinned(spec["priorClosedProof"]))
            need(spec["priorClosedProof"] == self.closed[0] and spec["expectedPlanSha256"] == prior["planSha256"],
                 "A1 binds accepted closed A0")
        self.started.append((label, dict(spec_pin)))

    def reject(self):
        self.failed = True

    def close(self, worker_pin, supervision_pin, closure, destination):
        need(not self.failed and len(self.started) == len(self.closed) + 1, "One pending owned capture")
        label, spec_pin = self.started[-1]
        worker = parsed(pinned(worker_pin))
        supervision = parsed(pinned(supervision_pin))
        need(worker["schema"] == "cat-raw-float-worker-cleaned/1" and worker["captureLabel"] == label
             and worker["sourceRef"] == self.source_ref and worker["spec"] == spec_pin
             and worker["workerResourcesClosed"] is True and worker["processAndJobClosed"] is False
             and supervision["exitCode"] == 0 and supervision["cleanupErrors"] == []
             and supervision["ownedJobCloseCompleted"] is True and supervision["pid"] == worker["pid"],
             "Worker certificate and original supervisor closure must agree")
        need(type(closure) is dict and closure.get("processHandleSignalled") is True
             and closure.get("jobMembersAbsent") is True and closure.get("gpuMonitorJoined") is True
             and closure.get("sourcePinsUnchanged") is True and closure.get("pid") == worker["pid"],
             "Independent actual retained-handle/Job/monitor/source closure required")
        pinned(worker["raw"])
        pinned(worker["end"])
        start = parsed(pinned(worker["start"], 16 * 1024))
        need(start["pid"] == worker["pid"], "Same exact START participant")
        if label == "A1":
            previous = parsed(pinned(self.closed[0]))
            need(worker["planSha256"] == previous["planSha256"]
                 and worker["targetStates"] == previous["targetStates"], "Repeat full plan and state identity")
        result = dict(schema="cat-raw-float-parent-closed/1", captureLabel=label,
            sourceRef=self.source_ref, planSha256=worker["planSha256"], targetStates=worker["targetStates"],
            worker=worker_pin, supervision=supervision_pin, processAndJobClosed=True,
            closure=closure, exportPhaseCommitted=False, qualityCredit=False, full45minuteQualified=False)
        publish(destination, result)
        proof = pin(destination)
        self.closed.append(proof)
        return proof


class GpuStopLatch:
    """Existing GPU watcher calls this decision seam; no polling/kill API here."""
    def __init__(self):
        self.pending_at, self.cancelled = None, False
        self.last_now = None
    def observe(self, now, *, valid, free_mib, acknowledged, stop, cancel_owned):
        need(type(now) in (int, float) and math.isfinite(now) and now >= 0
             and (self.last_now is None or now >= self.last_now), "Finite monotonic GPU guard time")
        self.last_now = now
        def cancel(reason):
            if not self.cancelled:
                self.cancelled = True
                cancel_owned(reason)
        if not valid or free_mib < 2048:
            if self.pending_at is None:
                self.pending_at = now
            try:
                delivered = stop()
            except BaseException:
                cancel("raw-gpu-stop-delivery-failed")
                raise
            if delivered is not True:
                cancel("raw-gpu-stop-delivery-failed")
        if self.pending_at is not None and not acknowledged and now - self.pending_at >= 2 and not self.cancelled:
            cancel("raw-gpu-no-ack")
