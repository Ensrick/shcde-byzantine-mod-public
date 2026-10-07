"""Compose internal fixed-phase sheets or decode review GIFs for visual inspection."""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
p = argparse.ArgumentParser()
p.add_argument('--raw', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--font', required=True)
p.add_argument('--frames', nargs='+', type=int, default=[12, 42, 60, 96, 108, 144])
p.add_argument('--views', nargs='+', default=['front_left', 'left'])
a = p.parse_args()
font = ImageFont.truetype(a.font, 16)
sheet = Image.new('RGB', (400 * len(a.frames), 470 * len(a.views)), (220, 226, 230))
draw = ImageDraw.Draw(sheet)
for row, view in enumerate(a.views):
    for col, frame in enumerate(a.frames):
        panel = Image.open(a.raw / f'diagnostic_{view}_{frame:03d}.png').convert('RGBA')
        sheet.paste(panel, (400 * col, 470 * row + 30), panel)
        draw.text((400 * col + 8, 470 * row + 5), f'INTERNAL | {view} | f{frame}', font=font, fill=(20, 30, 35))
sheet.save(a.out)
