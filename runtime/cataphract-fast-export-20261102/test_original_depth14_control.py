"""CPU return-boundary controls: actual adapter + frozen/current packer/decoder.

F32 arrays,14 member containers and film metadata are explicit synthetic return
stand-ins. No TiledCapture, HybridCapture, Blender, native session, scene, Job or
parent-retirement implementation is executed or qualified by these controls.
"""
from functools import partial
import importlib.util
import json
import hashlib
import os
from pathlib import Path
import sys
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
R = (Path(os.environ['CAT_DEPTH14_SOURCE_ROOT']) if 'CAT_DEPTH14_SOURCE_ROOT' in os.environ else
     next(p for p in HERE.parents if (p/'art/cataphract/production/full_variants_20261028/layer_packet.py').is_file()))
# Explicit private fixture source link. Production places this SAME pure module
# beside the worker; no neighboring repository path enters production code.
sys.path.insert(0, os.environ.get('ORDINARY_PROFILES_ROOT', str(HERE)))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


control = load('actual_original_depth14_control', HERE / 'original_depth14_control.py')
original = load('actual_frozen_packer', R / 'art/cataphract/production/full_variants_20261028/layer_packet.py')
current = load('actual_current_packer', R / 'runtime/cataphract-fast-export-20261102/native_packet.py')
decode = load('actual_qualified_decoder', R / 'runtime/cataphract-fast-export-20261102/native_packet_read.py').decode
selected = partial(current.encode, original_facing_groups=True, compression_level=1)


class ReturnControls(unittest.TestCase):
    def fields(self, depth_bits=1105778700):
        rgba = np.zeros((5, 6, 4), np.float32)
        rgba[1:4, 1:5] = (.125, .25, .5, 1)
        depth = np.full((5, 6), np.inf, np.float32)
        depth[1:4, 1:5] = np.float32(30)
        team = np.zeros((5, 6), np.float32)
        values = np.asarray([1018839738, 1014849398, 1012547099, 1065353216, depth_bits, 0], np.uint32).view(np.float32)
        rgba[2, 3] = values[:4]; depth[2, 3] = values[4]; team[2, 3] = values[5]
        return (rgba, depth, team), (434, 314)

    def original_return(self, fields=None):
        fields, origin = self.fields() if fields is None else fields
        packet, ignored = original.encode(*fields, origin)
        result = {key: (packet, dict(case=key, phase=0, facing=2, batch_count=14,
            tile_wh=[1536, 765]), fields) for key in control.GROUP}
        return result, fields

    def current_return(self, fields=None):
        arrays, origin = self.fields() if fields is None else fields
        rows = {key+'__face_2': dict(rgba=arrays[0], depth=arrays[1], team=arrays[2], origin=origin)
            for key in control.GROUP}
        timing = dict(arm='pbr2x', entries=14, width=1536, height=765, transport='direct')
        return rows, timing

    def observed(self, label):
        result, ignored = self.original_return()
        row = control.original_return(np, result, decode)
        row['label'] = label
        return row

    def pair(self):
        return [self.observed('O'), self.observed('O2')], [self.observed('C'), self.observed('C2')]

    def test_01_original_padding_maps_array_not_packet_index(self):
        result, fields = self.original_return()
        row = control.original_return(np, result, decode)
        self.assertEqual(row['arrayOrigin'], [434, 314])
        self.assertEqual(row['arrayXY'], [3, 2])
        self.assertEqual(row['packet']['origin'], [435, 315])
        self.assertEqual(row['packet']['cropXY'], [2, 1])
        self.assertEqual(row['actualStoredWords'], [9682, 9195, 8914, 15360, 0, 29105])

    def test_02_current_explicit_origin_matches_production_packet(self):
        records, timing = self.current_return()
        row = control.current_return(np, records, timing, selected, decode)
        self.assertEqual(row['arrayXY'], [3, 2])
        self.assertEqual(row['normalizedF32Bits'][4], 1105778700)

    def test_03_detached_scalars_do_not_retain_returned_arrays(self):
        result, fields = self.original_return()
        before = [a.copy() for a in fields]
        row = control.original_return(np, result, decode)
        for a, b in zip(fields, before): np.testing.assert_array_equal(a, b)
        snapshot = json.dumps(row, sort_keys=True)
        fields[1][2, 3] = 31
        self.assertEqual(json.dumps(row, sort_keys=True), snapshot)

    def test_04_missing_original_context_refused(self):
        result, ignored = self.original_return(); result.pop(control.GROUP[-1])
        with self.assertRaises(ValueError): control.original_return(np, result, decode)

    def test_05_reordered_original_group_refused(self):
        result, ignored = self.original_return(); result = dict(reversed(tuple(result.items())))
        with self.assertRaises(ValueError): control.original_return(np, result, decode)

    def test_06_wrong_original_phase_refused(self):
        result, ignored = self.original_return(); result[control.TARGET][1]['phase'] = 1
        with self.assertRaises(ValueError): control.original_return(np, result, decode)

    def test_07_wrong_fullfilm_extent_refused(self):
        result, ignored = self.original_return(); result[control.TARGET][1]['tile_wh'] = [1024, 765]
        with self.assertRaises(ValueError): control.original_return(np, result, decode)

    def test_08_float64_normalized_fields_refused(self):
        result, fields = self.original_return()
        value = result[control.TARGET]
        result[control.TARGET] = (value[0], value[1], (fields[0], fields[1].astype(np.float64), fields[2]))
        with self.assertRaises(ValueError): control.original_return(np, result, decode)

    def test_09_shape_mismatch_refused(self):
        result, fields = self.original_return(); value = result[control.TARGET]
        result[control.TARGET] = (value[0], value[1], (fields[0], fields[1][:-1], fields[2]))
        with self.assertRaises(ValueError): control.original_return(np, result, decode)

    def test_10_changed_depth_after_real_encoding_refused(self):
        result, fields = self.original_return(); fields[1][2, 3] = np.float32(31)
        with self.assertRaises(ValueError): control.original_return(np, result, decode)

    def test_11_changed_team_after_real_encoding_refused(self):
        result, fields = self.original_return(); fields[2][2, 3] = np.float32(.5)
        with self.assertRaises(ValueError): control.original_return(np, result, decode)

    def test_12_current_wrong_array_origin_refused(self):
        records, timing = self.current_return(); records[control.TARGET+'__face_2']['origin'] = (433, 314)
        # Encode into the wrong metadata origin while preserving intended target
        # packet geometry: an explicit fake encoder is ONLY this negative guard.
        def wrong_origin_encoder(rgba, depth, team, ignored):
            return selected(rgba, depth, team, (434, 314))
        with self.assertRaises(ValueError): control.current_return(np, records, timing, wrong_origin_encoder, decode)

    def test_13_current_repacked_extent_refused(self):
        records, timing = self.current_return(); timing['width'] = 1024
        with self.assertRaises(ValueError): control.current_return(np, records, timing, selected, decode)

    def test_14_wrong_f64_encoder_selection_refused_on_real_boundary(self):
        bits = int(np.asarray([29.6825008392334], np.float32).view(np.uint32)[0])
        records, timing = self.current_return(self.fields(bits))
        with self.assertRaises(ValueError):
            control.current_return(np, records, timing, partial(current.encode, compression_level=1), decode)

    def test_15_same_target_join_is_diagnostic_not_quality_credit(self):
        original_rows, current_rows = self.pair()
        joined = control.compare_rows(original_rows, current_rows)
        self.assertTrue(joined['originalRepeatExact'] and joined['currentRepeatExact'])
        self.assertEqual(joined['comparisons'][0]['firstObservedDifference'], 'none-at-target')
        self.assertFalse(joined['qualityCredit'])

    def test_16_f32_difference_is_visible_even_when_codes_equal(self):
        original_rows, current_rows = self.pair()
        current_rows[0]['normalizedF32Bits'][4] += 1
        joined = control.compare_rows(original_rows, current_rows)
        self.assertEqual(joined['comparisons'][0]['firstObservedDifference'], 'normalized-depth-F32')
        self.assertEqual(joined['comparisons'][0]['originalCode'], joined['comparisons'][0]['currentCode'])

    def test_17_unstable_repeat_is_reported(self):
        original_rows, current_rows = self.pair(); original_rows[1]['normalizedF32Bits'][4] += 1
        self.assertFalse(control.compare_rows(original_rows, current_rows)['originalRepeatExact'])

    def test_18_missing_or_wrong_arm_labels_refused(self):
        original_rows, current_rows = self.pair(); current_rows[0]['label'] = 'O'
        with self.assertRaises(ValueError): control.compare_rows(original_rows, current_rows)

    def test_19_actual_known_reference_association(self):
        pin = dict(path=str(R/control.REFERENCE_RELATIVE), bytes=control.REFERENCE_BYTES,
            sha256=control.REFERENCE_SHA256)
        row = control._reference({'original_depth14_reference': pin}, decode)
        self.assertEqual(row['storedWords'], [9682, 9195, 8914, 15360, 0, 29106])
        self.assertTrue(row['releaseQualityBlocked'])

    def test_20_oversize_reference_refused_with_bounded_read(self):
        # One owned CPU-temp file; never alter the real reference. Delete only
        # this exact fresh name after extent/content proof, without recursion.
        parent = Path(os.environ['TEMP']).resolve()
        path = parent/'depth14-reference-overrun.bin'
        self.assertFalse(path.exists())
        payload = (R/control.REFERENCE_RELATIVE).read_bytes()+b'!'
        self.assertEqual(len(payload), control.REFERENCE_BYTES+1)
        try:
            with path.open('xb') as stream: stream.write(payload)
            pin = dict(path=str(path), bytes=control.REFERENCE_BYTES, sha256=control.REFERENCE_SHA256)
            with self.assertRaises(ValueError): control._reference({'original_depth14_reference': pin}, decode)
        finally:
            self.assertEqual(path.resolve().parent, parent)
            self.assertFalse(path.is_symlink())
            self.assertEqual(path.stat().st_size, len(payload))
            self.assertEqual(hashlib.sha256(path.read_bytes()).digest(), hashlib.sha256(payload).digest())
            path.unlink()

    def test_21_restore_failure_still_attempts_visibility_and_camera(self):
        events, report = [], {'cleanup_errors': []}
        class Cap:
            def _field_layout(self, value): events.append('layout'); raise RuntimeError('layout failure')
            def restore_single(self): events.append('visibility')
        class Camera:
            def restore(self): events.append('camera')
        with self.assertRaises(RuntimeError): control._restore_current(Cap(), 'saved', Camera(), report)
        self.assertEqual(events, ['layout', 'visibility', 'camera'])
        self.assertEqual(len(report['cleanup_errors']), 1)

    def test_22_all_restore_errors_recorded_without_replacing_primary(self):
        events, report = [], {'cleanup_errors': []}
        class Cap:
            def _field_layout(self, value): events.append('layout'); raise RuntimeError('layout failure')
            def restore_single(self): events.append('visibility'); raise RuntimeError('visibility failure')
        class Camera:
            def restore(self): events.append('camera'); raise RuntimeError('camera failure')
        try:
            raise ValueError('original operation failure')
        except ValueError:
            control._restore_current(Cap(), 'saved', Camera(), report)
            self.assertIsInstance(sys.exc_info()[1], ValueError)
        self.assertEqual(events, ['layout', 'visibility', 'camera'])
        self.assertEqual(len(report['cleanup_errors']), 3)


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ReturnControls)
    # Fixed twenty-two registered cases protect this finite diagnostic recipe from
    # a vacuous zero-test success. This is fixture admission, not a public API count.
    if suite.countTestCases() != 22: raise SystemExit('Expected22 finite return controls')
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    print(json.dumps(dict(testsRun=result.testsRun, failed=len(result.failures)+len(result.errors),
        actualProductionPackersAndDecoder=True, nativeFilmMethodsExecuted=False,
        retirementOrEngineQualified=False)))
    raise SystemExit(0 if result.wasSuccessful() and result.testsRun == 22 else 1)
