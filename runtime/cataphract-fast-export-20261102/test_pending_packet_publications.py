"""Pure staging/cache controls; no native-quality or fresh-export proof."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

import pending_packet_publications as subject
from exact_packet_store import ExactPacketStore
from test_exact_packet_store import key, packet


def closed():
    return dict(schema=subject.CLOSURE_SCHEMA, complete=True, inputs_verified=True,
        source_verified=True, backend_closed=True, pool_closed=True,
        ownership_closed=True, producer_ref="a"*40)


class PendingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.store = ExactPacketStore(self.base/"cache")
        self.pending = subject.DeferredPacketPublications(self.store, self.base/"pending")

    def entry(self, k):
        return self.pending.root/k["sha256"]

    def test_add_does_not_publish_and_closed_publish_preserves_exact_bytes(self):
        for kind in ("color", "shadow"):
            k, data = key(kind), packet(kind)
            self.assertFalse(self.pending.add(k, data)["reused"])
            self.assertIsNone(self.store.read(k))
        self.assertEqual(len(self.pending.publish(closed())), 2)
        for kind in ("color", "shadow"):
            self.assertEqual(self.store.read(key(kind)), packet(kind))
            self.assertTrue((self.entry(key(kind))/"payload.bin").is_file())
        self.assertFalse(self.pending.marker["fresh_export_qualified"])
        self.assertFalse(self.pending.marker["quality_certified"])

    def test_each_closure_field_unknown_schema_or_false_refuses_before_cache_write(self):
        k = key(); self.pending.add(k, packet())
        bad = [dict(closed(), schema="unknown"), dict(closed(), producer_ref="x"*40),
               dict(closed(), unknown=True)]
        bad += [dict(closed(), **{field: False}) for field in closed()
                if field not in ("schema", "producer_ref")]
        for value in bad:
            with self.subTest(value=value), patch.object(self.store, "publish") as publish:
                with self.assertRaisesRegex(ValueError, "closure evidence"):
                    self.pending.publish(value)
                publish.assert_not_called()
        self.assertIsNone(self.store.read(k))

    def test_corrupt_later_packet_refuses_before_any_store_write(self):
        a, b = key(), key(context="second")
        self.pending.add(a, packet()); self.pending.add(b, packet())
        path = self.entry(b)/"payload.bin"
        raw = bytearray(path.read_bytes()); raw[-1] ^= 1; path.write_bytes(raw)
        with patch.object(self.store, "publish") as publish:
            with self.assertRaisesRegex(ValueError, "SHA256 differs"):
                self.pending.publish(closed())
            publish.assert_not_called()
        self.assertTrue(path.exists()); self.assertIsNone(self.store.read(a))

    def test_unknown_or_resealed_tampered_receipt_and_incomplete_entry_refuse(self):
        k = key(); self.pending.add(k, packet()); path = self.entry(k)/"receipt.json"
        original = path.read_bytes(); value = json.loads(original)
        for change in (dict(value, schema="unknown"), dict(value, sha256="0"*64)):
            path.write_bytes(subject.canonical(change))
            with patch.object(self.store, "publish") as publish:
                with self.assertRaises(ValueError): self.pending.publish(closed())
                publish.assert_not_called()
        path.write_bytes(original); path.rename(path.with_name("receipt.pending"))
        with self.assertRaisesRegex(ValueError, "incomplete"): self.pending.publish(closed())
        self.assertTrue(path.with_name("receipt.pending").exists())

    def test_duplicate_exact_is_idempotent_but_conflicting_bytes_refuse(self):
        k = key(); self.pending.add(k, packet())
        self.assertTrue(self.pending.add(k, packet())["reused"])
        with self.assertRaisesRegex(ValueError, "conflicting"):
            self.pending.add(k, packet(content=bytes([1])*24))
        self.assertEqual(len(self.pending.publish(closed())), 1)
        with self.assertRaisesRegex(ValueError, "Closed pending"):
            self.pending.add(key(context="later"), packet())

    def test_packet_entry_and_total_byte_caps_refuse_before_new_directory(self):
        spool = subject.DeferredPacketPublications(self.store, self.base/"one", max_packets=1)
        spool.add(key(), packet())
        with self.assertRaisesRegex(ValueError, "quota"): spool.add(key(context="extra"), packet())
        tiny = subject.DeferredPacketPublications(self.store, self.base/"tiny", max_bytes=512)
        with self.assertRaisesRegex(ValueError, "quota"): tiny.add(key(), packet())
        self.assertEqual({p.name for p in tiny.root.iterdir()}, {"PENDING.json"})
        for args in (dict(max_packets=593), dict(max_bytes=257*2**20)):
            with self.assertRaises(ValueError):
                subject.DeferredPacketPublications(self.store, self.base/"invalid", **args)

    def test_nonempty_root_disjoint_storage_and_unknown_files_refuse(self):
        with self.assertRaisesRegex(ValueError, "nonempty"):
            subject.DeferredPacketPublications(self.store, self.pending.root)
        with self.assertRaisesRegex(ValueError, "disjoint"):
            subject.DeferredPacketPublications(self.store, self.store.root/"pending")
        (self.pending.root/"foreign.txt").write_text("preserve")
        with self.assertRaisesRegex(ValueError, "unknown"):
            self.pending.add(key(), packet())
        self.assertTrue((self.pending.root/"foreign.txt").exists())

    def test_actual_receipt_file_length_is_counted_against_quota(self):
        spool = subject.DeferredPacketPublications(self.store, self.base/"receipt-quota", max_bytes=1400)
        spool.add(key(), packet())
        path = spool.root/key()["sha256"]/"receipt.json"
        path.write_bytes(path.read_bytes()+b" "*1400)
        with patch.object(self.store, "publish") as publish:
            with self.assertRaisesRegex(ValueError, "quota"): spool.publish(closed())
            publish.assert_not_called()

    def test_symlink_reparse_and_foreign_hardlink_refuse(self):
        k = key(); self.pending.add(k, packet()); path = self.entry(k)/"payload.bin"
        original = Path.lstat
        def reparse(value, *args, **kwargs):
            result = original(value, *args, **kwargs)
            if value == path:
                return SimpleNamespace(st_file_attributes=0x400, st_mode=result.st_mode,
                    st_nlink=result.st_nlink, st_size=result.st_size)
            return result
        with patch.object(Path, "lstat", reparse):
            with self.assertRaisesRegex(ValueError, "reparse"): self.pending.publish(closed())
        def hardlink(value, *args, **kwargs):
            result = original(value, *args, **kwargs)
            if value == path:
                return SimpleNamespace(st_file_attributes=0, st_mode=result.st_mode,
                    st_nlink=2, st_size=result.st_size)
            return result
        # Actual hard-link creation is denied by this environment. This is an
        # explicit lstat adapter negative, not an OS hard-link integration test.
        with patch.object(Path, "lstat", hardlink):
            with self.assertRaisesRegex(ValueError, "hard links"): self.pending.publish(closed())
        with patch.object(Path, "is_symlink", lambda value: value == path):
            with self.assertRaisesRegex(ValueError, "path/link"): self.pending.publish(closed())

    def test_partial_write_failure_preserves_files_and_refuses_later_use(self):
        original = subject._write
        def fail_receipt(path, data):
            if path.name == "receipt.pending": raise OSError("injected write failure")
            original(path, data)
        with patch.object(subject, "_write", side_effect=fail_receipt):
            with self.assertRaisesRegex(OSError, "injected"): self.pending.add(key(), packet())
        self.assertTrue((self.entry(key())/"payload.bin").is_file())
        with self.assertRaisesRegex(ValueError, "unknown or incomplete"):
            self.pending.publish(closed())
        self.assertIsNone(self.store.read(key()))

    def test_store_failure_never_deletes_pending_or_weakens_store_cap(self):
        self.pending.add(key(), packet())
        before = copy.deepcopy(self.store.marker)
        with patch.object(self.store, "publish", side_effect=ValueError("store refused")):
            with self.assertRaisesRegex(ValueError, "store refused"): self.pending.publish(closed())
        self.assertEqual(self.store.marker, before)
        self.assertTrue((self.entry(key())/"receipt.json").exists())
        self.assertEqual(len(self.pending.publish(closed())), 1)


if __name__ == "__main__":
    unittest.main()
