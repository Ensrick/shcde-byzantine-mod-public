"""Matched R30/R31 saddle connection views from original Cycles renders."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
OUT = Path(__file__).resolve().parents[2]/'review/rear_saddle_r31'
font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 20)
bg = (45,48,52,255)


def tile(file, label, size=None):
    im = Image.open(OUT/file).convert('RGBA')
    if size:
        im = im.resize(size, Image.Resampling.LANCZOS)
    out = Image.new('RGBA', (im.width,im.height+36), bg)
    out.alpha_composite(im)
    ImageDraw.Draw(out).text((10,im.height+4), label, font=font, fill='white')
    return out


def sheet(name, entries, columns, size=None):
    tiles = [tile(file,label,size) for file,label in entries]
    w,h = tiles[0].size
    out = Image.new('RGBA', (w*columns,h*((len(tiles)+columns-1)//columns)),bg)
    for i,im in enumerate(tiles):
        out.alpha_composite(im, ((i%columns)*w,(i//columns)*h))
    out.convert('RGB').save(OUT/(name+'.jpg'), quality=95)


sheet('before_after', [('before_left.png','Previous rear strap'), ('after_left.png','R31: connected to saddle')],2)
sheet('all_angles', [(f'after_{v}.png',v.replace('_',' ').title()) for v in ('left','right','back','rear_threequarter')],2,(432,432))
sheet('idle_phases', [('after_rear_threequarter.png','Rest: phase 1'),('after_phase12.png','Phase 12'),('after_phase24.png','Phase 24')],3,(384,384))
print('R31 matched and four-angle review sheets ready.')
