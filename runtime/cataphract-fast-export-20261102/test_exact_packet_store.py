"""Exact cache byte/evidence controls only; no render/fresh-export qualification."""
import copy
import hashlib
import json
from pathlib import Path
import struct
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch
import zlib

import exact_packet_store as subject


def key(kind="color", context="first"):
    value = dict(schema="cat-component-packet-key/1", kind=kind, dependencies=dict(context=context))
    return dict(value, sha256=subject.sha(subject.canonical(value)))


def packet(kind="color", content=None):
    body = content if content is not None else (bytes(24) if kind == "color" else bytes([0, 149]))
    compressor = zlib.compressobj(6, zlib.DEFLATED, -15)
    header = struct.pack("<4s6H", b"CLY1", 2, 1, 10, 12, 2, 0) if kind == "color" \
        else struct.pack("<4s2H", b"CSH1", 2, 1)
    return header+compressor.compress(body)+compressor.flush()


def proof(k, data):
    return dict(schema="cat-packet-cache-proof/1", complete=True, inputs_verified=True,
        source_verified=True, ownership_closed=True, packet_sha256=subject.sha(data),
        dependency_sha256=k["sha256"], producer_ref="a"*40)


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)/"owned"
        self.store = subject.ExactPacketStore(self.root)

    def entry(self, k):
        return self.root/k["sha256"][:2]/k["sha256"]

    def test_exact_color_and_shadow_bytes_roundtrip(self):
        for kind in ("color", "shadow"):
            k, data = key(kind), packet(kind)
            self.assertIsNone(self.store.read(k))
            self.assertFalse(self.store.publish(k, data, proof(k, data))["reused"])
            self.assertEqual(self.store.read(k), data)
            self.assertEqual(set(p.name for p in self.entry(k).iterdir()), {"payload.bin", "receipt.json"})
        self.assertFalse(self.store.marker["quality_certified"])
        self.assertFalse(self.store.marker["fresh_export_qualified"])

    def test_actual_maintained_color_encoder_bytes_are_reused_unchanged(self):
        import numpy as np
        from native_packet import encode
        rgba = np.array([[[.2, .1, .05, 1.], [.5, .3, .1, 1.]]], dtype=np.float32)
        depth = np.full((1, 2), 3., np.float32)
        team = np.full((1, 2), .25, np.float32)
        data, info = encode(rgba, depth, team, origin=(12, 14), compression_level=1)
        self.assertEqual((info["scale"], info["x"], info["y"]), (2, 12, 14))
        k = key()
        self.store.publish(k, data, proof(k, data))
        self.assertEqual(self.store.read(k), data)

    def test_same_exact_packet_reuses_across_producer_refs_without_overwrite(self):
        k, data = key(), packet()
        p = proof(k, data)
        self.store.publish(k, data, p)
        receipt = self.entry(k)/"receipt.json"
        before = receipt.read_bytes()
        p["producer_ref"] = "b"*40
        self.assertTrue(self.store.publish(k, data, p)["reused"])
        self.assertEqual(receipt.read_bytes(), before)

    def test_key_changes_make_a_miss_but_resealed_key_change_cannot_read_original(self):
        k, data = key(), packet()
        self.store.publish(k, data, proof(k, data))
        self.assertIsNone(self.store.read(key(context="different")))
        changed = copy.deepcopy(k); changed["dependencies"]["context"] = "different"
        with self.assertRaisesRegex(ValueError, "seal differs"): self.store.read(changed)

    def test_corrupt_payload_is_refused_not_treated_as_missing(self):
        k, data = key(), packet()
        self.store.publish(k, data, proof(k, data))
        path = self.entry(k)/"payload.bin"
        changed = bytearray(data); changed[-1] ^= 1; path.write_bytes(changed)
        with self.assertRaisesRegex(ValueError, "SHA256 differs"): self.store.read(k)
        with self.assertRaises(ValueError): self.store.publish(k, data, proof(k, data))

    def test_unknown_entry_proof_and_key_schemas_refuse(self):
        k, data = key(), packet()
        self.store.publish(k, data, proof(k, data))
        path = self.entry(k)/"receipt.json"
        original = json.loads(path.read_text())
        for location in ("entry", "proof", "key"):
            row = copy.deepcopy(original)
            (row if location == "entry" else row[location])["schema"] = "unknown"
            path.write_text(json.dumps(row))
            with self.subTest(location=location), self.assertRaises(ValueError): self.store.read(k)
        path.write_text(json.dumps(original))
        self.assertEqual(self.store.read(k), data)

    def test_closed_complete_evidence_is_required_before_any_entry_creation(self):
        k, data = key(), packet()
        for field in ("complete", "inputs_verified", "source_verified", "ownership_closed"):
            p = proof(k, data); p[field] = False
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "Complete matching"):
                self.store.publish(k, data, p)
        for field, value in (("packet_sha256", "f"*64), ("dependency_sha256", "e"*64),
                ("producer_ref", "../escape")):
            p = proof(k, data); p[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError): self.store.publish(k, data, p)
        self.assertEqual(list(self.root.iterdir()), [self.root/subject.MARKER])

    def test_truncated_trailing_wrong_header_and_decoded_extent_refuse(self):
        for kind in ("color", "shadow"):
            k = key(kind)
            original = packet(kind)
            bad = [original[:-1], original+b"trailing", packet(kind, b"too short"),
                original[:4]+bytes(4)+original[8:], b"WRNG"+original[4:]]
            for data in bad:
                with self.subTest(kind=kind, packet=data), self.assertRaises(ValueError):
                    self.store.publish(k, data, proof(k, data))

    def test_incomplete_publication_is_refused_and_keeps_failed_evidence(self):
        k, data = key(), packet()
        real = subject._write
        def interrupted(path, raw):
            if path.name == "receipt.pending": raise OSError("interrupted metadata")
            return real(path, raw)
        with patch.object(subject, "_write", interrupted), self.assertRaisesRegex(OSError, "interrupted"):
            self.store.publish(k, data, proof(k, data))
        self.assertTrue((self.entry(k)/"payload.bin").is_file())
        with self.assertRaisesRegex(ValueError, "incomplete"): self.store.read(k)
        with self.assertRaises(ValueError): self.store.publish(k, data, proof(k, data))

    def test_receipt_is_published_last_after_both_file_flushes(self):
        k, data = key(), packet()
        events = []
        real_sync, real_rename = subject.os.fsync, Path.rename
        def sync(fd): events.append("sync"); return real_sync(fd)
        def renamed(path, target):
            events.append("publish")
            self.assertEqual(events, ["sync", "sync", "sync", "publish"])
            return real_rename(path, target)
        with patch.object(subject.os, "fsync", sync), patch.object(Path, "rename", renamed):
            self.store.publish(k, data, proof(k, data))

    def test_same_key_different_valid_packet_is_not_overwritten(self):
        k, data = key(), packet()
        self.store.publish(k, data, proof(k, data))
        changed = packet(content=bytes([1])*24)
        with self.assertRaisesRegex(ValueError, "different packet bytes"):
            self.store.publish(k, changed, proof(k, changed))
        self.assertEqual(self.store.read(k), data)

    def test_storage_quota_and_entry_limit_refuse_without_new_entry(self):
        for options in (dict(max_store_bytes=500), dict(max_entries=1)):
            with tempfile.TemporaryDirectory() as directory:
                store = subject.ExactPacketStore(Path(directory)/"owned", **options)
                k, data = key(), packet()
                if options.get("max_entries") == 1:
                    store.publish(k, data, proof(k, data)); k = key(context="next")
                with self.assertRaisesRegex(ValueError, "quota"): store.publish(k, data, proof(k, data))
                self.assertFalse(store._entry(k).exists())

    def test_marker_limits_are_pinned_and_foreign_nonempty_roots_refuse(self):
        with self.assertRaisesRegex(ValueError, "pinned storage"):
            subject.ExactPacketStore(self.root, max_store_bytes=500)
        foreign = Path(self.temporary.name)/"foreign"; foreign.mkdir(); (foreign/"original").write_text("source")
        with self.assertRaisesRegex(ValueError, "not owned"): subject.ExactPacketStore(foreign)
        self.assertEqual((foreign/"original").read_text(), "source")

    def test_existing_and_replaced_publication_locks_refuse_without_deleting_foreign_bytes(self):
        k, data = key(), packet()
        path = self.root/"PUBLISH.lock"
        path.write_bytes(b"another owner")
        with self.assertRaises(FileExistsError): self.store.publish(k, data, proof(k, data))
        self.assertEqual(path.read_bytes(), b"another owner")
        path.unlink()
        with self.assertRaisesRegex(ValueError, "lock ownership changed"):
            with self.store._publication(): path.write_bytes(b"replacement")
        self.assertEqual(path.read_bytes(), b"replacement")

    def test_a_second_writer_cannot_race_the_quota_snapshot(self):
        k, data = key(), packet()
        other = subject.ExactPacketStore(self.root)
        with self.store._publication():
            with self.assertRaises(FileExistsError): other.publish(k, data, proof(k, data))
        self.assertFalse((self.root/"PUBLISH.lock").exists())
        self.assertIsNone(other.read(k))

    def test_path_escape_and_symlink_or_junction_refuse(self):
        k = key(); k["sha256"] = "../escape"
        with self.assertRaises(ValueError): self.store.read(k)
        k = key()
        prefix = self.root/k["sha256"][:2]
        prefix.mkdir()
        with patch.object(Path, "is_symlink", lambda path: path == prefix):
            with self.assertRaisesRegex(ValueError, "path/link"): self.store.read(k)

    def test_lstat_reparse_attributes_refuse_even_without_is_junction_support(self):
        # API boundary only: no real junction is created. Python3.11 has no
        # Path.is_junction and stat() follows the target, unlike lstat().
        actual = Path.lstat
        def reparse(path, *args, **options):
            value = actual(path, *args, **options)
            return SimpleNamespace(st_mode=value.st_mode, st_file_attributes=0x400)
        with patch.object(Path, "is_junction", lambda path: False, create=True), \
                patch.object(Path, "lstat", reparse):
            with self.assertRaisesRegex(ValueError, "reparse"):
                self.store._safe(self.root/subject.MARKER)
            with self.assertRaisesRegex(ValueError, "link|reparse"):
                subject.ExactPacketStore(self.root)


if __name__ == "__main__": unittest.main()
