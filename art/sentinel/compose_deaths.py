"""One sheet of four Sentinel falls, game facings 1/3 and three-quarter."""
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
m=json.loads((HERE/'_work'/'deaths'/'review_manifest.json').read_text('utf8'))
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
rows=[]
for kind,spec in m['kinds'].items():
    for view,caption,scale in (('g1','GAME CAMERA FACING 1 · 57.37 PX/M · 3×',3),
                               ('g3','GAME CAMERA FACING 3 · 57.37 PX/M · 3×',3),
                               ('3q','THREE-QUARTER',1)):
        imgs=[]
        for phase in spec['keys']:
            with Image.open(spec['views'][view][str(phase)]) as src:im=src.convert('RGB')
            if scale>1:im=im.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST)
            imgs.append(im)
        extra=' · OPPOSITE GAME FACING' if kind=='ladder' and view!='3q' else ''
        rows.append((f'SENTINEL {kind.upper()} · {caption}{extra}',spec['keys'],imgs))
cell_w=max(im.width for _label,_keys,imgs in rows for im in imgs)
width=len(rows[0][1])*(cell_w+10)+44
height=20+sum(max(im.height for im in imgs)+54 for _label,_keys,imgs in rows)
sheet=Image.new('RGB',(width,height),(34,37,42));draw=ImageDraw.Draw(sheet);y=12
for label,keys,imgs in rows:
    draw.text((18,y),label,font=font,fill=(236,232,221));y+=27
    row_h=max(im.height for im in imgs)
    for i,(phase,im) in enumerate(zip(keys,imgs)):
        x=20+i*(cell_w+10)+(cell_w-im.width)//2
        sheet.paste(im,(x,y))
        draw.text((x,y+row_h+2),f'phase {phase:02d}',font=small,fill=(221,214,201))
    y+=row_h+27
out=HERE/'review'/'deaths_sheet.png'
if out.exists():
    n=1
    while out.with_name(out.name+f'.bak.v{n}').exists():n+=1
    out.rename(out.with_name(out.name+f'.bak.v{n}'))
sheet.save(out)
print(out,sheet.size)
