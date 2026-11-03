"""Prepared plain-data cache tests; numpy real, Matrix construction explicitly fake.

No Blender, donor scene, renderer, native bank or installed game is touched.
"""
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / '_work/cataphract-fast-export-20261102/prepared_refs/tests'
spec = importlib.util.spec_from_file_location('prepared_cache_subject', HERE / 'prepared_refs.py')
subject = importlib.util.module_from_spec(spec)
spec.loader.exec_module(subject)


class Matrix:
    """Same float32 element storage needed by mathutils.Matrix roundtrip tests."""
    def __init__(self, values):
        self.values = np.array(values, dtype=np.float32)

    def __array__(self, dtype=None, copy=None):
        return np.array(self.values, dtype=dtype, copy=True)


class Unknown:
    calls = 0
    def __reduce__(self):
        Unknown.calls += 1
        raise AssertionError('Object serialization must not be invoked')

    def as_pointer(self):
        return 123


class CacheTests(unittest.TestCase):
    def setUp(self):
        WORK.mkdir(parents=True, exist_ok=True)
        self.directory = tempfile.TemporaryDirectory(dir=WORK)
        self.root = Path(self.directory.name)
        self.path = self.root / 'prepared.cpr'
        self.dep = 'a' * 64

    def tearDown(self):
        self.directory.cleanup()

    def cache(self, dep=None, **kwargs):
        return subject.PreparedReferences(self.path, ROOT, dep or self.dep,
                                           matrix_type=Matrix, **kwargs)

    def test_actual_reference_shapes_roundtrip_without_builder_on_hit(self):
        coordinates = np.array([[1.25, -.0, 3.5], [-2, 9.75, 1]], dtype=np.float32)
        matrix = Matrix([[1, 0, 0, .13], [0, 1, 0, -.72], [0, 0, 1, .94], [0, 0, 0, 1]])
        original = dict(refs={'old': {'Torso': {'co': coordinates,
            'weights': [{'hand': .5}, {'forearm': .125}], 'topo': 'abc'}},
            'helmet_source': ROOT / 'art/source.blend', 'helmet_materials': ['steel', 'gold'],
            'visibility': {7: .125, 18: None}, 'shield_relative': {'shield': matrix},
            'patch5': {'Torso': [([1, 4], [[1., 2., 3.]], [[4., 5., 6.]])]}},
            donors={'coats': {'Bay': {'scene': ROOT / 'Bay.blend', 'name': 'Horse', 'graph': 'hash'}}})
        calls = []
        cold, first = self.cache().get_or_build(lambda: calls.append(True) or original)
        hot, second = self.cache().get_or_build(lambda: self.fail('cache hit called builder'))
        self.assertEqual(calls, [True])
        self.assertFalse(first['hit']); self.assertTrue(second['hit'])
        self.assertEqual(first['sha256'], second['sha256'])
        self.assertEqual(first['bytes'], self.path.stat().st_size)
        self.assertIsInstance(hot['refs']['helmet_source'], Path)
        self.assertEqual(list(hot['refs']['visibility']), [7, 18])
        self.assertIs(type(next(iter(hot['refs']['visibility']))), int)
        self.assertIs(type(hot['refs']['patch5']['Torso'][0]), tuple)
        self.assertIs(type(hot['refs']['shield_relative']['shield']), Matrix)
        np.testing.assert_array_equal(np.asarray(matrix), np.asarray(hot['refs']['shield_relative']['shield']))
        for value in (cold, hot):
            result = value['refs']['old']['Torso']['co']
            self.assertEqual(result.dtype, coordinates.dtype)
            self.assertEqual(result.tobytes(), coordinates.tobytes())

    def test_float_payload_bits_numpy_dtype_and_scalar_types_are_lossless(self):
        nan = struct.unpack('<d', struct.pack('<Q', 0x7ff8000000000071))[0]
        values = [0., -0., float('inf'), float('-inf'), nan,
                  np.array([1, -2, 32768], dtype='>i4'),
                  np.array([1., -.0, np.nan], dtype='>f4'),
                  np.array(3., dtype=np.float32), np.float32(-.0), np.int64(123)]
        result, _ = self.cache().get_or_build(lambda: values)
        for left, right in zip(values[:5], result[:5]):
            self.assertEqual(struct.pack('<d', left), struct.pack('<d', right))
        for left, right in zip(values[5:], result[5:]):
            self.assertIs(type(left), type(right))
            self.assertEqual(left.dtype, right.dtype)
            self.assertEqual(left.shape, right.shape)
            self.assertEqual(left.tobytes(), right.tobytes())

    def test_dependency_change_builds_once_and_retains_only_previous(self):
        for index, dep in enumerate(('a' * 64, 'b' * 64, 'c' * 64), 1):
            value, receipt = self.cache(dep).get_or_build(lambda: index)
            self.assertEqual(value, index); self.assertFalse(receipt['hit'])
        self.assertEqual({p.name for p in self.root.iterdir()}, {'prepared.cpr', 'prepared.cpr.previous'})
        previous = subject.PreparedReferences(self.path.with_name('prepared.cpr.previous'), ROOT, 'b' * 64)
        value, receipt = previous.get_or_build(lambda: self.fail('previous was not retained exactly'))
        self.assertEqual(value, 2); self.assertTrue(receipt['hit'])

    def test_source_namespace_is_an_independent_cache_key(self):
        self.cache().get_or_build(lambda: 'first')
        other = subject.PreparedReferences(self.path, ROOT / 'different_source', self.dep)
        value, receipt = other.get_or_build(lambda: 'second')
        self.assertEqual(value, 'second'); self.assertFalse(receipt['hit'])
        self.assertEqual(receipt['namespace'], str((ROOT / 'different_source').resolve()))

    def test_tamper_fails_closed_without_builder_or_replacing_evidence(self):
        self.cache().get_or_build(lambda: {'x': 1})
        damaged = bytearray(self.path.read_bytes()); damaged[-1] ^= 1
        self.path.write_bytes(damaged)
        with self.assertRaisesRegex(subject.CacheError, 'integrity'):
            self.cache().get_or_build(lambda: self.fail('tamper must not build'))
        self.assertEqual(self.path.read_bytes(), damaged)

    def test_size_caps_refuse_before_publish_or_unbounded_read(self):
        with self.assertRaises(subject.CacheError):
            self.cache(max_bytes=512).get_or_build(lambda: np.zeros(1000, dtype=np.float64))
        self.assertFalse(self.path.exists())
        self.path.write_bytes(b'x' * 513)
        with self.assertRaisesRegex(subject.CacheError, 'bounds'):
            self.cache(max_bytes=512).get_or_build(lambda: self.fail('oversized blob must not build'))
        with self.assertRaises(subject.CacheError):
            self.cache(max_bytes=subject.MAX_BYTES + 1)

    def test_unknown_rna_object_arrays_and_unsafe_dtypes_refuse(self):
        values = [Unknown(), {1, 2}, np.array([Unknown()], dtype=object),
                  np.array([(1, 2.)], dtype=[('a', 'i4'), ('b', 'f8')]), b'not a data reference']
        for value in values:
            with self.subTest(value=type(value)), self.assertRaises(subject.CacheError):
                self.cache().get_or_build(lambda: value)
            self.assertFalse(self.path.exists())
        self.assertEqual(Unknown.calls, 0)

    def test_mutated_return_values_cannot_mutate_the_persistent_cache(self):
        value, _ = self.cache().get_or_build(lambda: {'array': np.arange(5, dtype=np.int32)})
        value['array'][0] = 100
        reread, receipt = self.cache().get_or_build(lambda: self.fail('unexpected miss'))
        self.assertEqual(reread['array'][0], 0); self.assertTrue(receipt['hit'])

    def test_failed_builder_or_publish_keeps_old_current_and_cleans_temps(self):
        self.cache('0' * 64).get_or_build(lambda: 'earlier')
        self.cache().get_or_build(lambda: 'old')
        original = self.path.read_bytes()
        previous = self.path.with_name('prepared.cpr.previous').read_bytes()
        with self.assertRaises(subject.CacheError):
            self.cache('b' * 64).get_or_build(lambda: Unknown())
        self.assertEqual(self.path.read_bytes(), original)
        replace = subject.os.replace
        def failing_current(source, target):
            if Path(target) == self.path:
                raise OSError('injected current publish failure')
            return replace(source, target)
        with patch.object(subject.os, 'replace', failing_current), self.assertRaises(OSError):
            self.cache('b' * 64).get_or_build(lambda: 'new')
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(self.path.with_name('prepared.cpr.previous').read_bytes(), previous)
        self.assertFalse(list(self.root.glob('*.tmp')))

    def test_typed_payload_validation_cannot_create_objects_or_bad_arrays(self):
        bad = [['execute', 'os.system'], ['a', ['|O', [1], base64.b64encode(b'12345678').decode()]],
               ['a', ['<f8', [100000000], base64.b64encode(b'12345678').decode()]],
               ['g', ['<i4', [1], base64.b64encode(b'1234').decode()]], ['f', '00'],
               ['m', ['a', ['<c8', [2, 2], base64.b64encode(bytes(32)).decode()]]]]
        cache = self.cache()
        for node in bad:
            payload = json.dumps(dict(schema=1, namespace=cache.namespace,
                dependency_sha256=self.dep, data=node), separators=(',', ':')).encode()
            self.path.write_bytes(subject.HEADER.pack(b'CPR1', len(payload), hashlib.sha256(payload).digest()) + payload)
            with self.subTest(node=node[0]), self.assertRaises(subject.CacheError):
                cache.get_or_build(lambda: self.fail('invalid typed payload must not build'))


if __name__ == '__main__':
    unittest.main()
