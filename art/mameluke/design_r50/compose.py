"""R50 review clips: game, side and back views side by side per variant and mode, as GIF.
Usage: py -3 compose.py [variant ...] [--modes stationary,riding]"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path('D:/CodexArt/shcde-mameluke-design/design_r50'); font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 20); BG = (32, 33, 37)
args = sys.argv[1:]; modes = ['stationary', 'riding']
if '--modes' in args: k = args.index('--modes'); modes = args[k + 1].split(','); args = args[:k] + args[k + 2:]
for variant in args or ['lance', 'sabre']:
    for mode in modes:
        d0 = ROOT / 'frames' / variant / mode
        names = sorted(p.name for p in (d0 / 'game').glob('*.png'))
        if not names: continue
        frames = []
        for n in names:
            tiles = []
            for view in ('game', 'side', 'back'):
                im = Image.open(d0 / view / n).convert('RGBA'); bg = Image.new('RGBA', im.size, BG + (255,)); bg.alpha_composite(im); tiles.append(bg.convert('RGB'))
            w, h = tiles[0].size; f = Image.new('RGB', (3 * w, h + 34), BG); dr = ImageDraw.Draw(f)
            for k, t in enumerate(tiles): f.paste(t, (k * w, 34))
            dr.text((10, 7), f'Mameluke {variant} variant, shooting {mode}: shield' + (' and lance' if variant == 'lance' else '') + f' on back  ({n[:3]}/120)', font=font, fill='white')
            frames.append(f)
        step = int(names[1][:3]) - int(names[0][:3]) if len(names) > 1 else 1
        gif = ROOT / f'mameluke_{variant}_{mode}_back_carry.gif'
        frames[0].save(gif, save_all=True, append_images=frames[1:], duration=int(1000 * step / 30), loop=0); print(gif)
