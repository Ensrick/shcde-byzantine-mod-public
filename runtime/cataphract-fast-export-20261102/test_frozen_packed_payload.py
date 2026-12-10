"""Exact receipt tests using the original texture and graph witness functions."""
import hashlib
from types import SimpleNamespace
import unittest

import frozen_shader_fields
from frozen_packed_payload import catalogue_payload_witness, diagnostic_payload_mode, packed_digest
import variant_materials


class Packed:
    def __init__(self, pointer, data):
        self.pointer = pointer
        self.payload = data
        self.reads = 0

    size = property(lambda self: len(self.payload))

    def as_pointer(self):
        return self.pointer

    @property
    def data(self):
        self.reads += 1
        return bytes(self.payload)


class Image:
    def __init__(self, pointer, packed):
        self.pointer = pointer
        self.bl_rna = SimpleNamespace(identifier="Image")
        self.packed_file = packed
        self.packed_files = [SimpleNamespace(packed_file=packed, filepath="texture.png",
                                             view=0, tile_number=1001)]
        self.library, self.source, self.type = None, "FILE", "IMAGE"
        self.name = self.filepath = "texture.png"
        self.colorspace_settings = SimpleNamespace(name="sRGB")
        self.alpha_mode = "STRAIGHT"
        self.is_dirty = self.is_multiview = self.is_stereo_3d = self.use_multiview = False
        self.use_half_precision = self.use_view_as_render = self.use_fake_user = False

    def as_pointer(self):
        return self.pointer


class CataloguePayloadChecks(unittest.TestCase):
    def setUp(self):
        self.image = Image(1, Packed(2, b"approved texture bytes"))

    def test_both_actual_witness_functions_are_exact_with_one_read(self):
        image = self.image
        original = (frozen_shader_fields.image_state(image), variant_materials._image(image))
        image.packed_file.reads = 0
        with catalogue_payload_witness() as witness:
            for _ in range(5):
                actual = (frozen_shader_fields.image_state(image), variant_materials._image(image))
                self.assertEqual(actual, original)
            self.assertEqual(witness.references, 10)
            self.assertEqual(witness.read_bytes, image.packed_file.size)
        self.assertEqual(image.packed_file.reads, 1)
        variant_materials._image(image)
        self.assertEqual(image.packed_file.reads, 2)

    def test_separate_pass_rehashes_even_same_pointer_and_size(self):
        image = self.image
        with catalogue_payload_witness():
            first = variant_materials._image(image)
        image.packed_file.payload = b"x" * image.packed_file.size
        with catalogue_payload_witness():
            latest = variant_materials._image(image)
        self.assertNotEqual(first["packed_sha256"], latest["packed_sha256"])
        self.assertEqual(latest["packed_sha256"], hashlib.sha256(image.packed_file.payload).hexdigest())

    def test_metadata_is_still_read_and_payload_identity_conflict_refuses(self):
        image = self.image
        with catalogue_payload_witness():
            variant_materials._image(image)
            image.colorspace_settings.name = "Non-Color"
            self.assertEqual(variant_materials._image(image)["colorspace"], "Non-Color")
            image.is_dirty = True
            with self.assertRaisesRegex(RuntimeError, "dirty"):
                frozen_shader_fields.image_state(image)
            image.packed_file = Packed(3, image.packed_file.payload)
            with self.assertRaisesRegex(ValueError, "identity changed"):
                variant_materials._image(image)
        self.assertEqual(variant_materials._image(image)["packed_sha256"],
                         hashlib.sha256(image.packed_file.payload).hexdigest())

    def test_failed_pass_cannot_leak_hashes_or_mix_image_pointer_aliases(self):
        image = self.image
        with self.assertRaisesRegex(ValueError, "identity changed"):
            with catalogue_payload_witness():
                variant_materials._image(image)
                variant_materials._image(Image(1, image.packed_file))
        variant_materials._image(image)
        self.assertEqual(image.packed_file.reads, 2)

    def test_fresh_size_must_match_metadata_receipt_even_on_a_cache_hit(self):
        image = self.image
        with catalogue_payload_witness():
            variant_materials._image(image)
            with self.assertRaisesRegex(RuntimeError, "length/type changed"):
                packed_digest(image, image.packed_file, size=image.packed_file.size + 1)
        self.assertEqual(image.packed_file.reads, 1)

    def test_nested_pass_refusal_leaves_original_scope_intact(self):
        image = self.image
        with catalogue_payload_witness():
            variant_materials._image(image)
            with self.assertRaisesRegex(ValueError, "already active"):
                with catalogue_payload_witness():
                    self.fail("Unexpected nested payload witness")
            variant_materials._image(image)
        self.assertEqual(image.packed_file.reads, 1)

    def test_matched_uncached_and_cached_reads_emit_same_witnesses(self):
        image = self.image
        observed = {}
        for mode in ("uncached", "cached"):
            image.packed_file.reads = 0
            with diagnostic_payload_mode(mode), catalogue_payload_witness():
                observed[mode] = [frozen_shader_fields.image_state(image),
                                  variant_materials._image(image)]
            self.assertEqual(image.packed_file.reads, 2 if mode == "uncached" else 1)
        self.assertEqual(observed["uncached"], observed["cached"])

    def test_diagnostic_mode_restores_default_after_failure(self):
        with self.assertRaisesRegex(RuntimeError, "stop"):
            with diagnostic_payload_mode("uncached"):
                raise RuntimeError("stop")
        with catalogue_payload_witness() as witness:
            self.assertIsNotNone(witness)
            with self.assertRaisesRegex(ValueError, "before catalogue"):
                with diagnostic_payload_mode("uncached"):
                    self.fail("Changed read policy inside a live verification")

    def test_diagnostic_mode_requires_exact_policy(self):
        with self.assertRaisesRegex(ValueError, "diagnostic read policy"):
            with diagnostic_payload_mode(None):
                self.fail("Missing read policy accepted")

    def test_uncached_verification_cannot_switch_policy_or_nest(self):
        with diagnostic_payload_mode("uncached"), catalogue_payload_witness():
            with self.assertRaisesRegex(ValueError, "before catalogue"):
                with diagnostic_payload_mode("cached"):
                    self.fail("Changed policy inside an uncached verification")
            with self.assertRaisesRegex(ValueError, "already active"):
                with catalogue_payload_witness():
                    self.fail("Nested an uncached verification")


if __name__ == "__main__":
    unittest.main()
