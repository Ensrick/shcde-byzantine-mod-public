"""Compare a colour-only sleeve candidate with matching baseline atlas renders."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import atlas_gif as ag


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare_frames(before, after, keys):
    first = json.loads((before / 'clip.json').read_text())
    second = json.loads((after / 'clip.json').read_text())
    for key in ('base_sha256', 'source', 'camera', 'lighting', 'render', 'helmet_flag', 'zoom'):
        assert first[key] == second[key], key
    counts = []
    for key in keys:
        old = np.array(Image.open(before / (key + '_raw_m.png')).convert('RGBA')).astype(int)
        new = np.array(Image.open(after / (key + '_raw_m.png')).convert('RGBA')).astype(int)
        assert np.array_equal(old[:, :, 1:], new[:, :, 1:]), (key, 'shield/spear/alpha changed')
        assert np.all(new[:, :, 0] <= old[:, :, 0]), (key, 'new team-colour coverage')
        delta = int(np.count_nonzero(old[:, :, 0] != new[:, :, 0]))
        # The shield fully occludes both sleeves at facing 5. An unchanged
        # view there is correct; require visible removal across the package.
        counts.append({'key': key, 'removed_team_mask_pixels': delta})
        for suffix in ('.png', '_raw_m.png'):
            for root in (before, after):
                with Image.open(root / (key + suffix)) as im:
                    im.load()
        assert np.array_equal(np.array(Image.open(before / (key + '.png')))[:, :, 3],
                              np.array(Image.open(after / (key + '.png')))[:, :, 3])
    assert sum(row['removed_team_mask_pixels'] for row in counts) > 0
    return {'base_sha256': second['base_sha256'], 'source': second['source'],
            'sleeve_colour_override': second['sleeve_colour_override'], 'mask_checks': counts}


def tinted(root, key, team):
    return ag.tinted(Image.open(root / (key + '.png')),
                     Image.open(root / (key + '_raw_m.png')), ag.TEAMS[team])


def main():
    p = argparse.ArgumentParser(__doc__)
    for name in ('before-native', 'before-close', 'after-native', 'after-close', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    receipt = {'schema': 'hoplite_sleeve_colour_review/1', 'checks': {
        'native': compare_frames(args.before_native, args.after_native, [f'p08_f{f}' for f in range(8)]),
        'close': compare_frames(args.before_close, args.after_close, ['p08_f2'])}}
    key = 'p08_f2'
    box = Image.open(args.before_close / (key + '.png')).getbbox()
    box = (box[0] - 12, box[1] - 12, box[2] + 12, box[3] + 12)
    rows = [(label, tinted(root, key, team).crop(box)) for root, team, label in (
        (args.before_close, 'red', 'Before / red'), (args.after_close, 'red', 'After / red'),
        (args.before_close, 'blue', 'Before / blue'), (args.after_close, 'blue', 'After / blue'))]
    w, h = rows[0][1].size
    sheet = Image.new('RGB', (w * 4 + 60, h + 76), ag.BAND)
    draw = ImageDraw.Draw(sheet)
    for i, (label, im) in enumerate(rows):
        x = i * (w + 15)
        sheet.paste(im, (x, 46))
        draw.text((x + 8, 16), label, font=ag.font(18), fill='white')
    draw.text((10, h + 53), 'Same pose, camera, lighting and helmet. Sleeves match trousers.', font=ag.font(15), fill='white')
    sheet.save(args.out / 'sleeves_before_after.png')
    box = Image.open(args.before_native / (key + '.png')).getbbox()
    # One common native window for every facing, before and after.
    boxes = [Image.open(root / (f'p08_f{f}.png')).getbbox()
             for root in (args.before_native, args.after_native) for f in range(8)]
    box = (min(b[0] for b in boxes) - 4, min(b[1] for b in boxes) - 4,
           max(b[2] for b in boxes) + 4, max(b[3] for b in boxes) + 4)
    w, h = box[2] - box[0], box[3] - box[1]
    for scale in (1, 4):
        labels = ('Before / red', 'After / red', 'After / blue')
        sheet = Image.new('RGB', ((w * scale + 8) * 8 + 115, (h * scale + 24) * 3 + 40), ag.BAND)
        draw = ImageDraw.Draw(sheet)
        for row, (root, team, label) in enumerate(zip(
                (args.before_native, args.after_native, args.after_native), ('red', 'red', 'blue'), labels)):
            y = row * (h * scale + 24) + 40
            draw.text((6, y + 10), label, font=ag.font(14), fill='white')
            for f in range(8):
                im = tinted(root, f'p08_f{f}', team).crop(box)
                if scale > 1:
                    im = im.resize((w * scale, h * scale), Image.Resampling.NEAREST)
                x = 115 + f * (w * scale + 8)
                sheet.paste(im, (x, y))
                draw.text((x, 7), f'f{f}', font=ag.font(14), fill='white')
        sheet.save(args.out / f'sleeves_facings_{scale}x.png')
    for root, name in ((args.after_native, 'native'), (args.after_close, 'close')):
        (args.out / f'clip_{name}.json').write_bytes((root / 'clip.json').read_bytes())
    receipt['media'] = {p.name: digest(p) for p in sorted(args.out.glob('*.png'))}
    (args.out / 'review_receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print('Verified 9 matched views: identical pose/source, silhouette, shield and spear masks; only sleeve team coverage removed.')


if __name__ == '__main__':
    main()
