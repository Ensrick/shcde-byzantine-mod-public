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
import types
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


def replay_requests(count=1, stage=0, role='colour'):
    """Exact native bytes and SHA64-shaped IDs; never searches/fits a block."""
    native = codec.decode(payload())
    return [{'id': format(i, '064x'), 'role': role, 'originalRGBANativeHex': native.tobytes().hex(),
             'pairedOriginalAlphaNativeHex': 'ff' * 16 if role == 'mask' else None,
             'budget': copy.deepcopy(producer.BUDGETS[stage]), 'contextIdentity': 'manufactured-no-fit'}
            for i in range(count)]


def replay_worker_bytes(input_bytes, binary_sha):
    """Manufactured legal native member replay; the child process is replaced."""
    input_rows = [producer.parse(line) for line in input_bytes.decode('utf-8').splitlines()]
    first, requests = input_rows[0], input_rows[1:]
    body = payload()
    native = codec.decode(body)
    result = [{'schema': 'troop_dds_fast_bc7_fit_results/1', 'inputSHA256': engine.digest(input_bytes),
               'binarySHA256': binary_sha, 'runtimeVersion': '9.0.13', 'jitPolicy': '0',
               'records': len(requests), 'pixelOrder': first['pixelOrder'],
               **{k: first[k] for k in ('configurations', 'starts', 'iterations')}}]
    for request in requests:
        source = np.frombuffer(bytes.fromhex(request['rgbaHex']), dtype=np.uint8).reshape(4, 4, 4)
        weights = np.ones((4, 4, 4), dtype=float)
        if request['role'] == 'colour':
            weights[:, :, :3], weights[:, :, 3] = source[:, :, 3:4] / 255., 16.
        else:
            alpha = np.frombuffer(bytes.fromhex(request['pairedAlphaHex']), dtype=np.uint8).reshape(4, 4)
            weights[:, :, :2], weights[:, :, 2], weights[:, :, 3] = (alpha[:, :, None] / 255.) ** 2, .01, .05
        objective = float(np.sum((native.astype(float) - source.astype(float)) ** 2 * weights))
        result.append({'id': request['id'], 'sourceRGBA_SHA256': engine.digest(source.tobytes()),
                       'pairedAlpha_SHA256': engine.digest(bytes.fromhex(request['pairedAlphaHex']))
                       if request['role'] == 'mask' else None,
                       'candidates': [{'payloadHex': body.hex(), 'mode': 4, 'rotation': 0, 'indexSelector': 0,
                                       'decodedNativeRGBAHex': native.tobytes().hex(),
                                       'objective': objective, 'fitObjective': objective,
                                       'hardAlpha': codec.hard_alpha(source[:, :, 3], native[:, :, 3])}]})
    result.append({'schema': 'troop_dds_fast_bc7_batch_complete/1',
                   'inputSHA256': engine.digest(input_bytes), 'binarySHA256': binary_sha,
                   'completed': len(requests), 'candidates': len(requests), 'fitSeconds': 0., 'batchSeconds': 0.})
    return b''.join((json.dumps(row, separators=(',', ':')) + '\n').encode('utf-8') for row in result)


def private_replay_fitter(folder, module=producer):
    """Real FastFitter provenance/boundary code over positively owned tiny files."""
    inputs = folder / 'pinned'; inputs.mkdir()
    source, runtime, worker = (inputs / name for name in ('source.py', 'dotnet.exe', 'worker.dll'))
    for path, data in ((source, b'# private source fixture\n'), (runtime, b'private runtime fixture'),
                       (worker, b'private worker fixture')):
        path.write_bytes(data)
    def inventory(path):
        return {str(path): {'sha256': module.sha(path), 'bytes': path.stat().st_size}}
    before_source, before_runtime = inventory(source), inventory(runtime)
    receipt = inputs / 'build-receipt.json'
    module.write_json(receipt, {'schema': 'troop_dds_fast_bc7_build/1', 'passed': True,
                                'sourceBefore': before_source, 'sourceAfter': before_source,
                                'toolchainBefore': before_runtime, 'toolchainAfter': before_runtime,
                                'artifacts': inventory(worker), 'sourceAndCompilerRuntimeStable': True,
                                'nugetDependencies': [], 'binary': str(worker), 'binarySHA256': module.sha(worker)})
    binding = {'kind': 'reviewed_managed_fast_fitter', 'worker': str(worker), 'dotnet': str(runtime),
               'binarySHA256': module.sha(worker), 'runtimeVersion': '9.0.13',
               'buildReceiptSHA256': module.sha(receipt), 'buildReceipt': str(receipt)}
    return module.FastFitter(binding, folder / 'fit-batches', lambda _: None, codec)


class NoFitThroughputControls(unittest.TestCase):
    """Production admission/capture/cache paths; no Python or managed fitting."""

    def test_all_three_256_sha64_stage_row_file_and_input_ceilings(self):
        # Independently derived from the fixed Program/Candidate grammar, not read from the API.
        for stage, candidates, row, output, input_size in (
                (0, 3, 1620, 415418, 72101), (1, 27, 12468, 3192507, 72101),
                (2, 108, 49080, 12565253, 72174)):
            with self.subTest(stage=stage):
                limits = producer.fit_batch_limits(replay_requests(256, stage, 'mask'))
                self.assertEqual(limits, {'records': 256, 'maxCandidatesPerRecord': candidates,
                                         'maximumInputBytes': input_size, 'maximumOutputBytes': output,
                                         'maximumOutputRowBytes': row})
                colour = producer.fit_batch_limits(replay_requests(256, stage, 'colour'))
                self.assertEqual(colour['maximumOutputRowBytes'], row - 62)
                self.assertEqual(colour['maximumOutputBytes'], output - 256 * 62)
                self.assertEqual(colour['maximumInputBytes'], input_size - 256 * 50)

    def test_generic_240_ascii_escaping_is_separate_from_producer_sha64_ids(self):
        requests = replay_requests(role='mask')
        requests[0]['id'] = '<' * 240
        limits = producer.fit_batch_limits(requests)
        self.assertEqual(limits['maximumOutputRowBytes'], 2996)
        self.assertEqual(limits['maximumOutputBytes'], 2996 + 698)
        requests[0]['id'] = '"' * 240
        quoted = producer.fit_batch_limits(requests)
        self.assertGreater(quoted['maximumInputBytes'], limits['maximumInputBytes'])
        self.assertEqual(quoted['maximumOutputRowBytes'], limits['maximumOutputRowBytes'])

    def test_request_limit_unique_typed_budget_and_native_role_shape_refusals(self):
        cases = [[], replay_requests(257), replay_requests(2)]
        cases[-1][1]['id'] = cases[-1][0]['id']
        for mutation in (lambda r: r.update(id='x' * 241), lambda r: r.update(id='has space'),
                         lambda r: r.update(id='\u03c1'), lambda r: r.update(role='other'),
                         lambda r: r.update(originalRGBANativeHex='00' * 63),
                         lambda r: r.update(originalRGBANativeHex='FF' * 64),
                         lambda r: r.update(pairedOriginalAlphaNativeHex='ff' * 16)):
            requests = replay_requests(); mutation(requests[0]); cases.append(requests)
        mask = replay_requests(role='mask'); mask[0]['pairedOriginalAlphaNativeHex'] = 'ff' * 15; cases.append(mask)
        # True == 1 and False == 0 must not let either first or later budgets alias approved integers.
        for member in (0, 1):
            for key in ('starts', 'iterations', 'configuration'):
                requests = replay_requests(2)
                if key == 'configuration': requests[member]['budget']['configurations'][0][1] = False
                else: requests[member]['budget'][key] = True
                cases.append(requests)
        mixed = replay_requests(2); mixed[1]['budget'] = copy.deepcopy(producer.BUDGETS[1]); cases.append(mixed)
        for index, requests in enumerate(cases):
            with self.subTest(case=index), self.assertRaises(ValueError):
                producer.fit_batch_limits(requests)

    def test_capture_accepts_exact_each_budget_file_cap_and_refuses_one_extra_byte(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'boundary.jsonl'
            for stage in range(3):
                with self.subTest(stage=stage):
                    limits = producer.fit_batch_limits(replay_requests(256, stage, 'mask'))
                    # These JSON rows prove only bounded capture grammar, not native fit semantics.
                    lines = []
                    for index in range(256):
                        line = json.dumps({'id': format(index, '064x'),
                                           'candidates': [{}] * limits['maxCandidatesPerRecord']},
                                          separators=(',', ':')).encode()
                        lines.append(line + b' ' * (limits['maximumOutputRowBytes'] - len(line) - 1) + b'\n')
                    overhead = limits['maximumOutputBytes'] - sum(map(len, lines))
                    raw = b'{}' + b' ' * (overhead - 6) + b'\n' + b''.join(lines) + b'{}\n'
                    self.assertEqual(len(raw), limits['maximumOutputBytes'])
                    path.write_bytes(raw)
                    rows, captured_sha = producer.capture_fit_output(path, limits)
                    self.assertEqual(len(rows), 258)
                    self.assertEqual(captured_sha, hashlib.sha256(raw).hexdigest())
                    path.write_bytes(raw + b' ')
                    with self.assertRaisesRegex(ValueError, 'byte bound'):
                        producer.capture_fit_output(path, limits)
                    # Move one header-padding byte into a result row: same file length, oversized row.
                    too_wide = b'{}' + b' ' * (overhead - 7) + b'\n' + lines[0][:-1] + b' \n' + b''.join(lines[1:]) + b'{}\n'
                    self.assertEqual(len(too_wide), len(raw))
                    path.write_bytes(too_wide)
                    with self.assertRaisesRegex(ValueError, 'fixed candidate grammar'):
                        producer.capture_fit_output(path, limits)

    def test_capture_budget_candidate_cap_lf_utf8_and_exact_parse_byte_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'output.jsonl'
            for stage, candidate_count in enumerate((3, 27, 108)):
                limits = producer.fit_batch_limits(replay_requests(stage=stage))
                raw = b'{}\n' + (json.dumps({'candidates': [{}] * candidate_count}) + '\n').encode() + b'{}\n'
                path.write_bytes(raw)
                rows, result_sha = producer.capture_fit_output(path, limits)
                self.assertEqual(result_sha, hashlib.sha256(raw).hexdigest())
                equivalent = raw.replace(b'{}\n', b'{} \n', 1)
                path.write_bytes(equivalent)
                same_rows, other_sha = producer.capture_fit_output(path, limits)
                self.assertEqual(rows, same_rows)
                self.assertNotEqual(result_sha, other_sha)
                over = b'{}\n' + (json.dumps({'candidates': [{}] * (candidate_count + 1)}) + '\n').encode() + b'{}\n'
                for bad in (over, raw[:-1], raw.replace(b'\n', b'\r\n'), raw + b'{}\n',
                            raw.replace(b'{}\n', b'\xff\n', 1)):
                    path.write_bytes(bad)
                    with self.subTest(stage=stage, bad=bad[:25]), self.assertRaises(ValueError):
                        producer.capture_fit_output(path, limits)

    def _replay_child(self, fitter, seen):
        def spawn(command, stdout, **unused):
            self.assertEqual(command[1:6], ['exec', '--fx-version', '9.0.13', '--roll-forward', 'Disable'])
            source, result = Path(command[-3]), Path(command[-1])
            raw = replay_worker_bytes(source.read_bytes(), fitter.binding['binarySHA256'])
            result.write_bytes(raw)
            count = len(source.read_bytes().splitlines()) - 1
            stdout.write(json.dumps({'completed': count, 'candidates': count, 'fitSeconds': 0.,
                                     'outputSHA256': engine.digest(raw)}) + '\n')
            stdout.flush()
            seen.update(source=source, result=result, raw=raw)
            return types.SimpleNamespace(returncode=0, poll=lambda: 0)
        return spawn

    def test_replayed_fast_batch_binds_actual_captured_input_output_receipt_bytes(self):
        for stage in range(3):
            with self.subTest(stage=stage), tempfile.TemporaryDirectory() as temp:
                fitter = private_replay_fitter(Path(temp)); seen = {}
                with patch.object(producer.subprocess, 'Popen', side_effect=self._replay_child(fitter, seen)) as child:
                    rows = fitter.fit_batch(replay_requests(256, stage, 'mask'))
                self.assertEqual(child.call_count, 1)
                self.assertEqual(len(rows), 256)
                for row in rows:
                    for kind in ('input', 'output', 'receipt'):
                        path = Path(temp) / row['provenance'][kind]['source']
                        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), row['provenance'][kind]['sha256'])
                    self.assertEqual(row['provenance']['recordId'], row['id'])
                receipt = producer.read_json(Path(temp) / rows[0]['provenance']['receipt']['source'])
                self.assertEqual(receipt['outputSHA256'], engine.digest(seen['raw']))
                self.assertEqual(set(receipt['phaseSeconds']),
                                 {'boundaryBefore', 'worker', 'captureAndValidation', 'boundaryAfter'})
                self.assertGreaterEqual(fitter.last_batch_timing['total'], 0)

    def test_valid_output_substitution_before_capture_refused_against_worker_summary(self):
        with tempfile.TemporaryDirectory() as temp:
            fitter = private_replay_fitter(Path(temp)); seen = {}
            original_capture = producer.capture_fit_output
            def substituted_capture(path, limits):
                original = path.read_bytes(); substituted = original.replace(b'\n', b' \n', 1)
                self.assertEqual([producer.parse(x) for x in original.splitlines()],
                                 [producer.parse(x) for x in substituted.splitlines()])
                path.write_bytes(substituted)
                self.assertNotEqual(hashlib.sha256(original).hexdigest(), producer.sha(path))
                return original_capture(path, limits)
            with patch.object(producer.subprocess, 'Popen', side_effect=self._replay_child(fitter, seen)), \
                    patch.object(producer, 'capture_fit_output', side_effect=substituted_capture), \
                    self.assertRaisesRegex(ValueError, 'actual worker summary hash'):
                fitter.fit_batch(replay_requests())
            self.assertFalse((seen['result'].parent / 'receipt.json').exists())

    def test_output_change_after_captured_validation_is_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            fitter = private_replay_fitter(Path(temp)); seen = {}
            actual_contract = producer.fast_result_contract
            def mutate_after_validation(*args):
                rows = actual_contract(*args)
                seen['result'].write_bytes(seen['raw'].replace(b'\n', b' \n', 1))
                return rows
            with patch.object(producer.subprocess, 'Popen', side_effect=self._replay_child(fitter, seen)), \
                    patch.object(producer, 'fast_result_contract', side_effect=mutate_after_validation), \
                    self.assertRaisesRegex(ValueError, 'Exact bound input differs'):
                fitter.fit_batch(replay_requests())

    def test_exact_captured_hash_survives_disk_mutation_during_parse_and_closure_refuses_it(self):
        with tempfile.TemporaryDirectory() as temp:
            fitter = private_replay_fitter(Path(temp)); seen = {}; captured = {}
            original_capture, original_parse = producer.capture_fit_output, producer.parse
            def mutate_during_parse(data):
                if isinstance(data, str) and data.startswith('{"schema":"troop_dds_fast_bc7_fit_results/1"'):
                    seen['result'].write_bytes(seen['raw'].replace(b'\n', b' \n', 1))
                return original_parse(data)
            def remember_capture(path, limits):
                rows, fingerprint = original_capture(path, limits)
                captured.update(rows=rows, sha256=fingerprint)
                return rows, fingerprint
            with patch.object(producer.subprocess, 'Popen', side_effect=self._replay_child(fitter, seen)), \
                    patch.object(producer, 'parse', side_effect=mutate_during_parse), \
                    patch.object(producer, 'capture_fit_output', side_effect=remember_capture), \
                    self.assertRaisesRegex(ValueError, 'Exact bound input differs'):
                fitter.fit_batch(replay_requests())
            self.assertEqual(captured['sha256'], hashlib.sha256(seen['raw']).hexdigest())
            self.assertNotEqual(captured['sha256'], producer.sha(seen['result']))
            self.assertEqual(captured['rows'], [original_parse(line) for line in seen['raw'].splitlines()])

    def test_worker_summary_shape_boolean_counts_and_oversize_refused_before_receipt(self):
        for bad in ('completed-bool', 'candidates-bool', 'fit-bool', 'extra', 'nan', 'oversize', 'second-line'):
            with self.subTest(summary=bad), tempfile.TemporaryDirectory() as temp:
                fitter = private_replay_fitter(Path(temp)); seen = {}; replay = self._replay_child(fitter, seen)
                def malformed_summary(command, stdout, **kwargs):
                    child = replay(command, stdout, **kwargs)
                    summary = {'completed': 1, 'candidates': 1, 'fitSeconds': 0., 'outputSHA256': engine.digest(seen['raw'])}
                    if bad == 'completed-bool': summary['completed'] = True
                    elif bad == 'candidates-bool': summary['candidates'] = True
                    elif bad == 'fit-bool': summary['fitSeconds'] = False
                    elif bad == 'nan': summary['fitSeconds'] = float('nan')
                    else: summary['extra'] = 'x' * 8192 if bad == 'oversize' else 1
                    stdout.seek(0); stdout.truncate(0)
                    stdout.write(json.dumps(summary) + '\n' + ('{}\n' if bad == 'second-line' else ''))
                    stdout.flush()
                    return child
                with patch.object(producer.subprocess, 'Popen', side_effect=malformed_summary), self.assertRaises(ValueError):
                    fitter.fit_batch(replay_requests())
                self.assertFalse((seen['result'].parent / 'receipt.json').exists())

    def test_closing_input_output_receipt_and_summary_changes_refused_after_receipt_write(self):
        for filename in ('input.jsonl', 'output.jsonl', 'receipt.json', 'worker.log'):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as temp:
                fitter = private_replay_fitter(Path(temp)); seen = {}
                original_write = producer.write_json
                def mutate_after_receipt(path, value):
                    original_write(path, value)
                    if path.name == 'receipt.json':
                        victim = path.parent / filename
                        original = victim.read_bytes()
                        victim.write_bytes(original + b' ')
                        self.assertNotEqual(engine.digest(original), producer.sha(victim))
                with patch.object(producer.subprocess, 'Popen', side_effect=self._replay_child(fitter, seen)), \
                        patch.object(producer, 'write_json', side_effect=mutate_after_receipt), self.assertRaises(ValueError):
                    fitter.fit_batch(replay_requests())
                self.assertTrue((seen['result'].parent / 'receipt.json').is_file())

    def test_oversized_generated_receipt_is_refused_before_reading_injected_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            fitter = private_replay_fitter(Path(temp)); seen = {}
            original_write, original_open = producer.write_json, Path.open
            def oversize_receipt(path, value):
                original_write(path, value)
                if path.name == 'receipt.json':
                    with path.open('ab') as stream: stream.write(b' ' * 65536)
            def guarded_open(path, mode='r', *args, **kwargs):
                if path.name == 'receipt.json' and 'r' in mode:
                    raise AssertionError('Oversized injected receipt was read')
                return original_open(path, mode, *args, **kwargs)
            with patch.object(producer.subprocess, 'Popen', side_effect=self._replay_child(fitter, seen)), \
                    patch.object(producer, 'write_json', side_effect=oversize_receipt), \
                    patch.object(Path, 'open', guarded_open), \
                    self.assertRaisesRegex(ValueError, 'receipt.*length|receipt.*size'):
                fitter.fit_batch(replay_requests())

    @staticmethod
    def _historical_module(filename, expected_sha):
        relative = Path('_work/bc7-dds-20261012/source-bbe27370e7/runtime/troop-dds-20261012/conversion') / filename
        historical = next((parent / relative for parent in Path(__file__).resolve().parents
                           if (parent / relative).is_file()), None)
        if historical is None: raise AssertionError('Exact historical export required for no-fit regression')
        data = historical.read_bytes()
        if engine.digest(data) != expected_sha: raise AssertionError('Historical source changed')
        old = types.ModuleType('historical_module_for_no_fit_checks')
        old.__file__ = str(historical)
        exec(compile(data, str(historical), 'exec'), old.__dict__)
        return old

    @classmethod
    def _historical_engine(cls):
        return cls._historical_module('corpus_engine.py', 'c2045936af83f8977625b5e8eb6bba7501b41f43c2c8c383e29873f9414b352b')

    def test_historical_producer_accepts_valid_file_substitution_without_worker_summary_binding(self):
        old = self._historical_module('corpus_producer.py', 'e9aee6565fb4cbb02f02df15d0f91c66a42b88a9a7eef2fa3f00413a4d513705')
        with tempfile.TemporaryDirectory() as temp:
            fitter = private_replay_fitter(Path(temp), old); seen = {}; original_read = Path.read_text
            def substitute_before_old_parse(path, *args, **kwargs):
                if path.name == 'output.jsonl': path.write_bytes(seen['raw'].replace(b'\n', b' \n', 1))
                return original_read(path, *args, **kwargs)
            with patch.object(old.subprocess, 'Popen', side_effect=self._replay_child(fitter, seen)), \
                    patch.object(Path, 'read_text', substitute_before_old_parse):
                accepted = fitter.fit_batch(replay_requests())
            self.assertEqual(len(accepted), 1)
            trace = accepted[0]['provenance']['output']
            self.assertEqual(trace['sha256'], producer.sha(seen['result']))
            self.assertNotEqual(trace['sha256'], engine.digest(seen['raw']))
            summary = producer.parse((seen['result'].parent / 'worker.log').read_text())
            self.assertEqual(summary['outputSHA256'], engine.digest(seen['raw']))

    def _selection_replay(self, module, folder, role, count, stage, duplicate_last=False):
        budget = producer.BUDGETS[stage]
        original = np.full((4, count * 4, 4), [33, 33, 33, 255], dtype=np.uint8)
        # Keep every uniqueness marker inside the unchanged128 matte hard bound
        # of the flat33 replay winner; this is not permission to relax that gate.
        for index in range(count): original[0, index * 4, :2] = (33 + index % 128, 33 + index // 128)
        if duplicate_last: original[:, -4:] = original[:, :4]
        selection = module.Selection(original, role, np)
        alphas = [np.full((4, count * 4), 255, dtype=np.uint8), np.full((4, count * 4), 128, dtype=np.uint8)] if role == 'mask' else []
        if alphas: alphas.append(alphas[0])  # Repeated alias is not a third actual fit request.
        bodies = [payload(value=value) for value in (100, 33, 0)]
        options = [{'payloadHex': body.hex(), 'mode': 4, 'rotation': 0, 'indexSelector': 0} for body in bodies]
        calls = []
        class Replay:
            identity = {'kind': 'manufactured-no-fit-replay'}
            def fit_batch(self, requests):
                if not 1 <= len(requests) <= 256: raise AssertionError('Actual worker request limit exceeded')
                if len({r['id'] for r in requests}) != len(requests): raise AssertionError('Duplicate actual request')
                if any(r['budget'] != budget for r in requests): raise AssertionError('Replay budget differs')
                calls.append([r['id'] for r in requests])
                return [{'id': r['id'], 'options': copy.deepcopy(options)} for r in requests]
        cache_path = folder / 'options.sqlite'
        identity = {'kind': 'manufactured-cache', 'role': role}
        cache = module.OptionCache(cache_path, identity)
        try:
            result = module.fit_residual(selection, [(i, 0) for i in range(count)], alphas, budget,
                                         Replay(), codec, cache, 'shared-original-context',
                                         lambda body: decode_top(header(4, 4) + body), count, 60)
            expected_ids = {r['id'] for index in range(count)
                            for r in module.fit_request(selection, index, 0, alphas, budget, 'shared-original-context')}
            values = {key: cache.get(key) for key in expected_ids}
        finally: cache.close()
        reopened = module.OptionCache(cache_path, identity)
        try: self.assertEqual({key: reopened.get(key) for key in expected_ids}, values)
        finally: reopened.close()
        return selection, calls, values, result

    def test_256_colour_coordinates_and_cross_group_duplicates_preserve_winners_and_cache(self):
        old = self._historical_engine()
        self.assertEqual(engine.COORDINATE_GROUP_BLOCKS, 256)
        prior_keys = set()
        for stage, budget in enumerate(producer.BUDGETS):
            with self.subTest(budget=budget), tempfile.TemporaryDirectory() as temp:
                first, second = Path(temp) / 'old', Path(temp) / 'new'; first.mkdir(); second.mkdir()
                a, old_calls, old_cache, old_result = self._selection_replay(old, first, 'colour', 257, stage, True)
                b, new_calls, new_cache, new_result = self._selection_replay(engine, second, 'colour', 257, stage, True)
                self.assertEqual([len(c) for c in old_calls], [64] * 4)
                self.assertEqual([len(c) for c in new_calls], [256])
                self.assertEqual([r for call in old_calls for r in call], [r for call in new_calls for r in call])
                self.assertEqual(len(new_cache), 256)
                self.assertEqual(old_cache, new_cache)
                self.assertTrue(prior_keys.isdisjoint(new_cache))
                prior_keys.update(new_cache)
                self.assertEqual(a.assembled(header(1028, 4)), b.assembled(header(1028, 4)))
                self.assertEqual(a.options, b.options)
                self.assertEqual(old_result['selectionImprovements'], new_result['selectionImprovements'])

    def test_distinct_mask_alpha_requests_split_actual_512_into_256_and_preserve_ordered_winner(self):
        old = self._historical_engine()
        prior_keys = set()
        for stage, budget in enumerate(producer.BUDGETS):
            with self.subTest(budget=budget), tempfile.TemporaryDirectory() as temp:
                first, second = Path(temp) / 'old', Path(temp) / 'new'; first.mkdir(); second.mkdir()
                a, old_calls, old_cache, old_result = self._selection_replay(old, first, 'mask', 256, stage)
                b, new_calls, new_cache, new_result = self._selection_replay(engine, second, 'mask', 256, stage)
                self.assertEqual([len(c) for c in old_calls], [128] * 4)
                self.assertEqual([len(c) for c in new_calls], [256, 256])
                self.assertEqual([r for call in old_calls for r in call], [r for call in new_calls for r in call])
                self.assertEqual(len(new_cache), 512)
                self.assertEqual(old_cache, new_cache)
                self.assertTrue(prior_keys.isdisjoint(new_cache))
                prior_keys.update(new_cache)
                self.assertEqual(a.assembled(header(1024, 4)), b.assembled(header(1024, 4)))
                self.assertEqual(a.options, b.options)
                self.assertEqual(old_result['selectionImprovements'], new_result['selectionImprovements'])


class SourceAndGateControls(unittest.TestCase):
    def test_actual_archived_crlf_codec_preserves_raw_and_original_lf_identity(self):
        relative = Path('_work/bc7-dds-20261012/source-f3441dc8f0/runtime/troop-dds-20261012/conversion/block_codec.py')
        archived = next((parent / relative for parent in Path(__file__).resolve().parents
                         if (parent / relative).is_file()), None)
        if archived is None:
            raise AssertionError('Exact archived codec unavailable from actual repository ancestor')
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


class FrameAdaptiveControls(unittest.TestCase):
    """Native tiny controls for the new policy; unchanged gates remain the oracle."""

    @staticmethod
    def _officials(data):
        decoded = [decode_top(item) for item in data]
        def load(index):
            return data[index], decoded[index], {'kind': 'official_whole_same_offset', 'name': 'official-' + str(index)}
        return load

    @staticmethod
    def _sparse_red(quantized_red, x):
        indices = [0] * 16
        # Native row 3 becomes top-down row 0. Both anchors remain zero.
        indices[12 + x] = 3
        return codec.pack(5, 0, 0, [[0, 0, 0], [quantized_red, 0, 0]],
                          [255, 255], indices, [0] * 16)

    @staticmethod
    def _alpha_context(hot_x):
        indices = [0] * 16
        indices[12 + hot_x] = 3
        return header(4, 4) + codec.pack(5, 0, 0, [[0, 0, 0]] * 2,
                                             [1, 255], [0] * 16, indices)

    @staticmethod
    def _gate_state(folder, original, paired_dds):
        # Real tiny native tables, original paired PNGs and selected paired DDSs.
        # No gate, frame-context adapter or decoded-colour dependency is mocked.
        selector = producer.load_module(Path(__file__).with_name('block_select.py'), 'adaptive_control_selector')
        quality = producer.load_module(Path(__file__).with_name('quality.py'), 'adaptive_control_quality')
        with patch.dict(sys.modules, {'quality': quality}):
            pipeline = producer.load_module(Path(__file__).with_name('pipeline.py'), 'adaptive_control_pipeline')
        h, w = original.shape[:2]
        tree = folder / 'selected'
        tree.mkdir()
        table = folder / 'frames.tsv'
        table.write_text(selector.FRAME_HEADER + '\n0\t0\t0\t0\t0\t' + str(w) + '\t' + str(h)
                         + '\t0\t0\t1\n', encoding='utf-8')
        aliases, rows, contexts, alpha_index = [], {}, [], {}
        for number, data in enumerate(paired_dds):
            source, target = 'colour-' + str(number) + '.png', 'colour-' + str(number) + '.dds'
            pixels = decode_top(data)
            Image.fromarray(pixels, 'RGBA').save(folder / source)
            (tree / target).write_bytes(data)
            original_sha = hashlib.sha256((folder / source).read_bytes()).hexdigest()
            rows[source] = {'source': source, 'target': target, 'oldSHA256': original_sha,
                            'logicalWidth': w, 'logicalHeight': h, 'width': w, 'height': h}
            aliases.append({'context': {'source': 'mask-alias-' + str(number),
                'pairedOriginalColour': source, 'pairedOriginalColourSHA256': original_sha,
                'frameContext': {'kind': 'atlas', 'table': 'frames.tsv',
                    'tableSHA256': hashlib.sha256(table.read_bytes()).hexdigest(), 'page': 0, 'rowCount': 1}}})
            contexts.append(pixels[..., 3])
            alpha_index[original_sha] = number
        row = {'logicalWidth': w, 'logicalHeight': h, 'width': w, 'height': h}
        state = {'engine': engine, 'selector': selector, 'quality': quality, 'pipeline': pipeline,
                 'baseline': folder, 'by_path': rows, 'alphaIndexByColourSHA': alpha_index,
                 'recipe': {'stageSeconds': 60}, 'resource_ledger': None}
        return {'aliases': aliases}, row, state, tree, contexts

    def test_overlapping_context_caps_take_minimum_in_either_alias_order(self):
        # Independent block-space golden: frame A spans the top row; frame B
        # spans the right column. The unowned lower-left block retains index12.
        rects, caps = [(0, 0, 2, 1), (1, 0, 2, 2)], [2, 0]
        expected = np.array([[2, 0], [12, 0]], dtype=np.uint8)
        self.assertTrue(np.array_equal(engine.frame_adaptive_block_policy(caps, rects, (2, 2), np), expected))
        self.assertTrue(np.array_equal(engine.frame_adaptive_block_policy(caps[::-1], rects[::-1], (2, 2), np), expected))
        # A second original context exchanges the constraints, rather than
        # overwriting a shared block according to the last alias encountered.
        other = np.array([[0, 0], [12, 2]], dtype=np.uint8)
        self.assertTrue(np.array_equal(engine.frame_adaptive_block_policy([0, 2], rects, (2, 2), np), other))
        for invalid in (-1, True, 13):
            with self.assertRaises(ValueError):
                engine.frame_adaptive_block_policy([invalid], rects[:1], (2, 2), np)
        with self.assertRaises(ValueError):
            engine.frame_adaptive_block_policy([0], [(0, 0, 3, 1)], (2, 2), np)

    def test_raw_alpha_only_red_resolves_from_native_pool_without_fitting(self):
        original = np.full((4, 4, 4), [0, 0, 0, 255], dtype=np.uint8)
        bad = header(4, 4) + payload(mode=5, value=0, alpha=195)
        good = header(4, 4) + payload(mode=5, value=2, alpha=255)
        self.assertTrue(np.array_equal(decode_top(bad), np.full_like(original, [0, 0, 0, 195])))
        self.assertTrue(np.array_equal(decode_top(good), np.full_like(original, [2, 2, 2, 255])))
        load = self._officials([bad, good, bad, bad, bad, bad])
        paired = [header(4, 4) + payload(mode=5, alpha=a) for a in (0, 8)]
        with tempfile.TemporaryDirectory() as temp:
            job, row, state, tree, contexts = self._gate_state(Path(temp), original, paired)
            first = engine.frame_adaptive_project(original, contexts, load, 6, [], np.zeros((1, 1), np.int32), np)
            gate, regions = producer.validate_selection(first, job['aliases'], row, state, tree, None)
            self.assertEqual(gate['frameCount'], 2)
            self.assertEqual(gate['failures'], [])
            self.assertFalse(gate['maskRawAlphaPassed'])
            self.assertEqual(gate['rawAlpha']['nonzeroSourcePixels'], {'samples': 16, 'mae': 60.0, 'p99': 60, 'max': 60})
            self.assertTrue(all(all(name.startswith('rawAlpha:') for name in region['failures']) for region in regions))
            self.assertEqual(engine.frame_adaptive_targets(first, regions, contexts, 1), [])
            with patch.object(engine, 'fit_residual', side_effect=AssertionError('Raw-alpha selection must not fit')) as fit:
                selected, summary = producer.frame_adaptive_search(original, contexts, load, 6, [], job, row, state, tree)
            fit.assert_not_called()
            self.assertTrue(summary['passed'])
            self.assertEqual(summary['stopReason'], 'WEIGHTED_WHOLE_GATE_PASS')
            self.assertEqual(summary['numerator'], 64)
            self.assertEqual(summary['weightedGateCalls'], 2)
            self.assertEqual(summary['adaptiveGateCalls'], 0)
            self.assertEqual(selected.assembled(good[:148]), good)
            final, unused = producer.validate_selection(selected, job['aliases'], row, state, tree, None)
            self.assertTrue(final['passed'])
            self.assertEqual(final['frameCount'], 2)

    def test_raw_alpha_only_unsolved_stops_without_new_fit_or_relaxation(self):
        original = np.full((4, 4, 4), [0, 0, 0, 255], dtype=np.uint8)
        bad = header(4, 4) + payload(mode=5, value=0, alpha=195)
        paired = [header(4, 4) + payload(mode=5, alpha=a) for a in (0, 8)]
        with tempfile.TemporaryDirectory() as temp:
            job, row, state, tree, contexts = self._gate_state(Path(temp), original, paired)
            with patch.object(engine, 'fit_residual', side_effect=AssertionError('No fresh fitting inside selection')) as fit:
                selected, summary = producer.frame_adaptive_search(original, contexts, self._officials([bad] * 6),
                                                                  6, [], job, row, state, tree)
            fit.assert_not_called()
            self.assertIsNone(selected)
            self.assertFalse(summary['passed'])
            self.assertEqual(summary['stopReason'], 'RAW_ALPHA_RED_WITH_ALL_FRAMES_PASS')
            self.assertEqual(summary['weightedGateCalls'], 13)
            self.assertEqual(summary['adaptiveGateCalls'], 1)

    def test_native_joint_context_winner_is_not_first_context_or_max_alpha(self):
        original = np.full((4, 4, 4), [0, 0, 0, 255], dtype=np.uint8)
        a = header(4, 4) + self._sparse_red(5, 0)
        b = header(4, 4) + self._sparse_red(10, 1)
        # Explicit native-decode goldens establish the two error coordinates.
        expected_a, expected_b = original.copy(), original.copy()
        expected_a[0, 0, 0], expected_b[0, 1, 0] = 10, 20
        self.assertTrue(np.array_equal(decode_top(a), expected_a))
        self.assertTrue(np.array_equal(decode_top(b), expected_b))
        load = self._officials([a, b, a, b, a, b])
        paired = [self._alpha_context(x) for x in (0, 1)]
        with tempfile.TemporaryDirectory() as temp:
            job, row, state, tree, contexts = self._gate_state(Path(temp), original, paired)
            one = engine.frame_adaptive_weighted_grid(original, contexts[:1], load, 6, [], np, 0)
            joint = engine.frame_adaptive_weighted_grid(original, contexts, load, 6, [], np, 0)
            self.assertEqual(int(one[0, 0]), 1)
            self.assertEqual(int(joint[0, 0]), 0)
            # Joint RG sums (not an averaged or max-alpha context) are hand goldens.
            self.assertEqual(int(engine.frame_adaptive_scores(original, expected_a, contexts, np, 0)[1][0][0, 0]), 64 * 6502600)
            self.assertEqual(int(engine.frame_adaptive_scores(original, expected_b, contexts, np, 0)[1][0][0, 0]), 64 * 26010400)
            selected, summary = producer.frame_adaptive_search(original, contexts, load, 6, [], job, row, state, tree)
            self.assertTrue(summary['passed'])
            self.assertEqual(summary['weightedGateCalls'], 1)
            self.assertEqual(selected.assembled(a[:148]), a)
            # Reversing original alias/context order preserves the native winner.
            job['aliases'].reverse()
            state['alphaIndexByColourSHA'] = {alias['context']['pairedOriginalColourSHA256']: i for i, alias in enumerate(job['aliases'])}
            selected, reverse = producer.frame_adaptive_search(original, contexts[::-1], load, 6, [], job, row, state, tree)
            self.assertTrue(reverse['passed'])
            self.assertEqual(selected.assembled(a[:148]), a)

    def test_target_budget_uses_real_frame_crop_top_ten_and_native_ties(self):
        original = np.full((16, 16, 4), [0, 0, 0, 255], dtype=np.uint8)
        selection = engine.Selection(original, 'mask', np)
        selection.choice[:] = 0
        selection.pixels[:] = original
        selection.pixels[::4, ::4, 0] = 30
        contexts = [np.full((16, 16), 255, np.uint8), np.zeros((16, 16), np.uint8)]
        region = {'rect': [0, 0, 16, 16], 'failures': ['mask:redTeamTint:p99'], 'alpha_context': 0, 'tail_only': True}
        expected = [(0, 3), (1, 3), (2, 3), (3, 3), (0, 2), (1, 2), (2, 2), (3, 2), (0, 1), (1, 1)]
        self.assertEqual(engine.frame_adaptive_targets(selection, [region], contexts, 10), expected)
        with self.assertRaisesRegex(ValueError, 'budget|Budget'):
            engine.frame_adaptive_targets(selection, [region], contexts, 9)
        invisible = dict(region, alpha_context=1)
        raw_only = {'rect': [0, 0, 16, 16], 'failures': ['rawAlpha:mae']}
        self.assertEqual(engine.frame_adaptive_targets(selection, [invisible, raw_only], contexts, 10), [])
        self.assertEqual(engine.frame_adaptive_targets(selection, [invisible, region], contexts, 10),
                         engine.frame_adaptive_targets(selection, [region, invisible], contexts, 10))
        # Error at (4,4) is inside the partial frame; error at (0,0) is outside.
        cropped = dict(region, rect=[3, 3, 2, 2])
        self.assertEqual(engine.frame_adaptive_targets(selection, [cropped], contexts, 1), [(1, 1)])
        selection.choice[0, 0] = -1
        self.assertEqual(engine.frame_adaptive_targets(selection, [raw_only], contexts, 1), [(0, 0)])
        for invalid in (0, True):
            with self.assertRaises(ValueError):
                engine.frame_adaptive_targets(selection, [], contexts, invalid)

    def test_projection_keeps_only_selected_owned_entries_at_original_native_offsets(self):
        a, b, c, d = [payload(mode=5, value=v) for v in (0, 2, 4, 6)]
        official = header(8, 8) + c + d + a + b
        original = decode_top(official)
        load = self._officials([official] * 6)
        owned = []
        for number, (coordinate, value) in enumerate((((1, 0), 8), ((0, 1), 10), ((1, 0), 12), ((1, 1), 14))):
            body = payload(mode=5, value=value)
            owned.append({'coordinate': coordinate, 'payload': body, 'decoded': decode_top(header(4, 4) + body),
                          'provenance': {'kind': 'owned_mode4_5', 'name': 'owned-' + str(number),
                                         'payloadSHA256': hashlib.sha256(body).hexdigest()}})
        grid = np.array([[0, 6], [7, 0]], dtype=np.int32)
        selected = engine.frame_adaptive_project(original, [original[..., 3]], load, 6, owned, grid, np)
        expected = header(8, 8) + owned[1]['payload'] + d + a + owned[0]['payload']
        self.assertEqual(selected.assembled(official[:148]), expected)
        self.assertTrue(np.array_equal(decode_top(expected), selected.pixels))
        chosen = [(int(bx), int(by), int(selected.choice[by, bx])) for by, bx in zip(*np.nonzero(selected.choice >= 6))]
        self.assertEqual(chosen, [(1, 0, 6), (0, 1, 7)])
        self.assertEqual([option['name'] for option in selected.options[6:]], ['owned-0', 'owned-1'])
        self.assertEqual(len(selected.options), 8)
        self.assertEqual(expected[148:164], owned[1]['payload'])
        self.assertEqual(expected[196:212], owned[0]['payload'])
        moved = grid.copy()
        moved[0, 0] = 6
        with self.assertRaisesRegex(ValueError, 'moved'):
            engine.frame_adaptive_project(original, [original[..., 3]], load, 6, owned, moved, np)


if __name__ == '__main__':
    unittest.main(verbosity=2)
