"""Finite baseline extraction/refusal controls; no original bank writes."""
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("finite_bank_reference_tested", HERE / "bank_reference.py")
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="cat-bank-reference-test-")
        self.root = Path(self.temp.name).resolve()
        self.bank = self.root / "_work/cataphract-full-variants-20261028/bank_measured_pilot_1/lance_walk"
        self.bank.mkdir(parents=True)
        self.out = self.root / "_work/result"
        self.policy = self.root / "policy.json"
        self.frozen = self.root / "frozen"
        self.frozen.mkdir()
        self.config = self.root / "config.json"
        self.exceptions = self.root / "exceptions.json"
        self.ref = b.load_reference()  # Actual unchanged authoritative index reader.
        self.catalog = b.read_json(b.FROZEN / "inputs.json")
        exceptions = b.read_json(b.EXCEPTIONS)
        self.write(self.frozen / "inputs.json", self.catalog)
        self.write(self.exceptions, exceptions)
        self.write(self.config, dict(canvas=dict(width=384, height=384, pivot_px=[192, 144])))
        self.keys = b.parts(self.catalog, exceptions)
        self.recipe = dict(producer_commit=b.CORE,
            action=next(v for v in self.catalog["actions"] if v["action"] == "lance_walk"))
        self.write(self.bank / "recipe.json", self.recipe)
        self.write(self.bank / "progress.json", dict(producer_commit=b.CORE, action="lance_walk",
            complete=False, phases_done=103, phases_total=128))
        qualification = self.root / "qualification.json"
        self.write(qualification, dict(schema="historical-only"))
        self.policy_value = dict(schema="cat-low-memory-action-attempt/1", core=b.CORE,
            source_ref=b.POLICY_REF, action="lance_walk", phase_begin=96, phase_end=97,
            implementation="frozen-all-tiles-clean-cache-v1", loop_order="phase-then-face-then-group",
            per_stream_slot="phase*8+face", frozen_recipe=self.ref.pin(self.bank / "recipe.json"),
            native_qualification=self.ref.pin(qualification),
            source_files={f"runtime/old_{i}.py": hashlib.sha256(b"historical\n").hexdigest() for i in range(8)})
        self.write(self.policy, self.policy_value)
        for key in self.keys:
            values = [(b"CSH1" if key.startswith("shadow_") else b"CLY1") + bytes([face]) * 12 for face in range(8)]
            (self.bank / (key + ".bin.partial")).write_bytes(b"".join(values))
            index = bytearray(103 * 8 * 44)
            for face, value in enumerate(values):
                start = (768 + face) * 44
                index[start:start + 44] = struct.pack("<qI", face * 16, len(value)) + hashlib.sha256(value).digest()
            (self.bank / (key + ".idx.partial")).write_bytes(index)
        self.source = self.root / "source.py"
        self.source.write_bytes(b"unchanged\n")
        self.patches = [patch.object(b, "ROOT", self.root), patch.object(b, "FROZEN", self.frozen),
            patch.object(b, "CONFIG", self.config), patch.object(b, "EXCEPTIONS", self.exceptions),
            patch.object(b, "RECIPE_SHA", self.ref.sha(self.bank / "recipe.json")),
            patch.object(b, "PROGRESS_SHA", self.ref.sha(self.bank / "progress.json")),
            patch.object(b, "POLICY_SHA", self.ref.sha(self.policy)),
            patch.object(b.subprocess, "check_output", return_value=b"historical\n"),
            patch.object(b, "allocation_unit", return_value=4096),
            patch.object(b.shutil, "disk_usage", return_value=SimpleNamespace(free=b.RESERVE + b.ALLOCATED_LIMIT))]
        for item in self.patches:
            item.start()
        self.capture = b.FrozenBankReference(self.bank, self.policy, self.out, "a" * 40)
        self.capture.source_proof = lambda: [self.source]

    def tearDown(self):
        for item in reversed(self.patches):
            item.stop()
        self.temp.cleanup()

    @staticmethod
    def write(path, value):
        Path(path).write_text(json.dumps(value), encoding="utf-8")

    def repin_policy(self):
        self.write(self.policy, self.policy_value)
        b.POLICY_SHA = self.ref.sha(self.policy)

    def test_actual_reader_all640_and_baseline_manifest(self):
        # This control uses real packet(), pin(), sha() over an isolated bank.
        with patch.object(self.capture.ref, "packet", wraps=self.capture.ref.packet) as reader:
            result = self.capture.run()
        self.assertEqual(reader.call_count, 1280)  # Preflight and one-at-a-time verified write.
        self.assertTrue(result["complete"] and result["inputs_exact"])
        self.assertEqual(result["encoded_bytes"], 640 * 16)
        self.assertLess(result["predicted_allocated_upper_bytes"], b.ALLOCATED_LIMIT)
        manifest = b.read_json(self.out / "manifest.json")
        self.assertEqual(manifest["schema"], "cat-low-memory-packets/1")
        self.assertEqual(manifest["scenarios"], [dict(action="lance_walk", phases=[96], width=384, height=384, groundY=240)])
        self.assertEqual(len(manifest["packets"]), 640)
        self.assertEqual(sum(row["part"].startswith("shadow_") for row in manifest["packets"]), 48)
        self.assertEqual(len(list(self.out.iterdir())), 642)
        self.assertFalse(manifest["synthetic"])
        self.assertEqual(manifest["provenance"]["freshly_rendered_packets"], 0)
        self.assertEqual(manifest["provenance"]["candidate_packets"], 0)
        self.assertFalse(manifest["provenance"]["quality_qualified"])
        self.assertEqual(result["before"], result["after"])
        self.assertEqual(result["manifest_sha256"], self.ref.sha(self.out / "manifest.json"))
        self.assertEqual(result["native_or_comparator_executions"], 0)

    def test_output_existing_or_escape_refuses(self):
        self.out.mkdir()
        with self.assertRaisesRegex(ValueError, "must not exist"):
            self.capture.run()
        for value in (self.root / "other", self.root / "_work", Path("D:/elsewhere")):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "owned C:"):
                b.output_path(value)

    def test_wrong_bank_refuses_before_source_read(self):
        self.capture.bank = self.root / "other/lance_walk"
        self.capture.source_proof = lambda: self.fail("source read before bank admission")
        with self.assertRaisesRegex(ValueError, "preserved original"):
            self.capture.run()

    def test_corrupt_payload_refused_by_authoritative_reader(self):
        path = self.bank / "shield_01.bin.partial"
        path.write_bytes(b"BROKEN" + path.read_bytes()[6:])
        with self.assertRaisesRegex(AssertionError, "Checkpoint packet hash mismatch"):
            self.capture.run()
        self.assertFalse(self.out.exists())

    def test_shadow_component_magic_is_not_interchangeable(self):
        key = next(v for v in self.keys if v.startswith("shadow_"))
        data, index = self.bank / (key + ".bin.partial"), self.bank / (key + ".idx.partial")
        value = b"CLY1" + bytes(12)
        data.write_bytes(value + data.read_bytes()[16:])
        raw = bytearray(index.read_bytes())
        raw[768 * 44 + 12:769 * 44] = hashlib.sha256(value).digest()
        index.write_bytes(raw)
        with self.assertRaisesRegex(ValueError, "Component/shadow packet magic"):
            self.capture.run()
        self.assertFalse(self.out.exists())

    def test_index_extent_and_offset_bounds(self):
        index = self.bank / "shield_01.idx.partial"
        original = index.read_bytes()
        index.write_bytes(original[:-1])
        with self.assertRaisesRegex(ValueError, "index extent"):
            self.capture.run()
        raw = bytearray(original)
        raw[768 * 44:768 * 44 + 8] = struct.pack("<q", 999999)
        index.write_bytes(raw)
        with self.assertRaises(AssertionError):
            self.capture.run()
        self.assertFalse(self.out.exists())

    def test_missing_or_extra_stream_refuses(self):
        extra = self.bank / "unknown.bin.partial"
        extra.write_bytes(b"CLY1test")
        actual_pin = self.capture.ref.pin
        def no_bank_hash(path):
            self.assertFalse(str(path).endswith(".partial"), "Hashed a non-admitted bank stream")
            return actual_pin(path)
        with patch.object(self.capture.ref, "pin", side_effect=no_bank_hash):
            with self.assertRaisesRegex(ValueError, "all80"):
                self.capture.run()
            extra.unlink()
            # Same160 files, an unknown replacement identity must still refuse
            # before any potentially large bank/data hash.
            original = self.bank / "shield_01.bin.partial"
            original.rename(extra)
            with self.assertRaisesRegex(ValueError, "all80"):
                self.capture.run()
            extra.rename(original)
            (self.bank / "shield_01.idx.partial").unlink()
            with self.assertRaisesRegex(ValueError, "all80"):
                self.capture.run()
        self.assertFalse(self.out.exists())

    def test_metadata_and_policy_refuse_before_output(self):
        for field, value in (("source_ref", "b" * 40), ("phase_begin", 95), ("per_stream_slot", "face")):
            with self.subTest(field=field):
                original = self.policy_value[field]
                self.policy_value[field] = value
                self.repin_policy()
                with self.assertRaisesRegex(ValueError, "Exact phase96"):
                    self.capture.run()
                self.policy_value[field] = original
        self.assertFalse(self.out.exists())

    def test_payload_and_allocation_limits_precede_mkdir(self):
        with patch.object(b, "ENCODED_LIMIT", 1), self.assertRaisesRegex(ValueError, "32MiB"):
            self.capture.run()
        with patch.object(b, "allocation_unit", return_value=2**20), self.assertRaisesRegex(ValueError, "64MiB"):
            self.capture.run()
        self.assertFalse(self.out.exists())

    def test_c_working_reserve_precedes_mkdir(self):
        with patch.object(b.shutil, "disk_usage", return_value=SimpleNamespace(free=b.RESERVE)), self.assertRaisesRegex(ValueError, "working reserve"):
            self.capture.run()
        self.assertFalse(self.out.exists())

    def test_changed_source_keeps_partial_files_without_success_manifest(self):
        original_pin = self.capture.ref.pin
        calls = 0
        def changing(path):
            nonlocal calls
            if Path(path) == self.source:
                calls += 1
                if calls == 2:
                    self.source.write_bytes(b"changed\n")
            return original_pin(path)
        with patch.object(self.capture.ref, "pin", side_effect=changing), self.assertRaisesRegex(ValueError, "bytes changed"):
            self.capture.run()
        self.assertEqual(len(list(self.out.iterdir())), 640)
        self.assertFalse((self.out / "manifest.json").exists())
        self.assertFalse((self.out / "REFERENCE_RECEIPT.json").exists())

    def test_final_committed_source_proof_repeated_before_publication(self):
        proof = unittest.mock.Mock(side_effect=[[self.source], ValueError("final committed source mismatch")])
        self.capture.source_proof = proof
        with self.assertRaisesRegex(ValueError, "final committed source"):
            self.capture.run()
        self.assertEqual(proof.call_count, 2)
        self.assertFalse((self.out / "manifest.json").exists())
        self.assertFalse((self.out / "REFERENCE_RECEIPT.json").exists())

    def test_manifest_write_failure_cannot_leave_complete_receipt(self):
        actual_open = Path.open
        def refusing(path, *args, **kwargs):
            if path == self.out / "manifest.json":
                raise OSError("controlled manifest write failure")
            return actual_open(path, *args, **kwargs)
        with patch.object(Path, "open", refusing), self.assertRaisesRegex(OSError, "controlled manifest"):
            self.capture.run()
        self.assertEqual(len(list(self.out.iterdir())), 640)
        self.assertFalse((self.out / "REFERENCE_RECEIPT.json").exists())

    def test_written_manifest_hash_is_checked_before_complete_receipt(self):
        actual_sha = self.capture.ref.sha
        def changed(path):
            return "0" * 64 if Path(path) == self.out / "manifest.json" else actual_sha(path)
        with patch.object(self.capture.ref, "sha", side_effect=changed), self.assertRaisesRegex(ValueError, "manifest checksum"):
            self.capture.run()
        self.assertTrue((self.out / "manifest.json").is_file())
        self.assertFalse((self.out / "REFERENCE_RECEIPT.json").exists())

    def test_duplicate_json_and_large_metadata_refuse(self):
        path = self.root / "invalid.json"
        path.write_text('{"phase":96,"phase":97}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Duplicate JSON"):
            b.read_json(path)
        with patch.object(b, "JSON_LIMIT", 4), self.assertRaisesRegex(ValueError, "Bounded JSON"):
            b.read_json(path)

    def test_committed_guard_and_optimized_python_refusal(self):
        with patch.object(b.subprocess, "check_output", return_value=b"different\n"), self.assertRaisesRegex(ValueError, "committed bytes"):
            b.committed(self.source, "a" * 40)
        with patch.object(b.sys, "flags", SimpleNamespace(optimize=1)), self.assertRaisesRegex(ValueError, "assertions enabled"):
            b.load_reference()

    def test_original_domain_duplicates_refuse(self):
        catalog = json.loads(json.dumps(self.catalog))
        catalog["shields"][1]["index"] = 0
        with self.assertRaisesRegex(ValueError, "shield identities"):
            b.parts(catalog, b.read_json(self.exceptions))


if __name__ == "__main__":
    unittest.main()
