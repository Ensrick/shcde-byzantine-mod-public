"""One labelled review sheet for each sixth-list Sentinel axe blow."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
manifest = json.loads((HERE / '_work' / 'melee_b3' / 'review_manifest.json').read_text('utf8'))
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 20)
small = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 16)


def backup(path):
    if not path.exists():
        return
    n = 1
    while path.with_name(path.name + f'.bak.v{n}').exists():
        n += 1
    path.rename(path.with_name(path.name + f'.bak.v{n}'))


for state, spec in manifest.items():
    keys, labels = spec['keys'], spec['labels']
    rows = []
    for view, caption, scale in (
        ('g1', 'GAME CAMERA · FACING 1 · 57.37 PX/M · 3×', 3),
        ('g3', 'GAME CAMERA · FACING 3 · 57.37 PX/M · 3×', 3),
        ('3q', 'THREE QUARTER · KEY PHASES', 1),
    ):
        imgs = []
        for phase in keys:
            with Image.open(spec['views'][view][str(phase)]) as src:
                im = src.convert('RGB')
            if scale > 1:
                im = im.resize((im.width * scale, im.height * scale), Image.Resampling.NEAREST)
            imgs.append(im)
        rows.append((caption, imgs))
    cell_w = max(im.width for _caption, imgs in rows for im in imgs)
    width = len(keys) * (cell_w + 12) + 42
    heights = [max(im.height for im in imgs) + 68 for _caption, imgs in rows]
    sheet = Image.new('RGB', (width, sum(heights) + 26), (34, 37, 42))
    draw = ImageDraw.Draw(sheet)
    y = 14
    for (caption, imgs), row_h in zip(rows, heights):
        draw.text((16, y), state.upper().replace('_', ' ') + ' · ' + caption,
                  font=font, fill=(235, 232, 221))
        y += 30
        image_h = max(im.height for im in imgs)
        for i, (phase, label, im) in enumerate(zip(keys, labels, imgs)):
            x = 27 + i * (cell_w + 12) + (cell_w - im.width) // 2
            sheet.paste(im, (x, y))
            name = f'{phase:02d} {label}'
            tw = draw.textlength(name, font=small)
            draw.text((27 + i * (cell_w + 12) + (cell_w - tw) / 2, y + image_h + 3),
                      name, font=small, fill=(221, 214, 201))
        y += row_h - 30
    out = HERE / 'review' / f'{state}_sheet.png'
    backup(out)
    sheet.save(out)
    print(out, sheet.size)
