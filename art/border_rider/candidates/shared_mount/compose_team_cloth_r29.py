"""Arrange original Cycles renders; never paint/recolor sprite pixels."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont
OUT = Path(__file__).resolve().parents[2] / 'review/team_cloth_r29'
FONT = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 20)
BG = (45, 48, 52, 255)


def panel(path, label, size=None):
    im = Image.open(path).convert('RGBA')
    if size:
        im = im.resize(size, Image.Resampling.LANCZOS)
    out = Image.new('RGBA', (im.width, im.height + 36), BG)
    out.alpha_composite(im)
    ImageDraw.Draw(out).text((12, im.height + 4), label, font=FONT, fill='white')
    return out


def sheet(name, entries, columns, size=None):
    tiles = [panel(OUT / f'{file}.png', label, size) for file, label in entries]
    w, h = tiles[0].size
    out = Image.new('RGBA', (w * columns, h * ((len(tiles) + columns - 1) // columns)), BG)
    for i, tile in enumerate(tiles):
        out.alpha_composite(tile, ((i % columns) * w, (i // columns) * h))
    out.convert('RGB').save(OUT / f'{name}.jpg', quality=95)


sheet('team_colors', [('red_threequarter', 'Red team'), ('blue_threequarter', 'Blue team')], 2)
sheet('before_after_close', [('before_close', 'Previous'), ('red_close', 'Team torso + blanket'), ('blue_close', 'Blue team')], 3)
sheet('all_angles', [(f'{team}_{view}', f'{team.title()}: {view}') for team in ('red', 'blue')
                    for view in ('front', 'left', 'back', 'threequarter')], 4, (288, 288))
sheet('new_region_mask', [('red_left', 'Red team'), ('blue_left', 'Blue team'),
                        ('new_region_mask_left', 'New regions only: 3D ID')], 3, (384, 384))
ims = [Image.open(OUT / f'{label}_native.png').convert('RGBA') for label in ('before', 'red', 'blue')]
boxes = [im.getchannel('A').getbbox() for im in ims]
box = (min(b[0] for b in boxes) - 4, min(b[1] for b in boxes) - 4,
       max(b[2] for b in boxes) + 4, max(b[3] for b in boxes) + 4)
crops = [im.crop(box) for im in ims]
w, h = crops[0].size
out = Image.new('RGBA', (3 * w * 4, h * 5 + 76), BG)
for i, (label, im) in enumerate(zip(('Previous', 'Red team', 'Blue team'), crops)):
    out.alpha_composite(im, (i * w * 4 + (w * 3) // 2, 0))
    ImageDraw.Draw(out).text((i * w * 4 + 6, h + 5), label + ': 1x / 4x', font=FONT, fill='white')
    out.alpha_composite(im.resize((w * 4, h * 4), Image.Resampling.NEAREST), (i * w * 4, h + 38))
out.convert('RGB').save(OUT / 'native_scale.jpg', quality=96)
r = json.loads((OUT / 'manifest.json').read_text())
assert r['selection']['counts']['torso_faces'] and r['selection']['counts']['blanket_faces']
mask = Image.open(OUT / 'new_region_mask_left.png').convert('RGBA')
assert mask.getchannel('R').getbbox(), 'Empty material mask'
print('R29 review sheets ready; nonempty 3D material-ID pass.', r['selection']['counts'])
