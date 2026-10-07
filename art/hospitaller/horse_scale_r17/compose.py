"""Native tint and fixed-world-scale proportion sheets, with no independent cropping."""
import argparse
import importlib.util
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

parser = argparse.ArgumentParser()
for name in ('before', 'after', 'palette', 'output', 'font'):
    parser.add_argument(name, type=Path)
args = parser.parse_args()
helper = Path(__file__).resolve().parent.parent / 'cosmetics_r12/compose.py'
spec = importlib.util.spec_from_file_location('native_tint', helper)
native = importlib.util.module_from_spec(spec)
spec.loader.exec_module(native)
palette = json.loads(args.palette.read_text())
for folder in (args.before, args.after):
    native.tint(folder, palette)
args.output.mkdir(parents=True, exist_ok=False)
title = ImageFont.truetype(str(args.font), 30)
font = ImageFont.truetype(str(args.font), 23)


def sheet(filename, heading, rows, size=620):
    canvas = Image.new('RGBA', (size * len(rows[0]), 66 + (size + 38) * len(rows)), (48, 52, 55, 255))
    draw = ImageDraw.Draw(canvas)
    draw.text((18, 13), heading, fill='white', font=title)
    for r, row in enumerate(rows):
        for c, entry in enumerate(row):
            label,folder,view,*extra=entry
            team=extra[0] if extra else 'red'
            image = Image.open(folder / 'tinted' / (team+'_' + view + '.png')).convert('RGBA')
            assert image.size == (900, 900)
            image = image.resize((size, size), Image.Resampling.LANCZOS)
            x, y = c * size, 66 + r * (size + 38)
            canvas.alpha_composite(image, (x, y))
            draw.text((x + 14, y + size + 3), label, fill='white', font=font)
    path = args.output / filename
    canvas.convert('RGB').save(path)
    print(path, flush=True)


sheet('Crusader_Larger_Horse_Before_After_R17.png',
      'Larger mount | knight unchanged | matched cameras | proposed', [
          [('Before', args.before, 'mounted'), ('Horse +15%', args.after, 'mounted')],
          [('Before | side', args.before, 'left'), ('Horse +15% | side', args.after, 'left')]])
sheet('Crusader_Larger_Horse_Angles_R17.png', 'Horse +15% | knight unchanged | static proposal', [
    [('Front', args.after, 'front'), ('Right', args.after, 'right'), ('Left', args.after, 'left')],
    [('Back', args.after, 'back'), ('Quarter', args.after, 'mounted'), ('Saddle cutaway', args.after, 'saddle')]], 540)
sheet('Crusader_Larger_Horse_Fit_R17.png', 'Dependent seated fit | cloak/shield hidden for inspection', [
    [('Before | left boot', args.before, 'feet_left'), ('Larger horse | left boot', args.after, 'feet_left')],
    [('Before | right boot', args.before, 'feet_right'), ('Larger horse | right boot', args.after, 'feet_right')]])
sheet('Crusader_Larger_Horse_Teams_R17.png','Larger mount | native red and blue | material networks unchanged',[
    [('Native red',args.after,'mounted','red'),('Native blue',args.after,'mounted','blue')]])

canvas = Image.new('RGBA', (2100, 2140), (48, 52, 55, 255))
draw = ImageDraw.Draw(canvas)
draw.text((18, 13), 'Native density | 57.37 px/m | exact 1x + nearest 4x | proposed', font=title, fill='white')
for row, view in enumerate(('native', 'native_side')):
    for col, (label, folder) in enumerate((('Before', args.before), ('Horse +15%', args.after))):
        image = Image.open(folder / 'tinted' / ('red_' + view + '.png')).convert('RGBA')
        assert image.size == (300, 300)
        x, y = col * 1050, 66 + row * 1020
        canvas.alpha_composite(image, (x + 12, y + 290))
        # Cropping translation only; no resampling except the labelled exact integer zoom.
        zoom = image.crop(image.getbbox()).resize(tuple(d * 4 for d in image.crop(image.getbbox()).size), Image.Resampling.NEAREST)
        assert zoom.width < 720 and zoom.height < 980
        canvas.alpha_composite(zoom, (x + 335, y + (980 - zoom.height) // 2))
        draw.text((x + 15, y + 985), label + ' | ' + view, font=font, fill='white')
path = args.output / 'Crusader_Larger_Horse_Native_R17.png'
canvas.convert('RGB').save(path)
print(path, flush=True)
