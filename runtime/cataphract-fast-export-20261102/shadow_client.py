"""Bounded synchronous client for the separately owned CPU shadow service.

Importing this module uses only the standard library. It never builds a DLL,
loads native code, changes global environment settings or launches Blender.
The service is an owned child of the caller's already bounded Windows Job.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
from types import ModuleType
import uuid


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MAX_JOB_BYTES = 11 * 1024**3 // 2


def _protocol():
    path = HERE / "shadow_service.py"
    module = ModuleType("cat_shadow_client_protocol")
    module.__file__ = str(path)
    sys.modules[module.__name__] = module
    # This source-only helper load must not create a cache beside frozen code.
    exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
    return module


def _positive_integer(value, label, maximum):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError(label + " is outside the supported positive integer bound")
    return value


def _write_all(stream, data):
    view = memoryview(data).cast("B")
    while view:
        written = stream.write(view)
        if type(written) is not int or not 1 <= written <= len(view):
            raise OSError("Shadow service pipe did not accept the bounded request")
        view = view[written:]


class ShadowClient:
    """One service child, one synchronous bounded request at a time.

    ``render(groups, width, height)`` returns six original CSH1 packets. Groups
    contain ``(membership_mask, points32, triangles)``; arrays must be plain,
    contiguous little-endian int32 arrays. Duplicate membership masks are valid.
    Inputs must remain unchanged until this synchronous method returns.
    """

    def __init__(self, python, dll, build_manifest, workdir, *, max_dimension=512,
                 max_job_bytes=MAX_JOB_BYTES, timeout=30):
        self.protocol = _protocol()
        self.runtime = self.protocol.runtime_spec()
        self.max_dimension = _positive_integer(max_dimension, "max_dimension", 512)
        self.max_job_bytes = _positive_integer(max_job_bytes, "max_job_bytes", (1 << 63)-1)
        if (isinstance(timeout, bool) or not isinstance(timeout, (int, float))
                or not math.isfinite(timeout) or not 0 < timeout <= 120):
            raise ValueError("A finite positive timeout of at most120 seconds is required")
        self.timeout = float(timeout)
        self._lock = threading.Lock()
        self._closed, self._broken, self._sequence = False, False, 0
        self._process = self._stderr = None
        self.python, self.dll = Path(python).resolve(), Path(dll).resolve()
        self.build_manifest, self.workdir = Path(build_manifest).resolve(), Path(workdir).resolve()
        work = (ROOT / "_work").resolve()
        if (not self.python.is_file() or not self.dll.is_file() or not self.build_manifest.is_file()
                or self.dll.name != "shadow_batch.dll" or self.build_manifest.name != "BUILD.json"
                or self.build_manifest.parent != self.dll.parent or self.dll.parent == work
                or not self.dll.is_relative_to(work) or self.workdir == work
                or not self.workdir.is_relative_to(work)):
            raise ValueError("Explicit Python and adjacent owned _work DLL/BUILD.json paths required")
        if (not 1 <= self.dll.stat().st_size <= 16*1024*1024
                or not 1 <= self.build_manifest.stat().st_size <= 1024*1024):
            raise ValueError("Unexpected native DLL or build-manifest size")
        manifest_bytes = self.build_manifest.read_bytes()
        manifest = json.loads(manifest_bytes)
        self.dll_sha256 = hashlib.sha256(self.dll.read_bytes()).digest()
        self.receipt_sha256 = hashlib.sha256(manifest_bytes).digest()
        if (manifest.get("success") is not True or manifest.get("environment_unchanged") is not True
                or manifest.get("binary_sha256") != self.dll_sha256.hex()
                or manifest.get("owner") != "runtime/cataphract-fast-export-20261102/native_shadow"):
            raise ValueError("Explicit native build receipt does not match DLL bytes")
        self.job_limit = self.protocol.job_limit_bytes()
        if type(self.job_limit) is not int or not 0 < self.job_limit <= self.max_job_bytes:
            raise RuntimeError("A positive inherited hard Job cap within the configured bound is required")
        self.workdir.mkdir(parents=True, exist_ok=True)
        self.stderr_path = self.workdir / ("shadow-service-" + uuid.uuid4().hex + ".stderr.log")
        self._stderr = self.stderr_path.open("xb", buffering=0)
        try:
            flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS
            child_env = dict(os.environ, TEMP=str(self.workdir), TMP=str(self.workdir),
                             PYTHONDONTWRITEBYTECODE="1",PYTHONNOUSERSITE="1")
            child_env.pop("PYTHONPATH",None);child_env.pop("PYTHONHOME",None)
            # In particular, never request CREATE_BREAKAWAY_FROM_JOB.
            self._process = subprocess.Popen([
                str(self.python), "-I", "-B", "-u", str(HERE / "shadow_service.py"), "--serve",
                "--dll", str(self.dll), "--build-manifest", str(self.build_manifest),
                "--max-dimension", str(self.max_dimension), "--max-job-bytes", str(self.max_job_bytes)],
                cwd=str(self.workdir), env=child_env, stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=self._stderr, bufsize=0, close_fds=True,
                creationflags=flags)
            self.ready = self._io(self._read_ready)
            if self.protocol.runtime_spec()!=self.runtime:
                raise RuntimeError("Shadow runtime package changed across READY")
        except BaseException as error:
            self._abort_preserving(error)
            raise

    def _read_ready(self):
        p = self.protocol
        raw = p.read_exact(self._process.stdout, p.READY.size)
        magic, version, status, abi, job, pid, dll_sha, receipt_sha = p.READY.unpack(raw)
        if (magic != b"SHY1" or version != p.VERSION or status or abi != p.ABI
                or job != self.job_limit or not 0 < job <= self.max_job_bytes
                or pid != self._process.pid or dll_sha != self.dll_sha256
                or receipt_sha != self.receipt_sha256 or p.job_limit_bytes() != self.job_limit):
            raise RuntimeError("Shadow service READY identity, build or inherited Job cap mismatch")
        return dict(pid=pid, job_limit_bytes=job, abi=abi,
                    dll_sha256=dll_sha.hex(), receipt_sha256=receipt_sha.hex(),runtime=self.runtime)

    @classmethod
    def preflight_runtime(cls,python,dll,build_manifest,workdir,*,max_job_bytes=MAX_JOB_BYTES):
        """Use the actual service READY/ABI path, then prove its clean exit."""
        with cls(python,dll,build_manifest,workdir,max_job_bytes=max_job_bytes) as client:
            ready=dict(client.ready)
        if not client._closed or client._process.poll()!=0:
            raise RuntimeError("Shadow runtime preflight did not close cleanly")
        return dict(complete=True,ready=ready,child_exited_zero=True,closed=True)

    def _io(self, operation):
        """Bound both pipe writes and reads; only our process is ever stopped."""
        result = queue.Queue(maxsize=1)
        def run():
            try:
                result.put((True, operation()))
            except BaseException as error:
                result.put((False, error))
        thread = threading.Thread(target=run, name="owned-shadow-pipe", daemon=True)
        thread.start()
        try:
            ok, value = result.get(timeout=self.timeout)
        except queue.Empty as error:
            failure = TimeoutError("Owned shadow service exceeded its bounded deadline")
            self._abort_preserving(failure)
            thread.join(timeout=2)
            raise failure from error
        except BaseException as error:
            self._abort_preserving(error)
            thread.join(timeout=2)
            raise
        thread.join(timeout=2)
        if not ok:
            self._abort_preserving(value)
            raise value
        return value

    def _geometry(self, groups, width, height):
        # NumPy is deliberately absent from the service/protocol import path.
        import numpy as np
        p = self.protocol
        p.validate_shape(width, height, self.max_dimension)
        if not isinstance(groups, (tuple, list)) or not 1 <= len(groups) <= p.MAX_GROUPS:
            raise ValueError("A finite explicit shadow-group sequence is required")
        descriptors, arrays, payload_bytes = [], [], 0
        vertices = triangles_total = 0
        for group in groups:
            if not isinstance(group, (tuple, list)) or len(group) != 3:
                raise ValueError("Each group requires membership, points and triangles")
            mask, points, triangles = group
            if type(mask) is not int or not 1 <= mask < 64:
                raise ValueError("Six-bit shadow membership required")
            for array, columns in ((points, 2), (triangles, 3)):
                if (type(array) is not np.ndarray or array.dtype != np.dtype("<i4")
                        or array.dtype.metadata or array.ndim != 2 or array.shape[1] != columns
                        or not array.flags.c_contiguous or not len(array)):
                    raise ValueError("Plain contiguous nonempty little-endian int32 geometry required")
            vertices += len(points)
            triangles_total += len(triangles)
            payload_bytes += points.nbytes + triangles.nbytes
            if (vertices > p.MAX_VERTICES or triangles_total > p.MAX_TRIANGLES
                    or payload_bytes > p.MAX_REQUEST_BYTES):
                raise ValueError("Shadow geometry exceeds the request population or byte bounds")
            if triangles.min() < 0 or triangles.max() >= len(points):
                raise ValueError("Shadow triangle index is outside its points array")
            descriptors.append((mask, len(points), len(triangles), 0))
            arrays.append((points, triangles))
        p.validate_descriptors(descriptors, width, height, payload_bytes, self.max_dimension)
        if p.required_job_bytes(width, height, payload_bytes) > self.job_limit:
            raise RuntimeError("Shadow request working set exceeds inherited hard Job cap")
        return descriptors, arrays, payload_bytes

    def render(self, groups, width, height):
        if not self._lock.acquire(blocking=False):
            raise RuntimeError("Concurrent shadow requests are not supported")
        try:
            if self._closed or self._broken:
                raise RuntimeError("Shadow client is closed or its child failed")
            if self.protocol.job_limit_bytes() != self.job_limit:
                raise RuntimeError("Parent inherited Job cap changed")
            descriptors, arrays, payload_bytes = self._geometry(groups, width, height)
            if self._sequence >= 0xffffffff:
                raise RuntimeError("Shadow request sequence exhausted")
            self._sequence += 1
            sequence, p = self._sequence, self.protocol
            def exchange():
                _write_all(self._process.stdin, p.REQUEST.pack(b"SHQ1", p.VERSION, 0,
                    sequence, width, height, len(descriptors), payload_bytes))
                # Complete descriptor preflight precedes every geometry byte.
                for descriptor in descriptors:
                    _write_all(self._process.stdin, p.DESCRIPTOR.pack(*descriptor))
                for pair in arrays:
                    for array in pair:
                        _write_all(self._process.stdin, memoryview(array).cast("B"))
                self._process.stdin.flush()
                header = p.RESPONSE.unpack(p.read_exact(self._process.stdout, p.RESPONSE.size))
                magic, version, status, seq, w, h, count, total = header
                maximum = 6 * p.max_packet_bytes(width, height)
                if (magic != b"SHO1" or version != p.VERSION or status or seq != sequence
                        or (w, h, count) != (width, height, 6) or not 0 < total <= maximum):
                    raise RuntimeError("Shadow response header is invalid or unbounded")
                lengths = p.LENGTHS.unpack(p.read_exact(self._process.stdout, p.LENGTHS.size))
                if sum(lengths) != total or any(not 0 < n <= p.max_packet_bytes(width, height) for n in lengths):
                    raise RuntimeError("Shadow packet lengths are invalid or unbounded")
                packets = tuple(bytes(p.read_exact(self._process.stdout, n)) for n in lengths)
                p.validate_packets(packets, width, height)
                return packets
            return self._io(exchange)
        finally:
            self._lock.release()

    def _close_handles(self):
        if self._process is not None:
            for stream in (self._process.stdin, self._process.stdout):
                if stream is not None:
                    try: stream.close()
                    except OSError: pass
        if self._stderr is not None:
            self._stderr.close()

    def _abort(self):
        self._broken = self._closed = True
        process = self._process
        try:
            if process is not None and process.poll() is None:
                process.kill()
                process.wait(timeout=2)
        finally:
            self._close_handles()

    def _abort_preserving(self, error):
        try:
            self._abort()
        except BaseException as cleanup:
            if hasattr(error, "add_note"):
                error.add_note("Owned shadow child cleanup failed: " + repr(cleanup))

    def close(self):
        if not self._lock.acquire(blocking=False):
            raise RuntimeError("Cannot close during an active shadow request")
        try:
            if self._closed:
                return
            self._closed = True
            try:
                self._process.stdin.close()  # Clean EOF is the service shutdown command.
                code = self._process.wait(timeout=min(self.timeout, 2))
                if code != 0:
                    raise RuntimeError("Owned shadow service exited nonzero on close: " + str(code))
            except (OSError, subprocess.TimeoutExpired) as error:
                self._abort_preserving(error)
                raise RuntimeError("Owned shadow service did not exit cleanly; inspect "
                                   + str(self.stderr_path)) from error
            except BaseException as error:
                self._abort_preserving(error)
                raise
            finally:
                self._close_handles()
        finally:
            self._lock.release()

    def __enter__(self):
        if self._closed:
            raise RuntimeError("Shadow client is closed")
        return self

    def __exit__(self, kind, value, traceback):
        try:
            self.close()
        except BaseException as cleanup:
            if kind is None:
                raise
            if hasattr(value, "add_note"):
                value.add_note("Owned shadow child close failed: " + repr(cleanup))
        return False
