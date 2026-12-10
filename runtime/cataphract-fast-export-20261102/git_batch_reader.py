"""Candidate one-validation read_git adapter; no worktree hash cache.

Use with the unchanged hybrid_batch_probe.pin_sources(..., read_git=reader).
Only committed blobs are collected. The caller still freshly reads, compares
and hashes every working file, including newly discovered executed helpers.
"""
import hashlib
from pathlib import Path
import re
import subprocess
import threading
import time


def _run_git(argv, request, *, max_output, timeout):
    """One deadline-bound child; cap both pipes before retaining their bytes."""
    process = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    outputs, errors = {}, []
    def collect(name, stream, limit):
        chunks, size = [], 0
        try:
            while block := stream.read(65536):
                size += len(block)
                if size > limit:
                    raise RuntimeError('Git batch ' + name + ' exceeds byte bound')
                chunks.append(block)
            outputs[name] = b''.join(chunks)
        except BaseException as error:
            errors.append(error)
            process.kill()
        finally:
            stream.close()
    def send():
        try:
            process.stdin.write(request)
        except (BrokenPipeError, OSError):
            pass  # Exit status/protocol validation remains mandatory.
        finally:
            try: process.stdin.close()
            except OSError: pass
    threads = [threading.Thread(target=collect, args=('stdout', process.stdout, max_output), daemon=True),
        threading.Thread(target=collect, args=('stderr', process.stderr, 65536), daemon=True),
        threading.Thread(target=send, daemon=True)]
    primary = cleanup = None
    try:
        for thread in threads: thread.start()
        process.wait(timeout=timeout)
    except BaseException as error:
        primary = error
    finally:
        try:
            if process.poll() is None: process.kill()
            process.wait(timeout=2)
        except BaseException as error:
            cleanup = error
        for thread in threads:
            if thread.ident is not None: thread.join(timeout=2)
        if any(thread.is_alive() for thread in threads):
            cleanup = RuntimeError('Git batch pipe cleanup did not complete')
        else:
            for stream in (process.stdin, process.stdout, process.stderr): stream.close()
    if cleanup is not None:
        raise RuntimeError('Git batch child retirement did not complete') from (primary or cleanup)
    if primary is not None: raise primary
    if errors: raise errors[0]
    if process.returncode:
        raise RuntimeError('Git batch failed: ' + outputs.get('stderr', b'').decode('utf-8', 'replace'))
    return outputs['stdout']


class GitBatchReader:
    """Single-use callable of relative path -> exact immutable Git blob bytes.

    Two cat-file children share one20-second deadline. Explicit bounds refuse
    oversized helper sets instead of skipping checks. close() drops canonical
    bytes; a path cannot be served twice or outside the declared validation.
    """
    MAX_FILES, MAX_PATH_BYTES = 512, 4096
    MAX_BLOB_BYTES, MAX_TOTAL_BYTES = 16 * 2**20, 64 * 2**20

    def __init__(self, root, source_ref, paths, *, run=_run_git,
                 max_blob_bytes=None, max_total_bytes=None):
        if type(source_ref) is not str or not re.fullmatch('[0-9a-f]{40}', source_ref):
            raise ValueError('A complete immutable commit reference is required')
        if max_blob_bytes is None: max_blob_bytes = self.MAX_BLOB_BYTES
        if max_total_bytes is None: max_total_bytes = self.MAX_TOTAL_BYTES
        if (type(max_blob_bytes) is not int or not 0 < max_blob_bytes <= self.MAX_BLOB_BYTES
                or type(max_total_bytes) is not int or not 0 < max_total_bytes <= self.MAX_TOTAL_BYTES):
            raise ValueError('Git batch byte limits must stay within the reader limits')
        self._blobs, self._closed = {}, False
        root = Path(root)
        relative = [path.relative_to(root).as_posix()
            for path in sorted(set(map(Path, paths)), key=str)]
        if len(relative) > self.MAX_FILES:
            raise ValueError('Git batch file-count bound exceeded')
        for path in relative:
            if (not path or path == '.' or '..' in Path(path).parts or
                    any(char in path for char in '\x00\r\n:') or
                    len(path.encode('utf-8')) > self.MAX_PATH_BYTES):
                raise ValueError('Bounded relative Git path required')
        if not relative: return
        deadline = time.monotonic() + 20
        def invoke(mode, request, maximum):
            remaining = deadline - time.monotonic()
            if remaining <= 0: raise TimeoutError('Git batch validation deadline expired')
            value = run(['git', '-C', str(root), 'cat-file', mode], request,
                max_output=maximum, timeout=remaining)
            if type(value) is not bytes or len(value) > maximum:
                raise RuntimeError('Bounded binary Git batch response required')
            return value
        queries = [source_ref] + [source_ref + ':' + path for path in relative]
        request = ('\n'.join(queries) + '\n').encode('utf-8')
        metadata = invoke('--batch-check', request, len(request) + 128 * len(queries))
        if not metadata.endswith(b'\n'): raise RuntimeError('Truncated Git batch metadata')
        lines = metadata[:-1].split(b'\n')
        if len(lines) != len(queries): raise RuntimeError('Git batch metadata count differs')
        rows, total = [], 0
        for index, line in enumerate(lines):
            match = re.fullmatch(rb'([0-9a-f]{40}) (commit|blob) (0|[1-9][0-9]*)', line)
            if match is None: raise RuntimeError('Missing or malformed committed Git object')
            oid, kind, size = match[1], match[2], int(match[3])
            if index == 0:
                if oid.decode() != source_ref or kind != b'commit':
                    raise RuntimeError('Requested source must be the exact commit object')
                continue
            total += size
            if kind != b'blob' or size > max_blob_bytes or total > max_total_bytes:
                raise RuntimeError('Committed helper blob type or byte bound differs')
            rows.append((oid, size))
        raw = invoke('--batch', b''.join(oid + b'\n' for oid, _ in rows),
            total + 128 * len(rows))
        offset = 0
        for path, (oid, size) in zip(relative, rows):
            header = oid + b' blob ' + str(size).encode() + b'\n'
            if raw[offset:offset + len(header)] != header:
                raise RuntimeError('Git batch content identity or size differs')
            offset += len(header)
            data = raw[offset:offset + size]
            offset += size
            if len(data) != size or raw[offset:offset + 1] != b'\n':
                raise RuntimeError('Truncated Git batch blob or separator')
            offset += 1
            if hashlib.sha1(b'blob ' + str(size).encode() + b'\x00' + data).hexdigest().encode() != oid:
                raise RuntimeError('Git batch content does not match immutable blob ID')
            self._blobs[path] = data
        if offset != len(raw): raise RuntimeError('Unexpected trailing Git batch bytes')

    def __call__(self, relative):
        if self._closed or relative not in self._blobs:
            raise RuntimeError('Git batch path is undeclared, already read or closed')
        return self._blobs.pop(relative)

    def close(self):
        self._blobs.clear()
        self._closed = True

    def __enter__(self): return self

    def __exit__(self, *_): self.close()
