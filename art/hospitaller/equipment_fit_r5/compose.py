"""Matched local review sheets with native RGB, framing checks and exact readback."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--palette', type=Path, required=True)
    parser.add_argument('--font', required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--publish', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    rgb = np.array(json.loads(args.palette.read_text())['colours'][1]['rgb'])
    title = ImageFont.truetype(args.font, 23)
    label = ImageFont.truetype(args.font, 18)
    small = ImageFont.truetype(args.font, 15)
    checks = []

    def panel(path, mask=None, cropped=False):
        image = np.array(Image.open(path).convert('RGBA'))
        y, x = np.where(image[:, :, 3] > 0)
        assert len(x) > 1000, path
        margin = int(min(x.min(), y.min(), image.shape[1]-1-x.max(), image.shape[0]-1-y.max()))
        assert cropped or margin >= 8, (path, margin)
        if mask:
            coverage = np.array(Image.open(mask).convert('RGBA'))
            assert np.array_equal(image[:, :, 3], coverage[:, :, 3]), path
            strength = coverage[:, :, :1] / 255
            image[:, :, :3] = np.rint(image[:, :, :3] * (1-strength+strength*rgb)).clip(0, 255).astype('uint8')
        checks.append(dict(name=path.parent.name + '/' + path.name, sha256=sha(path),
                           nonblank_pixels=len(x), unclipped_margin=margin, paired_mask=bool(mask),
                           intentional_detail_crop=cropped))
        background = Image.new('RGBA', (image.shape[1], image.shape[0]), (216, 224, 227, 255))
        background.alpha_composite(Image.fromarray(image))
        return background.convert('RGB')

    def body(folder, view):
        return panel(args.root / folder / f'neutral_{view}_270.png', args.root / folder / f'mask_{view}_270.png')

    comparison = Image.new('RGB', (900, 1270), (243, 246, 247))
    draw = ImageDraw.Draw(comparison)
    draw.text((18, 12), 'Whole sword +25% / heater painted face outward', font=title, fill='#24343b')
    for row, view in enumerate(['front_left', 'right']):
        for col, (folder, text) in enumerate([('views_baseline_b', 'Before R4'), ('views_b', 'After R5')]):
            x, y = 5 + col*450, 75 + row*585
            comparison.paste(body(folder, view), (x, y))
            draw.text((x+10, y-27), text, font=label, fill='#24343b')
    draw.text((18, 1240), 'Same cameras, lights and pose. Native red. Static fitting review; not installed.', font=small, fill='#51636b')
    comparison.save(args.out / 'Crusader_Equipment_Fit_R5.png')

    angles = Image.new('RGB', (1350, 1270), (243, 246, 247))
    draw = ImageDraw.Draw(angles)
    draw.text((18, 12), 'R5 equipped views / original body and hands unchanged', font=title, fill='#24343b')
    for index, view in enumerate(['front_left', 'right', 'front', 'back_left', 'left']):
        x, y = 5 + (index % 3)*450, 75 + (index // 3)*585
        angles.paste(body('views_b', view), (x, y))
        draw.text((x+10, y-27), view.replace('_', ' ').title(), font=label, fill='#24343b')
    draw.text((18, 1240), 'Original shape and heraldry retained. Ready-idle equipment proposal only.', font=small, fill='#51636b')
    angles.save(args.out / 'Crusader_Equipment_Angles_R5.png')

    sword = Image.new('RGB', (1080, 1450), (243, 246, 247))
    draw = ImageDraw.Draw(sword)
    draw.text((18, 12), 'Entire arming sword / fixed-scale comparison', font=title, fill='#24343b')
    for col, (tag, text) in enumerate([('before', 'Before R4'), ('after', 'After R5 / +25% including pommel')]):
        x = 15 + col*535
        draw.text((x+5, 48), text, font=label, fill='#24343b')
        sword.paste(panel(args.root / 'sword_pair_b' / f'{tag}_full.png'), (x, 80))
        hilt = panel(args.root / 'sword_pair_b' / f'{tag}_hilt.png', cropped=True)
        hilt = hilt.resize((500, 500), Image.Resampling.LANCZOS)
        sword.paste(hilt, (x, 900))
    draw.text((18, 1415), 'Same transform and cameras for both. D octagonal pommel; dark-brown grip unchanged.', font=small, fill='#51636b')
    sword.save(args.out / 'Crusader_Sword_Size_R5.png')

    grip = Image.new('RGB', (1590, 510), (243, 246, 247))
    draw = ImageDraw.Draw(grip)
    draw.text((18, 12), 'R5 grip / original fist, cloak and shield hidden for inspection', font=title, fill='#24343b')
    for col, view in enumerate(['right', 'front', 'oblique']):
        im = panel(args.root / 'grip_b' / f'neutral_{view}_270.png', args.root / 'grip_b' / f'mask_{view}_270.png', cropped=True)
        grip.paste(im, (5+col*530, 50))
        draw.text((15+col*530, 486), view.title(), font=small, fill='#51636b')
    grip.save(args.out / 'Crusader_Grip_R5.png')
    published = []
    for path in args.out.glob('*.png'):
        destination = args.publish / path.name
        assert not destination.exists(), 'Refuse overwrite: ' + str(destination)
        shutil.copy2(path, destination)
        assert sha(path) == sha(destination)
        published.append(dict(name=path.name, sha256=sha(path), size=list(Image.open(path).size)))
    (args.out / 'checks.json').write_text(json.dumps(dict(native_red_rgb=rgb.tolist(),
        native_palette_sha256=sha(args.palette), panels=checks, published=published), indent=2) + '\n')
    print(json.dumps(published), flush=True)


if __name__ == '__main__':
    main()
