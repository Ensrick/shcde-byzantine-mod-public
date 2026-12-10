"""Bounded pure-encoder jobs with FIFO writes on the context's calling thread.

Use a context manager. The encoder must be a finite, thread-safe pure callable
returning (packet, info); it receives only immutable owned float32 arrays.
Input-byte accounting excludes encoder scratch, encoded results, key references and Python
overhead. Queued jobs cancel; running encoder calls finish and join on cleanup.
No Python thread API can forcibly stop an arbitrary nonterminating callback.
FIFO preserves submission order; native-bank integration must provide canonical
slot order or a separate bounded phase assembler. This queue does not sort keys.
"""
from collections import deque
from concurrent.futures import CancelledError, Future, ThreadPoolExecutor
from dataclasses import dataclass
from operator import index
import threading
import traceback

import numpy as np

MIB = 2**20


@dataclass
class _Pending:
    key: object
    arrays: object
    origin: tuple
    input_bytes: int
    future: object = None


class PacketEncodePipeline:
    def __init__(self, *, encoder, sink, compression_level=6, max_pending=8,
                 max_owned_input_bytes=32*MIB, max_workers=2, observe_copied=None):
        if not callable(encoder) or not callable(sink):
            raise TypeError("An explicit encoder and sink are required")
        if observe_copied is not None and not callable(observe_copied):
            raise TypeError("The optional immutable input observer must be callable")
        for name, value, maximum in (("max_pending", max_pending, 8),
                ("max_owned_input_bytes", max_owned_input_bytes, 128*MIB),
                ("max_workers", max_workers, 2)):
            if type(value) is not int or not 0 < value <= maximum:
                raise ValueError(f"{name} must be an integer from 1 through {maximum}")
        if type(compression_level) is not int or compression_level not in (1, 3, 6):
            raise ValueError("compression_level must be a Python integer: 1, 3 or 6")
        self._encoder, self._sink = encoder, sink
        self._observe_copied = observe_copied
        self._level, self._max_pending = compression_level, max_pending
        self._budget, self._workers = max_owned_input_bytes, max_workers
        self._owner = threading.get_ident()
        self.thread_name_prefix = f"NativePacket-{id(self):x}"
        self._pending, self._executor = deque(), None
        self._entered = self._closed = self._in_sink = False
        self._owned = self._peak_owned = self._peak_pending = self._written = self._cancelled = 0
        self._errors = []

    @property
    def stats(self):
        return dict(pending=len(self._pending), owned_input_bytes=self._owned,
            peak_owned_input_bytes=self._peak_owned, peak_pending=self._peak_pending,
            written=self._written, cancelled=self._cancelled, closed=self._closed,
            failed=bool(self._errors))

    def _check(self, *, active=True):
        if threading.get_ident() != self._owner:
            raise RuntimeError("Pipeline operations and sink writes belong to the constructing thread")
        if self._in_sink:
            raise RuntimeError("The sink must not re-enter its packet pipeline")
        if active and (not self._entered or self._closed):
            raise RuntimeError("Use an active packet pipeline context")

    def __enter__(self):
        self._check(active=False)
        if self._entered or self._closed:
            raise RuntimeError("A packet pipeline context cannot be reused")
        self._entered = True
        return self

    @staticmethod
    def _input_size(rgba, depth, team):
        values = (rgba, depth, team)
        if any(type(a) is not np.ndarray or a.dtype != np.float32 for a in values):
            raise TypeError("Pipeline inputs must be NumPy float32 arrays")
        if (rgba.ndim != 3 or rgba.shape[2] != 4 or not all(rgba.shape[:2])
                or depth.shape != rgba.shape[:2] or team.shape != depth.shape):
            raise ValueError("RGBA/depth/team input shapes do not agree")
        return sum(a.nbytes for a in values)

    @staticmethod
    def _copy_inputs(values):
        copies, storage = [], None
        try:
            for value in values:
                storage = value.tobytes(order="C")
                copies.append(np.frombuffer(storage, dtype=value.dtype).reshape(value.shape))
            return tuple(copies)
        finally:
            copies.clear()
            storage = None

    def submit(self, order_key, rgba, depth, team, origin=(0, 0)):
        """Admit/copy one packet; backpressure may write older packets first."""
        self._check()
        hash(order_key)  # Opaque immutable/hashable tag; order is FIFO submission.
        if len(origin) != 2 or any(isinstance(v, (bool, np.bool_)) for v in origin):
            raise ValueError("Two integer origin coordinates are required")
        origin = tuple(index(v) for v in origin)
        size = self._input_size(rgba, depth, team)
        if size > self._budget:
            raise ValueError("One packet exceeds the owned input-byte budget")
        while len(self._pending) >= self._max_pending or self._owned+size > self._budget:
            self._drain_one()
        self._owned += size
        self._peak_owned = max(self._peak_owned, self._owned)
        arrays, job, appended = None, None, False
        try:
            arrays = self._copy_inputs((rgba, depth, team))
            if self._observe_copied is not None:
                self._observe_copied(order_key, arrays)
            if self._executor is None:
                self._executor = ThreadPoolExecutor(max_workers=self._workers, thread_name_prefix=self.thread_name_prefix)
            job = _Pending(order_key, arrays, origin, size, Future())
            self._pending.append(job)
            appended = True
            self._peak_pending = max(self._peak_pending, len(self._pending))
            # Own completion before submit: thread creation can fail after enqueue.
            self._executor.submit(self._encode_job, job)
        except BaseException as error:
            arrays = None
            if not appended:
                if job is not None:
                    job.arrays = None
                self._owned -= size
            self._fail(error)

    def _encode_job(self, job):
        if not job.future.set_running_or_notify_cancel():
            return
        try:
            result = self._encoder(*job.arrays, job.origin, compression_level=self._level)
        except BaseException as error:
            job.future.set_exception(error)
        else:
            job.future.set_result(result)

    def _release(self, job):
        self._owned -= job.input_bytes
        job.input_bytes, job.arrays, job.future = 0, None, None

    def _drain_one(self):
        job = self._pending[0]
        error = packet = info = None
        try:
            packet, info = job.future.result()
            if not isinstance(packet, bytes) or not isinstance(info, dict):
                raise TypeError("Encoder must return immutable packet bytes and an info dictionary")
            self._in_sink = True
            try:
                self._sink(job.key, packet, info)
            finally:
                self._in_sink = False
            self._written += 1
        except BaseException as failure:
            error = failure
        finally:
            packet = info = None  # Invalid outputs can otherwise retain input arrays in this traceback.
            self._pending.popleft()
            self._release(job)
        if error is not None:
            self._fail(error)

    @staticmethod
    def _raise(errors):
        if len(errors) == 1:
            raise errors[0]
        raise BaseExceptionGroup("Packet pipeline failed", errors)

    @staticmethod
    def _clear_worker_frames(error):
        """Retain exception locations, not finished worker input buffers."""
        pending, seen = [error], set()
        while pending:
            current = pending.pop()
            if id(current) in seen:
                continue
            seen.add(id(current))
            traceback.clear_frames(current.__traceback__)
            if isinstance(current, BaseExceptionGroup):
                pending.extend(current.exceptions)
            pending.extend(e for e in (current.__cause__, current.__context__) if e is not None)

    def _abort(self):
        """Consume every owned future, including failures after cancellation."""
        errors = []
        for job in self._pending:
            if job.future is not None:
                job.future.cancel()
        try:
            if self._executor is not None:
                self._executor.shutdown(wait=True, cancel_futures=True)
        except BaseException as error:
            errors.append(error)
        finally:
            self._executor = None
            while self._pending:
                job = self._pending.popleft()
                try:
                    if job.future is not None:
                        if job.future.cancelled():
                            self._cancelled += 1
                        else:
                            job.future.result()
                except BaseException as error:
                    self._clear_worker_frames(error)
                    errors.append(error)
                finally:
                    self._release(job)
            self._closed = True
        return errors

    def _fail(self, error):
        self._errors = [error, *self._abort()]
        # Keep traceback locations while releasing finished worker-frame inputs.
        for failure in self._errors:
            self._clear_worker_frames(failure)
        self._raise(self._errors)

    def drain(self):
        self._check()
        before = self._written
        while self._pending:
            self._drain_one()
        return self._written-before

    def cancel(self):
        """Cancel the phase; queued writes are discarded and closure fails."""
        self._check()
        self._fail(CancelledError("Packet pipeline phase cancelled"))

    def close(self):
        self._check(active=False)
        if self._closed:
            if self._errors:
                self._raise(self._errors)
            return
        try:
            if self._entered:
                self.drain()
        finally:
            if not self._closed:
                errors = self._abort()
                if errors:
                    self._errors = errors
                    self._raise(errors)

    @staticmethod
    def _merge_with_body(error, previous):
        """Keep earlier failures unless the body already exposes those leaves."""
        visible, pending = set(), [error]
        while pending:
            current = pending.pop()
            if id(current) in visible:
                continue
            visible.add(id(current))
            if isinstance(current, BaseExceptionGroup):
                pending.extend(current.exceptions)
            if current.__cause__ is not None:
                pending.append(current.__cause__)
            elif not current.__suppress_context__ and current.__context__ is not None:
                pending.append(current.__context__)
        missing, pending = [], list(reversed(previous))
        while pending:
            current = pending.pop()
            if isinstance(current, BaseExceptionGroup):
                pending.extend(reversed(current.exceptions))
            elif id(current) not in visible:
                visible.add(id(current))
                missing.append(current)
        return [error, *missing]

    def __exit__(self, _kind, error, _traceback):
        self._check(active=False)
        if error is None:
            self.close()
        else:
            other_errors = self._errors if self._closed else self._abort()
            self._errors = self._merge_with_body(error, other_errors)
            if len(self._errors) > 1:
                self._raise(self._errors)
        return False
