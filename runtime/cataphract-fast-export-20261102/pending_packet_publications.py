"""Stage exact misses until full input/source/backend/pool/owner closure.

This single-owner spool never deletes failed evidence. It does not certify
native pixel quality or a fresh-unit deadline. Allocated storage admission for
both pending files and the cache remains the caller's separate responsibility.
"""
import json
import os
from pathlib import Path
import threading
import uuid

from exact_packet_store import (ExactPacketStore, MAX_JSON, canonical, hex_string,
    key_value, need, packet_format, sha)

MAX_PACKETS = 592
MAX_BYTES = 256 * 2**20
CLOSURE_SCHEMA = "cat-pending-packet-closure/1"


def closed_value(value):
    flags = ("complete", "inputs_verified", "source_verified", "backend_closed",
             "pool_closed", "ownership_closed")
    need(type(value) is dict and set(value) == {"schema", "producer_ref", *flags}
         and value["schema"] == CLOSURE_SCHEMA and all(value[key] is True for key in flags)
         and hex_string(value["producer_ref"], 40),
         "Complete input/source/backend/pool/owner closure evidence required")
    return json.loads(canonical(value))


def _write(path, data):
    with path.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def _json(path):
    need(path.is_file() and 0 < path.stat().st_size <= MAX_JSON, "Bounded pending JSON required")
    def unique(pairs):
        result = {}
        for key, value in pairs:
            need(key not in result, "Duplicate pending JSON property")
            result[key] = value
        return result
    with path.open("rb") as stream:
        raw = stream.read(MAX_JSON+1)
    need(len(raw) <= MAX_JSON, "Pending JSON grew beyond its bound")
    return json.loads(raw.decode("utf8"), object_pairs_hook=unique,
        parse_constant=lambda value: need(False, "Nonfinite pending JSON"))


class DeferredPacketPublications:
    """Process-local exclusive staging; existing nonempty roots never resume.

    Every staged entry is read/hashed/formatted before the first publication;
    each is read/hashed/formatted again immediately before ExactPacketStore.
    The owned tree excludes hostile concurrent namespace mutation. A later
    cache failure can leave already-verified entries published; it never causes
    pending evidence deletion or weakens the cache's immutable-entry rules.
    """
    def __init__(self, store, owned_pending_directory, max_packets=MAX_PACKETS,
                 max_bytes=MAX_BYTES):
        need(isinstance(store, ExactPacketStore), "ExactPacketStore publication boundary required")
        need(type(max_packets) is int and 0 < max_packets <= MAX_PACKETS
             and type(max_bytes) is int and 0 < max_bytes <= MAX_BYTES,
             "Explicit bounded pending packet/byte limits required")
        supplied = Path(owned_pending_directory)
        need(not supplied.is_symlink() and not getattr(supplied, "is_junction", lambda: False)()
             and (not supplied.exists() or not getattr(supplied.lstat(), "st_file_attributes", 0) & 0x400),
             "Pending root cannot be a link/reparse point")
        self.root = supplied.resolve()
        need(not self.root.is_relative_to(store.root) and not store.root.is_relative_to(self.root),
             "Pending and cache roots must be disjoint")
        self.store, self.maximum, self.bytes_maximum = store, max_packets, max_bytes
        self._entries, self._sealed, self._lock = {}, False, threading.RLock()
        self.root.mkdir(parents=True, exist_ok=True)
        need(not any(self.root.iterdir()), "Existing nonempty pending root is not owned")
        stat = self.root.stat(); self._identity = (stat.st_dev, stat.st_ino)
        self.marker = dict(schema="cat-pending-packet-spool/1", nonce=uuid.uuid4().hex,
            max_packets=max_packets, max_bytes=max_bytes, max_packet_bytes=store.maximum,
            fresh_export_qualified=False, quality_certified=False)
        raw = canonical(self.marker)
        need(len(raw) <= max_bytes, "Pending marker exceeds byte quota")
        _write(self.root/"PENDING.json", raw)
        self._inventory()

    def _safe(self, path):
        need(path.resolve().is_relative_to(self.root) and not path.is_symlink()
             and not getattr(path, "is_junction", lambda: False)(),
             "Pending path/link escapes owned root")
        if path.exists():
            stat = path.lstat()
            need(not getattr(stat, "st_file_attributes", 0) & 0x400,
                 "Pending entry is a reparse point")
            need(not path.is_file() or stat.st_nlink == 1, "Pending file has foreign hard links")
        return path

    def _inventory(self):
        root = self._safe(self.root); stat = root.stat()
        need((stat.st_dev, stat.st_ino) == self._identity, "Pending root ownership changed")
        marker = self._safe(root/"PENDING.json")
        need(_json(marker) == self.marker, "Pending schema or pinned limits changed")
        need({path.name for path in root.iterdir()} == {"PENDING.json", *self._entries},
             "Pending root contains unknown or incomplete entries")
        total = marker.stat().st_size
        for name, expected in self._entries.items():
            value, _ = self._entry(name)
            need(sha(canonical(value)) == expected, "Pending receipt changed since staging")
            total += value["bytes"] + self._safe(root/name/"receipt.json").stat().st_size
        need(len(self._entries) <= self.maximum and total <= self.bytes_maximum,
             "Pending spool exceeds pinned quota")
        return total

    def _entry(self, name):
        entry = self._safe(self.root/name)
        need(entry.is_dir() and {path.name for path in entry.iterdir()} == {"payload.bin", "receipt.json"},
             "Pending entry is incomplete or contains unknown files")
        receipt, payload = self._safe(entry/"receipt.json"), self._safe(entry/"payload.bin")
        value = _json(receipt)
        need(type(value) is dict and set(value) == {"schema", "key", "bytes", "sha256"}
             and value["schema"] == "cat-pending-packet-entry/1", "Unknown pending entry schema")
        key = key_value(value["key"])
        need(name == key["sha256"] and hex_string(value["sha256"], 64)
             and type(value["bytes"]) is int and 8 < value["bytes"] <= self.store.maximum
             and payload.is_file() and payload.stat().st_size == value["bytes"],
             "Pending dependency identity or packet extent differs")
        return value, payload

    def _packet(self, name):
        value, payload = self._entry(name)
        need(sha(canonical(value)) == self._entries[name], "Pending receipt changed since staging")
        with payload.open("rb") as stream:
            packet = stream.read(self.store.maximum+1)
        need(len(packet) == value["bytes"] and sha(packet) == value["sha256"],
             "Pending packet content SHA256 differs")
        packet_format(packet, value["key"]["kind"], self.store.maximum)
        return value, packet

    def add(self, key, exact_packet):
        with self._lock:
            need(not self._sealed, "Closed pending spool cannot accept more packets")
            key = key_value(key)
            packet_format(exact_packet, key["kind"], self.store.maximum)
            total, name = self._inventory(), key["sha256"]
            if name in self._entries:
                _, old = self._packet(name)
                need(old == exact_packet, "Duplicate pending key has conflicting packet bytes")
                return dict(sha256=sha(old), bytes=len(old), reused=True)
            value = dict(schema="cat-pending-packet-entry/1", key=key,
                bytes=len(exact_packet), sha256=sha(exact_packet))
            raw = canonical(value)
            need(len(raw) <= MAX_JSON and len(self._entries)+1 <= self.maximum
                 and total+len(raw)+len(exact_packet) <= self.bytes_maximum,
                 "Staging exceeds pinned pending quota")
            entry = self._safe(self.root/name); entry.mkdir()
            _write(entry/"payload.bin", exact_packet)
            pending = entry/"receipt.pending"; _write(pending, raw)
            pending.rename(entry/"receipt.json")
            self._entries[name] = sha(raw)  # Retain seals, not up to256MiB of full key JSON.
            need(self._packet(name)[1] == exact_packet, "Staged packet failed exact readback")
            return dict(sha256=value["sha256"], bytes=value["bytes"], reused=False)

    def publish(self, closed_evidence):
        with self._lock:
            evidence = closed_value(closed_evidence)
            self._inventory()
            for name in self._entries:
                self._packet(name)  # Validate complete spool before the first cache write.
            self._sealed = True
            result = []
            for name in self._entries:
                value, packet = self._packet(name)
                proof = dict(schema="cat-packet-cache-proof/1", complete=True,
                    inputs_verified=True, source_verified=True, ownership_closed=True,
                    packet_sha256=value["sha256"], dependency_sha256=name,
                    producer_ref=evidence["producer_ref"])
                result.append(dict(dependency_sha256=name,
                    publication=self.store.publish(value["key"], packet, proof)))
                del packet
            return result
