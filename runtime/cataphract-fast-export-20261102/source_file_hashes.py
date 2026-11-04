"""Scoped fresh file SHA256 reads for one owned source-export process.

The legacy source recipe is immutable. Only its exact known sha callable is
temporarily replaced; every caller still receives a newly computed full digest.
No Blender import, image cache, persistent setting or file write occurs here.
"""
import ast
import hashlib
import os
from pathlib import Path
import stat
import threading
import types

BUFFER_BYTES = 64 * 1024
MAX_MODULE_BYTES = 256 * 1024
LEGACY_EXPRESSION = "lambda p: hashlib.sha256(p.read_bytes()).hexdigest()"


def need(value, message):
    if not value:
        raise RuntimeError(message)


def _stamp(value):
    return (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns,
            value.st_ctime_ns)


def _identity_stamp(value):
    # Windows stat and fstat may expose different ctime meanings. Compare
    # ctime exactly within each API, never across those distinct contracts.
    return (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns)


def _stream(path):
    need(isinstance(path, Path), "Legacy source SHA requires a Path")
    digest, total, largest = hashlib.sha256(), 0, 0
    buffer = bytearray(BUFFER_BYTES)
    view = memoryview(buffer)
    path_before = path.stat()
    with path.open("rb", buffering=0) as stream:
        before = os.fstat(stream.fileno())
        need(stat.S_ISREG(before.st_mode), "Source SHA requires a regular file")
        need(_identity_stamp(before) == _identity_stamp(path_before),
             "Source file identity changed while opening SHA256 input")
        while True:
            count = stream.readinto(buffer)
            need(type(count) is int and 0 <= count <= BUFFER_BYTES,
                 "Source SHA returned an invalid bounded read")
            if count == 0:
                break
            digest.update(view[:count])
            total += count
            largest = max(largest, count)
        after = os.fstat(stream.fileno())
    path_after = path.stat()
    need(_stamp(before) == _stamp(after) and _stamp(path_before) == _stamp(path_after)
         and _identity_stamp(before) == _identity_stamp(path_after)
         and total == before.st_size, "Source file changed during fresh SHA256 read")
    return digest.hexdigest(), total, largest


def stream_sha256(path):
    return _stream(path)[0]


def qualify_legacy_module(module, source_path, expected_sha256):
    """Check the committed file and live function, without executing source."""
    source_path = Path(source_path).resolve()
    need(isinstance(module, types.ModuleType)
         and Path(module.__file__).resolve() == source_path,
         "Source SHA module path differs from the pinned recipe")
    need(type(expected_sha256) is str and len(expected_sha256) == 64
         and all(c in "0123456789abcdef" for c in expected_sha256),
         "Committed source-module SHA256 required")
    need(0 < source_path.stat().st_size <= MAX_MODULE_BYTES
         and stream_sha256(source_path) == expected_sha256,
         "Source SHA module bytes differ from the committed pin")
    # The module is a bounded script, not a large scene. Its literal source
    # identifies the callable contract; compile only, never exec or clone it.
    with source_path.open("rb") as source:
        raw = source.read(MAX_MODULE_BYTES + 1)
    need(len(raw) <= MAX_MODULE_BYTES and hashlib.sha256(raw).hexdigest() == expected_sha256,
         "Source SHA module changed during contract read")
    assignments = [node for node in ast.parse(raw).body if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "sha" for target in node.targets)]
    expected = ast.parse(LEGACY_EXPRESSION, mode="eval").body
    need(len(assignments) == 1 and len(assignments[0].targets) == 1
         and ast.dump(assignments[0].value, include_attributes=False)
             == ast.dump(expected, include_attributes=False),
         "Pinned source SHA expression is no longer the known legacy callable")
    original = getattr(module, "sha", None)
    need(isinstance(original, types.FunctionType) and original.__globals__ is vars(module)
         and original.__module__ == module.__name__ and original.__defaults__ is None
         and original.__kwdefaults__ is None and original.__closure__ is None
         and getattr(module, "hashlib", None) is hashlib
         and Path(original.__code__.co_filename).resolve() == source_path,
         "Live source SHA callable or globals differ from the pinned recipe")
    compiled = compile(raw, original.__code__.co_filename, "exec")
    candidates = [value for value in compiled.co_consts if isinstance(value, types.CodeType)
        and value.co_name == "<lambda>" and value.co_firstlineno == assignments[0].value.lineno]
    need(len(candidates) == 1 and original.__code__ == candidates[0],
         "Live source SHA bytecode differs from its committed expression")
    return original


class SourceFileHashScope:
    """Lazy binding after START; caller owns the complete shared-runner lifetime."""
    def __init__(self, source_path):
        self.source_path = Path(source_path).resolve()
        self.module = self.original = self.wrapper = None
        self.entered = self.used = self.bound = self.restored = False
        self.calls = self.bytes_hashed = self.maximum_read_bytes = 0
        self.close_error = None

    def __enter__(self):
        need(not self.used, "Source SHA scope is single-use")
        self.entered = self.used = True
        self.thread, self.pid = threading.get_ident(), os.getpid()
        return self

    def _thread_check(self):
        need(self.entered and self.thread == threading.get_ident() and self.pid == os.getpid(),
             "Source SHA scope belongs to its active owned process/thread")

    def bind(self, module, *, expected_sha256):
        self._thread_check()
        need(not self.bound and self.module is None, "Source SHA scope binds exactly once")
        original = qualify_legacy_module(module, self.source_path, expected_sha256)
        self.module, self.original = module, original
        self.expected_sha256 = expected_sha256
        self.wrapper = self._hash
        module.sha = self.wrapper
        self.bound = True
        need(module.sha is self.wrapper, "Owned source SHA replacement did not bind")

    def _hash(self, path):
        self._thread_check()
        need(self.bound and self.module.sha is self.wrapper,
             "Owned source SHA replacement was changed")
        result, count, largest = _stream(path)
        self.calls += 1
        self.bytes_hashed += count
        self.maximum_read_bytes = max(self.maximum_read_bytes, largest)
        return result

    def __exit__(self, kind, error, traceback):
        cleanup = None
        try:
            self._thread_check()
            if self.bound:
                need(self.module.sha is self.wrapper,
                     "Foreign source SHA replacement preserved; refusing to overwrite it")
                self.module.sha = self.original
                self.restored = self.module.sha is self.original
                need(self.restored and stream_sha256(self.source_path) == self.expected_sha256,
                     "Source SHA function or committed module did not restore")
        except BaseException as failure:
            cleanup = failure
            self.close_error = repr(failure)
        finally:
            self.entered = False
        if cleanup is not None:
            if error is not None:
                error.add_note("Source SHA scope cleanup: " + repr(cleanup))
            else:
                raise cleanup
        return False

    def report(self):
        return dict(schema="cat-source-file-hash-scope/1", bound=self.bound,
            active=self.entered, original_function_restored=self.restored,
            source_module=str(self.source_path), source_module_sha256=getattr(self, "expected_sha256", None),
            completed_fresh_hash_calls=self.calls, total_bytes_hashed=self.bytes_hashed,
            buffer_bytes=BUFFER_BYTES, maximum_read_bytes=self.maximum_read_bytes,
            cached_digests=0, close_error=self.close_error,
            scope="Fresh complete file SHA256 on every call; only pinned source-module sha is replaced")
