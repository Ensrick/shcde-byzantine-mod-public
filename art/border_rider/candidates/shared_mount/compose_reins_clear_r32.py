"""Arrange original rein fitting renders; shared palette and carrier idle timing."""
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parents[2]/'review/reins_clear_r32'
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
BG=(45,48,52,255)


def panel(file,label,size=None):
    im=Image.open(OUT/file).convert('RGBA')
    if size:im=im.resize(size,Image.Resampling.LANCZOS)
    tile=Image.new('RGBA',(im.width,im.height+36),BG);tile.alpha_composite(im)
    ImageDraw.Draw(tile).text((10,im.height+4),label,font=FONT,fill='white')
    return tile


def sheet(name,entries,columns,size=None):
    tiles=[panel(file,label,size) for file,label in entries];w,h=tiles[0].size
    out=Image.new('RGBA',(w*columns,h*((len(tiles)+columns-1)//columns)),BG)
    for i,tile in enumerate(tiles):out.alpha_composite(tile,((i%columns)*w,(i//columns)*h))
    out.convert('RGB').save(OUT/(name+'.jpg'),quality=95)


sheet('before_after',[('before_threequarter.png','Previous reins'),('after_threequarter.png','R32: wider reins / neck clearance')],2)
sheet('all_angles',[(f'after_{v}.png',v.title()) for v in ('left','right','front','threequarter')],2,(432,432))
r=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'))
frames={p:panel(f'frames/{p:02d}.png','R32: rein clearance / rest idle').convert('RGB') for p in sorted(set(r['idle_table']))}
w,h=next(iter(frames.values())).size;strip=Image.new('RGB',(w*len(frames),h))
for i,im in enumerate(frames.values()):strip.paste(im,(i*w,0))
palette=strip.quantize(colors=255);table=r['idle_table'];start=next(i for i,p in enumerate(table) if p!=table[0])
ordered=[frames[p].quantize(palette=palette,dither=Image.Dither.NONE) for p in table[start:]+table[:start]]
dest=OUT/'rest_idle.gif';ordered[0].save(dest,save_all=True,append_images=ordered[1:],duration=150,loop=0,disposal=2,optimize=False)
with Image.open(dest) as check:
    duration=0
    for i in range(check.n_frames):check.seek(i);duration+=check.info['duration']
    assert duration==10650
sheet('idle_contact_sheet',[(f'frames/{p:02d}.png',f'Phase {p}') for p in frames],4,(216,216))
print('R32 sheets / idle loop ready:',duration,'ms')
