"""Native C batch versus installed Pillow12.3.0 oracle; no Blender or GPU."""
import ctypes
import importlib.util
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import bridge

spec = importlib.util.spec_from_file_location('batch_original_worker',
    ROOT/'runtime/cataphract-export-speed-20261029/shadow_union_worker.py')
original = importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)


def oracle(points, triangles, size):
    result = Image.new('L', size, 0)
    draw = ImageDraw.Draw(result)
    for xy in (points/32.*3-.5)[triangles].astype(np.int32).reshape(-1, 6).tolist():
        draw.polygon(xy, fill=255)
    return result


class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = os.environ.get('SHADOW_BATCH_DLL')
        if not path: raise RuntimeError('Set child-only SHADOW_BATCH_DLL to the explicitly built candidate')
        cls.raster = bridge.Rasterizer(Path(path))

    def test_random_quantization_clipping_degenerates_winding_and_duplicates(self):
        rng = np.random.default_rng(7183)
        for trial in range(1000):
            points = rng.integers(-128, 16*32, (99, 2), dtype='<i4')
            triangles = np.arange(99, dtype='<i4').reshape(-1, 3)
            triangles = np.vstack((triangles, triangles[:, ::-1], [0, 0, 0])).astype('<i4')
            before = points.tobytes(), triangles.tobytes()
            actual = self.raster.draw(points, triangles, (36, 36))
            self.assertEqual(actual.tobytes(), oracle(points, triangles, (36, 36)).tobytes(), trial)
            self.assertEqual((points.tobytes(), triangles.tobytes()), before)

    def test_all_quantized_subpixel_coordinates_near_zero(self):
        rng = np.random.default_rng(371)
        for value in range(-64, 65):
            points = rng.integers(-64, 224, (12, 2), dtype='<i4')
            points[0] = value, value
            triangles = np.array([[0, 1, 2], [0, 3, 4], [0, 5, 6]], dtype='<i4')
            self.assertEqual(self.raster.draw(points, triangles, (18, 18)).tobytes(),
                             oracle(points, triangles, (18, 18)).tobytes())

    def test_six_case_masks_and_original_csh1_encoder(self):
        rng = np.random.default_rng(1931)
        for trial in range(24):
            old, new = original.BinaryUnion(24, 24), bridge.BinaryUnion(24, 24, self.raster)
            masks = [63, 21, 42, 9, 18, 36]
            rng.shuffle(masks)
            for membership in masks:
                points = rng.integers(-32, 25*32, (99, 2), dtype='<i4')
                triangles = np.arange(99, dtype='<i4').reshape(-1, 3)
                old.add(membership, points, triangles); new.add(membership, points, triangles)
            self.assertEqual(new.packets(original.encode), old.packets(), trial)
            self.assertEqual([x.tobytes() for x in new.cases], [x.tobytes() for x in old.cases])

    def test_empty_noncontiguous_and_extreme_isolated_points(self):
        empty = np.empty((0, 3), dtype='<i4')
        self.assertEqual(self.raster.draw(np.empty((0, 2), dtype='<i4'), empty, (9, 9)).tobytes(), bytes(81))
        points = np.array([[0, 0], [2147483647, 2147483647], [-2147483648, -2147483648]], dtype='<i4')
        triangles = np.array([[0, 0, 0], [1, 1, 1], [2, 2, 2]], dtype='<i4')
        self.assertEqual(self.raster.draw(points[::-1], triangles[::-1], (9, 9)).tobytes(),
                         oracle(points[::-1], triangles[::-1], (9, 9)).tobytes())

    def test_extreme_crossing_preserves_integer_input_float32_conversion(self):
        # Peer minimized a mismatch outside ordinary native camera bounds.
        # ImageDraw's Python-int path rounds these pixel coordinates via float32.
        points = np.array([[1366539872, 1060443909], [186, 18],
                           [589427735, -1599289124]], dtype='<i4')
        triangles = np.array([[0, 1, 2]], dtype='<i4')
        self.assertEqual(self.raster.draw(points, triangles, (37, 29)).tobytes(),
                         oracle(points, triangles, (37, 29)).tobytes())

    def test_extreme_outside_bbox_retains_original_cancellation_pixel(self):
        # Every vertex is left of the canvas, but Pillow's float scanline
        # arithmetic draws pixel(y4,x0). Outside geometry must not be skipped.
        points = np.array([[-652185502, -922378823], [-24, 56],
                           [-1432817138, -1154397930]], dtype='<i4')
        triangles = np.array([[0, 1, 2]], dtype='<i4')
        expected = oracle(points, triangles, (37, 29))
        self.assertEqual(expected.getpixel((0, 4)), 255)
        self.assertEqual(self.raster.draw(points, triangles, (37, 29)).tobytes(), expected.tobytes())

    def test_invalid_geometry_native_topology_and_canaries(self):
        points = np.array([[32, 32], [64, 32], [32, 64]], dtype='<i4')
        triangles = np.array([[0, 1, 2]], dtype='<i4')
        with self.assertRaises(ValueError): self.raster.draw(points.astype(float), triangles, (9, 9))
        for size in ((0, 9), (6144, 6144)):
            with self.assertRaises(ValueError): self.raster.draw(points, triangles, size)
        storage = np.full(83, 37, np.uint8)
        output = storage[1:-1]
        bad = np.array([[-1, 1, 2]], dtype='<i4')
        result = self.raster.call(output.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)), 81, 9, 9,
            points.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)), 3,
            bad.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)), 1)
        self.assertEqual(result, 2)
        self.assertEqual(storage.tobytes(), bytes([37])*83)
        result = self.raster.call(output.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)), 81, 9, 9,
            points.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)), 3,
            triangles.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)), 1)
        self.assertEqual(result, 0)
        self.assertEqual((storage[0], storage[-1]), (37, 37))

    def test_covered_partial_and_fully_outside_boxes_keep_exact_seed_pixels(self):
        triangles = np.array([[0, 1, 2]], dtype='<i4')
        for outside in (False, True):
            points = np.array([[32, 32], [96, 32], [32, 96]], dtype='<i4')
            if outside: points += 1024
            for hole in (None, (3, 3), (9, 9)):
                mask = np.full((12, 12), 255, np.uint8)
                if hole: mask[hole] = 0
                expected = Image.fromarray(mask.copy())
                ImageDraw.Draw(expected).polygon((points/32.*3-.5)[triangles].astype(np.int32).ravel().tolist(), fill=255)
                result = self.raster.call(mask.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)), mask.nbytes, 12, 12,
                    points.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)), 3,
                    triangles.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)), 1)
                self.assertEqual(result, 0)
                self.assertEqual(mask.tobytes(), expected.tobytes(), (outside, hole))

    def test_many_overlapping_tiny_triangles_keep_point_and_line_pixels(self):
        rng = np.random.default_rng(5501)
        points = rng.integers(-32, 300, (120, 2), dtype='<i4')
        triangles = np.arange(120, dtype='<i4').reshape(-1, 3)
        triangles = np.vstack((np.tile(triangles, (30, 1)), [[0, 0, 0], [0, 0, 1]])).astype('<i4')
        self.assertEqual(self.raster.draw(points, triangles, (27, 27)).tobytes(),
                         oracle(points, triangles, (27, 27)).tobytes())

    def test_inplace_or_same_buffer_partial_overlap_and_output_canaries(self):
        rng = np.random.default_rng(172)
        destination = rng.integers(0, 256, (9, 9), dtype=np.uint8)
        source = rng.integers(0, 256, (9, 9), dtype=np.uint8)
        expected = np.bitwise_or(destination, source)
        original_source = source.tobytes()
        self.raster.or_into(destination, source)
        self.assertEqual(destination.tobytes(), expected.tobytes())
        self.assertEqual(source.tobytes(), original_source)
        before = destination.tobytes()
        self.raster.or_into(destination, destination.view())
        self.assertEqual(destination.tobytes(), before)
        overlapping = np.arange(83, dtype=np.uint8)
        before = overlapping.tobytes()
        views = overlapping[1:].reshape(2, 41), overlapping[:-1].reshape(2, 41)
        for dst, src in (views, views[::-1]):
            with self.assertRaises(RuntimeError): self.raster.or_into(dst, src)
        self.assertEqual(overlapping.tobytes(), before)
        storage = np.full(83, 37, np.uint8)
        self.raster.or_into(storage[1:-1].reshape(9, 9), source)
        self.assertEqual((storage[0], storage[-1]), (37, 37))
        self.assertEqual(storage[1:-1].tobytes(), np.bitwise_or(np.full((9, 9), 37, np.uint8), source).tobytes())

    def test_pil_views_share_owned_buffers_across_adds_and_encoding(self):
        union = bridge.BinaryUnion(9, 9, self.raster)
        views = tuple(union.cases)
        addresses = [buffer.ctypes.data for buffer in union._buffers]
        for view, buffer in zip(views, union._buffers):
            self.assertEqual((view.mode, view.size, view.readonly), ('L', (27, 27), 1))
            buffer[0, 0] = 255
            self.assertEqual(view.getpixel((0, 0)), 255)
            buffer[0, 0] = 0
        points = np.array([[32, 32], [96, 32], [32, 96]], dtype='<i4')
        triangles = np.array([[0, 1, 2]], dtype='<i4')
        union.add(63, points, triangles)
        union.packets(original.encode)
        union.add(1, points+32, triangles)
        for index, (view, buffer) in enumerate(zip(views, union._buffers)):
            self.assertIs(union.cases[index], view)
            self.assertEqual(buffer.ctypes.data, addresses[index])
            self.assertEqual(view.readonly, 1)
            self.assertEqual(view.tobytes(), buffer.tobytes())
        self.assertEqual(union.rows[-1]['orCalls'], 1)

    def test_or_refuses_invalid_storage_and_allows_readonly_source(self):
        destination = np.zeros((9, 9), np.uint8)
        source = np.full((9, 9), 255, np.uint8)
        source.flags.writeable = False
        self.raster.or_into(destination, source)
        self.assertTrue((destination == 255).all())
        destination.flags.writeable = False
        with self.assertRaises(ValueError): self.raster.or_into(destination, source)
        for bad in (np.zeros((9, 9), np.int16), np.zeros((9, 9), np.uint8)[:, ::-1]):
            with self.assertRaises(ValueError): self.raster.or_into(bad, source)
        with self.assertRaises(ValueError): self.raster.or_into(np.zeros((9, 9), np.uint8), source[:8])
        with self.assertRaises(ValueError): self.raster.or_into([[np.uint8(0)]], np.zeros((1, 1), np.uint8))
        self.raster.or_into(np.empty((0, 0), np.uint8), np.empty((0, 0), np.uint8))
        self.assertEqual(self.raster.or_call(None, None, 0), 0)
        self.assertEqual(self.raster.or_call(None, None, 1), 1)
        self.assertEqual(self.raster.or_call(None, None, 16*1024*1024+1), 1)

    def test_old_abi_is_refused_before_accessing_new_export(self):
        class OldVersion:
            def __call__(self): return 0x00010000
        with patch.object(bridge.ctypes, 'CDLL', return_value=SimpleNamespace(shadow_abi=OldVersion())):
            with self.assertRaisesRegex(ValueError, 'ABI'):
                bridge.Rasterizer(Path(os.environ['SHADOW_BATCH_DLL']))

    def test_version_receipt_and_dll_identity_refuse(self):
        with patch.object(bridge.PIL, '__version__', 'other'):
            with self.assertRaises(ValueError): bridge.Rasterizer(Path(os.environ['SHADOW_BATCH_DLL']))
        with self.assertRaises(ValueError): bridge.Rasterizer(ROOT/'arbitrary.dll')


if __name__ == '__main__': unittest.main(verbosity=2)
