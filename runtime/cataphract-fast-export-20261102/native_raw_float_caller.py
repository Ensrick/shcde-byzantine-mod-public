"""PRIVATE default-off phase-factory proposal, NOT an executable worker.

Bind only through a separately reviewed action_export raw-diagnostic option.
The current active HOLD refuses before snapshot/render. This class never closes
the existing owner's resources, fabricates an export receipt or grants credit.
"""
import hashlib
import json
import os
from pathlib import Path
import stat
import threading


GIB = 2**30


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def pinned(record, *, maximum=256 * 1024):
    need(type(record) is dict and set(record) == {"path", "bytes", "sha256"}
         and type(record["bytes"]) is int and 0 < record["bytes"] <= maximum
         and type(record["sha256"]) is str and len(record["sha256"]) == 64,
         "Complete materialized pin required; draft authority cannot execute")
    path = Path(record["path"])
    need(path.is_absolute() and path.resolve() == path and not path.is_symlink()
         and path.is_file() and path.stat().st_size == record["bytes"], "Pinned regular path changed")
    before = path.lstat()
    def identity(value):
        need(stat.S_ISREG(value.st_mode) and not getattr(value, "st_file_attributes", 0) & 0x400,
             "Regular non-reparse pin required")
        return value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns
    expected = identity(before)
    with path.open("rb") as stream:
        need(identity(os.fstat(stream.fileno())) == expected, "Pinned open-file identity changed")
        raw = stream.read(maximum + 1)
        need(identity(os.fstat(stream.fileno())) == expected, "Pinned handle changed during read")
    need(identity(path.lstat()) == expected and len(raw) == record["bytes"]
         and hashlib.sha256(raw).hexdigest() == record["sha256"],
         "Pinned bytes changed")
    return raw


def authorize(resource_safety, spec):
    # This is the original fail-closed authority path, not a private override.
    hold = resource_safety.require_released_hold()
    authority = spec["authority"]
    fixed = dict(schema="cat-raw-float-stage/1", action="lance_walk", phase=0,
        maximumCaptures=2, capturesPerWorker=1, maximumRetries=0, filmsPerCapture=24,
        colourJobsPerCapture=592, tapRowsPerCapture=16, qualityCredit=False, bankCredit=False)
    need(type(authority) is dict and hold.get("rawFloatWitness") == authority
         and set(authority) == set(fixed) | {"caller", "witness", "nativeContract", "worker"}
         and all(type(authority.get(key)) is type(value) and authority[key] == value
                 for key, value in fixed.items()),
         "Exact separately reviewed raw-float scope required")
    need(spec["captureLabel"] in ("A0", "A1") and type(spec["sourceRef"]) is str
         and len(spec["sourceRef"]) == 40 and all(c in "0123456789abcdef" for c in spec["sourceRef"])
         and spec["sourceRef"] == hold.get("authoritySource")
         == hold.get("runtimeSourceRef") == hold.get("actorSourceRef"), "Exact capture/source identity")
    need(spec["captureLabel"] == "A0" or type(spec["expectedPlanSha256"]) is str
         and len(spec["expectedPlanSha256"]) == 64, "A1 requires closed A0 plan identity")
    pinned(authority["caller"])
    need(Path(authority["caller"]["path"]).resolve() == Path(__file__).resolve(), "Exact caller source")
    worker = authority["worker"]
    pinned(worker)
    envelope = resource_safety.load_work_envelope(hold)
    envelope.validate_pilot("runtime/cataphract-fast-export-20261102/action_export.py",
        worker["sha256"], budget=6 * GIB, resident=4 * GIB, timeout=300,
        blender_threads=2, cycles_allocation_log=True, worker_runtime="blender")
    pinned(authority["witness"])
    pinned(authority["nativeContract"], maximum=128 * 1024)
    return hashlib.sha256(Path(resource_safety.HOLD_PATH).read_bytes()).hexdigest()


class RawCaptureRecorded(Exception):
    """Expected diagnostic stop. NEVER a completed PhaseExporter transaction.

    The unchanged ActionExporter must first finish all finally cleanup. A future
    explicit main/controller branch may certify RAW_CLOSED only from END, source,
    metadata, process and Job closure. Catching this signal alone proves nothing.
    """
    def __init__(self, record):
        self.record = dict(record)
        super().__init__("RAW_CAPTURE_RECORDED_CLEANUP_AND_PARENT_CLOSURE_PENDING")


class RawFloatPhase:
    """Matches the existing phase_factory boundary; no normal receipt returned.

    `after_snapshot` and `check` are the existing ActionExporter-owned callbacks.
    The parent controller, not this class, serializes at most A0/A1 fresh workers.
    """
    def __init__(self, capture, writers, shadow_client, spool_directory, *,
                 after_snapshot, check, encoder, spec, resource_safety,
                 witness_module, np, encode_function, quantize_function,
                 decode_function, pipeline_type, render_state):
        self._owner, self._used = threading.get_ident(), False
        self.capture, self.writers = capture, writers
        self.after_snapshot, self.check = after_snapshot, check
        self.spec, self.safety, self.witness_module = spec, resource_safety, witness_module
        self.encoder, self.np = encoder, np
        self.encode_function, self.quantize_function = encode_function, quantize_function
        self.decode_function, self.pipeline_type = decode_function, pipeline_type
        self.render_state = render_state
        self.attempt = Path(spool_directory).resolve().parent
        self._hold_sha = authorize(resource_safety, spec)
        authority = spec["authority"]
        need(Path(witness_module.__file__).resolve() == Path(authority["witness"]["path"]).resolve(),
             "Actual frozen qualified witness module required")
        worker = Path(authority["worker"]["path"]).resolve()
        for callback in (after_snapshot, check):
            code = getattr(callback, "__code__", getattr(getattr(callback, "__func__", None), "__code__", None))
            need(code is not None and Path(code.co_filename).resolve() == worker,
                 "Existing ActionExporter source-owned callbacks required")
        self.contract = witness_module.load_contract(authority["nativeContract"]["path"])
        witness_module.verify_sources(self.contract)  # Draft/old active-HOLD pins must refuse.
        state_pin = next(pin for pin in self.contract["source_pins"]
                         if Path(pin["path"]).name == "raw_depth_probe.py")
        need(Path(render_state.__code__.co_filename).resolve() == Path(state_pin["path"]).resolve(),
             "Reuse existing read-only render_state proof")
        need(self.attempt.is_dir() and not self.attempt.is_symlink()
             and len(writers) == 80 and all(writer.count == 0 for writer in writers.values()),
             "Fresh zero-prefix original owner required")

    def _check(self):
        need(threading.get_ident() == self._owner, "Existing worker main thread required")
        need(authorize(self.safety, self.spec) == self._hold_sha, "Authority changed during witness")
        self.check()  # Original STOP/source/cooperative pressure gate; never suppress a yield.

    def export_phase(self, phase, source_frame):
        need(not self._used and type(phase) is int and phase == 0
             and type(source_frame) is int and source_frame == 0, "One phase0 capture per worker")
        self._used = True
        self._check()
        before = self.capture.verify()
        authority=getattr(self.safety,"authority",None)
        if authority is not None:authority.consume("capture")
        self.capture.snapshot(source_frame)  # Same original PhaseExporter ordering.
        self.after_snapshot()  # Opens the existing sole ActionPoolReadback owner.
        cap = self.capture.readback_capture
        need(cap is not self.capture and cap.render_backend is not None
             and cap.render_backend.entered is True and cap.render_backend.closed is False,
             "Existing live action-readback scope required")
        self._check()
        module, state_rows = self.witness_module, []
        base = module.CaptureBoundary(cap, self.contract)
        caller = self
        class StateBoundary:
            synthetic = base.synthetic
            encoder = base.encoder
            def stream(self, consume, raw, preflight):
                def observe(index, plan, boxes, fields):
                    if index in (2, 10):
                        need(len(state_rows) < 2, "At most two target film state proofs")
                        state_rows.append(dict(planIndex=index, proof=caller.render_state(cap, plan, caller.np)))
                        module.bounded_json(state_rows, 64 * 1024)
                        expected=caller.spec.get('expectedTargetStates')
                        if expected is not None:
                            need(type(expected) is list and len(expected)==2
                                 and state_rows[-1]==expected[len(state_rows)-1],
                                 'A1 target film settings/matrices differ from closed A0')
                    raw(index, plan, boxes, fields)
                return base.stream(consume, observe, preflight)
        probe = module.RawFloatWitness(self.np, self.contract, label=self.spec["captureLabel"],
            encoder=self.encoder, encode_function=self.encode_function,
            quantize_function=self.quantize_function, decode_function=self.decode_function,
            expected_plan_hash=self.spec["expectedPlanSha256"])
        try:
            report = probe.run(StateBoundary(), self.pipeline_type)
            self._check()
            after = self.capture.verify()
            need(after.get("source") == before.get("source")
                 and after.get("original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged") is True
                 and after.get("maximum_snapshot_error_m") == 0 and len(state_rows) == 2,
                 "Original post-capture guard/state proofs required")
            report.update(target_film_state=state_rows, source_guard_before=before, source_guard_after=after,
                caller_resources_closed=False, parent_completion_proof_required=True,
                export_phase_committed=False, capture_label=self.spec["captureLabel"], hold_sha256=self._hold_sha)
            encoded = module.bounded_json(report, 1024 * 1024 - 2).encode("utf-8") + b"\r\n"
            output = self.attempt / ("RAW_FLOAT_" + self.spec["captureLabel"] + ".json")
            need(not output.exists() and output.resolve().parent == self.attempt, "Fresh owned numeric record")
            with output.open("xb") as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            raise RawCaptureRecorded(dict(path=str(output), bytes=len(encoded),
                                          sha256=hashlib.sha256(encoded).hexdigest()))
        except RawCaptureRecorded:
            raise
        except BaseException as error:
            # Existing utility releases finished callback traceback buffers; it
            # does not replace the original exception or original owner cleanup.
            self.pipeline_type._clear_worker_frames(error)
            raise
