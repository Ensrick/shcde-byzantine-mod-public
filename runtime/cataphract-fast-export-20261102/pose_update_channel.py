"""Bounded exact pose deltas; no Blender archive, renderer or source mutation.

A native adapter supplies a COMPLETE named numeric-field inventory. Topology
fields and immutable shader/image/case roots seal one action segment. Derived
fields (notably corner normals) travel as exact expectations, never fabricated
normal setters. A receiver writes only through an explicitly owned target and
verifies every field, including unchanged fields, before acknowledging a pose.

Target boundary: guard() must establish exclusive derived-ID ownership and
immutable roots and return True; read(name) returns exact immutable bytes;
write(name, bytes) changes only that declared mutable field; flush(names)
updates its native derived caches. This module does not certify that adapter.
"""
from dataclasses import dataclass
import hashlib
import json
import struct
import time
from types import MappingProxyType

MAX_FRAME_BYTES = 128 * 2**20
MAX_DELTA_BYTES = 64 * 2**20
MAX_TRANSACTION_BYTES = 128 * 2**20
MAX_FIELD_BYTES = 32 * 2**20
MAX_FIELDS = 16384
MAX_HEADER_BYTES = 2 * 2**20
VALIDATION_SCRATCH_BYTES = 2**20
MAGIC = b"CPD1"
PREFIX = struct.Struct("<4sI")
DTYPES = {"<f4": 4, "<f8": 8, "<i4": 4, "<u4": 4, "|b1": 1, "|u1": 1}
ROLES = ("mutable", "derived", "topology")


class RebuildRequired(RuntimeError):
    """The next pose requires an explicit new schema/segment, never truncation."""


class ApplyFailed(RuntimeError):
    """Candidate refused; previous fields were restored and verified exactly."""


class RollbackFailed(RuntimeError):
    """Target state is unqualified; the poisoned receiver cannot continue."""


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf8")


def digest(value):
    return sha(canonical(value))


def valid_digest(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


@dataclass(frozen=True)
class FieldSpec:
    name: str
    dtype: str
    shape: tuple
    role: str
    domain: str
    native_type: str

    def __post_init__(self):
        need(type(self.name) is str and 0 < len(self.name) <= 256, "Bounded unique native field name required")
        need(self.dtype in DTYPES and self.role in ROLES, "Explicit native dtype/field role required")
        need(self.domain in ("POINT", "EDGE", "FACE", "CORNER", "OBJECT", "SCENE")
             and type(self.native_type) is str and 0 < len(self.native_type) <= 64
             and all(c.isascii() and (c.isalnum() or c in "_-." ) for c in self.native_type),
             "Explicit native domain and attribute/property type required")
        need(type(self.shape) is tuple and 1 <= len(self.shape) <= 2
             and all(type(n) is int and n >= 0 for n in self.shape), "Exact one/two-dimensional field layout required")
        need(self.bytes <= MAX_FIELD_BYTES, "One numeric field exceeds its byte bound")

    @property
    def bytes(self):
        count = 1
        for n in self.shape:
            count *= n
        return count * DTYPES[self.dtype]

    def record(self):
        return [self.name, self.dtype, list(self.shape), self.role, self.domain, self.native_type]


def check_bytes(spec, data):
    need(type(data) is bytes and len(data) == spec.bytes, "Immutable exact-layout numeric bytes required: " + spec.name)
    # Import only on actual numeric operation; cold import is asset/NumPy free.
    if data and (spec.dtype.startswith("<f") or spec.dtype == "|b1"):
        import numpy as np
        values = np.frombuffer(data, dtype=spec.dtype)
        step = max(1, VALIDATION_SCRATCH_BYTES // values.dtype.itemsize)
        for offset in range(0, len(values), step):
            chunk = values[offset:offset+step]
            need(bool(np.isfinite(chunk).all()), "Nonfinite numeric field: " + spec.name)
            if spec.dtype == "|b1":
                raw = np.frombuffer(data, dtype="u1", count=len(chunk), offset=offset)
                need(not bool((raw > 1).any()), "Noncanonical boolean bytes: " + spec.name)
    return sha(data)


def inventory(specs):
    need(type(specs) is tuple and 0 < len(specs) <= MAX_FIELDS
         and all(type(s) is FieldSpec for s in specs), "Bounded typed complete field inventory required")
    need(tuple(sorted(s.name for s in specs)) == tuple(s.name for s in specs)
         and len({s.name for s in specs}) == len(specs), "Field inventory must be uniquely sorted")
    need(sum(s.bytes for s in specs) <= MAX_FRAME_BYTES, "Complete pose exceeds numeric byte bound")
    return {s.name: s for s in specs}


def state_digest(schema, seals):
    return digest([schema, sorted(seals.items())])


class ReadReceipt:
    """Immutable one-use evidence issued only by the current read observation."""
    __slots__ = ("_spec", "_data", "_seal")

    def __new__(cls, *args, **kwargs):
        raise ValueError("Only a current observation may issue a validated read receipt")

    def __setattr__(self, name, value):
        raise AttributeError("Validated read receipts are immutable")

    def __delattr__(self, name):
        raise AttributeError("Validated read receipts are immutable")

    @property
    def spec(self): return self._spec

    @property
    def data(self): return self._data

    @property
    def seal(self): return self._seal


def _spec_key(spec):
    return (spec.name, spec.dtype, spec.shape, spec.role, spec.domain, spec.native_type)


class ReadObservation:
    """At most one freshly validated field; no receipt/hash survives its scope.

    The consumer owns this scope. A prior receipt cannot prove a new native
    read: only an object issued and consumed once by this exact scope admits.
    Immutable issued values are retained separately to detect forged/tampered
    wrappers without hashing the same bytes a second time.
    """
    __slots__ = ("_open", "_pending")

    def __init__(self):
        self._open, self._pending = True, {}

    def __enter__(self):
        need(self._open, "Read observation is closed")
        return self

    def __exit__(self, *args):
        self._pending.clear()
        self._open = False

    def validated(self, spec, data):
        need(self._open and not self._pending and type(spec) is FieldSpec,
            "One current typed native field must be consumed before reading another")
        seal = check_bytes(spec, data)
        receipt = object.__new__(ReadReceipt)
        for name, value in (("_spec", spec), ("_data", data), ("_seal", seal)):
            object.__setattr__(receipt, name, value)
        self._pending[receipt] = (_spec_key(spec), data, seal)
        return receipt

    def consume(self, receipt, spec):
        need(self._open and type(receipt) is ReadReceipt and type(spec) is FieldSpec,
            "Current exact validated native read receipt required")
        issued = self._pending.pop(receipt, None)
        need(issued is not None and type(getattr(receipt, "spec", None)) is FieldSpec
            and _spec_key(spec) == issued[0] == _spec_key(receipt.spec)
            and getattr(receipt, "data", None) is issued[1] and getattr(receipt, "seal", None) == issued[2],
            "Stale, consumed, forged or wrong-spec native read receipt")
        return issued[1], issued[2]


class ValidatedFieldReader:
    """Explicit adapter opt-in; implementation must freshly read each field."""
    def read_validated(self, name, observation):
        raise NotImplementedError


def _read_field(target, spec, observation):
    if isinstance(target, ValidatedFieldReader):
        return observation.consume(target.read_validated(spec.name, observation), spec)
    data = target.read(spec.name)
    return data, check_bytes(spec, data)  # Generic/untrusted raw targets retain complete validation.


def _frame_state(specs, by_name, copied, roots, seals):
    schema = digest([roots, [s.record() for s in specs],
        [(s.name, seals[s.name]) for s in specs if s.role == "topology"]])
    return dict(specs=specs, by_name=MappingProxyType(by_name), values=MappingProxyType(copied),
        seals=MappingProxyType(seals), roots=roots, schema=schema, digest=state_digest(schema, seals))


@dataclass(frozen=True, init=False)
class PoseFrame:
    """One immutable complete evaluated pose; caller releases it after prepare()."""
    specs: tuple
    by_name: object
    values: object
    seals: object
    roots: str
    schema: str
    digest: str

    def __init__(self, specs, values, roots):
        by_name = inventory(specs)
        need(valid_digest(roots), "Exact immutable shader/image/case root digest required")
        need(type(values) is dict and set(values) == set(by_name), "Complete evaluated field coverage required")
        copied = dict(values)  # bytes are shared immutably, never recopied.
        seals = {s.name: check_bytes(s, copied[s.name]) for s in specs}
        for name, value in _frame_state(specs, by_name, copied, roots, seals).items():
            object.__setattr__(self, name, value)

    @classmethod
    def from_reader(cls, specs, reader, roots):
        """Validate fresh reader bytes once; never accept caller-supplied seals."""
        need(cls is PoseFrame, "Exact immutable pose frame required")
        by_name = inventory(specs)
        need(valid_digest(roots), "Exact immutable shader/image/case root digest required")
        values, seals = {}, {}
        with ReadObservation() as observation:
            for spec in specs:
                values[spec.name], seals[spec.name] = _read_field(reader, spec, observation)
        result = object.__new__(cls)
        for name, value in _frame_state(specs, by_name, values, roots, seals).items():
            object.__setattr__(result, name, value)
        return result


@dataclass(frozen=True)
class PoseDelta:
    sequence: int
    pose: str
    schema: str
    before: str
    after: str
    changes: tuple  # (field name, immutable bytes), sorted and unique.

    def __post_init__(self):
        need(type(self.sequence) is int and 0 < self.sequence < 2**32, "Finite positive pose sequence required")
        need(type(self.pose) is str and 0 < len(self.pose) <= 128, "Bounded explicit action/phase identity required")
        need(all(valid_digest(x) for x in (self.schema, self.before, self.after)), "Exact pose state digests required")
        need(type(self.changes) is tuple and len(self.changes) <= MAX_FIELDS, "Bounded immutable field changes required")
        need(all(type(row) is tuple and len(row) == 2 and type(row[0]) is str
                 and 0 < len(row[0]) <= 256 and type(row[1]) is bytes
                 and len(row[1]) <= MAX_FIELD_BYTES for row in self.changes), "Typed immutable field blocks required")
        names = tuple(name for name, _ in self.changes)
        need(names == tuple(sorted(set(names))), "Changed fields must be uniquely sorted")
        need(self.bytes <= MAX_DELTA_BYTES, "Pose delta exceeds its byte bound")

    @property
    def bytes(self):
        return sum(len(data) for _, data in self.changes)


class PoseSender:
    """Keeps hashes only; at most one unacknowledged numeric delta is retained."""
    def __init__(self, first):
        need(type(first) is PoseFrame, "Qualified initial evaluated frame required")
        self.specs, self.schema = first.specs, first.schema
        self.seals, self.current, self.sequence = dict(first.seals), first.digest, 0
        self.pending = None

    def prepare(self, frame, pose):
        need(self.pending is None, "Acknowledge or abort the pending pose before preparing another")
        need(type(frame) is PoseFrame, "Complete evaluated source frame required")
        if frame.specs != self.specs or frame.schema != self.schema:
            raise RebuildRequired("Topology, field schema or immutable roots changed; create a new explicit segment")
        changes = tuple((s.name, frame.values[s.name]) for s in self.specs if frame.seals[s.name] != self.seals[s.name])
        delta = PoseDelta(self.sequence+1, pose, self.schema, self.current, frame.digest, changes)
        self.pending = (delta, dict(frame.seals))
        return delta

    def acknowledge(self, sequence, observed_digest):
        need(self.pending is not None, "No pending pose to acknowledge")
        delta, seals = self.pending
        need(type(sequence) is int and sequence == delta.sequence and observed_digest == delta.after,
             "Receiver acknowledgement differs from the exact pending pose")
        self.sequence, self.current, self.seals = sequence, observed_digest, seals
        self.pending = None

    def abort(self):
        self.pending = None  # Never advances hashes/sequence after a failed send/apply.


def _read_exact(stream, count):
    result = bytearray()
    while len(result) < count:
        part = stream.read(min(count-len(result),2**20))
        need(type(part) is bytes and 0 < len(part) <= count-len(result), "Truncated or invalid pose stream")
        result.extend(part)
    return bytes(result)


def _write_exact(stream, data):
    view = memoryview(data)
    while view:
        count = stream.write(view)
        need(type(count) is int and 0 < count <= len(view), "Pose stream did not accept bounded bytes")
        view = view[count:]


def write_delta(stream, delta):
    need(type(delta) is PoseDelta, "Typed pose delta required")
    header = canonical(dict(sequence=delta.sequence, pose=delta.pose, schema=delta.schema,
        before=delta.before, after=delta.after,
        fields=[[name, len(data), sha(data)] for name, data in delta.changes]))
    need(len(header) <= MAX_HEADER_BYTES, "Pose metadata exceeds its byte bound")
    _write_exact(stream, PREFIX.pack(MAGIC, len(header)))
    _write_exact(stream, header)
    for _, data in delta.changes:
        _write_exact(stream, data)


def read_delta(stream):
    magic, count = PREFIX.unpack(_read_exact(stream, PREFIX.size))
    need(magic == MAGIC and 0 < count <= MAX_HEADER_BYTES, "Wrong or oversized pose header")
    raw = _read_exact(stream, count)
    header = json.loads(raw)
    need(canonical(header) == raw and type(header) is dict
         and set(header) == {"sequence", "pose", "schema", "before", "after", "fields"}, "Exact canonical pose header required")
    rows = header["fields"]
    need(type(rows) is list and len(rows) <= MAX_FIELDS, "Bounded field table required")
    need(all(type(row) is list and len(row) == 3 and type(row[0]) is str
             and 0 < len(row[0]) <= 256 and type(row[1]) is int and 0 <= row[1] <= MAX_FIELD_BYTES
             and valid_digest(row[2]) for row in rows), "Invalid bounded field block declaration")
    need(sum(row[1] for row in rows) <= MAX_DELTA_BYTES, "Declared pose payload exceeds its byte bound")
    need([row[0] for row in rows] == sorted({row[0] for row in rows}), "Repeated or unsorted wire field")
    changes = []
    for name, size, expected in rows:
        data = _read_exact(stream, size) if size else b""
        need(sha(data) == expected, "Corrupt pose field payload: " + name)
        changes.append((name, data))
    return PoseDelta(header["sequence"], header["pose"], header["schema"], header["before"], header["after"], tuple(changes))


class PoseReceiver:
    """Exact, rollback-checked application to an explicit owned native boundary."""
    def __init__(self, first, target, *, transaction_bytes=MAX_TRANSACTION_BYTES):
        need(type(first) is PoseFrame and type(transaction_bytes) is int
             and 0 < transaction_bytes <= MAX_TRANSACTION_BYTES, "Qualified bounded receiver required")
        self.specs, self.schema = first.specs, first.schema
        self.by_name = inventory(self.specs)
        self.seals, self.current, self.sequence = dict(first.seals), first.digest, 0
        self.target, self.limit, self.poisoned = target, transaction_bytes, False
        self.timings = []
        self._guard()
        need(self._observe() == self.seals, "Initial owned target differs from the source frame")

    def _guard(self):
        need(self.target.guard() is True, "Owned target/root guard did not establish exact ownership")

    def _observe(self):
        with ReadObservation() as observation:
            observed = {s.name: _read_field(self.target, s, observation)[1] for s in self.specs}
        self._guard()  # A native read may itself invalidate ownership/root proof.
        return observed

    def apply(self, delta):
        need(not self.poisoned and type(delta) is PoseDelta, "Closed/poisoned receiver or wrong message")
        need(len(self.timings) < 2048, "Action pose history exceeds its bounded segment")
        if delta.schema != self.schema:
            raise RebuildRequired("Receiver schema/immutable roots differ; rebuild before applying")
        need(delta.sequence == self.sequence+1 and delta.before == self.current, "Stale, replayed or out-of-order pose")
        expected = dict(self.seals)
        for name, data in delta.changes:
            need(name in self.by_name, "Unknown pose field: " + name)
            spec = self.by_name[name]
            if spec.role == "topology":
                raise RebuildRequired("A topology field cannot change inside an existing segment")
            expected[name] = check_bytes(spec, data)
        need(state_digest(self.schema, expected) == delta.after, "Declared resulting pose digest differs")
        mutable = tuple((name, data) for name, data in delta.changes if self.by_name[name].role == "mutable")
        # Pending delta + old writable blocks + one native read/verification field.
        peak = (delta.bytes + sum(len(data) for _, data in mutable)
            + max((s.bytes for s in self.specs), default=0) + VALIDATION_SCRATCH_BYTES)
        need(peak <= self.limit, "Pose transaction exceeds its admitted numeric buffer bound")
        began = time.monotonic()
        self._guard()
        need(self._observe() == self.seals, "Owned target changed outside the pose channel")
        with ReadObservation() as observation:
            old_fields = tuple((name, *_read_field(self.target, self.by_name[name], observation)) for name, _ in mutable)
        need(all(seal == self.seals[name] for name, data, seal in old_fields),
             "Target changed while collecting rollback fields")
        old = tuple((name, data) for name, data, seal in old_fields)
        del old_fields
        names = tuple(name for name, _ in delta.changes)
        try:
            for name, data in mutable:
                self._guard()
                self.target.write(name, data)
            self._guard()
            self.target.flush(names)
            self._guard()
            observed = self._observe()
            if observed != expected:
                changed = [name for name in expected if observed[name] != expected[name]]
                raise ValueError("Exact native pose readback differs: " + repr(changed[:8]))
        except BaseException as primary:
            try:
                self._guard()  # Never restore fields after losing exclusive ownership.
                for name, data in old:
                    self._guard()
                    self.target.write(name, data)
                self._guard()
                self.target.flush(names)
                self._guard()
                need(self._observe() == self.seals, "Rollback did not restore every exact native field")
            except BaseException as cleanup:
                self.poisoned = True
                raise RollbackFailed("Pose application failed and rollback is unqualified") from BaseExceptionGroup(
                    "Application and rollback failures", [primary, cleanup])
            raise ApplyFailed("Pose refused; all prior native fields restored exactly") from primary
        self.seals, self.current, self.sequence = expected, delta.after, delta.sequence
        self.timings.append(dict(sequence=self.sequence, pose=delta.pose, changed_fields=len(delta.changes),
            transported_bytes=delta.bytes, numeric_peak_bound=peak, seconds=time.monotonic()-began))
        return dict(sequence=self.sequence, observed_digest=self.current, complete=True)
