"""One contact sheet per Fire Siphoner core-state item."""
import json
import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
state=sys.argv[1] if len(sys.argv)>1 else 'walk'
m=json.loads((HERE/'_work'/state/'review_manifest.json').read_text('utf8'))
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
rows=[]
for view,caption,scale in (('g1','GAME CAMERA FACING 1 · 57.37 PX/M · 3×',3),
                           ('g3','GAME CAMERA FACING 3 · 57.37 PX/M · 3×',3),
                           ('3q','THREE-QUARTER',1)):
    imgs=[]
    for frame in m['keys']:
        with Image.open(m['views'][view][str(frame)]) as source:
            im=source.convert('RGB')
        if scale>1:
            im=im.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST)
        imgs.append(im)
    rows.append((f'{state.upper()} · {caption}',imgs))
cell_w=max(im.width for _label,imgs in rows for im in imgs)
width=len(m['keys'])*(cell_w+10)+44
height=20+sum(max(im.height for im in imgs)+54 for _label,imgs in rows)
sheet=Image.new('RGB',(width,height),(34,37,42))
draw=ImageDraw.Draw(sheet);y=12
for label,imgs in rows:
    draw.text((18,y),label,font=font,fill=(236,232,221));y+=27
    row_h=max(im.height for im in imgs)
    for i,(frame,im) in enumerate(zip(m['keys'],imgs)):
        x=20+i*(cell_w+10)+(cell_w-im.width)//2
        sheet.paste(im,(x,y))
        caption=(f'{(frame-1)//2:02d}' + ('x' if frame%2==0 else '')) if state=='walk' else f'{frame:02d}'
        draw.text((x,y+row_h+2),caption,font=small,fill=(221,214,201))
    y+=row_h+27
out=HERE/'review'/f'{state}_sheet.png'
if out.exists():
    n=1
    while out.with_name(out.name+f'.bak.v{n}').exists():n+=1
    out.rename(out.with_name(out.name+f'.bak.v{n}'))
sheet.save(out)
print(out,sheet.size)
