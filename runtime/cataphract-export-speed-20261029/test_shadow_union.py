"""CPU-only exact frozen-worker controls; camera/Matrix boundaries are explicit."""
import ast
import io
import os
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import weakref

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FROZEN = ROOT/'art/cataphract/production/full_variants_20261028'
sys.path.insert(0, str(HERE))
import shadow_union as candidate
from shadow_union_worker import BinaryUnion, MAX_MASK_BYTES, main
import shadow_union_worker as worker_module


class MatrixBoundary:
    @staticmethod
    def Rotation(angle, size, axis):
        assert size == 4 and axis == 'Z'
        c, s = np.cos(angle), np.sin(angle)
        return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])


def original_class():
    # Execute the actual original class, with only unavailable Blender's
    # mathutils Matrix replaced by the explicitly described test boundary.
    source = ast.parse((FROZEN/'export_action.py').read_text(encoding='utf-8'))
    node = next(node for node in source.body if isinstance(node, ast.ClassDef) and node.name == 'Shadow')
    namespace = dict(np=np, Matrix=MatrixBoundary, H=FROZEN, PYTHON=candidate.PYTHON,
                     subprocess=candidate.subprocess, os=os, struct=struct)
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(FROZEN/'export_action.py'), 'exec'), namespace)
    return namespace['Shadow']


class CameraBoundary:
    def to_px(self, points):
        # Fixed linear camera, no source art or native camera is simulated.
        return points[:, :2]*2 + 64


def fixture():
    capture = SimpleNamespace(phase=0, cam=CameraBoundary(), points={}, triangles={}, cases={},
        native_cfg=dict(canvas=dict(width=64, height=64), ground_z=-.004, shadow=dict(shear=[.31, -.27])))
    common = {'horse', 'saddle', 'Cataphract_Lance_ignored', 'Blood_ignored'}
    for index, key in enumerate(candidate.NATIVE_CASES):
        style, shape = index//3, index%3
        capture.cases[key] = dict(objects=common | {'body_'+str(style), 'shield_'+str(shape)})
    names = sorted(set().union(*(value['objects'] for value in capture.cases.values())))
    rng = np.random.default_rng(312)
    for name in names:
        center = rng.uniform(-10, 10, (1, 3)); center[:, 2] = 1.4
        # Shared and overlapping polygons, winding reversals, subpixel edges,
        # partially below-ground vertices and a degenerate triangle.
        points = rng.uniform(-8, 8, (36, 3)) + center
        points[:, 2] = rng.uniform(-.2, 7, 36)
        capture.points[name] = points
        triangles = np.arange(36, dtype='<i4').reshape(-1, 3)
        capture.triangles[name] = np.vstack((triangles, triangles[:, ::-1], [0, 0, 0])).astype('<i4')
    return capture


class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (ROOT/'_work/cataphract-speed-audit-20261029/shadow_union').mkdir(parents=True, exist_ok=True)

    def test_all_six_native_cases_eight_faces_match_actual_frozen_worker_bytes(self):
        capture = fixture()
        work = ROOT/'_work/cataphract-speed-audit-20261029/shadow_union'
        with tempfile.TemporaryDirectory(prefix='worker-control-', dir=work) as directory:
            original = original_class()(Path(directory))
            new = candidate.Shadow(Path(directory))
            try:
                with patch.dict(sys.modules, mathutils=SimpleNamespace(Matrix=MatrixBoundary)):
                    for face in range(8):
                        for key in candidate.NATIVE_CASES:
                            self.assertEqual(original.packet(capture, key, face), new.packet(capture, key, face))
                        self.assertEqual(new.requests, face+1)
                self.assertLess(new.last_geometry_stats['triangles'], new.last_geometry_stats['originalRepeatedTriangles'])
            finally:
                original.close(); original.child.stdout.close(); new.close()

    def test_same_face_cache_invalidates_on_snapshot_points_replacement(self):
        capture = fixture()
        work = ROOT/'_work/cataphract-speed-audit-20261029/shadow_union'
        with tempfile.TemporaryDirectory(prefix='cache-control-', dir=work) as directory:
            worker = candidate.Shadow(Path(directory))
            try:
                with patch.dict(sys.modules, mathutils=SimpleNamespace(Matrix=MatrixBoundary)):
                    first = worker.packet(capture, candidate.NATIVE_CASES[0], 3)
                    self.assertEqual(first, worker.packet(capture, candidate.NATIVE_CASES[0], 3))
                    self.assertEqual(worker.requests, 1)
                    capture.points = {name: value.copy() for name, value in capture.points.items()}
                    self.assertEqual(first, worker.packet(capture, candidate.NATIVE_CASES[0], 3))
                    self.assertEqual(worker.requests, 2)
                    capture.phase = .5
                    self.assertEqual(first, worker.packet(capture, candidate.NATIVE_CASES[0], 3))
                    self.assertEqual(worker.requests, 3)
            finally:
                worker.close(); worker.close()
            with self.assertRaises(RuntimeError): worker.packet(capture, candidate.NATIVE_CASES[0], 3)

    def test_binary_union_before_filter_matches_frozen_overlap_edges(self):
        sys.path.insert(0, str(FROZEN.parent/'first_test_20261022'))
        from fast_shadow import shadow_coverage
        rng = np.random.default_rng(151)
        for trial in range(12):
            groups = []
            union = BinaryUnion(48, 48)
            for membership in (63, 21, 42, 9, 18, 36):
                points = np.rint(rng.uniform(2, 45, (45, 2))*32).astype('<i4')
                triangles = np.arange(45, dtype='<i4').reshape(-1, 3)
                union.add(membership, points, triangles); groups.append((membership, points, triangles))
            for index, packet in enumerate(union.packets()):
                all_points, all_triangles, offset = [], [], 0
                for membership, points, triangles in groups:
                    if membership & (1 << index):
                        all_points.append(points/32.); all_triangles.append(triangles+offset); offset += len(points)
                alpha = np.asarray(shadow_coverage(np.vstack(all_points), np.vstack(all_triangles), (48, 48), 3), dtype=np.uint16)
                import zlib
                compressor = zlib.compressobj(6, zlib.DEFLATED, -15)
                alpha = np.rint(alpha*(149/255.)).astype(np.uint8)
                expected = struct.pack('<4s2H', b'CSH1', 48, 48)+compressor.compress(alpha.tobytes())+compressor.flush()
                self.assertEqual(packet, expected, (trial, index))

    def test_worker_rejects_truncated_unknown_and_oversize_requests(self):
        for request in (b'BAD!', b'SHU1', struct.pack('<4s3I', b'SHU1', 2048, 2048, 1),
                        struct.pack('<4s3I3I', b'SHU1', 64, 64, 1, 63, 2_000_001, 1)):
            with self.assertRaises((ValueError, EOFError)):
                main(io.BytesIO(request), io.BytesIO())

    def test_worker_releases_old_masks_before_next_request_allocates(self):
        points = np.array([[4, 4], [12, 4], [4, 12]], dtype='<i4')*32
        triangles = np.array([[0, 1, 2]], dtype='<i4')
        request = struct.pack('<4s3I3I', b'SHU1', 32, 32, 1, 63, 3, 1)+points.tobytes()+triangles.tobytes()
        prior = []
        class CheckedUnion(BinaryUnion):
            def __init__(self, width, height):
                if prior:
                    self_test.assertIsNone(prior[-1](), 'Prior six masks survived until the next allocation')
                super().__init__(width, height)
                prior.append(weakref.ref(self))
        self_test = self
        with patch.object(worker_module, 'BinaryUnion', CheckedUnion):
            main(io.BytesIO(request*2), io.BytesIO())
        self.assertEqual(len(prior), 2)
        self.assertTrue(all(reference() is None for reference in prior))

    def test_empty_and_wire_only_objects_match_actual_original_case(self):
        capture = fixture()
        capture.points['empty'] = np.empty((0, 3))
        capture.points['wire'] = np.array([[1., 2., 3.], [2., 2., 4.]])
        for name in ('empty', 'wire'):
            capture.triangles[name] = np.empty((0, 3), dtype='<i4')
            for case in capture.cases.values(): case['objects'].add(name)
        work = ROOT/'_work/cataphract-speed-audit-20261029/shadow_union'
        with tempfile.TemporaryDirectory(prefix='empty-control-', dir=work) as directory:
            original, new = original_class()(Path(directory)), candidate.Shadow(Path(directory))
            try:
                with patch.dict(sys.modules, mathutils=SimpleNamespace(Matrix=MatrixBoundary)):
                    for key in candidate.NATIVE_CASES:
                        self.assertEqual(original.packet(capture, key, 3), new.packet(capture, key, 3))
                capture.points['wire'] += [100, 0, 0]
                with self.assertRaises(ValueError): candidate.project_groups(capture, 3, rotation=np.eye(3))
            finally:
                original.close(); original.child.stdout.close(); new.close()

    def test_union_refuses_duplicate_membership_bad_indices_or_incomplete_cases(self):
        points = np.array([[2, 2], [10, 2], [2, 10]], dtype='<i4')*32
        triangles = np.array([[0, 1, 2]], dtype='<i4')
        union = BinaryUnion(32, 32); union.add(1, points, triangles)
        with self.assertRaises(ValueError): union.add(1, points, triangles)
        with self.assertRaises(ValueError): union.add(2, points, triangles+10)
        with self.assertRaises(ValueError): union.packets()

    def test_projection_excludes_lance_and_blood_and_refuses_canvas(self):
        capture = fixture()
        _, _, _, stats = candidate.project_groups(capture, 3, rotation=np.eye(3))
        self.assertEqual(stats['objects'], 7)
        capture.points['horse'] = capture.points['horse'] + [100, 0, 0]
        with self.assertRaises(ValueError): candidate.project_groups(capture, 3, rotation=np.eye(3))
        with self.assertRaises(ValueError): candidate.project_groups(capture, True, rotation=np.eye(3))


if __name__ == '__main__':
    unittest.main(verbosity=2)
