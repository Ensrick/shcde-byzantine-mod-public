"""Native-pixel comparison from the installed Sentinel atlas and the candidate."""
import csv
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
receipt = json.loads((REPO / 'runtime/units/installed.json').read_text('utf-8'))
base = Path(receipt['game']) / 'BepInEx/plugins/ByzantineUnits/units/Sentinel/body_archer'
candidate = REPO / 'runtime/preview/out/sentinel_double_candidate/packed/Sentinel/body_archer'
CELL_W, CELL_H = 112, 148
MARGIN, TITLE = 12, 26
phases = tuple(range(0, 16, 2))
rows = ((base, 1, 'INSTALLED GROUNDED'), (candidate, 1, 'DOUBLE CADENCE'),
        (base, 3, 'INSTALLED GROUNDED'), (candidate, 3, 'DOUBLE CADENCE'))
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 14)
sheet = Image.new('RGBA', (MARGIN * 2 + CELL_W * len(phases),
                           MARGIN * 2 + (CELL_H + TITLE) * len(rows)), (33, 36, 41, 255))
draw = ImageDraw.Draw(sheet)
cache = {}


def frame(root, slot):
    if root not in cache:
        with (root / 'frames.tsv').open(encoding='utf-8', newline='') as handle:
            table = {(int(row['slot']), int(row['alt'])): row
                     for row in csv.DictReader(handle, delimiter='\t')}
        pages = [Image.open(root / f'page{i}.png').convert('RGBA')
                 for i in range(len(json.loads((root / 'manifest.json').read_text('utf-8'))['pages']))]
        cache[root] = table, pages
    table, pages = cache[root]
    row = table[(slot, 0)]
    x, y, w, h = (int(row[name]) for name in ('x', 'y', 'w', 'h'))
    source = pages[int(row['page'])]
    top = source.height - y - h
    crop = source.crop((x, top, x + w, top + h))
    pivot = (float(row['pivot_x']) * w, float(row['pivot_y']) * h)
    return crop, pivot


for ri, (root, facing, label) in enumerate(rows):
    y0 = MARGIN + ri * (CELL_H + TITLE)
    draw.text((MARGIN, y0), f'FACING {facing} | {label} | native atlas pixels', font=font,
              fill=(241, 238, 225, 255))
    for ci, phase in enumerate(phases):
        x0, top = MARGIN + ci * CELL_W, y0 + TITLE
        draw.rectangle((x0, top, x0 + CELL_W - 2, top + CELL_H - 2), fill=(52, 56, 60, 255))
        draw.line((x0 + 56, top + 126, x0 + 56, top + 140), fill=(82, 91, 98, 255))
        sprite, (px, py) = frame(root, 128 + 8 * phase + facing)
        x = round(x0 + 56 - px)
        y = round(top + 126 - (sprite.height - py))
        sheet.alpha_composite(sprite, (x, y))
        draw.text((x0 + 4, top + 3), f'p{phase:02d}', font=font, fill=(230, 230, 224, 255))

out = HERE / 'review/sentinel_jog_packed_native.png'
sheet.convert('RGB').save(out)
print(out, sheet.size)
