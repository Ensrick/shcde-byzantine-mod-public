"""Manufactured tiny-payload controls; never reads/encodes the actual art corpus."""
import sys
sys.dont_write_bytecode = True
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
import corpus_engine as engine
import corpus_producer as producer

CODEC_SHA = 'e78316766594da52ed9b393b234e15fdb96494936541b1cb107801930fa6850f'
CODEC_PATH = Path(__file__).with_name('block_codec.py')
if hashlib.sha256(CODEC_PATH.read_bytes().replace(b'\r\n', b'\n')).hexdigest() != CODEC_SHA:
    raise ValueError('Controls require the exact frozen reference codec')
spec = importlib.util.spec_from_file_location('reference_codec_for_corpus_controls', CODEC_PATH)
codec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(codec)


def header(w, h, code=98):
    data = bytearray(148)
    data[:4] = b'DDS '
    for offset, value in ((4, 124), (8, 0x81007), (12, h), (16, w), (20, w * h), (24, 1),
                          (76, 32), (80, 4), (108, 0x1000), (128, code), (132, 3), (140, 1), (144, 1)):
        struct.pack_into('<I', data, offset, value)
    data[84:88] = b'DX10'
    return bytes(data)


def payload(mode=4, rotation=0, selector=0, value=0, alpha=255):
    cb, ab = (5, 6) if mode == 4 else (7, 8)
    colour = int(np.argmin(np.abs(codec.expand(np.arange(1 << cb), cb) - value)))
    opacity = int(np.argmin(np.abs(codec.expand(np.arange(1 << ab), ab) - alpha)))
    return codec.pack(mode, rotation, selector, [[colour] * 3] * 2, [opacity] * 2, [0] * 16, [0] * 16)


def decode_top(data):
    with Image.open(io.BytesIO(data)) as image:
        return np.asarray(image.convert('RGBA')).copy()[::-1]


class NativePayloadControls(unittest.TestCase):
    def test_all_twelve_owned_configs_match_independent_pillow(self):
        for config in producer.ALL_CONFIGS:
            body = payload(*config, value=33, alpha=200)
            self.assertEqual(engine.payload_config(body), tuple(config))
            self.assertTrue(np.array_equal(decode_top(header(4, 4) + body)[::-1], codec.decode(body)))

    def test_bc3_payload_cannot_enter_bc7_selection(self):
        body = bytes(16)
        with self.assertRaisesRegex(ValueError, 'straight-alpha'):
            engine.header_contract(header(4, 4, 77) + body)

    def test_header_array_gamma_alpha_mips_and_length_refused(self):
        base = header(4, 4) + payload()
        for offset, value in ((128, 99), (136, 4), (140, 2), (144, 2), (28, 2), (20, 17), (108, 0)):
            altered = bytearray(base)
            struct.pack_into('<I', altered, offset, value)
            with self.assertRaises(ValueError):
                engine.header_contract(bytes(altered))
        with self.assertRaises(ValueError):
            engine.header_contract(base + b'x')

    def test_native_grid_copies_correct_bottom_row_and_offset(self):
        bodies = [payload(value=value) for value in (0, 33, 99, 200)]
        data = header(8, 8) + b''.join(bodies)
        original = decode_top(data)
        selection = engine.Selection(original, 'colour', np)
        selection.add_official(data, original, [], {'kind': 'official_whole_same_offset'})
        self.assertEqual(selection.assembled(data[:148]), data)
        self.assertEqual(bytes(selection.payloads[0, 0]), bodies[2])
        self.assertEqual(engine.native_offset(0, 0, 8, 8), 180)
        self.assertEqual(engine.native_offset(0, 1, 8, 8), 148)

    def test_hard_holes_refuse_complete_assembly(self):
        original = np.full((4, 4, 4), 255, dtype=np.uint8)
        selection = engine.Selection(original, 'colour', np)
        with self.assertRaisesRegex(ValueError, 'Hard holes|hard holes'):
            selection.assembled(header(4, 4))


class RankingControls(unittest.TestCase):
    def test_exact_integer_colour_sse_and_class_preference(self):
        original = np.full((4, 4, 4), [100, 100, 100, 128], dtype=np.uint8)
        flipped = original.copy()
        flipped[:, :, 3] = 127
        preserved = original.copy()
        preserved[:, :, :3] += 3
        _, a = engine.score_blocks(original, flipped, 'colour', [], np, 'sse')
        _, b = engine.score_blocks(original, preserved, 'colour', [], np, 'sse')
        self.assertLess(a[1][0, 0], b[1][0, 0])
        self.assertTrue(engine.rank_better(np.ones((1, 1), dtype=bool), b, a, np)[0, 0])

    def test_mask_joint_original_context_changes_winner(self):
        original = np.zeros((4, 4, 4), dtype=np.uint8)
        original[:, :, 3] = 255
        first, second = original.copy(), original.copy()
        first[0, 0, 0], second[0, 1, 0] = 10, 20
        a, b = np.zeros((4, 4), dtype=np.uint8), np.zeros((4, 4), dtype=np.uint8)
        a[0, 0], b[0, 1] = 255, 255
        _, one = engine.score_blocks(original, first, 'mask', [a], np, 'sse')
        _, two = engine.score_blocks(original, second, 'mask', [a], np, 'sse')
        self.assertLess(two[0][0, 0], one[0][0, 0])
        _, joint_one = engine.score_blocks(original, first, 'mask', [a, b], np, 'sse')
        _, joint_two = engine.score_blocks(original, second, 'mask', [a, b], np, 'sse')
        self.assertLess(joint_one[0][0, 0], joint_two[0][0, 0])

    def test_mask_context_missing_or_layout_changed_refused(self):
        a = np.zeros((4, 4, 4), dtype=np.uint8)
        for contexts in ([], [np.zeros((3, 4), dtype=np.uint8)]):
            with self.assertRaises(ValueError):
                engine.score_blocks(a, a, 'mask', contexts, np, 'sse')

    def test_alpha64_inclusive_and_alpha65_refused(self):
        a = np.full((4, 4, 4), [0, 0, 0, 255], dtype=np.uint8)
        b = a.copy()
        b[:, :, 3] = 191
        self.assertTrue(engine.score_blocks(a, b, 'mask', [a[:, :, 3]], np, 'sse')[0][0, 0])
        b[:, :, 3] = 190
        self.assertFalse(engine.score_blocks(a, b, 'mask', [a[:, :, 3]], np, 'sse')[0][0, 0])

    def test_recipe_order_breaks_exact_official_tie(self):
        body = payload(value=33)
        data = header(4, 4) + body
        original = decode_top(data)
        selection = engine.Selection(original, 'colour', np)
        selection.add_official(data, original, [], {'kind': 'official_whole_same_offset', 'name': 'first'})
        selection.add_official(data, original, [], {'kind': 'official_whole_same_offset', 'name': 'second'})
        self.assertEqual(selection.choice[0, 0], 0)

    def test_rg_plateau_can_repair_raw_alpha_and_ba_without_rg_tradeoff(self):
        spec = importlib.util.spec_from_file_location('frozen_gate_plateau_control', Path(__file__).with_name('quality.py'))
        quality = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(quality)
        original = np.full((4, 4, 4), [0, 0, 100, 255], dtype=np.uint8)
        bad = np.full((4, 4, 4), [0, 0, 110, 250], dtype=np.uint8)
        improved = original.copy()
        colour = np.full((4, 4, 4), [0, 0, 0, 255], dtype=np.uint8)
        bad_report = quality.frame_report(colour, colour, original, bad)
        good_report = quality.frame_report(colour, colour, original, improved)
        self.assertEqual(bad_report['maskVisibleWeighted']['redTeamTint']['max'], 0)
        self.assertEqual(bad_report['maskVisibleWeighted']['greenChop']['max'], 0)
        self.assertGreater(bad_report['maskVisibleWeighted']['blue']['mae'], 3)
        self.assertGreater(bad_report['maskVisibleWeighted']['alpha']['mae'], 3)
        self.assertGreater(int(np.abs(original[..., 3].astype(int) - bad[..., 3].astype(int)).mean()), 2)
        _, old_rank = engine.score_blocks(original, bad, 'mask', [colour[..., 3]], np, 'sse')
        _, new_rank = engine.score_blocks(original, improved, 'mask', [colour[..., 3]], np, 'sse')
        self.assertEqual(old_rank[0][0, 0], new_rank[0][0, 0])
        self.assertTrue(engine.rank_better(np.ones((1, 1), dtype=bool), new_rank, old_rank, np)[0, 0])
        self.assertTrue(good_report['passed'])
        self.assertEqual(good_report['maskVisibleWeighted']['blue']['mae'], 0)
        self.assertEqual(good_report['maskVisibleWeighted']['alpha']['mae'], 0)

    def test_owned_winner_slot_does_not_accumulate_every_improvement(self):
        original = np.full((4, 4, 4), [33, 33, 33, 255], dtype=np.uint8)
        selection = engine.Selection(original, 'colour', np)
        for value in (200, 100, 33):
            body = payload(value=value)
            selection.consider_owned(0, 0, body, codec.decode(body)[::-1], [], {'kind': 'owned_mode4_5'})
        self.assertEqual(len(selection.options), 1)


class FitProtocolControls(unittest.TestCase):
    def test_request_native_rows_and_distinct_alpha_contexts(self):
        original = np.arange(64, dtype=np.uint8).reshape(4, 4, 4)
        selection = engine.Selection(original, 'mask', np)
        alpha_a, alpha_b = np.arange(16, dtype=np.uint8).reshape(4, 4), np.full((4, 4), 9, dtype=np.uint8)
        requests = engine.fit_request(selection, 0, 0, [alpha_a, alpha_b, alpha_a], producer.BUDGETS[0], 'bound')
        self.assertEqual(len(requests), 2)
        self.assertEqual(requests[0]['originalRGBANativeHex'], original[::-1].tobytes().hex())
        self.assertEqual({r['pairedOriginalAlphaNativeHex'] for r in requests},
                         {alpha_a[::-1].tobytes().hex(), alpha_b[::-1].tobytes().hex()})

    def test_response_order_mode_rotation_and_duplicates_refused(self):
        selection = engine.Selection(np.zeros((4, 4, 4), dtype=np.uint8), 'colour', np)
        request = engine.fit_request(selection, 0, 0, [], producer.BUDGETS[0], 'bound')[0]
        option = {'payloadHex': payload().hex(), 'mode': 4, 'rotation': 0, 'indexSelector': 0}
        row = {'id': request['id'], 'options': [option]}
        self.assertEqual(engine.response_contract([request], [row]), [row])
        for bad in (dict(row, id='other'), dict(row, options=[option, option]),
                    dict(row, options=[dict(option, rotation=1)]), dict(row, options=[dict(option, rotation=False)])):
            with self.assertRaises(ValueError):
                engine.response_contract([request], [bad])

    def test_fast_footer_source_bytes_and_decoder_claim_are_required(self):
        body = payload()
        native = codec.decode(body)
        selection = engine.Selection(native[::-1].copy(), 'colour', np)
        request = engine.fit_request(selection, 0, 0, [], producer.BUDGETS[0], 'bound')[0]
        first = {'schema': 'troop_dds_fast_bc7_fit_results/1', 'inputSHA256': '1' * 64,
                 'binarySHA256': '2' * 64, 'runtimeVersion': 'bound', 'jitPolicy': '0', 'records': 1,
                 'pixelOrder': 'native-bottom-up-x+4*y', **producer.BUDGETS[0]}
        candidate = {'payloadHex': body.hex(), 'mode': 4, 'rotation': 0, 'indexSelector': 0,
                     'decodedNativeRGBAHex': native.tobytes().hex(), 'objective': 0., 'fitObjective': 0.,
                     'hardAlpha': codec.hard_alpha(native[:, :, 3], native[:, :, 3])}
        middle = {'id': request['id'], 'sourceRGBA_SHA256': engine.digest(native.tobytes()),
                  'pairedAlpha_SHA256': None, 'candidates': [candidate]}
        footer = {'schema': 'troop_dds_fast_bc7_batch_complete/1', 'inputSHA256': '1' * 64, 'binarySHA256': '2' * 64, 'completed': 1}
        rows = [first, middle, footer]
        self.assertEqual(len(producer.fast_result_contract([request], rows, '1' * 64, '2' * 64, 'bound', codec)), 1)
        for mutated in (rows[:-1], [first, dict(middle, sourceRGBA_SHA256='3' * 64), footer],
                        [first, dict(middle, candidates=[dict(candidate, decodedNativeRGBAHex='00' * 64)]), footer],
                        [first, middle, dict(footer, completed=0)]):
            with self.assertRaises(ValueError):
                producer.fast_result_contract([request], mutated, '1' * 64, '2' * 64, 'bound', codec)

    def test_python_reference_cannot_be_bulk_fallback(self):
        with self.assertRaises(ValueError):
            engine.ReferenceFitter(codec, np, maximum_requests=33)
        fitter = engine.ReferenceFitter(codec, np, maximum_requests=1)
        selection = engine.Selection(np.full((4, 4, 4), [33, 33, 33, 255], dtype=np.uint8), 'colour', np)
        request = engine.fit_request(selection, 0, 0, [], producer.BUDGETS[0], 'bound')[0]
        engine.response_contract([request], fitter.fit_batch([request]))
        with self.assertRaisesRegex(ValueError, 'cap'):
            fitter.fit_batch([request])

    def test_cache_context_drift_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'cache.sqlite'
            cache = engine.OptionCache(path, {'source': 'bound', 'alpha': 'one'})
            cache.put('test', [{'payloadHex': '00' * 16}])
            cache.close()
            with self.assertRaisesRegex(ValueError, 'identity changed'):
                engine.OptionCache(path, {'source': 'bound', 'alpha': 'two'})

    def test_selected_owned_block_fails_if_independent_decoder_disagrees(self):
        original = np.full((4, 4, 4), [33, 33, 33, 255], dtype=np.uint8)
        selection = engine.Selection(original, 'colour', np)
        with tempfile.TemporaryDirectory() as temp:
            cache = engine.OptionCache(Path(temp) / 'cache.sqlite', {'source': 'bound'})
            fitter = engine.ReferenceFitter(codec, np, maximum_requests=1)
            with self.assertRaisesRegex(ValueError, 'Pillow native block differ'):
                engine.fit_residual(selection, [(0, 0)], [], producer.BUDGETS[0], fitter, codec, cache,
                                    'bound', lambda _: np.zeros((4, 4, 4), dtype=np.uint8), 1, 30)
            cache.close()


class SourceAndGateControls(unittest.TestCase):
    def test_actual_archived_crlf_codec_preserves_raw_and_original_lf_identity(self):
        archived = Path(__file__).parents[3] / '_work/bc7-dds-20261012/source-f3441dc8f0/runtime/troop-dds-20261012/conversion/block_codec.py'
        raw_sha = '895009f4af7698e00c1b283ed222c5f821a8f6a905ba8bf1901a73d2ad424a50'
        producer.check(archived, raw_sha)
        identity = producer.original_codec_identity(archived, CODEC_SHA)
        self.assertEqual(identity, {'rawSHA256': raw_sha, 'originalNormalizedLFSHA256': CODEC_SHA})
        with tempfile.TemporaryDirectory() as temp:
            corrupted = Path(temp) / 'codec.py'
            corrupted.write_bytes(archived.read_bytes() + b'#changed\r\n')
            with self.assertRaisesRegex(ValueError, 'normalized codec changed'):
                producer.original_codec_identity(corrupted, CODEC_SHA)

    def test_replacing_private_hardlink_preserves_input_inode_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            tree = folder / 'art'
            tree.mkdir()
            original, changed, target = folder / 'input', folder / 'owned-output', tree / 'target'
            original.write_bytes(b'original')
            changed.write_bytes(b'owned')
            producer.os.link(original, target)
            producer.replace_private_link(tree, changed, target, producer.sha(original))
            self.assertEqual(original.read_bytes(), b'original')
            self.assertEqual(target.read_bytes(), b'owned')
            with self.assertRaises(ValueError):
                producer.replace_private_link(tree, changed, original, producer.sha(original))

    def test_failed_frame_support_uses_original_native_intersection(self):
        original = np.full((8, 8, 4), [0, 0, 0, 255], dtype=np.uint8)
        selection = engine.Selection(original, 'mask', np)
        selection.choice[:] = 0
        selection.pixels[:] = original
        selection.pixels[4, 4, 0] = 30
        regions = [{'rect': [3, 3, 2, 2], 'failures': ['mask:redTeamTint'], 'alpha_context': 0, 'tail_only': True}]
        self.assertEqual(engine.residual_blocks(selection, regions, [original[:, :, 3]], 0), [(1, 1)])

    def test_resource_cap_retains_red_before_fit(self):
        selection = engine.Selection(np.zeros((8, 8, 4), dtype=np.uint8), 'colour', np)
        with self.assertRaisesRegex(ValueError, 'budget exceeded'):
            engine.fit_residual(selection, [(0, 0), (1, 0)], [], producer.BUDGETS[0], None, None, None,
                                'bound', None, 1, 30)

    def test_negative_boolean_zero_and_unbounded_disk_bytes_refused(self):
        class Space:
            free = 0
        for temporary in (-1024 ** 4, True, 0, 2 * 1024 ** 3 + 1):
            with self.assertRaisesRegex(ValueError, 'positive, integral'):
                producer.disk_gate(Path.cwd(), {'reserveBytes': 1024 ** 3}, temporary)
        with patch.object(producer.shutil, 'disk_usage', return_value=Space()):
            with self.assertRaisesRegex(ValueError, 'disk preflight failed'):
                producer.disk_gate(Path.cwd(), {'reserveBytes': 1024 ** 3}, 1)

    def test_declared_cumulative_disk_plan_cannot_understate_work(self):
        class Space:
            free = 100 * 1024 ** 3
        with patch.object(producer.shutil, 'disk_usage', return_value=Space()):
            computed = {'maximumAdditionalBytes': 10 * 1024 ** 3, 'peakTemporaryBytes': 128 * 1024 ** 2}
            policy = {'reserveBytes': 1024 ** 3, 'temporaryBytes': 128 * 1024 ** 2, 'maximumAdditionalBytes': 1}
            with self.assertRaisesRegex(ValueError, 'understates'):
                producer.complete_disk_gate(Path.cwd(), policy, computed)

    def test_verified_copy_mode_does_not_require_hardlinks(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            source, target = folder / 'source', folder / 'target'
            source.write_bytes(b'bounded-copy-control')
            with patch.object(producer.os, 'link', side_effect=AssertionError('exFAT must not attempt links')):
                producer.stage_file(source, target, producer.sha(source), 'copy')
            self.assertEqual(source.read_bytes(), target.read_bytes())

    def test_no_recipe_execution_flag_does_not_create_art(self):
        self.assertEqual(producer.RECIPE_SCHEMA, 'troop_dds_corpus_repair_recipe/1')
        with self.assertRaises(ValueError):
            producer.parse('{"executionApproved":true,"executionApproved":false}')


if __name__ == '__main__':
    unittest.main(verbosity=2)
