"""Cooperative worker unwind only; parent owns pressure policy and restart.

Call after the existing hard-Job START gate. Poll only at caller-certified safe
Python boundaries, never in a native callback or during writer replay. CLEANED_UP
acknowledges caller-proven owner cleanup, not process exit or returned OS memory.
"""
from contextlib import contextmanager
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import time

WORK = Path(__file__).resolve().parents[2]/"_work"
MAX_JSON = 16384
SESSION = re.compile(r"[0-9a-f]{32}")


class PressureGateError(RuntimeError):
    pass


class CooperativeMemoryYield(Exception):
    """A validated parent request; caller must unwind, not wait or suspend."""
    def __init__(self, request, boundary):
        self.request, self.boundary = dict(request), boundary
        super().__init__("Cooperative memory yield at "+boundary)


def need(condition, message):
    if not condition:
        raise PressureGateError(message)


def _object(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "Duplicate pressure protocol JSON key")
        result[key] = value
    return result


def _constant(value):
    raise PressureGateError("Nonfinite pressure protocol JSON constant")


def _identity(value):
    need(stat.S_ISREG(value.st_mode) and not getattr(value, "st_file_attributes", 0) & 0x400,
         "Pressure protocol requires a regular non-reparse file")
    return value.st_dev, value.st_ino


def _read(path):
    before = path.lstat()
    expected = _identity(before)
    need(before.st_size <= MAX_JSON, "Pressure protocol file exceeds16KiB")
    with path.open("rb") as stream:
        need(_identity(os.fstat(stream.fileno())) == expected, "Pressure protocol file identity changed")
        raw = stream.read(MAX_JSON+1)
        need(_identity(os.fstat(stream.fileno())) == expected, "Pressure protocol file identity changed")
    need(len(raw) <= MAX_JSON and len(raw) == before.st_size
         and _identity(path.lstat()) == expected, "Pressure protocol file changed during read")
    try:
        value = json.loads(raw, object_pairs_hook=_object, parse_constant=_constant)
    except (ValueError, UnicodeError) as error:
        raise PressureGateError("Invalid pressure protocol JSON") from error
    need(type(value) is dict, "Pressure protocol object required")
    return value, hashlib.sha256(raw).hexdigest()


class PressureGate:
    """One fresh worker session, one latched yield, one immutable cleanup ack."""
    @classmethod
    def from_start(cls, token, *, allowed_root=WORK, now=None, pid=None, parent_pid=None):
        token, allowed = Path(token).absolute(), Path(allowed_root).resolve()
        need(token.is_relative_to(allowed) and token.parent != allowed,
             "Pressure START must belong to an owned run below work root")
        for path in (token.parent, *token.parent.parents):
            if path == allowed:
                break
            value = path.lstat()
            need(stat.S_ISDIR(value.st_mode) and not getattr(value,"st_file_attributes",0) & 0x400
                 and not path.is_symlink(), "Pressure run path must not contain a reparse point")
        need(token.resolve() == token, "Pressure START path must be canonical")
        value, signature = _read(token)
        current_pid, current_parent = os.getpid() if pid is None else pid, os.getppid() if parent_pid is None else parent_pid
        need(value.get("schema") == "cat-fast-pilot-start/1" and type(value.get("pid")) is int
             and value["pid"] == current_pid and type(value.get("supervisorPid")) is int
             and value["supervisorPid"] == current_parent, "Pressure START process identity mismatch")
        try:
            issued = datetime.fromisoformat(value["issuedUtc"])
            need(issued.tzinfo is not None, "Pressure START requires timezone")
            age = (time.time() if now is None else now)-issued.timestamp()
        except (KeyError, TypeError, ValueError) as error:
            raise PressureGateError("Invalid pressure START time") from error
        need(0 <= age <= 600, "Pressure START is not fresh")
        adaptive = value.get("adaptiveMemory")
        need(type(adaptive) is dict and set(adaptive) == {"schema","session"}
             and adaptive.get("schema") == "cat-adaptive-start/1"
             and type(adaptive.get("session")) is str and SESSION.fullmatch(adaptive["session"]),
             "Explicit adaptive START session required")
        self = cls()
        self.token, self.runroot, self.signature = token, token.parent, signature
        self.root_identity = self._directory_identity()
        self.session, self.pid = adaptive["session"], current_pid
        self.request = self.boundary = None
        self._cleanup_depth, self._acknowledged = 0, False
        return self

    def _directory_identity(self):
        value = self.runroot.lstat()
        need(stat.S_ISDIR(value.st_mode) and not getattr(value,"st_file_attributes",0) & 0x400
             and not self.runroot.is_symlink() and self.runroot.resolve() == self.runroot,
             "Pressure run directory identity changed")
        return value.st_dev, value.st_ino

    def _bookend(self):
        need(self._directory_identity() == self.root_identity, "Pressure run directory replaced")
        need(_read(self.token)[1] == self.signature, "Pressure START changed")

    def poll(self, boundary):
        need(type(boundary) is str and 0 < len(boundary) <= 120 and boundary.isprintable(),
             "Bounded printable safe-boundary name required")
        if self._cleanup_depth:
            return
        need(not self._acknowledged, "Cleaned worker cannot resume polling")
        self._bookend()
        if self.request is None:
            path = self.runroot/"MEMORY_PRESSURE.json"
            try:
                value, unused = _read(path)
            except FileNotFoundError:
                return
            need(set(value) == {"schema","session","sequence","reason"}
                 and value.get("schema") == "cat-memory-pressure-request/1"
                 and value.get("session") == self.session and type(value.get("sequence")) is int
                 and 1 <= value["sequence"] <= 2**53-1 and type(value.get("reason")) is str
                 and 0 < len(value["reason"]) <= 512 and value["reason"].isprintable(),
                 "Invalid or foreign pressure request")
            self.request, self.boundary = value, boundary
        raise CooperativeMemoryYield(self.request, self.boundary)

    @contextmanager
    def cleanup(self):
        """Disable only cooperative polling while existing cleanup guards run."""
        self._cleanup_depth += 1
        try:
            yield
        finally:
            self._cleanup_depth -= 1

    def acknowledge_cleanup(self, cleanup_report, checkpoint=None):
        need(self.request is not None and not self._cleanup_depth and not self._acknowledged,
             "Cleanup acknowledgment requires a latched request and finished unwind")
        need(type(cleanup_report) is dict and cleanup_report.get("complete") is True
             and type(cleanup_report.get("remaining_owned_resources")) is int
             and cleanup_report["remaining_owned_resources"] == 0 and cleanup_report.get("errors") == [],
             "Verified zero-owner cleanup report required")
        need(checkpoint is None or type(checkpoint) is dict, "Optional provisional checkpoint must be an object")
        encoded = json.dumps(dict(cleanup_report=cleanup_report,checkpoint=checkpoint),
                             allow_nan=False, separators=(",",":")).encode()
        need(len(encoded) <= 4096, "Cleanup proof exceeds4KiB")
        self._bookend()
        value = dict(schema="cat-memory-quiesced/1", status="CLEANED_UP", session=self.session,
            sequence=self.request["sequence"], pid=self.pid, boundary=self.boundary,
            cleanup_report=cleanup_report, checkpoint=checkpoint, proof_sha256=hashlib.sha256(encoded).hexdigest(),
            parent_must_verify_exit=True)
        raw = json.dumps(value, allow_nan=False, separators=(",",":")).encode()
        target, temporary = self.runroot/"MEMORY_QUIESCED.json", self.runroot/".MEMORY_QUIESCED.tmp"
        need(not target.exists(), "Retain existing cleanup acknowledgment")
        temporary_identity = None
        try:
            with temporary.open("xb") as stream:
                temporary_identity = _identity(os.fstat(stream.fileno()))
                stream.write(raw); stream.flush(); os.fsync(stream.fileno())
            self._bookend()
            if os.name == "nt":
                os.rename(temporary, target)  # Windows atomic rename refuses an existing target.
            else:
                os.link(temporary, target)  # Equivalent no-overwrite publication for pure tests.
            self._bookend()
            self._acknowledged = True
        finally:
            if temporary_identity is not None and temporary.exists():
                need(_identity(temporary.lstat()) == temporary_identity, "Cleanup temporary identity changed")
                temporary.unlink()
        return value
