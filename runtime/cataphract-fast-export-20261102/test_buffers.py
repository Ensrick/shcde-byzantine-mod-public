"""Pure-array and fake-Blender tests; no renderer or native image decode runs."""
from pathlib import Path
import tempfile
import unittest

import numpy as np

from buffers import MAX_TILE_PIXELS, NativeFieldReader


class Pixels:
    def __init__(self, values, error=None):
        self.values, self.error = values, error
        self.calls = 0

    def foreach_get(self, output):
        self.calls += 1
        if self.error:
            raise self.error
        output[:] = self.values.ravel()


class Image:
    def __init__(self, values, *, size=None, error=None):
        self.size = size if size is not None else (values.shape[1], values.shape[0])
        self.pixels = Pixels(values, error)


class Images:
    def __init__(self, values):
        self.values = values
        self.live = []
        self.loads = []
        self.removed = []
        self.maximum_live = 0
        self.load_error = self.remove_error = None
        self.size_override = self.read_error = None

    def load(self, path, *, check_existing):
        assert check_existing is False
        if self.load_error:
            raise self.load_error
        image = Image(self.values[Path(path).name], size=self.size_override,
                      error=self.read_error)
        self.loads.append(Path(path).name)
        self.live.append(image)
        self.maximum_live = max(self.maximum_live, len(self.live))
        return image

    def remove(self, image):
        if self.remove_error:
            raise self.remove_error
        self.live.remove(image)
        self.removed.append(image)


class ReaderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="native-fields-")
        self.root = Path(self.temp.name)
        self.values = np.arange(3 * 2 * 4, dtype=np.float32).reshape(3, 2, 4)

    def tearDown(self):
        self.temp.cleanup()

    def path(self, name):
        path = self.root / (name + ".exr")
        path.write_bytes(b"fake owned image")
        return path

    def images(self, names=("rgba",), values=None):
        return Images({name + ".exr": self.values if values is None else values
                       for name in names})

    def assert_bits_equal(self, left, right):
        np.testing.assert_array_equal(left.view(np.uint32), right.view(np.uint32))

    def test_rgba_exact_top_down_independent_float32(self):
        path = self.path("rgba")
        images = self.images()
        result = NativeFieldReader(lambda: images).read_rgba(path, (2, 3))
        self.assert_bits_equal(result, self.values[::-1].copy())
        self.assertEqual(result.dtype, np.float32)
        self.assertTrue(result.flags.owndata and result.flags.c_contiguous)
        self.assertIsNone(result.base)
        self.assertFalse(np.shares_memory(result, self.values))
        self.assertFalse(path.exists())
        self.assertEqual(images.live, [])

    def test_scalar_exact_channel_zero_owns_only_one_channel(self):
        path = self.path("aid")
        images = self.images(("aid",))
        result = NativeFieldReader(lambda: images).read_scalar(path, (2, 3))
        self.assert_bits_equal(result, self.values[::-1, :, 0].copy())
        self.assertEqual(result.shape, (3, 2))
        self.assertEqual(result.nbytes, 3 * 2 * 4)
        self.assertTrue(result.flags.owndata and result.flags.c_contiguous)
        self.assertIsNone(result.base)
        self.assertEqual(images.live, [])

    def test_native_reads_only_four_fields_one_image_at_a_time(self):
        names = ("rgba", "zaid", "weight", "team")
        paths = {name: self.path(name) for name in names}
        unused = self.path("z")
        images = self.images(names)
        result = NativeFieldReader(lambda: images).read_native(paths, (2, 3))
        self.assertEqual(images.loads, [name + ".exr" for name in names])
        self.assertEqual(images.maximum_live, 1)
        self.assertEqual(images.live, [])
        self.assertTrue(unused.exists())
        self.assertEqual(sum(field.nbytes for field in result), 28 * 2 * 3)
        self.assert_bits_equal(result.rgba, self.values[::-1].copy())
        for field in result[1:]:
            self.assert_bits_equal(field, self.values[::-1, :, 0].copy())
            self.assertIsNone(field.base)

    def test_float_bits_including_nonfinite_and_signed_zero_are_untouched(self):
        bits = np.array([0x00000000, 0x80000000, 0x7f800000, 0xff800000,
                         0x7fc01234, 0x00000001, 0x3f000001, 0x3f7fffff],
                        dtype=np.uint32).reshape(2, 1, 4)
        values = bits.view(np.float32)
        for scalar in (False, True):
            with self.subTest(scalar=scalar):
                path = self.path("rgba")
                images = self.images(values=values)
                reader = NativeFieldReader(lambda: images)
                result = (reader.read_scalar if scalar else reader.read_rgba)(path, (1, 2))
                expected = values[::-1, :, 0].copy() if scalar else values[::-1].copy()
                self.assert_bits_equal(result, expected)

    def test_scene_database_replacement_between_reads_resolves_current_collection(self):
        first, second = self.images(), self.images()
        active = [first]
        reader = NativeFieldReader(lambda: active[0])
        reader.read_rgba(self.path("rgba"), (2, 3))
        active[0] = second
        reader.read_rgba(self.path("rgba"), (2, 3))
        self.assertEqual((len(first.loads), len(second.loads)), (1, 1))
        self.assertEqual(first.live, [])
        self.assertEqual(second.live, [])
        self.assertEqual(set(reader.__dict__), {"_images_getter", "max_pixels", "unlink"})

    def test_read_failure_removes_image_and_retains_failed_file(self):
        path = self.path("rgba")
        images = self.images()
        images.read_error = RuntimeError("read failed")
        with self.assertRaisesRegex(RuntimeError, "read failed"):
            NativeFieldReader(lambda: images).read_rgba(path, (2, 3))
        self.assertEqual(images.live, [])
        self.assertEqual(len(images.removed), 1)
        self.assertTrue(path.exists())

    def test_load_failure_does_not_remove_an_unowned_image_or_file(self):
        path = self.path("rgba")
        images = self.images()
        images.load_error = RuntimeError("load failed")
        with self.assertRaisesRegex(RuntimeError, "load failed"):
            NativeFieldReader(lambda: images).read_rgba(path, (2, 3))
        self.assertEqual(images.removed, [])
        self.assertTrue(path.exists())

    def test_cleanup_failure_propagates_and_preserves_file(self):
        path = self.path("rgba")
        images = self.images()
        images.remove_error = RuntimeError("remove failed")
        with self.assertRaisesRegex(RuntimeError, "remove failed"):
            NativeFieldReader(lambda: images).read_rgba(path, (2, 3))
        self.assertTrue(path.exists())

    def test_unlink_can_be_disabled_without_retaining_blender_image(self):
        path = self.path("rgba")
        images = self.images()
        NativeFieldReader(lambda: images, unlink=False).read_rgba(path, (2, 3))
        self.assertTrue(path.exists())
        self.assertEqual(images.live, [])

    def test_extent_mismatch_rejects_before_pixel_read_and_still_cleans_image(self):
        path = self.path("rgba")
        images = self.images()
        with self.assertRaisesRegex(ValueError, "extent differs"):
            NativeFieldReader(lambda: images).read_rgba(path, (2, 2))
        self.assertEqual(images.removed[0].pixels.calls, 0)
        self.assertEqual(images.live, [])
        self.assertTrue(path.exists())

    def test_budget_rejects_before_loading_any_image(self):
        images = self.images()
        reader = NativeFieldReader(lambda: images, max_pixels=5)
        with self.assertRaisesRegex(ValueError, "pixel budget"):
            reader.read_rgba(self.path("rgba"), (2, 3))
        self.assertEqual(images.loads, [])

    def test_invalid_dimensions_and_limits_refuse(self):
        for extent in ((0, 3), (2, -1), (True, 3), (1.5, 2), (1,), None):
            with self.subTest(extent=extent), self.assertRaises(ValueError):
                NativeFieldReader(lambda: self.images()).read_rgba(self.path("rgba"), extent)
        for limit in (0, -1, True, 1.5):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                NativeFieldReader(lambda: self.images(), max_pixels=limit)
        with self.assertRaises(TypeError):
            NativeFieldReader(self.images())

    def test_native_mapping_is_exact_and_paths_are_distinct_before_any_read(self):
        images = self.images()
        reader = NativeFieldReader(lambda: images)
        paths = {name: self.path(name) for name in ("rgba", "zaid", "weight", "team")}
        for invalid in ({}, {**paths, "z": self.path("z")}, {**paths, "team": paths["weight"]}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                reader.read_native(invalid, (2, 3))
        self.assertEqual(images.loads, [])

    def test_documented_array_budget_at_maximum_does_not_allocate_a_large_fixture(self):
        self.assertEqual(28 * MAX_TILE_PIXELS, 224 * 1024 * 1024)
        self.assertEqual(44 * MAX_TILE_PIXELS, 352 * 1024 * 1024)
        self.assertEqual(80 * MAX_TILE_PIXELS, 640 * 1024 * 1024)


if __name__ == "__main__":
    unittest.main()
