"""One bounded disk phase, replayed into contiguous native bank streams.

The caller owns writers, exact production80-key coverage and progress commits.
This helper owns only its new spool file. Failure preserves it and may leave
uncheckpointed writer tails for the existing NativeWriter resume protocol.
"""
from collections.abc import Mapping
import hashlib
import json
import os
from pathlib import Path
import stat
import struct

WORK = (Path(__file__).resolve().parents[2]/'_work').resolve()
HEADER = struct.Struct('<4sII32s')
RECORD = struct.Struct('<HBBI32s')
MAX_SPOOL = 128*1024**2
MAX_PACKET = 64*1024**2


class PhaseSpool:
    def __init__(self, writers, phase, spool_path, magic_by_key, *,
                 max_spool_bytes=MAX_SPOOL, max_packet_bytes=MAX_PACKET):
        if type(phase) is not int or not 0 <= phase <= 0xffffffff//8:
            raise ValueError('Phase must fit eight UInt32 native slots')
        if (not isinstance(writers, Mapping) or not 1 <= len(writers) <= 80
                or not isinstance(magic_by_key, Mapping) or set(magic_by_key) != set(writers)):
            raise ValueError('One to80 explicit writers and matching magic keys required')
        if any(type(key) is not str or not 1 <= len(key) <= 128 for key in writers):
            raise ValueError('Bounded nonempty string stream keys required')
        if (type(max_spool_bytes) is not int or not HEADER.size <= max_spool_bytes <= MAX_SPOOL
                or type(max_packet_bytes) is not int or not 8 <= max_packet_bytes <= MAX_PACKET):
            raise ValueError('Invalid spool or packet byte cap')
        self._writers, self._magic = dict(writers), dict(magic_by_key)
        if (len({id(writer) for writer in self._writers.values()}) != len(writers)
                or any(type(magic) is not bytes or magic not in (b'CLY1', b'CSH1') for magic in self._magic.values())):
            raise ValueError('Distinct writers and explicit CLY1/CSH1 magic required')
        self.phase, self.keys = phase, tuple(sorted(self._writers))
        self._positions = {key:index for index,key in enumerate(self.keys)}
        self.max_spool_bytes, self.max_packet_bytes = max_spool_bytes, max_packet_bytes
        self._check_writers(phase*8)  # Before any directory/file creation.
        path = Path(spool_path)
        if path.is_symlink(): raise ValueError('A new regular owned spool file is required')
        self.path = path.resolve()
        if self.path == WORK or not self.path.is_relative_to(WORK):
            raise ValueError('Spool must be a new file beneath owned project _work')
        catalog = json.dumps([(key,self._magic[key].decode()) for key in self.keys],
                             ensure_ascii=True, separators=(',', ':')).encode()
        self._header = HEADER.pack(b'PSP1', phase, len(self.keys), hashlib.sha256(catalog).digest())
        self._index, self._size = {}, HEADER.size
        self._finished = self._failed = False
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._file = self.path.open('xb+', buffering=0)
        try:
            value = os.fstat(self._file.fileno())
            if not stat.S_ISREG(value.st_mode): raise ValueError('Regular spool required')
            self._identity = value.st_dev, value.st_ino
            self._write(self._header)
        except BaseException as error:
            self._abort(error)
            raise

    @property
    def finished(self): return self._finished

    @property
    def closed(self): return self._file.closed

    def _check_writers(self, count):
        for key, writer in self._writers.items():
            if (not callable(getattr(writer, 'add', None)) or not callable(getattr(writer, 'flush', None))
                    or type(getattr(writer, 'count', None)) is not int or writer.count != count
                    or getattr(writer, 'key', key) != key):
                raise RuntimeError('Writer identity/count/lifecycle mismatch: '+key)

    def _ready(self):
        if self.closed or self._finished or self._failed:
            raise RuntimeError('Phase spool is closed, completed or failed')

    def _write(self, value):
        remaining = memoryview(value)
        while remaining:
            written = self._file.write(remaining)
            if type(written) is not int or not 0 < written <= len(remaining):
                raise OSError('Spool write did not accept bounded bytes')
            remaining = remaining[written:]

    def _owned_path(self):
        value = self.path.lstat()
        if (self.path.resolve() != self.path or not stat.S_ISREG(value.st_mode)
                or (value.st_dev, value.st_ino) != self._identity):
            raise RuntimeError('Owned spool physical path/file identity changed')
        return value

    def accept(self, identity, packet, info=None):
        """Pipeline sink; opaque info is deliberately ignored, never retained."""
        self._ready()
        if type(identity) is not tuple or len(identity) != 3:
            raise ValueError('Explicit (case,phase,face) identity required')
        key, phase, face = identity
        if (type(key) is not str or key not in self._writers or type(phase) is not int or phase != self.phase
                or type(face) is not int or not 0 <= face < 8 or (key,face) in self._index):
            raise ValueError('Unknown, mismatched or duplicate phase packet')
        minimum = 16 if self._magic[key] == b'CLY1' else 8
        if type(packet) is not bytes or not minimum <= len(packet) <= self.max_packet_bytes:
            raise ValueError('Immutable bounded native packet bytes required')
        if packet[:4] != self._magic[key]: raise ValueError('Wrong native stream magic')
        extent = RECORD.size+len(packet)
        if self._size+extent > self.max_spool_bytes: raise ValueError('Phase spool byte cap exceeded')
        digest = hashlib.sha256(packet).digest()
        record = RECORD.pack(self._positions[key], face, 0, len(packet), digest)
        try:
            self._write(record)
            self._write(packet)
        except BaseException as error:
            self._abort(error)
            raise
        self._index[key,face] = self._size+RECORD.size, len(packet), digest
        self._size += extent

    def _read_packet(self, key, record):
        offset, length, digest = record
        self._file.seek(offset)
        packet = self._file.read(length)
        if len(packet) != length or packet[:4] != self._magic[key] or hashlib.sha256(packet).digest() != digest:
            raise RuntimeError('Spool payload is truncated, corrupt or wrong-magic')
        return packet

    def _preflight(self):
        expected = {(key,face) for key in self.keys for face in range(8)}
        if set(self._index) != expected: raise RuntimeError('Phase spool is incomplete')
        self._check_writers(self.phase*8)
        self._file.flush()
        if self._owned_path().st_size != self._size or self._size > self.max_spool_bytes:
            raise RuntimeError('Spool file length changed')
        self._file.seek(0)
        if self._file.read(HEADER.size) != self._header: raise RuntimeError('Spool catalog/header changed')
        checksum = hashlib.sha256(self._header)
        cursor = HEADER.size
        for (key,face), record in sorted(self._index.items(), key=lambda item:item[1][0]):
            offset, length, digest = record
            if (type(offset) is not int or type(length) is not int or offset != cursor+RECORD.size
                    or not (16 if self._magic[key] == b'CLY1' else 8) <= length <= self.max_packet_bytes
                    or offset+length > self._size or type(digest) is not bytes or len(digest) != 32):
                raise RuntimeError('Spool record ranges/metadata changed')
            self._file.seek(cursor)
            raw_record = self._file.read(RECORD.size)
            if raw_record != RECORD.pack(self._positions[key], face, 0, length, digest):
                raise RuntimeError('Spool record index changed')
            packet = self._read_packet(key, record)
            checksum.update(raw_record); checksum.update(packet)
            cursor = offset+length
            del packet
        if cursor != self._size: raise RuntimeError('Spool has an unindexed tail')
        return checksum.hexdigest()

    def finish(self):
        self._ready()
        try:
            spool_sha = self._preflight()  # Entire phase before the first add.
            self._check_writers(self.phase*8)
            records = []
            for key in self.keys:
                writer = self._writers[key]
                for face in range(8):
                    record = self._index[key,face]
                    packet = self._read_packet(key, record)
                    slot = self.phase*8+face
                    writer.add(slot, packet)
                    del packet
                    if type(writer.count) is not int or writer.count != slot+1:
                        raise RuntimeError('Writer did not advance exactly one native slot')
                    records.append(dict(key=key, face=face, bytes=record[1], sha256=record[2].hex()))
            for key in self.keys: self._writers[key].flush()
            self._check_writers((self.phase+1)*8)
            receipt = dict(phase=self.phase, streams=len(self.keys), packets=len(records),
                slot_start=self.phase*8, slot_stop=(self.phase+1)*8, key_order=list(self.keys),
                spool_bytes=self._size, spool_sha256=spool_sha, records=records,
                writer_counts={key:self._writers[key].count for key in self.keys},
                writers_flushed=True, progress_checkpoint_written=False, info_retained=False)
            self._owned_path()
            self.close()
            self._owned_path()  # Windows unlink only after close and identity check.
            self.path.unlink()
            self._finished = True
            return receipt
        except BaseException as error:
            self._abort(error)
            raise

    def close(self):
        if not self._file.closed: self._file.close()

    def _abort(self, error):
        self._failed = True
        try: self.close()
        except BaseException as cleanup:
            if hasattr(error, 'add_note'): error.add_note('Owned spool close failed: '+repr(cleanup))

    def __enter__(self):
        self._ready()
        return self

    def __exit__(self, kind, error, traceback):
        try: self.close()
        except BaseException as cleanup:
            if error is None: raise
            if hasattr(error, 'add_note'): error.add_note('Owned spool close failed: '+repr(cleanup))
        if kind is None and not self._finished:
            raise RuntimeError('Incomplete phase spool closed without successful finish')
        return False
