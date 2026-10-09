"""Publish checked local review images; tint uses the game's extracted RGB table."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SHAPES = ['templar_heater', 'medieval_heater', 'crusader_kite', 'triangular_kite']
CROSSES = ['hospitaller', 'templar', 'jerusalem']
PATTERNS = ['white_on_team', 'team_on_white', 'quartered']
LABELS = ['New Templar Heater', 'New Medieval Heater', 'Original Crusader Kite', 'Retained Triangular Kite']


def sha(path):
    return hashlib.file_digest(path.open('rb'), 'sha256').hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--palette', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--publish', type=Path, required=True)
    p.add_argument('--font', required=True)
    p.add_argument('--replace-owned', type=Path, help='Previous checks receipt; refuse overwrite if its published hash changed')
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    font = ImageFont.truetype(args.font, 18)
    title = ImageFont.truetype(args.font, 25)
    small = ImageFont.truetype(args.font, 14)
    rgb = np.array(json.loads(args.palette.read_text())['colours'][1]['rgb'])
    checks = []

    def panel(path, mask=None, team=None, allow_crop=False):
        a = np.array(Image.open(path).convert('RGBA'))
        y, x = np.where(a[:, :, 3] > 0)
        assert len(x) > 1000, path
        margin = min(x.min(), y.min(), a.shape[1] - 1 - x.max(), a.shape[0] - 1 - y.max())
        assert allow_crop or margin >= 6, (path, margin)
        if mask:
            m = np.array(Image.open(mask).convert('RGBA'))
            assert np.array_equal(a[:, :, 3], m[:, :, 3]), path
            coverage = m[:, :, :1] / 255.
            tint = rgb if team is None else np.array(team)
            a[:, :, :3] = np.rint(a[:, :, :3] * (1 - coverage + coverage * tint)).clip(0, 255).astype('uint8')
        checks.append(dict(name=path.name, sha256=sha(path), alpha_pixels=len(x), unclipped_margin=int(margin), paired_mask=mask is not None,
                           intentional_detail_crop=allow_crop))
        canvas = Image.new('RGBA', (a.shape[1], a.shape[0]), (216, 224, 227, 255))
        canvas.alpha_composite(Image.fromarray(a))
        return canvas.convert('RGB')

    raw = args.root / 'shield_views_a'
    bank = Image.new('RGB', (1900, 1270), (243, 246, 247))
    d = ImageDraw.Draw(bank)
    d.text((22, 14), 'Four shield shapes / independent crosses and patterns', fill='#24343b', font=title)
    for i, cross in enumerate(CROSSES):
        d.text((225 + i * 555, 55), cross.title(), fill='#24343b', font=font)
    for j in range(9):
        d.text((225 + j * 185, 82), ['White cross', 'Colored cross', 'Quartered'][j % 3], fill='#24343b', font=small)
    for row, (shape, label) in enumerate(zip(SHAPES, LABELS)):
        d.text((18, 133 + row * 280), label, fill='#24343b', font=font)
        for col, (cross, pattern) in enumerate((c, p) for c in CROSSES for p in PATTERNS):
            stem = shape + '_' + cross + '_' + pattern
            im = panel(raw / (stem + '_neutral.png'), raw / (stem + '_mask.png'))
            im.thumbnail((180, 245), Image.Resampling.LANCZOS)
            bank.paste(im, (225 + col * 185, 115 + row * 280))
    d.text((22, 1230), 'Native red RGB, pixel-space tint. Local 3D paint-bank review only; not installed.', fill='#51636b', font=small)
    bank.save(args.out / 'Crusader_Shield_Cross_Patterns_R4.png')
    teams = Image.new('RGB', (1420, 1020), (243, 246, 247))
    d = ImageDraw.Draw(teams)
    d.text((20, 14), 'Native red and blue / shield paint only', fill='#24343b', font=title)
    blue = json.loads(args.palette.read_text())['colours'][2]['rgb']
    for row, team in enumerate([rgb, blue]):
        for col, (shape, label) in enumerate(zip(SHAPES, LABELS)):
            stem = shape + '_hospitaller_white_on_team'
            im = panel(raw / (stem + '_neutral.png'), raw / (stem + '_mask.png'), team)
            im.thumbnail((330, 430), Image.Resampling.LANCZOS)
            teams.paste(im, (12 + col * 352, 60 + row * 470))
            d.text((20 + col * 352, 490 + row * 470), label, fill='#51636b', font=small)
    teams.save(args.out / 'Crusader_Shield_Native_Red_Blue_R4.png')
    detail = Image.new('RGB', (1420, 1930), (243, 246, 247))
    d = ImageDraw.Draw(detail)
    d.text((20, 15), 'Shield shape review / source backs and straps retained', fill='#24343b', font=title)
    for row, (shape, label) in enumerate(zip(SHAPES, LABELS)):
        y = 60 + row * 460
        d.text((20, y), label, fill='#24343b', font=font)
        for col, view in enumerate(['front', 'back', 'profile', 'oblique']):
            stem = shape + '_hospitaller_white_on_team'
            sides = args.root / 'shield_side_masks_b'
            path = raw / (stem + '_neutral.png') if view == 'front' else sides / (shape + '_' + view + '_neutral.png')
            mask = raw / (stem + '_mask.png') if view == 'front' else sides / (shape + '_' + view + '_mask.png')
            im = panel(path, mask)
            im.thumbnail((330, 415), Image.Resampling.LANCZOS)
            detail.paste(im, (12 + col * 352, y + 25))
            d.text((20 + col * 352, y + 440), view.title(), fill='#51636b', font=small)
    detail.save(args.out / 'Crusader_Four_Shield_Shapes_R4.png')
    sword = Image.new('RGB', (1500, 1180), (243, 246, 247))
    d = ImageDraw.Draw(sword)
    d.text((20, 14), 'New blade and guard / Arming Sword D octagonal pommel and finish', fill='#24343b', font=title)
    fullpath = args.root / 'sword_views_b/hybrid_full.png'
    full = panel(fullpath)
    bounds = Image.open(fullpath).getchannel('A').getbbox()
    full = full.crop((max(0, bounds[0] - 10), max(0, bounds[1] - 10), min(full.width, bounds[2] + 10), min(full.height, bounds[3] + 10)))
    full.thumbnail((335, 1040), Image.Resampling.LANCZOS)
    sword.paste(full, (10, 68))
    hilt = panel(args.root / 'sword_views_b/hybrid_hilt.png', allow_crop=True)
    hilt.thumbnail((560, 560))
    sword.paste(hilt, (360, 68))
    for i, view in enumerate(['right', 'front', 'oblique']):
        im = panel(args.root / ('grip_views_b/' + view + '.png'), allow_crop=True)
        im.thumbnail((520, 430), Image.Resampling.LANCZOS)
        x, y = (955, 68) if i == 0 else (360 + (i - 1) * 595, 695)
        sword.paste(im, (x, y))
        d.text((x + 5, y + im.height + 10), 'Original fist / ' + view, fill='#51636b', font=small)
    sword.save(args.out / 'Crusader_New_Arming_Sword_R4.png')
    foot = Image.new('RGB', (900, 1220), (243, 246, 247))
    d = ImageDraw.Draw(foot)
    d.text((18, 15), 'Sword + first new heater / unchanged ready pose', fill='#24343b', font=title)
    for i, view in enumerate(['front_left', 'right', 'back_left', 'left']):
        im = panel(args.root / ('foot_views_b/neutral_' + view + '_270.png'),
                   args.root / ('foot_views_b/mask_' + view + '_270.png'))
        foot.paste(im, ((i % 2) * 450 + 5, (i // 2) * 585 + 50))
        d.text(((i % 2) * 450 + 15, (i // 2) * 585 + 610), view.replace('_', ' ').title(), fill='#51636b', font=small)
    foot.save(args.out / 'Crusader_Foot_Equipment_R4.png')
    published = []
    owned = {r['name']: r['sha256'] for r in json.loads(args.replace_owned.read_text())['published']} if args.replace_owned else {}
    for path in args.out.glob('*.png'):
        target = args.publish / path.name
        assert not target.exists() or (target.name in owned and sha(target) == owned[target.name]), 'Refuse overwrite of changed/unowned output: ' + str(target)
        shutil.copy2(path, target)
        assert sha(path) == sha(target)
        published.append(dict(name=path.name, sha256=sha(path), size=list(Image.open(path).size)))
    (args.out / 'checks.json').write_text(json.dumps(dict(native_rgb=rgb.tolist(), checks=checks, published=published), indent=2) + '\n')
    print(json.dumps(published), flush=True)


if __name__ == '__main__':
    main()
