"""Bounded immutable CLY1/CSH1 byte reuse; no renderer or quality certificate.

The caller supplies complete-context keys and closed pipeline evidence. Disk
allocation/reserves remain the exporter's separate guard; this pilot also caps
logical bytes and entries. No cache miss or hit qualifies a fresh45-minute run.
"""
import hashlib
from contextlib import contextmanager
import json
import os
from pathlib import Path
import struct
import uuid
import zlib

MAX_JSON = 2 * 2**20
MAX_PACKET = 64 * 2**20
MAX_ENTRIES = 1024
MARKER = "CACHE.json"
LOCK_SCHEMA = "cat-exact-packet-lock/1"


def need(value, message):
    if not value:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf8")


def sha(value):
    return hashlib.sha256(value).hexdigest()


def hex_string(value, size):
    return type(value) is str and len(value) == size and all(c in "0123456789abcdef" for c in value)


def key_value(value):
    need(type(value) is dict and set(value) == {"schema", "kind", "dependencies", "sha256"}
         and value["schema"] == "cat-component-packet-key/1" and value["kind"] in ("color", "shadow")
         and type(value["dependencies"]) is dict and value["dependencies"]
         and hex_string(value["sha256"], 64), "Exact complete-context packet key required")
    raw = canonical(value)
    need(len(raw) <= MAX_JSON and sha(canonical({k: v for k, v in value.items() if k != "sha256"}))
         == value["sha256"], "Packet dependency key seal differs")
    return json.loads(raw)


def proof_value(proof, key, packet_sha):
    need(type(proof) is dict and set(proof) == {"schema", "complete", "inputs_verified", "source_verified",
        "ownership_closed", "packet_sha256", "dependency_sha256", "producer_ref"}
        and proof["schema"] == "cat-packet-cache-proof/1"
        and all(proof[k] is True for k in ("complete", "inputs_verified", "source_verified", "ownership_closed"))
        and proof["packet_sha256"] == packet_sha and hex_string(packet_sha, 64)
        and proof["dependency_sha256"] == key["sha256"] and hex_string(proof["producer_ref"], 40),
        "Complete matching packet/input/source/ownership evidence required")
    return json.loads(canonical(proof))


def packet_format(packet, kind, maximum):
    need(type(packet) is bytes and 8 < len(packet) <= maximum, "Bounded exact packet bytes required")
    if kind == "color":
        need(len(packet) > 16, "Truncated CLY1 packet")
        magic, width, height, x, y, scale, flags = struct.unpack("<4s6H", packet[:16])
        need(magic == b"CLY1" and 0 < width <= 2048 and 0 < height <= 2048
            and width*height <= 1048576 and x+width <= 4096 and y+height <= 4096
            and scale == 2 and flags == 0, "CLY1 header contract differs")
        offset, expected = 16, width*height*12
    else:
        magic, width, height = struct.unpack("<4s2H", packet[:8])
        need(magic == b"CSH1" and 0 < width <= 2048 and 0 < height <= 2048,
            "CSH1 header contract differs")
        offset, expected = 8, width*height
    decoder = zlib.decompressobj(-15)
    try:
        raw = decoder.decompress(packet[offset:], expected+1)
    except zlib.error as error:
        raise ValueError("Invalid native raw-DEFLATE packet") from error
    need(len(raw) == expected and decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,
         "Native packet decoded extent/trailing bytes differ")


def _json(path):
    need(path.is_file() and 0 < path.stat().st_size <= MAX_JSON, "Bounded cache JSON required")
    def unique(pairs):
        value = {}
        for k, v in pairs:
            need(k not in value, "Duplicate cache JSON property")
            value[k] = v
        return value
    with path.open("rb") as stream:
        raw = stream.read(MAX_JSON+1)
    need(len(raw) <= MAX_JSON, "Cache JSON grew beyond its bound")
    return json.loads(raw.decode("utf8"), object_pairs_hook=unique,
        parse_constant=lambda value: need(False, "Nonfinite cache JSON"))


def _write(path, data):
    with path.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


class ExactPacketStore:
    def __init__(self, root, max_packet_bytes=MAX_PACKET, *, max_store_bytes=2**30, max_entries=MAX_ENTRIES):
        need(type(max_packet_bytes) is int and 16 < max_packet_bytes <= MAX_PACKET
             and type(max_store_bytes) is int and 0 < max_store_bytes <= 2**30
             and type(max_entries) is int and 0 < max_entries <= MAX_ENTRIES,
             "Explicit bounded pilot packet/store/entry limits required")
        supplied = Path(root)
        need(not supplied.is_symlink() and not getattr(supplied, "is_junction", lambda: False)(),
             "Cache root cannot be a link")
        need(not supplied.exists() or not getattr(supplied.lstat(), "st_file_attributes", 0) & 0x400,
             "Cache root cannot be a reparse point")
        self.root = supplied.resolve()
        self.maximum, self.store_maximum, self.entries_maximum = max_packet_bytes, max_store_bytes, max_entries
        self.lock_bytes = len(canonical(dict(schema=LOCK_SCHEMA, pid="0"*20, nonce="0"*32)))
        self.marker = dict(schema="cat-exact-packet-store/1", max_packet_bytes=max_packet_bytes,
            max_store_bytes=max_store_bytes, max_entries=max_entries,
            publication_reserve_bytes=self.lock_bytes,
            fresh_export_qualified=False, quality_certified=False)
        need(len(canonical(self.marker))+self.lock_bytes <= max_store_bytes,
             "Owned cache marker/publication reserve exceeds storage quota")
        self.root.mkdir(parents=True, exist_ok=True)
        marker = self.root/MARKER
        if not marker.exists():
            need(not any(self.root.iterdir()), "Existing nonempty cache root is not owned")
            _write(marker, canonical(self.marker))
        self._marker()

    def _safe(self, path):
        need(path.resolve().is_relative_to(self.root) and not path.is_symlink()
             and not getattr(path, "is_junction", lambda: False)(), "Cache path/link escapes owned root")
        if path.exists():
            need(not getattr(path.lstat(), "st_file_attributes", 0) & 0x400,
                 "Cache entry is a reparse point")
        return path

    def _marker(self):
        path = self._safe(self.root/MARKER)
        need(_json(path) == self.marker and path.stat().st_size+self.lock_bytes <= self.store_maximum,
             "Cache schema or pinned storage limits changed")

    def _entry(self, key):
        prefix = self._safe(self.root/key["sha256"][:2])
        return self._safe(prefix/key["sha256"])

    def _receipt(self, entry, key=None):
        need(entry.is_dir() and {p.name for p in entry.iterdir()} == {"payload.bin", "receipt.json"},
             "Cache entry is incomplete or contains unknown files")
        receipt_path, payload = self._safe(entry/"receipt.json"), self._safe(entry/"payload.bin")
        value = _json(receipt_path)
        need(type(value) is dict and set(value) == {"schema", "key", "proof", "bytes", "sha256"}
             and value["schema"] == "cat-exact-packet-entry/1", "Unknown cache entry schema")
        stored = key_value(value["key"])
        need(entry.name == stored["sha256"] and (key is None or canonical(stored) == canonical(key)),
             "Stored dependency key differs")
        need(type(value["bytes"]) is int and 8 < value["bytes"] <= self.maximum
             and payload.is_file() and payload.stat().st_size == value["bytes"], "Stored packet extent differs")
        proof_value(value["proof"], stored, value["sha256"])
        return value, payload

    @contextmanager
    def _publication(self):
        path = self._safe(self.root/"PUBLISH.lock")
        token = canonical(dict(schema=LOCK_SCHEMA, pid=str(os.getpid()).zfill(20), nonce=uuid.uuid4().hex))
        need(len(token) == self.lock_bytes, "Fixed publication reserve contract changed")
        _write(path, token)  # Existing/foreign locks refuse; no stale-lock removal.
        primary = None
        try:
            yield token
        except BaseException as error:
            primary = error
            raise
        finally:
            try:
                self._lock_owned(token)
                path.unlink()
            except BaseException as error:
                if primary is not None: primary.add_note("Packet publication lock: "+repr(error))
                else: raise

    def _lock_owned(self, token):
        path = self._safe(self.root/"PUBLISH.lock")
        need(path.is_file() and path.stat().st_size == len(token), "Packet publication lock ownership changed")
        with path.open("rb") as stream:
            need(stream.read(len(token)+1) == token, "Packet publication lock ownership changed")

    def _usage(self, lock_token):
        self._lock_owned(lock_token)
        total, entries = (self.root/MARKER).stat().st_size+self.lock_bytes, 0
        for prefix in self.root.iterdir():
            if prefix.name in (MARKER, "PUBLISH.lock"):
                continue
            self._safe(prefix)
            need(prefix.is_dir() and hex_string(prefix.name, 2), "Unknown cache-root entry")
            for entry in prefix.iterdir():
                self._safe(entry)
                need(hex_string(entry.name, 64) and entry.name.startswith(prefix.name), "Unknown cache key directory")
                value, payload = self._receipt(entry)
                total += payload.stat().st_size + (entry/"receipt.json").stat().st_size
                entries += 1
                need(entries <= self.entries_maximum and total <= self.store_maximum, "Existing cache exceeds pinned quota")
        return total, entries

    def read(self, key_record):
        self._marker()
        key = key_value(key_record)
        entry = self._entry(key)
        if not entry.exists():
            return None
        value, path = self._receipt(entry, key)
        with path.open("rb") as stream:
            packet = stream.read(self.maximum+1)
        need(len(packet) == value["bytes"] and sha(packet) == value["sha256"], "Stored packet content SHA256 differs")
        packet_format(packet, key["kind"], self.maximum)
        return packet

    def publish(self, key_record, packet, proof):
        self._marker()
        key = key_value(key_record)
        packet_format(packet, key["kind"], self.maximum)
        packet_sha = sha(packet)
        proof = proof_value(proof, key, packet_sha)
        with self._publication() as token:
            return self._publish(key, packet, proof, packet_sha, token)

    def _publish(self, key, packet, proof, packet_sha, lock_token):
        entry = self._entry(key)
        if entry.exists():
            need(self.read(key) == packet, "Existing immutable key has different packet bytes")
            return dict(reused=True, bytes=len(packet), sha256=packet_sha)
        value = dict(schema="cat-exact-packet-entry/1", key=key, proof=proof,
            bytes=len(packet), sha256=packet_sha)
        raw = canonical(value)
        need(len(raw) <= MAX_JSON, "Cache receipt exceeds2MiB")
        total, count = self._usage(lock_token)
        need(count+1 <= self.entries_maximum and total+len(packet)+len(raw) <= self.store_maximum,
             "Publication exceeds pinned cache quota")
        entry.parent.mkdir(exist_ok=True)
        entry.mkdir()  # Exclusive ownership; incomplete entries are never a miss.
        _write(entry/"payload.bin", packet)
        pending = entry/"receipt.pending"
        _write(pending, raw)
        pending.rename(entry/"receipt.json")  # Last publication record, after both fsyncs.
        need(self.read(key) == packet, "Published exact packet failed readback")
        return dict(reused=False, bytes=len(packet), sha256=packet_sha)
