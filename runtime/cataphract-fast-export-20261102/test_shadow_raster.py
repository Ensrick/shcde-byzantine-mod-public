"""Exact original CPU raster/encoder controls; no Blender/camera emulation."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import shadow_raster as candidate


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT/relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


native = load('shadow_original_binary_worker', 'runtime/cataphract-export-speed-20261029/shadow_union_worker.py')
coverage = load('shadow_original_pillow_raster', 'art/cataphract/production/first_test_20261022/fast_shadow.py')


def raw_original(points, triangles, size):
    mask = Image.new('L', size, 0)
    draw = ImageDraw.Draw(mask)
    polygons = (points/32.*3-.5)[triangles].astype(np.int32).reshape(-1, 6).tolist()
    for polygon in polygons:
        draw.polygon(polygon, fill=255)
    return mask


class Controls(unittest.TestCase):
    def test_random_clipping_degenerate_duplicates_winding_raw_and_csh1(self):
        rng = np.random.default_rng(9271)
        for trial in range(200):
            points = rng.integers(-128, 13*32, (63, 2), dtype='<i4')
            triangles = np.arange(63, dtype='<i4').reshape(-1, 3)
            triangles = np.vstack((triangles, triangles[::-1], triangles[:, ::-1], [[0, 0, 0]])).astype('<i4')
            before_points, before_triangles = points.tobytes(), triangles.tobytes()
            actual, stats = candidate.rasterize(points, triangles, (27, 27))
            self.assertEqual(actual.tobytes(), raw_original(points, triangles, (27, 27)).tobytes(), trial)
            expected = coverage.shadow_coverage(points/32., triangles, (9, 9), 3)
            self.assertEqual(actual.resize((9, 9), Image.Resampling.LANCZOS).tobytes(), expected.tobytes())
            self.assertEqual(native.encode(actual, 9, 9), native.encode(raw_original(points, triangles, (27, 27)), 9, 9))
            self.assertEqual(points.tobytes(), before_points)
            self.assertEqual(triangles.tobytes(), before_triangles)
            self.assertEqual(stats['uniqueTriangles'], stats['drawCalls']+stats['coveredBboxes']+stats['outsideBboxes'])

    def test_empty_wire_and_blank_seed_preserve_original(self):
        for points in (np.empty((0, 2), dtype='<i4'), np.array([[1, 2], [3, 4]], dtype='<i4')):
            mask, stats = candidate.rasterize(points, np.empty((0, 3), dtype='<i4'), (9, 9))
            self.assertEqual(mask.tobytes(), bytes(81))
            self.assertEqual(stats['drawCalls'], 0)
        seed = Image.new('L', (9, 9), 0)
        seed.putpixel((4, 4), 255)
        mask, _ = candidate.rasterize(points, np.empty((0, 3), dtype='<i4'), (9, 9), seed)
        self.assertEqual(mask.tobytes(), seed.tobytes())
        self.assertIsNot(mask, seed)

    def test_int32_extremes_do_not_overflow_bbox_or_dedup_fallback(self):
        limits = np.iinfo(np.int32)
        points = np.array([[limits.min, limits.min], [limits.max, limits.max],
                           [limits.max, limits.min], [0, 0]], dtype='<i4')
        # Avoid feeding Pillow a huge spanning triangle: isolated extreme
        # points prove clipping/packing arithmetic without unbounded C loops.
        triangles = np.array([[0, 0, 0], [1, 1, 1], [2, 2, 2], [3, 3, 3]], dtype='<i4')
        actual, _ = candidate.rasterize(points, triangles, (9, 9))
        self.assertEqual(actual.tobytes(), raw_original(points, triangles, (9, 9)).tobytes())

    def test_bounded_blocks_and_large_roi_fallback_are_exact(self):
        points = np.array([[32, 32], [160, 32], [32, 160], [128, 128]], dtype='<i4')
        triangles = np.tile(np.array([[0, 1, 2], [1, 2, 3], [2, 1, 0]], dtype='<i4'), (17, 1))
        with patch.object(candidate, 'BLOCK_TRIANGLES', 7), patch.object(candidate, 'MAX_ROI_PIXELS', 1):
            actual, stats = candidate.rasterize(points, triangles, (27, 27))
        self.assertEqual(actual.tobytes(), raw_original(points, triangles, (27, 27)).tobytes())
        self.assertEqual(stats['blocks'], 8)

    def test_intersection_seeding_matches_actual_union_every_case_and_order(self):
        rng = np.random.default_rng(1937)
        for trial in range(24):
            memberships = [63, 21, 42, 9, 18, 36]
            if trial % 2: rng.shuffle(memberships)
            original, actual = native.BinaryUnion(24, 24), candidate.BinaryUnion(24, 24)
            for membership in memberships:
                points = rng.integers(-32, 25*32, (90, 2), dtype='<i4')
                triangles = np.arange(90, dtype='<i4').reshape(-1, 3)
                triangles = np.vstack((triangles, triangles[:, ::-1], [0, 0, 0])).astype('<i4')
                original.add(membership, points, triangles)
                actual.add(membership, points, triangles)
            self.assertEqual(actual.packets(native.encode), original.packets(), trial)
            self.assertEqual([mask.tobytes() for mask in actual.cases], [mask.tobytes() for mask in original.cases])

    def test_shared_seed_omits_covered_work_without_losing_case_only_pixels(self):
        points = np.array([[32, 32], [224, 32], [32, 224], [160, 160]], dtype='<i4')
        triangle = np.array([[0, 1, 2]], dtype='<i4')
        union = candidate.BinaryUnion(9, 9)
        union.add(63, points, triangle)
        union.add(1, points, triangle)
        self.assertEqual(union.rows[-1]['drawCalls'], 1)  # inclusive bbox contains uncovered corner
        point = np.array([[32, 32]], dtype='<i4')
        union.add(2, point, np.array([[0, 0, 0]], dtype='<i4'))
        self.assertEqual(union.rows[-1]['drawCalls'], 0)
        self.assertEqual(union.rows[-1]['coveredBboxes'], 1)

    def test_invalid_inputs_seeds_memberships_and_request_budgets_refuse(self):
        points = np.array([[32, 32], [64, 32], [32, 64]], dtype='<i4')
        triangles = np.array([[0, 1, 2]], dtype='<i4')
        for bad in (points.astype(np.float64), points[:, :1], points.reshape(-1)):
            with self.assertRaises(ValueError): candidate.rasterize(bad, triangles, (9, 9))
        for bad in (triangles.astype(np.int64), triangles-1, triangles+10):
            with self.assertRaises(ValueError): candidate.rasterize(points, bad, (9, 9))
        for seed in (Image.new('RGB', (9, 9)), Image.new('L', (8, 9)), Image.new('L', (9, 9), 1)):
            with self.assertRaises(ValueError): candidate.rasterize(points, triangles, (9, 9), seed)
        for size in ((0, 9), (6145, 9), (6144, 6144)):
            with self.assertRaises(ValueError): candidate.rasterize(points, triangles, size)
        with self.assertRaises(ValueError): candidate.BinaryUnion(2048, 2048)
        union = candidate.BinaryUnion(9, 9)
        for membership in (0, 64, True):
            with self.assertRaises(ValueError): union.add(membership, points, triangles)
        union.add(1, points, triangles)
        with self.assertRaises(ValueError): union.add(1, points, triangles)
        with self.assertRaises(ValueError): union.packets(native.encode)
        before = (union.vertices, union.triangles, union.groups.copy())
        with patch.object(candidate, 'MAX_VERTICES', 5):
            with self.assertRaises(ValueError): union.add(2, points, triangles)
        self.assertEqual((union.vertices, union.triangles, union.groups), before)


if __name__ == '__main__': unittest.main(verbosity=2)
