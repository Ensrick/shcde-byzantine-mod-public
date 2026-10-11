"""Matched before/after, eight team colors, and stock-reference proof sheets."""
import importlib.util
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import reference as ref

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ref.OUT
P1 = OUT / 'pilot1'
P2 = OUT / 'pilot2'
P3 = OUT / 'pilot3'
P4 = OUT / 'pilot4'
OLD = Path('C:/CodexArtReviews/yellow_team_heraldry_r1')
OLD_HOP = Path('C:/CodexArtReviews/hoplite_shield_gold_r52')
spec = importlib.util.spec_from_file_location('eight_colors_review', HERE.parent / 'colors_r2/compose.py')
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)
review.OUT = OUT
review.HERE = HERE
old_sources = review.sources
records = []


def before_sources(unit, view, shape=None):
    if unit == 'Sentinel':
        folder = P4 / 'Sentinel/raw/chi_rho' / view
        return folder / 'before_gold.png', folder / 'before_white.png', folder / 'mask.png', folder / 'mask.png'
    return old_sources(unit, view, shape)


def sources(unit, view, shape=None):
    if unit == 'Hoplite':
        base = P1 / 'Hoplite/raw/chi_rho' / view
        name = 'p22_f3'
        return base / 'gold' / (name + '.png'), base / 'white' / (name + '.png'), base / 'gold' / (name + '_raw_m.png'), base / 'white' / (name + '_raw_m.png')
    if unit == 'Sentinel':
        folder = P4 / 'Sentinel/raw/chi_rho' / view
    elif unit == 'Vanguard' and view == 'native':
        folder = P1 / 'Vanguard/native' / shape / 'f3'
    elif unit == 'Vanguard':
        folder = P1 / 'Vanguard/raw' / shape / 'chi_rho_gold' / view
    else:
        folder = P3 / 'IconBearer/raw/eagle' / view
    return folder / 'gold.png', folder / 'white.png', folder / 'mask.png', folder / 'mask.png'


def tint(path, mask, team):
    return Image.fromarray(ref.shader(np.array(Image.open(path).convert('RGBA')),
                                    np.array(Image.open(mask).convert('RGBA')), team))


def before_after():
    cases = [('Sentinel', 'Sentinel', None, 'close'), ('Hoplite', 'Hoplite', None, 'close'),
             ('Vanguard kite', 'Vanguard', 'kite', 'close'), ('Vanguard triangular', 'Vanguard', 'triangular', 'close'),
             ('Icon Bearer', 'IconBearer', None, 'quarter')]
    cw, ch, top = 205, 350, 82
    sheet = Image.new('RGB', (cw * 6, ch * len(cases) + top), review.BG)
    d = ImageDraw.Draw(sheet)
    font = lambda n: ImageFont.truetype(review.FONT, n)
    d.text((14, 8), 'Source team-color calibration | before / corrected', font=font(26), fill='white')
    d.text((14, 43), 'Same source view and lights. Only selected team branches and kite paint grain changed.', font=font(18), fill='white')
    for row, (title, unit, shape, view) in enumerate(cases):
        before = before_sources(unit, view, shape)
        after = sources(unit, view, shape)
        for k, index in enumerate((1, 2, 4)):
            for col, paths in enumerate((before, after)):
                bank = 1 if index == 4 else 0
                pic = tint(paths[bank], paths[2 + bank], index)
                bounds = Image.open(paths[0]).convert('RGBA').getbbox()
                pic = pic.crop(bounds)
                x = (k * 2 + col) * cw
                y = top + row * ch
                d.text((x + 9, y + 5), title, font=font(16), fill='white')
                d.text((x + 9, y + 28), ref.NAMES[index].replace('_', ' ') + (' / before' if col == 0 else ' / corrected'), font=font(16), fill=(196, 204, 215))
                review.paste_fitted(sheet, pic, (x + 7, y + 57, cw - 14, ch - 66))
    path = OUT / 'before_after.png'
    sheet.save(path)
    return {'path': str(path), 'sha256': ref.sha(path)}


def stock_comparison():
    cases = [('Stock Archer', 'archer'), ('Stock Spearman', 'spearman'),
             ('Hoplite', 'Hoplite'), ('Sentinel', 'Sentinel'),
             ('Vanguard kite', 'kite'), ('Vanguard triangle', 'triangular'), ('Icon Bearer', 'IconBearer')]
    cw, ch, top = 146, 285, 73
    sheet = Image.new('RGB', (cw * 8, ch * len(cases) + top), review.BG)
    d = ImageDraw.Draw(sheet)
    font = lambda n: ImageFont.truetype(review.FONT, n)
    d.text((12, 7), 'Actual stock references and corrected source sprites | all eight team colors', font=font(23), fill='white')
    d.text((12, 41), 'Exact native RGB multiply. Integer pixel enlargement for review; no game installation.', font=font(17), fill='white')
    for row, (title, unit) in enumerate(cases):
        if unit in ('archer', 'spearman'):
            cp = ref.NATIVE / f'body_{unit}-3.png'
            mp = cp.with_name(cp.stem + '_m.png')
            pair = (cp, cp, mp, mp)
        else:
            shape = unit if unit in ('kite', 'triangular') else None
            actual = 'Vanguard' if shape else unit
            view = 'native6' if unit == 'Sentinel' else 'native3' if unit == 'IconBearer' else 'native'
            pair = sources(actual, view, shape)
        for col, index in enumerate(range(1, 9)):
            bank = 1 if index == 4 and unit not in ('archer', 'spearman') else 0
            pic = tint(pair[bank], pair[2 + bank], index)
            pic.putalpha(Image.open(pair[0]).convert('RGBA').getchannel('A'))
            pic = pic.crop(Image.open(pair[0]).convert('RGBA').getbbox())
            x, y = col * cw, top + row * ch
            d.text((x + 6, y + 2), title, font=font(14), fill='white')
            d.text((x + 6, y + 24), ref.NAMES[index].replace('_', ' '), font=font(14), fill=(196, 204, 215))
            review.paste_fitted(sheet, pic, (x + 7, y + 48, cw - 14, ch - 58), nearest=True)
    path = OUT / 'native_reference_all_colors.png'
    sheet.save(path)
    return {'path': str(path), 'sha256': ref.sha(path)}


def main():
    review.sources = sources
    review.main()
    extra = [before_after(), stock_comparison(), native_facings()]
    report = json.loads((OUT / 'receipt.json').read_text())
    report['status'] = 'Corrected source materials; all eight colors; author source verdict pending. No atlas or game write.'
    report['material_baseline'] = 'R3 calibrated team branches; Sentinel pilot4, Icon Bearer pilot3, Hoplite/Vanguard pilot1; other owners proposed materials not adopted.'
    report['outputs'] += extra
    (HERE / 'visual_checks.json').write_text(json.dumps(report, indent=2) + '\n')
    (HERE / 'receipt.json').write_text(json.dumps(report, indent=2) + '\n')
    (OUT / 'receipt.json').write_text(json.dumps(report, indent=2) + '\n')
    print('PASS: corrected all-color views, stock reference comparison and matched before/after.')


def native_facings():
    # Reuse the exact source selection checked by the region regression.
    from check import native
    cases = [('Hoplite', None), ('Sentinel', None), ('Vanguard', 'kite'),
             ('Vanguard', 'triangular'), ('IconBearer', None)]
    cw, ch, top = 160, 210, 76
    sheet = Image.new('RGB', (cw * 8, ch * 10 + top), review.BG)
    d = ImageDraw.Draw(sheet)
    font = lambda n: ImageFont.truetype(review.FONT, n)
    d.text((12, 8), 'Corrected source | all eight native facings | gold / yellow-white artwork', font=font(25), fill='white')
    d.text((12, 43), 'One preserved pose per unit. Native RGB multiply, enlarged for source review.', font=font(18), fill='white')
    for unit_index, (unit, shape) in enumerate(cases):
        for bank, team in ((0, 1), (1, 4)):
            row = unit_index * 2 + bank
            for f in range(8):
                pair = native(unit, f, shape)
                pic = tint(pair[bank], pair[2], team)
                pic.putalpha(Image.open(pair[0]).convert('RGBA').getchannel('A'))
                pic = pic.crop(Image.open(pair[0]).convert('RGBA').getbbox())
                x, y = f * cw, top + row * ch
                title = unit + (' ' + shape if shape else '')
                d.text((x + 5, y + 3), title, font=font(13), fill='white')
                d.text((x + 5, y + 22), f'{ref.NAMES[team]} / facing {f}', font=font(13), fill=(196, 204, 215))
                review.paste_fitted(sheet, pic, (x + 6, y + 44, cw - 12, ch - 51), nearest=True)
    path = OUT / 'native_facings.png'
    sheet.save(path)
    return {'path': str(path), 'sha256': ref.sha(path)}


if __name__ == '__main__':
    main()
