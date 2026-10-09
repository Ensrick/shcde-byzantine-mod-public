"""Combine the inspected equipped 3D views without modifying their content."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

p = argparse.ArgumentParser()
p.add_argument('--out', type=Path, default=Path(__file__).resolve().parent / 'on_model_r3')
opt = p.parse_args()
receipt = json.loads((opt.out / 'receipt.json').read_text(encoding='utf-8'))
font = ImageFont.truetype('arial.ttf', 24)
def sheet(entries, name, cols=2):
    w, h = 800, 1096
    result = Image.new('RGB', (w * cols, h * ((len(entries) + cols - 1) // cols)), (230, 232, 230))
    draw = ImageDraw.Draw(result)
    for i, item in enumerate(entries):
        im = Image.open(opt.out / item['file']).convert('RGBA')
        bg = Image.new('RGBA', im.size, (230, 232, 230, 255))
        bg.alpha_composite(im)
        x, y = (i % cols) * w, (i // cols) * h
        result.paste(bg.convert('RGB'), (x, y + 46))
        draw.text((x + 14, y + 10), item['label'], fill=(24, 28, 30), font=font)
    result.save(opt.out / name)
byname = {v['file']: v for v in receipt['views']}
sheet([byname[n + '.png'] for n in ('front', 'sword_quarter', 'sheath_quarter', 'sheath_profile')], 'equipped_front_sides.png')
sheet([byname[n + '.png'] for n in ('sword_profile', 'sword_rear', 'back', 'sheath_rear')], 'equipped_back_sides.png')
sheet([byname[n + '.png'] for n in ('sword_grip', 'sheath_belt')], 'equipped_attachment_closeups.png')
