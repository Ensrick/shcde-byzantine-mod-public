"""Focused production-function regressions. No encoder/GPU/game is invoked.

The convert_one case names its fake encoder and page-decoder boundaries; real
codec fidelity remains a separate bounded Root measurement of actual DDS.
"""
import argparse
import copy
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

import numpy as np
from PIL import Image

import mask_policy
import pipeline
import quality

BINDING = None


def header(width=4, height=4, alpha=3):
    result = bytearray(148)
    result[:4] = b'DDS '
    struct.pack_into('<IIII', result, 4, 124, 0x81007, height, width)
    struct.pack_into('<I', result, 28, 1)
    struct.pack_into('<II', result, 76, 32, 4)
    result[84:88] = b'DX10'
    struct.pack_into('<IIIII', result, 128, 98, 3, 0, 1, alpha)
    return bytes(result) + bytes(width * height)


class ShaderMaskChecks(unittest.TestCase):
    def pixels(self):
        colour = np.full((5, 3, 4), (160, 100, 50, 255), dtype=np.uint8)
        colour[0, :, 3] = (0, 64, 128)
        mask = np.full_like(colour, (128, 192, 17, 64))
        return colour, mask

    def test_unread_input_channels_canonicalize_identically_without_mutation(self):
        _, mask = self.pixels()
        saved = mask.copy()
        other = mask.copy(); other[:, :, 2:] = (255, 255)
        a, b = mask_policy.canonical_mask(mask), mask_policy.canonical_mask(other)
        self.assertTrue(np.array_equal(mask, saved))
        self.assertTrue(np.array_equal(a, b))
        self.assertTrue(np.array_equal(a[:, :, :2], mask[:, :, :2]))
        self.assertTrue(np.all(a[:, :, 2] == 0) and np.all(a[:, :, 3] == 255))

    def test_unread_decoded_channels_do_not_change_rg_verdict_or_shader(self):
        colour, mask = self.pixels()
        decoded = mask.copy(); decoded[:, :, 2:] = (255, 255)
        a = quality.frame_report(colour, colour, mask, mask, palettes=True)
        b = quality.frame_report(colour, colour, mask, decoded, palettes=True)
        self.assertEqual(a['passed'], b['passed'])
        self.assertEqual(a['failures'], b['failures'])
        for channel in mask_policy.MASK_POLICY['requiredChannels']:
            self.assertEqual(a['maskVisibleWeighted'][channel], b['maskVisibleWeighted'][channel])
        self.assertEqual(a['sevenCutoffAlphaCPU'], b['sevenCutoffAlphaCPU'])
        self.assertEqual(a['eightPaletteCutawayCompositeCPU'], b['eightPaletteCutawayCompositeCPU'])
        self.assertGreater(b['maskVisibleWeighted']['alpha']['mae'], 64)

    def test_r_and_g_damage_still_fails_original_bounds(self):
        colour, mask = self.pixels()
        for index, name in ((0, 'redTeamTint'), (1, 'greenChop')):
            decoded = mask.copy(); decoded[:, :, index] = 0
            result = quality.frame_report(colour, colour, mask, decoded)
            self.assertIn('mask:' + name, result['failures'])

    def test_colour_alpha_halo_and_erasure_remain_failures(self):
        colour, mask = self.pixels()
        damaged = colour.copy(); damaged[0, 0, 3] = 65
        self.assertIn('clearPixelsRaisedAbove64', quality.frame_report(colour, damaged, mask, mask)['failures'])
        damaged = colour.copy(); damaged[2, 1, 3] = 159
        self.assertIn('opaquePixelsErased', quality.frame_report(colour, damaged, mask, mask)['failures'])

    def test_cutaway_is_subtractive_colour_alpha_and_ignores_mask_alpha(self):
        colour = np.array([[[200, 100, 50, 128]]], dtype=np.uint8)
        mask = np.array([[[128, 191, 255, 0]]], dtype=np.uint8)
        rgb, alpha = quality.shader_outputs(colour, mask, (.8, .2, .4), .3)
        t = max(0., min(1., 10. * (191 / 255. + .3 - 1.)))
        self.assertAlmostEqual(float(alpha[0, 0, 0]), max(0., 128 / 255. - t * t * (3. - 2. * t)), places=5)
        self.assertAlmostEqual(float(rgb[0, 0, 0]), 200 / 255. * (1. - 128 / 255. + 128 / 255. * .8), places=5)
        other = mask.copy(); other[:, :, 2:] = (0, 255)
        actual = quality.shader_outputs(colour, other, (.8, .2, .4), .3)
        self.assertTrue(np.array_equal(rgb, actual[0]) and np.array_equal(alpha, actual[1]))

    def test_optimized_all_cutoff_palette_outputs_exactly_match_reference(self):
        values = np.arange(256, dtype=np.uint8).reshape(16, 16)
        colour = np.stack((values, np.roll(values, 1, axis=0), 255 - values,
                           np.roll(values, 3, axis=1)), axis=2)
        mask = np.stack((values[::-1], values, 255 - values, np.roll(values, 1, axis=1)), axis=2)
        decoded_colour, decoded_mask = np.roll(colour, 1, axis=1), np.roll(mask, 1, axis=0)
        report = quality.frame_report(colour, decoded_colour, mask, decoded_mask, palettes=True)
        normalized = [(c.astype(np.float32), m.astype(np.float32))
                      for c, m in ((colour, mask), (decoded_colour, decoded_mask))]
        for cutoff in mask_policy.CUTOFFS:
            for name, team in quality.PALETTE.items():
                reference = []
                for (c, m), (raw_c, raw_m) in zip(normalized, ((colour, mask), (decoded_colour, decoded_mask))):
                    rgb = quality.tinted_rgb(c[:, :, :3] / 255., m[:, :, 0:1] / 255., team)
                    for vertex_alpha in (0., .5, 1.):
                        alpha = quality.cutaway_alpha(c[:, :, 3:4] / 255., m[:, :, 1:2] / 255., cutoff, vertex_alpha)
                        old_rgb, old_alpha = quality.shader_outputs(raw_c, raw_m, team, cutoff, vertex_alpha)
                        self.assertTrue(np.array_equal(rgb, old_rgb))
                        self.assertTrue(np.array_equal(alpha, old_alpha))
                    reference.append((old_rgb, old_alpha))  # Final vertexAlpha1, as used by the diagnostic.
                (ra, aa), (rb, ab) = reference
                self.assertEqual(report['sevenCutoffAlphaCPU'][str(cutoff)], quality.metrics(np.abs(aa - ab) * 255.))
                for background, value in (('black', 0.), ('white', 1.)):
                    expected = quality.metrics(np.abs(ra * aa + value * (1. - aa)
                        - rb * ab - value * (1. - ab)) * 255.)
                    self.assertEqual(report['eightPaletteCutawayCompositeCPU'][str(cutoff)][name][background], expected)

    def test_opaque_header_allowed_without_relaxing_other_reader_checks(self):
        with tempfile.TemporaryDirectory(prefix='shader-rg-header-') as temporary:
            path = Path(temporary) / 'test.dds'
            for mode in (0, 1, 3):
                path.write_bytes(header(alpha=mode))
                self.assertEqual(pipeline.dds_info(path)['alphaMode'], mode)
            for offset, value in ((144, 2), (144, 4), (140, 2), (128, 99), (28, 2)):
                raw = bytearray(header()); struct.pack_into('<I', raw, offset, value)
                path.write_bytes(raw)
                with self.assertRaises(ValueError): pipeline.dds_info(path)
            path.write_bytes(header()[:-1])
            with self.assertRaises(ValueError): pipeline.dds_info(path)

    def test_actual_convert_one_canonical_input_padding_and_provenance(self):
        colour, mask = self.pixels()
        with tempfile.TemporaryDirectory(prefix='shader-rg-entry-') as temporary:
            root = Path(temporary); source = root / 'source'; source.mkdir()
            path = source / 'page0_m.png'; Image.fromarray(mask).save(path)
            original_sha = pipeline.sha(path)
            captured = []
            def encoder(_exe, png, output, format_name, backend, alpha_weight):
                output.mkdir()
                with Image.open(png) as image: pixels = np.asarray(image.convert('RGBA')).copy()
                captured.append(pixels)
                self.assertEqual((format_name, backend, alpha_weight), ('BC7_UNORM', 'gpu', 32))
                result = output / (png.stem + '.dds')
                result.write_bytes(header(pixels.shape[1], pixels.shape[0]))
                return result, {'boundary': 'Synthetic header/payload; no real encoder or decoder acceptance'}
            row = {'source': path.name, 'oldSHA256': original_sha, 'width': 3, 'height': 5, 'role': 'mask'}
            with patch.object(pipeline, 'run_encoder', encoder), patch.object(pipeline, 'validate_page', return_value={}):
                result = pipeline.convert_one(source, root / 'work', None, row, 'gpu', mask_policy=BINDING)
            prepared = captured[0]
            self.assertEqual(prepared.shape, (8, 4, 4))
            self.assertTrue(np.array_equal(prepared[3:, :3, :2], mask[:, :, :2]))
            self.assertTrue(np.all(prepared[:, :, 2] == 0) and np.all(prepared[:, :, 3] == 255))
            self.assertEqual(pipeline.sha(path), original_sha)
            mask_policy.require_encoding(result, BINDING)
            self.assertFalse(result['paddingPreservesAllLogicalPixels'])
            bad = copy.deepcopy(result); bad['maskEncoding']['derivedLogicalRG_SHA256'] = 'f' * 64
            with self.assertRaises(ValueError): mask_policy.require_encoding(bad, BINDING)
            # Actual direct gate must not call any historical codec fallback or fit path.
            Image.fromarray(colour).save(source / 'page0.png')
            colour_row = dict(result, source='page0.png', target='page0.dds', role='colour')
            entries = [{'slot': 0, 'alternate': 0, 'page': 0, 'x': 0, 'y': 0, 'width': 3, 'height': 5}]
            with patch.object(pipeline, 'logical_pixels', side_effect=[colour, mask_policy.canonical_mask(mask)]), \
                    patch.object(pipeline, 'mask_exception_allowed', side_effect=AssertionError('Legacy fitting reached')):
                reports = pipeline.gated_page(source, root, colour_row, result, entries, root, None, 'gpu', 32)
            self.assertTrue(reports[0]['passed'])

    def test_exact_shader_proof_refuses_mutation(self):
        with tempfile.TemporaryDirectory(prefix='shader-rg-proof-') as temporary:
            path = Path(temporary) / 'proof.json'
            path.write_bytes(Path(BINDING['shaderProof']['path']).read_bytes() + b'\n')
            with self.assertRaises(ValueError): mask_policy.shader_policy(path)

    def test_actual_batch_colour_cache_copy_has_fresh_lineage_without_refitting(self):
        # One-entry unit fixture of the real batch branch. The separate release
        # helper enforces actual49 and native-proof lineage; that is not mocked proof here.
        colour, _ = self.pixels()
        with tempfile.TemporaryDirectory(prefix='shader-rg-cache-') as temporary:
            root = Path(temporary); source = root / 'source'; source.mkdir()
            Image.fromarray(colour).save(source / 'page0.png')
            old_sha = pipeline.sha(source / 'page0.png')
            cached = root / 'cached.dds'; cached.write_bytes(header(4, 8, alpha=1))
            row = {'source': 'page0.png', 'oldSHA256': old_sha, 'width': 3, 'height': 5, 'role': 'colour'}
            prior = dict(row, logicalWidth=3, logicalHeight=5, width=4, height=8,
                target='page0.dds', newSHA256=pipeline.sha(cached), format='BC7_UNORM', dds=pipeline.dds_info(cached),
                corpusRepair={'historical': True}, codecException={'historical': True}, priorEncoderTiming={},
                reusedExactSourceIdentity='historical-alias/page0.png')
            cache = {'binding': {'source': 'evidence/codec/colour-cache/index.json', 'sha256': 'a' * 64, 'bytes': 1},
                'entries': {old_sha: {'candidatePath': cached, 'candidateSHA256': pipeline.sha(cached),
                    'sourceSHA256': old_sha, 'proofSHA256': 'b' * 64, 'row': prior}}}
            output = root / 'run'; output.mkdir()
            with patch.object(pipeline, 'run_encoder', side_effect=AssertionError('Colour unexpectedly refitted')), \
                    patch.object(pipeline, 'validate_page', return_value={'boundary': 'Decoder omitted in copy unit'}), \
                    patch.object(pipeline, 'regenerate_metadata', return_value=([], {})), \
                    patch.object(pipeline, 'finish', side_effect=lambda *args: args[7]), \
                    patch.object(pipeline.shutil, 'disk_usage', return_value=SimpleNamespace(free=20 * 1024 ** 3)):
                result = pipeline.batch(source, output, None, 'gpu', 32, {'page0.png': old_sha}, {},
                                        [row], {}, {}, colour_cache=cache)
            self.assertEqual(pipeline.sha(output / 'art/page0.dds'), pipeline.sha(cached))
            self.assertEqual(result[0]['colourCache'], {'sourceSHA256': old_sha, 'proofSHA256': 'b' * 64})
            for field in ('corpusRepair', 'codecException', 'priorEncoderTiming', 'reusedExactSourceIdentity'):
                self.assertNotIn(field, result[0])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shader-proof', required=True)
    args = parser.parse_args()
    BINDING = mask_policy.shader_policy(args.shader_proof)
    unittest.main(argv=['shader_mask_checks'], verbosity=2)
