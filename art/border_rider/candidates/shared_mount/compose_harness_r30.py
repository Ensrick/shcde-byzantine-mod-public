"""Arrange authentic Cycles fitting views and preserve native idle timing."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[2] / 'review/horse_harness_r30'
FONT = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 20)
BG = (45, 48, 52, 255)


def panel(file, label, size=None):
    im = Image.open(OUT / file).convert('RGBA')
    if size:
        im = im.resize(size, Image.Resampling.LANCZOS)
    out = Image.new('RGBA', (im.width, im.height + 36), BG)
    out.alpha_composite(im)
    ImageDraw.Draw(out).text((10, im.height + 4), label, font=FONT, fill='white')
    return out


def sheet(name, entries, columns, size=None):
    tiles = [panel(file, label, size) for file, label in entries]
    w, h = tiles[0].size
    out = Image.new('RGBA', (w * columns, h * ((len(tiles)+columns-1)//columns)), BG)
    for i, tile in enumerate(tiles):
        out.alpha_composite(tile, ((i % columns)*w, (i//columns)*h))
    out.convert('RGB').save(OUT / (name+'.jpg'), quality=95)


sheet('before_after', [('before_threequarter.png', 'Previous'), ('red_threequarter.png', 'R30: first harness fitting')], 2)
sheet('bridle_close', [('red_head_close.png', 'Red team: bridle close'), ('blue_head_close.png', 'Blue team: bridle close')], 2)
sheet('all_angles', [(f'red_{v}.png', v.replace('threequarter', 'Three quarter').title())
                    for v in ('front', 'left', 'right', 'back', 'threequarter')], 3, (384, 384))
receipt = json.loads((OUT / 'manifest.json').read_text(encoding='utf-8'))
frames = {p: panel(f'frames/{p:02d}.png', 'R30: harness fitting / rest idle').convert('RGB')
          for p in sorted(set(receipt['idle_table']))}
w, h = next(iter(frames.values())).size
strip = Image.new('RGB', (w*len(frames), h))
for i, im in enumerate(frames.values()):
    strip.paste(im, (i*w, 0))
palette = strip.quantize(colors=255)
table = receipt['idle_table']
start = next(i for i, p in enumerate(table) if p != table[0])
ordered = [frames[p].quantize(palette=palette, dither=Image.Dither.NONE) for p in table[start:]+table[:start]]
dest = OUT / 'rest_idle.gif'
ordered[0].save(dest, save_all=True, append_images=ordered[1:], duration=receipt['entry_duration_ms'], loop=0, disposal=2, optimize=False)
with Image.open(dest) as check:
    duration = 0
    for i in range(check.n_frames):
        check.seek(i)
        duration += check.info['duration']
    assert duration == len(table)*receipt['entry_duration_ms'] == 10650
sheet('idle_contact_sheet', [(f'frames/{p:02d}.png', f'Phase {p}') for p in frames], 4, (216, 216))
print('R30 review sheets and native-timed loop:', duration, 'ms', dest.stat().st_size, 'bytes')
