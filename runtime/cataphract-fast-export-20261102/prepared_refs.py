"""Lossless plain-data preparation cache; never cache Blender RNA or execute pickle.

The caller supplies a SHA256 of verified dependency bytes/environment and a
source-root namespace. Use under the caller's single-writer job ownership.
Only current and previous generations persist; publication is atomic for readers.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import tempfile

import numpy as np

MAX_BYTES = 32 * 2**20
HEADER = struct.Struct('<4sI32s')


class CacheError(ValueError):
    pass


class _Miss(Exception):
    pass


class PreparedReferences:
    def __init__(self, path, source_root, dependency_sha256, *, matrix_type=None,
                 max_bytes=MAX_BYTES):
        if type(dependency_sha256) is not str or not re.fullmatch('[0-9a-f]{64}', dependency_sha256):
            raise CacheError('Explicit verified dependency SHA256 required')
        if type(max_bytes) is not int or not HEADER.size < max_bytes <= MAX_BYTES:
            raise CacheError('Prepared cache limit must be at most32MiB')
        self.path = Path(path).resolve()
        self.previous = self.path.with_name(self.path.name + '.previous')
        self.namespace = str(Path(source_root).resolve())
        self.dependency_sha256, self.matrix_type, self.max_bytes = dependency_sha256, matrix_type, max_bytes

    def _array(self, value):
        if value.dtype.hasobject or value.dtype.fields or value.dtype.metadata or value.dtype.kind not in 'biufc':
            raise CacheError('Only plain numeric/bool numpy values may be cached')
        return [value.dtype.str, list(value.shape), base64.b64encode(value.tobytes(order='C')).decode('ascii')]

    def _pack(self, value, remaining, depth=0):
        if depth > 64:
            raise CacheError('Prepared data nesting exceeds64')
        remaining[0] -= 16
        if remaining[0] < 0:
            raise CacheError('Prepared data exceeds its byte budget')
        kind = type(value)
        if value is None: return ['n']
        if kind is bool: return ['b', value]
        if kind is int: return ['i', str(value)]
        if kind is float: return ['f', struct.pack('<d', value).hex()]
        if kind is str:
            remaining[0] -= len(json.dumps(value).encode('utf-8'))
            if remaining[0] < 0: raise CacheError('Prepared string exceeds budget')
            return ['s', value]
        child = lambda item: self._pack(item, remaining, depth + 1)
        if kind is dict: return ['d', [[child(k), child(v)] for k, v in value.items()]]
        if kind in (list, tuple): return ['l' if kind is list else 't', [child(v) for v in value]]
        if isinstance(value, Path): return ['p', child(str(value))]
        if self.matrix_type is not None and kind is self.matrix_type:
            return ['m', child(np.array(value, dtype=np.float64))]
        if kind is np.ndarray or isinstance(value, np.generic):
            array = np.asarray(value)
            encoded_bound = (array.nbytes + 2) // 3 * 4
            remaining[0] -= encoded_bound
            if remaining[0] < 0: raise CacheError('Prepared numpy data exceeds budget')
            return ['a' if kind is np.ndarray else 'g', self._array(array)]
        raise CacheError('Unsupported prepared value: ' + kind.__name__)

    def _unpack(self, node, depth=0):
        if depth > 64 or type(node) is not list or not node or type(node[0]) is not str:
            raise CacheError('Invalid prepared node')
        tag = node[0]
        if tag == 'n' and len(node) == 1: return None
        if len(node) != 2: raise CacheError('Invalid prepared node extent')
        value = node[1]
        child = lambda item: self._unpack(item, depth + 1)
        if tag == 'b' and type(value) is bool: return value
        if tag == 's' and type(value) is str: return value
        if tag == 'i' and type(value) is str: return int(value)
        if tag == 'f' and type(value) is str:
            if not re.fullmatch('[0-9a-fA-F]{16}', value): raise CacheError('Invalid prepared float bits')
            return struct.unpack('<d', bytes.fromhex(value))[0]
        if tag == 'p': return Path(child(value))
        if tag in ('l', 't') and type(value) is list:
            values = [child(item) for item in value]
            return values if tag == 'l' else tuple(values)
        if tag == 'd' and type(value) is list:
            result = {}
            for pair in value:
                if type(pair) is not list or len(pair) != 2: raise CacheError('Invalid prepared dictionary')
                key = child(pair[0])
                if key in result: raise CacheError('Duplicate prepared dictionary key')
                result[key] = child(pair[1])
            return result
        if tag == 'm' and self.matrix_type is not None:
            rows = child(value)
            if (type(rows) is not np.ndarray or rows.dtype != np.dtype(np.float64)
                    or rows.ndim != 2 or any(x not in range(2, 5) for x in rows.shape)):
                raise CacheError('Invalid prepared Matrix')
            return self.matrix_type(rows.tolist())
        if tag in ('a', 'g') and type(value) is list and len(value) == 3:
            dtype, shape, encoded = value
            dtype = np.dtype(dtype)
            if dtype.hasobject or dtype.fields or dtype.metadata or dtype.kind not in 'biufc':
                raise CacheError('Unsafe prepared numpy dtype')
            if type(shape) is not list or len(shape) > 32 or any(type(x) is not int or x < 0 for x in shape):
                raise CacheError('Invalid prepared numpy shape')
            if tag == 'g' and shape: raise CacheError('Prepared numpy scalar is not scalar')
            raw = base64.b64decode(encoded, validate=True)
            count = 1
            for size in shape: count *= size
            if count * dtype.itemsize != len(raw): raise CacheError('Prepared numpy byte length differs')
            array = np.frombuffer(raw, dtype=dtype).reshape(shape).copy()
            return array if tag == 'a' else array[()]
        raise CacheError('Unknown or incorrectly typed prepared node')

    def _raw(self, path):
        with path.open('rb') as stream: blob = stream.read(self.max_bytes + 1)
        if not HEADER.size <= len(blob) <= self.max_bytes: raise CacheError('Prepared blob exceeds bounds')
        magic, size, digest = HEADER.unpack_from(blob)
        if magic != b'CPR1' or size != len(blob) - HEADER.size or hashlib.sha256(blob[HEADER.size:]).digest() != digest:
            raise CacheError('Prepared blob integrity failed')
        return blob

    def _decode(self, blob):
        body = json.loads(blob[HEADER.size:].decode('utf-8'))
        if type(body['schema']) is not int or body['schema'] != 1: raise CacheError('Unknown prepared cache schema')
        if body['namespace'] != self.namespace or body['dependency_sha256'] != self.dependency_sha256:
            raise _Miss()
        return self._unpack(body['data'])

    def _temporary(self, blob):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        target = None
        try:
            with tempfile.NamedTemporaryFile(prefix=self.path.name + '.', suffix='.tmp',
                                             dir=self.path.parent, delete=False) as stream:
                target = Path(stream.name)
                stream.write(blob); stream.flush(); os.fsync(stream.fileno())
        except BaseException:
            if target is not None: target.unlink(missing_ok=True)
            raise
        return target

    def get_or_build(self, builder):
        """Return (typed data, receipt). Tampered/unsafe caches fail closed."""
        hit, pending, previous_pending = True, None, None
        try:
            try:
                blob = self._raw(self.path)
                data = self._decode(blob)
            except (FileNotFoundError, _Miss):
                hit = False
                packed = self._pack(builder(), [self.max_bytes - HEADER.size])
                payload = json.dumps(dict(schema=1, namespace=self.namespace,
                    dependency_sha256=self.dependency_sha256, data=packed),
                    separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode('utf-8')
                if len(payload) + HEADER.size > self.max_bytes: raise CacheError('Prepared blob exceeds32MiB')
                blob = HEADER.pack(b'CPR1', len(payload), hashlib.sha256(payload).digest()) + payload
                data = self._decode(blob)
                pending = self._temporary(blob)
                self._decode(self._raw(pending))
                if self.path.exists():
                    previous_pending = self._temporary(self._raw(self.path))
                os.replace(pending, self.path)
                if previous_pending is not None:
                    os.replace(previous_pending, self.previous)
            return data, dict(path=str(self.path), bytes=len(blob), sha256=hashlib.sha256(blob).hexdigest(),
                              hit=hit, namespace=self.namespace, dependency_sha256=self.dependency_sha256)
        except (TypeError, ValueError, KeyError, OverflowError, UnicodeError, RecursionError) as error:
            raise CacheError('Invalid prepared cache/data: ' + str(error)) from error
        finally:
            for target in (pending, previous_pending):
                if target is not None: target.unlink(missing_ok=True)
