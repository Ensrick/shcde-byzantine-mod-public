"""All native team colors on the frozen R1 heraldry source review.

Only the native encoded-RGB mask multiply changes. Materials, cameras, lighting,
geometry, motion and the original review files remain unchanged.
"""
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = Path('C:/CodexArtReviews/yellow_team_heraldry_r1')
HOP_GOLD = Path('C:/CodexArtReviews/hoplite_shield_gold_r52')
OUT = Path('C:/CodexArtReviews/team_heraldry_colors_r2')
PALETTE_PATH = ROOT / 'art/sentinel/review/team_depth_r65/native_palette.json'
PALETTE = json.loads(PALETTE_PATH.read_text(encoding='utf-8'))
TEAMS = list(zip(('Red', 'Blue', 'Orange', 'Yellow', 'Purple', 'Black', 'Light blue', 'Green'), range(1, 9)))
RGB = {name: np.array(next(c['rgb'] for c in PALETTE['colours'] if c['index'] == index))
       for name, index in TEAMS}
BG = (37, 40, 46)
FONT = 'C:/Windows/Fonts/segoeui.ttf'
inputs = {}
checks = []

spec = importlib.util.spec_from_file_location('paired_matte', ROOT / 'runtime/team-heraldry/pair_white_atlas.py')
paired = importlib.util.module_from_spec(spec)
spec.loader.exec_module(paired)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    inputs[str(path)] = sha(path)
    return np.array(Image.open(path).convert('RGBA'))


def pair(gold, white, gold_mask, white_mask, name):
    normal, replacement = load(gold), load(white)
    gm, wm = load(gold_mask), load(white_mask)
    assert np.array_equal(gm, wm), (name, 'team masks differ')
    protected, matte_check = paired.freeze_matte(normal, replacement)
    bounds = Image.fromarray(normal).getbbox()
    assert bounds and normal.shape == gm.shape, name
    pics = {}
    for team, index in TEAMS:
        original = protected if team == 'Yellow' else normal
        pixels = original.copy()
        mask = gm[:, :, :1] / 255.0
        pixels[:, :, :3] = np.rint(original[:, :, :3] * (1 - mask + mask * RGB[team])).astype(np.uint8)
        assert np.array_equal(pixels[:, :, 3], normal[:, :, 3]), (name, team, 'matte changed')
        fixed = gm[:, :, 0] == 0
        assert np.array_equal(pixels[:, :, :3][fixed], original[:, :, :3][fixed]), (name, team, 'fixed artwork tinted')
        pic = Image.fromarray(pixels).crop(bounds)
        target = OUT / 'individual' / name.replace(' ', '_') / (team.replace(' ', '_') + '.png')
        target.parent.mkdir(parents=True, exist_ok=True)
        pic.save(target)
        pics[team] = pic
    checks.append({'case': name, 'mask_exact': True, **matte_check,
                   'colors': 8, 'alpha_and_fixed_artwork_preserved_for_all_colors': True,
                   'gold': str(gold), 'white': str(white), 'mask': str(gold_mask)})
    return pics


def sources(unit, view, shape=None):
    if unit == 'Hoplite':
        filename = 'p22_f3.png'
        gd = HOP_GOLD / 'raw/chi_rho' / view
        wd = SOURCE / 'Hoplite/raw/chi_rho' / view
        return gd / filename, wd / filename, gd / 'p22_f3_raw_m.png', wd / 'p22_f3_raw_m.png'
    if unit == 'Sentinel':
        folder = SOURCE / 'Sentinel/raw/chi_rho' / view
    elif unit == 'Vanguard' and view == 'native':
        folder = SOURCE / 'Vanguard/native' / shape / 'f3'
    elif unit == 'Vanguard':
        folder = SOURCE / 'Vanguard/raw' / shape / 'chi_rho_gold' / view
    else:
        folder = SOURCE / 'IconBearer/raw/eagle' / view
    return folder / 'gold.png', folder / 'white.png', folder / 'mask.png', folder / 'mask.png'


def paste_fitted(canvas, pic, box, nearest=False):
    x, y, w, h = box
    if nearest:
        factor = max(1, min(w // pic.width, h // pic.height))
        displayed = pic.resize((pic.width * factor, pic.height * factor), Image.Resampling.NEAREST)
    else:
        displayed = pic.copy()
        displayed.thumbnail((w, h), Image.Resampling.LANCZOS)
    canvas.paste(displayed, (x + (w - displayed.width) // 2, y + (h - displayed.height) // 2), displayed)


def sheet(title, slug, close, native):
    cw, ch, top = 320, 444, 99
    canvas = Image.new('RGB', (cw * 4, ch * 2 + top), BG)
    d = ImageDraw.Draw(canvas)
    d.text((16, 9), title + ' | all eight team colors', font=ImageFont.truetype(FONT, 28), fill='white')
    d.text((16, 48), 'Current source materials. Yellow artwork is white; other colors keep gold.',
           font=ImageFont.truetype(FONT, 20), fill=(225, 229, 235))
    d.text((16, 75), 'Large: source close view. Small: equipped model, native projection enlarged without smoothing.',
           font=ImageFont.truetype(FONT, 16), fill=(175, 184, 198))
    for i, (team, index) in enumerate(TEAMS):
        x = (i % 4) * cw
        y = top + (i // 4) * ch
        swatch = tuple(np.rint(RGB[team] * 255).astype(int))
        d.rectangle((x + 14, y + 15, x + 35, y + 36), fill=swatch)
        d.text((x + 45, y + 9), team, font=ImageFont.truetype(FONT, 24), fill='white')
        d.text((x + 16, y + 47), 'White artwork' if team == 'Yellow' else 'Gold artwork',
               font=ImageFont.truetype(FONT, 17), fill=(180, 189, 202))
        paste_fitted(canvas, close[team], (x + 10, y + 77, 214, 346))
        paste_fitted(canvas, native[team], (x + 226, y + 100, 88, 286), nearest=True)
        d.line((x + 5, y + ch - 1, x + cw - 5, y + ch - 1), fill=(66, 71, 81))
    path = OUT / (slug + '_all_colors.png')
    canvas.save(path)
    return {'unit': title, 'path': str(path), 'sha256': sha(path)}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    outputs = []
    cases = [('Sentinel', 'Sentinel', None, 'close', 'native6'),
             ('Vanguard kite', 'Vanguard', 'kite', 'close', 'native'),
             ('Vanguard triangular', 'Vanguard', 'triangular', 'close', 'native'),
             ('Hoplite', 'Hoplite', None, 'close', 'native'),
             ('Icon Bearer', 'IconBearer', None, 'quarter', 'native3')]
    for title, unit, shape, close_view, native_view in cases:
        close = pair(*sources(unit, close_view, shape), title + '_close')
        native = pair(*sources(unit, native_view, shape), title + '_native')
        outputs.append(sheet(title, title.replace(' ', '_'), close, native))
    for path, digest in inputs.items():
        assert sha(path) == digest, ('source changed during review', path)
    receipt = {'status': 'Source color review only; material brightness unchanged; author verdict pending. No atlas export or game write.',
               'formula': 'spriteRGB*((1-maskR)+maskR*resolvedDisplayedTeamRGB), applied in encoded PNG RGB',
               'palette_source': str(PALETTE_PATH), 'palette_sha256': sha(PALETTE_PATH),
               'palette': {name: RGB[name].tolist() for name, _ in TEAMS},
               'material_baseline': 'Frozen yellow_r1. Vanguard R132/R134 kite and R138 triangle; proposed R140/R141 excluded.',
               'checks': checks, 'input_sha256': inputs, 'outputs': outputs}
    (HERE / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    (OUT / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print('PASS: 5 unit/shape sheets, 8 displayed colors each; 10 matched source pairs; 80 views retain exact normal mattes and fixed artwork.')


if __name__ == '__main__':
    main()
