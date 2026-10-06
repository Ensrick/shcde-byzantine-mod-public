"""R51 review media from render.py frames (plain Python + Pillow):
  mameluke_gallop_barding_shot.gif   : R50 riding forward shot, game + side, barding from the physics loop
  mameluke_gallop_barding_cycle.gif  : one gallop cycle at the 32 simulated phases, game + side + front
  mameluke_front_opening_before_after.png : R50 as rendered vs R51 physics at the widest front-opening phase
    py -3 art/mameluke/design_r51/compose.py
"""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
import sys
RAW = 'raw' in sys.argv[1:]                                  # py -3 compose.py raw  -> review_raw_unclosed/
ROOT = Path('D:/CodexArt/shcde-mameluke-design/design_r51') / ('review_raw_unclosed' if RAW else ''); FR = ROOT / 'frames'
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 20); small = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 16)
BG = (32, 33, 37)
rec = json.loads((HERE / ('review_receipt_raw_unclosed.json' if RAW else 'review_receipt.json')).read_text()); op = rec['opening']
TAG = '  UNCLOSED native bake: front seam fails the 60 mm gate' if RAW else ''


def tile(path):
    im = Image.open(path).convert('RGBA'); bg = Image.new('RGBA', im.size, BG + (255,)); bg.alpha_composite(im)
    return bg.convert('RGB')


def strip(paths, label):
    tiles = [tile(p) for p in paths]; w, h = tiles[0].size
    f = Image.new('RGB', (w * len(tiles), h + 34), BG); d = ImageDraw.Draw(f)
    for k, t in enumerate(tiles): f.paste(t, (k * w, 34))
    d.text((10, 7), label, font=font, fill='white'); return f


out = []
names = sorted(p.name for p in (FR / 'shot' / 'game').glob('*.png'))
if names:
    step = int(names[1][:3]) - int(names[0][:3]) if len(names) > 1 else 1
    frames = [strip([FR / 'shot' / v / n for v in ('game', 'side')],
                    f'Mameluke R51: gallop barding physics (Cataphract R53 recipe), forward shot  ({n[:3]}/120){TAG}') for n in names]
    gif = ROOT / 'mameluke_gallop_barding_shot.gif'
    frames[0].save(gif, save_all=True, append_images=frames[1:], duration=int(1000 * step / 30), loop=0); out.append(gif)
names = sorted(p.name for p in (FR / 'cycle' / 'game').glob('*.png'))
if names:
    frames = []
    for n in names:
        ph = int(n[:2])
        frames.append(strip([FR / 'cycle' / v / n for v in ('game', 'side', 'front')],
                            f'R51 gallop cycle, simulated phase {ph:02d}/32  front slit at hem {op["after_hem_opening_mm_per_phase"][ph]:.0f} mm'
                            f'  (R50: {op["before_r50_hem_opening_mm_per_phase"][ph]:.0f} mm){TAG}'))
    gif = ROOT / 'mameluke_gallop_barding_cycle.gif'
    frames[0].save(gif, save_all=True, append_images=frames[1:], duration=30, loop=0); out.append(gif)
p = op['widest_phase_by_hem']
st = ROOT / 'stills'
if (st / f'after_r51_side_p{p:02d}.png').exists():
    rows = []
    for v in ('game', 'side', 'front'):
        a, b = tile(st / f'before_r50_{v}_p{p:02d}.png'), tile(st / f'after_r51_{v}_p{p:02d}.png')
        w, h = a.size; r = Image.new('RGB', (2 * w, h), BG); r.paste(a, (0, 0)); r.paste(b, (w, 0)); rows.append(r)
    w = rows[0].size[0]; H = sum(r.size[1] for r in rows) + 64
    sheet = Image.new('RGB', (w, H), BG); d = ImageDraw.Draw(sheet)
    d.text((10, 6), f'Gallop phase {p:02d}/32 (t = {p * .025:.3f} s), widest front opening{TAG}', font=font, fill='white')
    d.text((10, 36), f'Before: R50 as rendered, slit {op["before_r50_hem_opening_mm_per_phase"][p]:.0f} mm', font=small, fill='white')
    d.text((w // 2 + 10, 36), f'After: R51 Cataphract cloth physics + form, slit {op["after_hem_opening_mm_per_phase"][p]:.0f} mm at hem',
           font=small, fill='white')
    y = 64
    for r in rows: sheet.paste(r, (0, y)); y += r.size[1]
    path = ROOT / 'mameluke_front_opening_before_after.png'; sheet.save(path); out.append(path)
for o in out: print(o)
