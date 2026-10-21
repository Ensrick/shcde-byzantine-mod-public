"""Tiny authored-PNG/atlas fixtures for the finite offline review composer.

Only 8x8 synthetic images are decoded. The compose refusal and encoder cleanup
checks use fail-fast mocks and a fake owned child; they do not create real review
media or call production_bank, ffmpeg, Blender, storage guards, a game, or native/
GPU rendering. The actual captured CPU shader helper is imported for tint only.
Windows encoder_child creation-time/handle/API behavior remains unverified.
Source/art quality, capacity and actual media remain separate gates.
"""
import argparse
from contextlib import contextmanager, ExitStack
import copy
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

import numpy as np
from PIL import Image

import compose_standing_review as subject


WORK = None


def save(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


class ToyBank:
    """Two phases/two facings, retaining native slot stride8 and bottom-left TSV."""
    phases, facings, size, pivot = 2, (0, 1), (8, 8), (4, 6)

    def __init__(self, root):
        self.root = Path(root)
        self.raw, self.finished, self.atlas = [self.root / name for name in ('raw', 'finished', 'atlas')]
        for folder in (self.raw, self.finished, self.atlas):
            folder.mkdir(parents=True)
        self.colours, self.masks, self.manifests, self.tables = {}, {}, {}, {}
        raw_frames = []
        for phase in range(self.phases):
            for facing in self.facings:
                key = f'{phase:03d}_{facing}'
                raw_frames.append(dict(key=key, phase_index=phase, horse_facing=facing,
                                       slot=5000 + phase * 8 + facing,
                                       seat_anchor_px=[0., 0.] if phase == 0 else [9., -7.], images={}))
                for layer in ('lower', 'upper'):
                    colour = Image.new('RGBA', self.size)
                    mask = Image.new('RGBA', self.size)
                    points = ([(2, 4, (120, 100, 80, 255), 128),
                               (3, 5, (60, 120, 180, 255), 255),
                               (1, 6, (0, 0, 0, 149), 0),
                               (4, 5, (90, 30, 20, 128), 64)] if layer == 'lower' else
                              [(1, 1, (80, 100, 120, 255), 128),
                               (2, 1, (180, 80, 100, 255), 255),
                               (1, 2, (90, 160, 60, 128), 64),
                               (3, 3, (200, 170, 140, 128), 0)])
                    if layer == 'upper' and facing == 1:
                        points.append((4, 2, (70, 90, 130, 255), 0))
                    for x, y, rgba, red in points:
                        # Distinguish every phase/facing without changing alpha/bounds.
                        if rgba[:3] != (0, 0, 0):
                            rgba = (rgba[0] + phase + facing, *rgba[1:])
                        colour.putpixel((x, y), rgba)
                        green = int(np.clip(np.rint(189.84 + 2.23457 * (y - self.pivot[1])), 0, 255))
                        mask.putpixel((x, y), (red, green, 0, rgba[3]))
                    self.colours[(phase, facing, layer)] = colour
                    self.masks[(phase, facing, layer)] = mask
        self.raw_doc = dict(schema='border_rider_export_frames/1', action=subject.ACTION,
                            complete=True, input_sha256='1' * 64, exporter_sha256='2' * 64,
                            inputs_sha256='3' * 64, camera=dict(canvas=list(self.size),
                            pivot_px_top_left=list(self.pivot)), frames=raw_frames)
        self.finished_doc = dict(copy.deepcopy(self.raw_doc), finish_sha256='4' * 64)
        self.rebuild_images()

    def rebuild_images(self):
        """Write only synthetic images, then bind their actual hashes and geometry."""
        rows = []
        for raw in self.raw_doc['frames'][:4]:
            row = dict(copy.deepcopy(raw), images={})
            phase, facing = row['phase_index'], row['horse_facing']
            for layer in ('lower', 'upper'):
                name, mask = row['key'] + '_' + layer + '.png', row['key'] + '_' + layer + '_m.png'
                colour, team = self.colours[(phase, facing, layer)], self.masks[(phase, facing, layer)]
                colour.save(self.finished / name)
                team.save(self.finished / mask)
                row['images'][layer] = dict(path=name, mask=mask, sha256=subject.sha(self.finished / name),
                    mask_sha256=subject.sha(self.finished / mask), bounds=list(colour.getbbox()))
            Image.alpha_composite(self.colours[(phase, facing, 'lower')],
                                  self.colours[(phase, facing, 'upper')]).save(self.finished / (row['key'] + '_composite.png'))
            rows.append(row)
        self.finished_doc['frames'] = rows
        for layer in ('lower', 'upper'):
            folder = self.atlas / layer
            folder.mkdir(exist_ok=True)
            beauty, mask = Image.new('RGBA', (32, 16)), Image.new('RGBA', (32, 16))
            frames = []
            lines = ['slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu']
            for index, row in enumerate(rows):
                phase, facing = row['phase_index'], row['horse_facing']
                item = row['images'][layer]
                left, top, right, bottom = item['bounds']
                width, height, x, y = right-left, bottom-top, 2+(index % 2)*12, 1+(index // 2)*7
                px, py, slot = self.pivot[0]-left, bottom-self.pivot[1], phase*8+facing
                for image, canvas in ((self.colours[(phase, facing, layer)], beauty),
                                      (self.masks[(phase, facing, layer)], mask)):
                    canvas.paste(image.crop(item['bounds']), (x, y))
                frame = dict(source=copy.deepcopy(item), box=item['bounds'], slot=slot, export_id=row['slot'],
                             page=0, x=x, y=y, w=width, h=height, pivot_x=px, pivot_y=py,
                             rect_bottom_left=[x, 16-y-height, width, height])
                frames.append(frame)
                lines.append('\t'.join(map(str, (slot, 0, 0, x, 16-y-height, width, height, px/width, py/height, 64))))
            beauty.save(folder / 'page0.png')
            mask.save(folder / 'page0_m.png')
            self.tables[layer] = lines
            self.manifests[layer] = dict(schema='border_rider_action_atlas/1', action=subject.ACTION,
                layer=layer, frame_count=4, frames=frames,
                pages=[dict(file='page0.png', mask='page0_m.png', size=[32, 16],
                            sha256=subject.sha(folder/'page0.png'), mask_sha256=subject.sha(folder/'page0_m.png'))])
        self.metadata()

    def metadata(self, rebind_raw=True):
        save(self.raw/'frames.json', self.raw_doc)
        if rebind_raw:
            self.finished_doc['raw_receipt_sha256'] = subject.sha(self.raw/'frames.json')
        save(self.finished/'frames.json', self.finished_doc)
        for layer, manifest in self.manifests.items():
            folder = self.atlas/layer
            (folder/'frames.tsv').write_text('\n'.join(self.tables[layer]) + '\n', encoding='utf-8')
            manifest.update(input_frames_sha256=subject.sha(self.finished/'frames.json'),
                            frames_tsv_sha256=subject.sha(folder/'frames.tsv'))
            save(folder/'manifest.json', manifest)

    def open(self):
        return subject.Bank(self.raw, self.finished, self.atlas, self.phases, self.facings)


class ComposerChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='toy-composer-', dir=WORK)
        self.addCleanup(self.temp.cleanup)
        self.root, self.counter = Path(self.temp.name), 0

    def fresh(self):
        self.counter += 1
        return ToyBank(self.root/str(self.counter))

    def test_native_bottom_left_tsv_pivot_and_full_canvas_restore(self):
        toy = self.fresh()
        bank = toy.open()
        self.assertEqual(bank.size, (8, 8))
        self.assertEqual(set(bank.frames['upper']), {0, 1, 8, 9})
        for phase in range(2):
            for facing in (0, 1):
                for layer in ('lower', 'upper'):
                    colour, mask = bank.layer(phase, facing, layer)
                    self.assertEqual(colour.tobytes(), toy.colours[(phase, facing, layer)].tobytes())
                    self.assertEqual(mask.tobytes(), toy.masks[(phase, facing, layer)].tobytes())
        self.assertEqual(bank.check_pixels(), dict(phaseFacingPairs=4, atlasBeautyMaskCropComparisons=16,
                                                  synchronizedComposites=4, semanticChecked=False))

    def test_continuous_r_tint_preserves_shadow_alpha_and_ignores_g(self):
        toy = self.fresh()
        colour, mask = toy.colours[(0, 0, 'lower')], toy.masks[(0, 0, 'lower')]
        original, helper = colour.tobytes(), subject.shader_helper()
        team = (.5, .25, 1.)
        tinted = subject.tint(colour, mask, team, helper)
        self.assertEqual(tinted.getpixel((2, 4)), (90, 62, 80, 255))  # R128, not binary tint.
        self.assertEqual(tinted.getpixel((3, 5)), (30, 30, 180, 255))  # R255.
        self.assertEqual(tinted.getpixel((4, 5)), (79, 24, 20, 128))   # R64, partial beauty alpha.
        self.assertEqual(tinted.getpixel((1, 6)), (0, 0, 0, 149))     # Existing shadow, G nonzero.
        changed = np.array(mask)
        changed[:, :, 1:] = (255, 255, 0)  # G/B/A do not enter the normal RGB proxy.
        self.assertEqual(subject.tint(colour, Image.fromarray(changed), team, helper).tobytes(), tinted.tobytes())
        self.assertEqual(colour.tobytes(), original)
        self.assertEqual(tinted.getchannel('A').tobytes(), colour.getchannel('A').tobytes())
        up, um = toy.colours[(0, 0, 'upper')], toy.masks[(0, 0, 'upper')]
        self.assertEqual(subject.tint(up, um, team, helper).getpixel((3, 3)), up.getpixel((3, 3)))

    def test_independent_anchor_sign_global_padding_and_no_clipping(self):
        toy = self.fresh()
        bank = toy.open()
        self.assertEqual(bank.shift(1, 0, 0), (9, 7))
        self.assertEqual(bank.shift(0, 1, 0), (-9, -7))
        layout = bank.layout()
        self.assertEqual(layout, dict(padding=[12, 10, 10, 7], tile=[30, 26], anchorPairs=8))
        for facing in (0, 1):
            for lower in range(2):
                for upper in range(2):
                    frame = bank.paired(lower, upper, facing, layout)
                    lo, up = toy.colours[(lower, facing, 'lower')], toy.colours[(upper, facing, 'upper')]
                    # All synthetic upper/lower occupied pixels are disjoint, so lost alpha is detectable.
                    self.assertEqual(int(np.asarray(frame)[:, :, 3].sum()),
                                     int(np.asarray(lo)[:, :, 3].sum()) + int(np.asarray(up)[:, :, 3].sum()))
                    dx, dy = bank.shift(lower, upper, facing)
                    self.assertEqual(frame.getpixel((12+dx+1, 10+dy+1)), up.getpixel((1, 1)))
        for lower, upper in ((0, 1), (1, 0)):
            with self.assertRaisesRegex(ValueError, 'clip'):
                bank.paired(lower, upper, 0, dict(padding=[0, 0, 0, 0], tile=[8, 8]))

    def test_corrupted_beauty_and_mask_atlas_pages_refuse(self):
        for name in ('page0.png', 'page0_m.png'):
            with self.subTest(page=name):
                toy = self.fresh()
                path = toy.atlas/'upper'/name
                data = path.read_bytes()
                path.write_bytes(data[:-1] + bytes((data[-1] ^ 1,)))
                with self.assertRaisesRegex(ValueError, 'Atlas page hash changed'):
                    toy.open().layer(0, 0, 'upper')

    def test_rehashed_authored_mask_alpha_blue_and_transparent_channels_refuse(self):
        for kind in ('alpha', 'blue', 'transparent'):
            with self.subTest(kind=kind):
                toy = self.fresh()
                mask = toy.masks[(0, 0, 'upper')]
                if kind == 'alpha':
                    r, g, b, _ = mask.getpixel((1, 1))
                    mask.putpixel((1, 1), (r, g, b, 123))
                elif kind == 'blue':
                    r, g, _, a = mask.getpixel((1, 1))
                    mask.putpixel((1, 1), (r, g, 1, a))
                else:
                    # Inside the trim, but a transparent hole in the beauty.
                    mask.putpixel((2, 2), (0, 1, 0, 0))
                toy.rebuild_images()
                with self.assertRaisesRegex(ValueError, 'Mask alpha|Mask B/transparent'):
                    toy.open().layer(0, 0, 'upper')

    def test_missing_and_duplicate_coverage_refuse_with_valid_metadata_hashes(self):
        for kind in ('finished_missing', 'finished_duplicate', 'raw_missing', 'raw_duplicate',
                     'atlas_missing', 'atlas_duplicate', 'tsv_duplicate'):
            with self.subTest(kind=kind):
                toy = self.fresh()
                if kind.startswith('finished_'):
                    rows = toy.finished_doc['frames']
                elif kind.startswith('raw_'):
                    rows = toy.raw_doc['frames']
                else:
                    rows = toy.manifests['upper']['frames']
                if kind == 'tsv_duplicate':
                    toy.tables['upper'][2] = toy.tables['upper'][1]
                elif kind.endswith('missing'):
                    rows.pop()
                else:
                    rows.append(copy.deepcopy(rows[0]))
                toy.metadata()
                with self.assertRaises(ValueError):
                    toy.open()

    def test_finished_raw_and_atlas_finished_identity_mismatch_refuse(self):
        toy = self.fresh()
        toy.finished_doc['raw_receipt_sha256'] = '0' * 64
        toy.metadata(rebind_raw=False)
        with self.assertRaisesRegex(ValueError, 'Finished/raw identity mismatch'):
            toy.open()
        toy = self.fresh()
        manifest = toy.manifests['upper']
        manifest['input_frames_sha256'] = '0' * 64
        save(toy.atlas/'upper'/'manifest.json', manifest)
        with self.assertRaisesRegex(ValueError, 'Atlas/finished identity mismatch'):
            toy.open()

    def test_rehashed_tsv_origin_pivot_and_saved_composite_damage_refuse(self):
        for kind in ('origin', 'pivot'):
            with self.subTest(kind=kind):
                toy = self.fresh()
                cells = toy.tables['upper'][1].split('\t')
                cells[4 if kind == 'origin' else 7] = '0'
                toy.tables['upper'][1] = '\t'.join(cells)
                toy.metadata()
                with self.assertRaisesRegex(ValueError, 'TSV rectangle|TSV pivot'):
                    toy.open()
        toy = self.fresh()
        path = toy.finished/'000_0_composite.png'
        with Image.open(path) as image:
            damaged = image.convert('RGBA')
        damaged.putpixel((0, 0), (0, 0, 0, 1))
        damaged.save(path)
        with self.assertRaisesRegex(ValueError, 'Saved synchronized composite differs'):
            toy.open().check_pixels()

    def test_existing_review_or_evidence_refuses_before_any_production_work(self):
        for existing_name in ('destination', 'evidence'):
            with self.subTest(existing=existing_name):
                root = self.root/existing_name
                destination, evidence = root/'review', root/'evidence'
                existing = destination if existing_name == 'destination' else evidence
                existing.mkdir(parents=True)
                sentinel = existing/'original.bin'
                sentinel.write_bytes(b'Existing author evidence must remain exact.\x00\xff')
                original = sentinel.read_bytes()
                plan = dict(destination=str(destination), evidence=str(evidence), ffmpeg='never-execute')
                forbidden = ('make_plan', 'production_bank', 'encode_movie', 'encoder_child',
                             'storage', 'Resources', 'physical', 'inventory_matches', 'compose_locked')
                with ExitStack() as stack:
                    blocked = {name: stack.enter_context(patch.object(subject, name,
                        side_effect=AssertionError('Existing result reached forbidden '+name))) for name in forbidden}
                    popen = stack.enter_context(patch.object(subject.subprocess, 'Popen',
                        side_effect=AssertionError('No real child is authorized by this fixture')))
                    with self.assertRaisesRegex(ValueError, 'Existing result/evidence must be preserved'):
                        subject.compose(plan)
                    for mocked in (*blocked.values(), popen):
                        mocked.assert_not_called()
                self.assertEqual(sentinel.read_bytes(), original)
                self.assertEqual(list(existing.iterdir()), [sentinel])
                self.assertFalse((evidence if existing_name == 'destination' else destination).exists())

    def test_production_plan_survives_json_roundtrip(self):
        """Real plan builder with controlled metadata; no binaries/art/OS queried."""
        proposal = json.loads((subject.OWN/'ASSEMBLED_REVIEW_PROPOSAL.json').read_bytes())
        ffmpeg = self.root/'fake-ffmpeg.exe'
        original_sha = subject.sha
        def fake_binary_sha(path):
            if Path(path) == ffmpeg:
                return proposal['ffmpegSha256']
            if Path(path) == Path(subject.sys.executable):
                return proposal['pythonSha256']
            return original_sha(path)
        bank = Mock(size=(384, 384), pivot=(192, 256))
        bank.inventory.return_value = {}
        bank.layout.return_value = {'padding':[4,4,4,4], 'tile':[392,392], 'anchorPairs':32768}
        helper = Mock(PALETTE={'red':(.8,.109,.219), 'blue':(.058,.572,.831)})
        modules = {name:{'path':'fixture-module', 'sha256':digest}
                   for name,digest in proposal['imageLibraryHashes'].items()}
        with patch.object(subject, 'committed_sources'), patch.object(subject, 'inventory_matches'), \
             patch.object(subject, 'physical', return_value={'physical':'\\\\?\\C:\\fixture'}), \
             patch.object(subject, 'sha', side_effect=fake_binary_sha), \
             patch.object(subject, 'image_library_files', return_value=modules), \
             patch.object(subject, 'production_bank', return_value=bank), \
             patch.object(subject, 'shader_helper', return_value=helper), \
             patch.object(subject, 'playback', return_value=[]), \
             patch.object(subject.subprocess, 'check_output', return_value=b'fixture-owned-commit\n'):
            plan = subject.make_plan(Path('C:/CodexArtReviews/border-r169-standing-aim3-review-1'),
                                     subject.OWN/'_work/fixture-plan-no-output', ffmpeg)
        self.assertEqual(plan, json.loads(json.dumps(plan)))

    def test_actual_decoded_strip_has_three_labelled_frames_and_refuses_truncation(self):
        """Synthetic decoded bytes only; native decode/filter selection remains unrun."""
        pixels = b''.join(bytes(rgb)*16 for rgb in ((255,0,0),(0,255,0),(0,0,255)))
        sheet = subject.decoded_strip(pixels, (4,4))
        self.assertEqual(sheet.size, (6,50))
        self.assertEqual([sheet.getpixel((x,48)) for x in (0,2,4)],
                         [(255,0,0),(0,255,0),(0,0,255)])
        with self.assertRaisesRegex(ValueError, 'selected-frame count'):
            subject.decoded_strip(pixels[:-1], (4,4))
        with self.assertRaisesRegex(ValueError, 'Invalid decoded geometry'):
            subject.decoded_strip(pixels, (3,4))

    def test_frame_generator_failure_cleans_only_fake_owned_child_and_writer(self):
        """Actual encode_movie control flow; encoder_child and OS handles are fake."""
        producer_closed = threading.Event()

        class Pipe:
            def __init__(self):
                self.chunks, self.closed = [], False

            def write(self, data):
                self.chunks.append(data)

            def close(self):
                self.closed = True
                producer_closed.set()

        class Child:
            def __init__(self, pid):
                self.pid, self.returncode = pid, None
                self.stdin = Pipe()
                self.terminated, self.killed, self.waits = 0, 0, []

            def poll(self):
                # Deterministic fake boundary: let the real writer finish/fail first.
                if not producer_closed.wait(timeout=2):
                    raise AssertionError('Synthetic frame writer did not close')
                return self.returncode

            def terminate(self):
                self.terminated += 1
                self.returncode = -15

            def kill(self):
                self.killed += 1
                self.returncode = -9

            def wait(self, timeout):
                self.waits.append(timeout)
                if self.returncode is None:
                    raise AssertionError('Wait before owned fake child termination')
                return self.returncode

        owned, foreign = Child(12001), Child(12002)
        context_exits, writers = [], []

        @contextmanager
        def fake_encoder(argv, prefix, env, **pipes):
            self.assertEqual(argv[0], 'fake-ffmpeg')
            self.assertEqual(env, {'TEMP': 'synthetic-child-only'})
            self.assertIn('stdin', pipes)
            try:
                yield owned
            finally:
                # Deliberately no cleanup here: encode_movie must do it itself.
                context_exits.append(owned.pid)

        def broken_frames():
            yield Image.new('RGB', (2, 2), (10, 20, 30))
            raise RuntimeError('Injected source generator failure')

        original_thread = threading.Thread

        def track_writer(*args, **kwargs):
            writer = original_thread(*args, **kwargs)
            writers.append(writer)
            return writer

        resources = Mock()
        with patch.object(subject, 'encoder_child', side_effect=fake_encoder) as factory, \
             patch.object(subject.subprocess, 'Popen', side_effect=AssertionError('Unexpected real process')) as popen, \
             patch.object(subject.threading, 'Thread', side_effect=track_writer):
            with self.assertRaisesRegex(ValueError, 'Frame production/pipe failed'):
                subject.encode_movie('fake-ffmpeg', self.root/'never-created.mp4', broken_frames(), (2, 2),
                                     resources, self.root/'fake-encoder.log', {'TEMP': 'synthetic-child-only'})
            factory.assert_called_once()
            popen.assert_not_called()
        self.assertEqual(owned.stdin.chunks, [bytes((10, 20, 30))*4])
        self.assertTrue(owned.stdin.closed and producer_closed.is_set())
        self.assertEqual((owned.terminated, owned.killed, owned.waits, owned.returncode), (1, 0, [5], -15))
        self.assertEqual((foreign.terminated, foreign.killed, foreign.waits), (0, 0, []))
        self.assertFalse(foreign.stdin.closed)
        self.assertEqual(context_exits, [owned.pid])
        self.assertEqual(len(writers), 1)
        self.assertFalse(writers[0].is_alive())
        self.assertFalse((self.root/'never-created.mp4').exists())
        resources.check.assert_called_once_with()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path)
    args, remaining = parser.parse_known_args()
    if args.work:
        args.work.mkdir(parents=True, exist_ok=True)
        WORK = str(args.work)
    unittest.main(argv=[__file__, *remaining], verbosity=2)
