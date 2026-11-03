"""Oracle-file and real scope lifecycle controls; no Blender/native run."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import metadata_option as subject
import native_image_metadata as actual_metadata
import test_native_image_metadata as fixtures


def fixture_catalog():
    # Tiny fake payload qualification is explicitly a unit fixture, not proof.
    value = fixtures.catalog(fixtures.Image())
    return actual_metadata.QualifiedMetadata(value.keys, value.dimensions, value.decoder,
        dict(fixture_only=True), _token=actual_metadata._SEAL)


class OptionTests(unittest.TestCase):
    def references(self, root):
        directory = root/"oracle"
        directory.mkdir()
        path = directory/"ORACLE.json"
        path.write_text(json.dumps(dict(source_ref="a"*40)), encoding="utf-8")
        result = dict(execution_inputs=dict(source_ref="a"*40), close_errors=[], error=None,
                      render_calls=0, installed=False, inventory=dict(roles=dict(core=12, horse=6, shield=60)))
        path.with_name("RESULT.json").write_text(json.dumps(result), encoding="utf-8")
        return path

    def test_default_off_never_reads_qualifies_or_patches(self):
        with patch.object(subject, "read_reference", side_effect=AssertionError("OFF must not read")):
            option = subject.MetadataOption(None, work_root=Path("unused"))
            option.activate(None, None, decoder=None, identity=None, native_path=None, image_path=None)
            option.finish()
        self.assertFalse(option.report()["enabled"])
        self.assertIsNone(option.scope)

    def test_failed_durable_write_preserves_previous_receipt(self):
        option = subject.MetadataOption(None, work_root=Path("unused"))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"metadata.json"
            path.write_bytes(b"previous receipt")
            with patch.object(os, "fsync", side_effect=OSError("durable write failed")):
                with self.assertRaisesRegex(OSError, "durable write failed"):
                    option.publish(path)
            self.assertEqual(path.read_bytes(), b"previous receipt")

    def test_bounded_original_oracle_qualification_and_both_raw_file_bookends(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory);path = self.references(root);catalog = fixture_catalog()
            with patch.object(subject.QualifiedMetadata, "from_oracle", return_value=catalog) as qualify:
                option = subject.MetadataOption(path, work_root=root)
            qualify.assert_called_once()
            option.verify_references("before_constructor");option.finish()
            receipt = option.report()
            option.publish(root/"metadata.json")
            self.assertEqual(json.loads((root/"metadata.json").read_text()), receipt)
            self.assertFalse((root/"metadata.json.tmp").exists())
            self.assertEqual(len(receipt["reference_files"]), 2)
            self.assertEqual([row["stage"] for row in receipt["reference_bookends"]],
                             ["before_constructor", "after_source_and_image_bookends"])
            for value in receipt["reference_files"].values():
                self.assertEqual(len(value["sha256"]), 64)
            path.write_text(path.read_text()+" ")
            with self.assertRaisesRegex(ExceptionGroup, "metadata close"):
                option.finish()

    def test_invalid_proof_paths_and_oversize_refuse_before_activation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory);path = self.references(root)
            with self.assertRaisesRegex(ValueError, "under project work"):
                subject.MetadataOption(path, work_root=root/"different")
            result_path = path.with_name("RESULT.json")
            result = json.loads(result_path.read_text());result["close_errors"] = ["missing bookend"]
            result_path.write_text(json.dumps(result))
            with patch.object(subject.QualifiedMetadata, "from_oracle", side_effect=AssertionError("Bad proof must stop")):
                with self.assertRaisesRegex(ValueError, "unmodified"):
                    subject.MetadataOption(path, work_root=root)
            with patch.object(subject, "MAX_JSON", 3):
                with self.assertRaisesRegex(ValueError, "Bounded"):
                    subject.read_reference(path)

    def test_real_scope_is_restored_on_constructor_error_even_when_reference_changes(self):
        native = fixtures.fixtures.fixtures.native();Images = fixtures.fixtures.original.Images
        original = native.sha_image, Images.image
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory);path = self.references(root);catalog = fixture_catalog()
            with patch.object(subject.QualifiedMetadata, "from_oracle", return_value=catalog):
                option = subject.MetadataOption(path, work_root=root)
            option.activate(native, Images, decoder=("fixture", "build"), identity=lambda:1,
                            native_path=native.sha_image.__code__.co_filename,
                            image_path=Images.image.__code__.co_filename)
            self.assertTrue(option.scope.active)
            try:
                raise RuntimeError("constructor failed")
            except RuntimeError as primary:
                path.write_text(path.read_text()+" ")
                with self.assertRaises(ExceptionGroup):
                    option.finish()
                self.assertEqual(str(primary), "constructor failed")
            self.assertIs(native.sha_image, original[0]);self.assertIs(Images.image, original[1])
            self.assertTrue(option.report()["scope"]["helpers_restored"])

    def test_decoder_and_original_function_identity_fail_closed_without_patching(self):
        native = fixtures.fixtures.fixtures.native();Images = fixtures.fixtures.original.Images
        original = native.sha_image, Images.image
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory);path = self.references(root);catalog = fixture_catalog()
            with patch.object(subject.QualifiedMetadata, "from_oracle", return_value=catalog):
                option = subject.MetadataOption(path, work_root=root)
            kwargs = dict(identity=lambda:1, native_path=native.sha_image.__code__.co_filename,
                          image_path=Images.image.__code__.co_filename)
            with self.assertRaisesRegex(RuntimeError, "decoder build"):
                option.activate(native, Images, decoder=("wrong", "build"), **kwargs)
            kwargs["image_path"] = root/"wrong.py"
            with self.assertRaisesRegex(RuntimeError, "Original native"):
                option.activate(native, Images, decoder=("fixture", "build"), **kwargs)
            self.assertEqual((native.sha_image, Images.image), original)
            self.assertIsNone(option.scope)


if __name__ == "__main__":
    unittest.main()
