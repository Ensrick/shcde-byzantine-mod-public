"""Pack complete Mameluk frame pairs and verify their atlas readback."""
import argparse
import hashlib
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageFilter

from shadow import shadow_coverage
WIDTH = 1024
HEIGHT = 1024


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def tracks(core=False, lamellar=False):
    actions = ('idle', 'attentive', 'walk', 'gallop', 'melee', 'death', 'arrow_death')
    actions += tuple(f'{mode}_{aim}_upper' for mode in ('standing', 'riding') for aim in range(8))
    actions += ('standing_0_lower', 'riding_0_lower')
    return [(armour, weapon, action) for armour in (('scale',) if core and not lamellar else ('scale', 'lamellar'))
            for weapon in ('saber', 'lance') for action in actions]


def verified_track(folder, armour, weapon, action):
    receipt = json.loads((folder / 'receipt.json').read_text(encoding='utf8'))
    motion, split = track_source(action)
    assert (receipt['armour'], receipt['weapon'], receipt['action'], receipt.get('split')) == (armour, weapon, motion, split)
    assert not receipt['pilot'] and receipt['exact_readback'] and receipt['team_pixels']
    assert bool(receipt['shadow_only_pixels']) == (split != 'upper')
    phases = 18 if motion == 'melee' else 24 if motion in ('death', 'arrow_death') else 32
    assert receipt['phases'] == phases
    assert receipt['frames'] == [f'{phase:03d}_{face}' for phase in range(phases) for face in range(8)]
    rows = (folder / 'frames.tsv').read_text(encoding='utf8').splitlines()
    assert len(rows) == phases * 8 and all(len(row.split('\t')) == (9 if split else 7) for row in rows)
    aliases = verified_aliases(receipt)
    if aliases:
        row_by_name = dict(zip(receipt['frames'], rows))
        assert all(row_by_name[stem] == row_by_name[source] for stem, source in aliases.items())
    for i, page in enumerate(receipt['pages']):
        assert set(page) == {f'page{i}.png', f'page{i}_m.png'}
        assert all(re.fullmatch(r'[0-9a-f]{64}', expected) and digest(folder / name) == expected
                   for name, expected in page.items())
    assert 0 < len(receipt['pages']) < 40
    return receipt


def track_source(action):
    if action.endswith(('_upper', '_lower')):
        return tuple(action.rsplit('_', 1))
    return action, None


def verified_aliases(manifest):
    aliases = manifest.get('frame_aliases', {})
    if aliases:
        assert not manifest['pilot'] and (manifest['split'] == 'lower' or manifest.get('schedule') == 'core')
        indices = {stem: i for i, stem in enumerate(manifest['frames'])}
        seats = manifest['seat_anchors']
        for stem, source in aliases.items():
            assert source not in aliases and indices[source] < indices[stem]
            assert stem[-1] == source[-1]
            if manifest['split']:
                assert seats[stem] == seats[source]
    return aliases


def pack(raw, destination, pilot):
    manifest = json.loads((raw / 'frames.json').read_text(encoding='utf8'))
    phases = manifest['phases']
    names = manifest['frames']
    assert manifest['pilot'] == pilot
    if pilot:
        assert len(names) == 8 and all(stem.endswith(f'_{facing}') for facing, stem in enumerate(names))
    else:
        assert names == [f'{phase:03d}_{face}' for phase in range(phases) for face in range(8)]
    pivot_x, pivot_y = manifest['ground_pivot']
    split = manifest.get('split')
    aliases = verified_aliases(manifest)
    shadow, depth = manifest['shadow'], manifest['mask']
    destination.mkdir(parents=True, exist_ok=False)
    page, mask_page = Image.new('RGBA', (WIDTH, HEIGHT)), Image.new('RGBA', (WIDTH, HEIGHT))
    number, left, top, shelf = 0, 2, 2, 0
    rows, pages, staged = {}, [], []
    topologies = {}
    team_pixels = shadow_pixels = 0

    def flush():
        right = WIDTH
        bottom = min(HEIGHT, 1 << (top + shelf + 1).bit_length())
        colour_path, mask_path = [destination / f'page{number}{suffix}.png' for suffix in ('', '_m')]
        page.crop((0, 0, right, bottom)).save(colour_path, compress_level=3)
        mask_page.crop((0, 0, right, bottom)).save(mask_path, compress_level=3)
        with Image.open(colour_path) as read_colour, Image.open(mask_path) as read_mask:
            for stem, row, pixels, mask_pixels in staged:
                x, y, w, h = row[1:5]
                rect = (x, y, x + w, y + h)
                assert read_colour.crop(rect).tobytes() == pixels and read_mask.crop(rect).tobytes() == mask_pixels
                rows[stem] = (number, x, bottom - y - h, w, h, *row[5:])
        staged.clear()
        pages.append({path.name: digest(path) for path in (colour_path, mask_path)})

    for stem in names:
        if stem in aliases:
            continue
        with Image.open(raw / f'{stem}_colour.png') as source, Image.open(raw / f'{stem}_mask.png') as mask:
            body = source.convert('RGBA')
            team_raw = np.asarray(mask.convert('RGBA'))
        assert body.size == (team_raw.shape[1], team_raw.shape[0])
        width, height = body.size
        alpha = np.asarray(body.getchannel('A'))
        # Use the same evaluated, ground-projected polygon silhouette as the
        # existing production renderer. Colour and mask share final coverage.
        if split == 'upper':
            shadow_alpha = Image.new('L', body.size)
            colour = body
        else:
            with np.load(raw / f'{stem}_shadow.npz') as native:
                name = str(native['topology'])
                if name not in topologies:
                    topologies[name] = np.load(raw / name)
                coverage = shadow_coverage(native['pts32'] / 32, topologies[name], body.size, shadow['supersample'])
            layer = Image.new('RGBA', body.size)
            shadow_alpha = coverage.point(lambda value: round(value * shadow['alpha'] / 255))
            layer.putalpha(shadow_alpha)
            colour = Image.alpha_composite(layer, body)
        final_alpha = np.asarray(colour.getchannel('A'))
        mask_values = np.zeros((height, width, 4), dtype=np.uint8)
        mask_values[:, :, 0] = np.rint(team_raw[:, :, 0] * (alpha / np.maximum(final_alpha, 1)))
        mask_values[:, :, 1] = np.clip(np.rint(depth['green_intercept'] + depth['green_slope_per_px'] * (np.arange(height)[:, None] - pivot_y)), 0, 255)
        mask_values[:, :, 3] = final_alpha
        mask_values[final_alpha == 0] = 0
        shadow_only = (np.asarray(shadow_alpha) > 0) & (alpha == 0)
        assert not np.any(mask_values[:, :, 0][shadow_only])
        shadow_pixels += int(shadow_only.sum())
        team_pixels += int(np.count_nonzero(mask_values[:, :, 0]))
        bound = colour.getchannel('A').getbbox()
        assert bound and min(bound[:2]) > 0 and bound[2] < width and bound[3] < height, (stem, bound, body.size)
        crop = (min(bound[0], pivot_x) - 1, min(bound[1], pivot_y) - 1,
                max(bound[2], pivot_x) + 1, max(bound[3], pivot_y) + 1)
        image = colour.crop(crop)
        linear_mask = Image.fromarray(mask_values).crop(crop)
        w, h = image.size
        if left + w + 2 > WIDTH:
            left, top, shelf = 2, top + shelf + 2, 0
        if top + h + 2 > HEIGHT:
            flush()
            number += 1
            page, mask_page = Image.new('RGBA', (WIDTH, HEIGHT)), Image.new('RGBA', (WIDTH, HEIGHT))
            left, top, shelf = 2, 2, 0
        page.paste(image, (left, top))
        mask_page.paste(linear_mask, (left, top))
        row = (number, left, top, w, h, (pivot_x - crop[0]) / w, (crop[3] - pivot_y) / h)
        if split:
            sx, sy = manifest['seat_anchors'][stem]
            assert 0 < sx < width and 0 < sy < height
            row += (round(sx - pivot_x, 5), round(sy - (height - pivot_y), 5))
        staged.append((stem, row, image.tobytes(), linear_mask.tobytes()))
        left += w + 2
        shelf = max(shelf, h)
    flush()
    assert len(rows) + len(aliases) == len(names) and team_pixels and bool(shadow_pixels) == (split != 'upper')
    (destination / 'frames.tsv').write_text(
        ''.join('\t'.join(map(str, rows[aliases.get(stem, stem)])) + '\n' for stem in names), encoding='utf8')
    receipt = dict(manifest, pages=pages, exact_readback=True, team_pixels=team_pixels, shadow_only_pixels=shadow_pixels)
    (destination / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf8')
    return receipt


def portrait(raw, output):
    """Fit the approved quarter-view mounted frame into the native portrait area."""
    with Image.open(raw / '000_2_colour.png') as frame:
        actor = frame.convert('RGBA')
    actor = actor.crop(actor.getchannel('A').getbbox())
    actor.thumbnail((124, 194), Image.Resampling.LANCZOS)
    padded = Image.new('RGBA', (128, 204))
    padded.alpha_composite(actor, ((128 - actor.width) // 2, 200 - actor.height))
    outline = Image.new('RGBA', padded.size, (28, 21, 16, 0))
    outline.putalpha(padded.getchannel('A').filter(ImageFilter.MaxFilter(5)))
    outline = Image.alpha_composite(outline, padded)
    with output.open('xb') as stream:
        outline.save(stream, format='PNG')
    with Image.open(output) as loaded:
        assert loaded.size == (128, 204) and loaded.tobytes() == outline.tobytes()


def discard_raw(raw, receipt):
    """Remove only the exact intermediates covered by a verified atlas receipt."""
    expected = {'frames.json'}
    journaled = (raw / 'export_recipe.json').is_file()
    if journaled:
        expected.add('export_recipe.json')
    aliases = verified_aliases(receipt)
    for stem in receipt['frames']:
        if stem in aliases:
            continue
        expected.update({f'{stem}_colour.png', f'{stem}_mask.png'})
        if receipt.get('shadow_exported', True):
            name = f'{stem}_shadow.npz'
            with np.load(raw / name) as native:
                topology = str(native['topology'])
            assert len(topology) == 20 and topology.endswith('.npy') and all(c in '0123456789abcdef' for c in topology[:16])
            expected.update({name, topology})
        if journaled:
            expected.add(f'{stem}.verified')
    assert receipt['exact_readback'] and {item.name for item in raw.iterdir()} == expected
    for name in sorted(expected):
        (raw / name).unlink()
    raw.rmdir()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for key in ('raw', 'out'):
        parser.add_argument('--' + key, required=True, type=Path)
    parser.add_argument('--pilot', action='store_true')
    parser.add_argument('--portrait', type=Path)
    parser.add_argument('--discard-raw', action='store_true')
    args = parser.parse_args()
    result = pack(args.raw.resolve(), args.out.resolve(), args.pilot)
    if args.portrait:
        portrait(args.raw.resolve(), args.portrait.resolve())
    if args.discard_raw:
        discard_raw(args.raw.resolve(), result)
    print(f"Packed {len(result['frames'])} verified frames into {len(result['pages'])} colour/mask pairs.")
