"""Compose labelled Fire Siphoner rest and aim contact sheets."""
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
manifest=json.loads((HERE/'_work'/'review_manifest.json').read_text('utf8'))
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
for state,spec in manifest.items():
    keys=spec['keys'];labels=spec['labels']
    rows=[]
    for view,caption,scale in (('g1','GAME CAMERA · FACING 1 · 57.37 PX/M · 3×',3),
                               ('g3','GAME CAMERA · FACING 3 · 57.37 PX/M · 3×',3),
                               ('3q','THREE QUARTER · KEY PHASES',1)):
        imgs=[]
        for phase in keys:
            with Image.open(spec['views'][view][str(phase)]) as src:
                im=src.convert('RGB')
            if scale>1:im=im.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST)
            imgs.append(im)
        rows.append((caption,imgs))
    cell_w=max(im.width for _caption,imgs in rows for im in imgs)
    widths=[len(keys)*cell_w+12*(len(keys)+1)]
    width=max(widths)+30
    row_heights=[max(im.height for im in imgs)+68 for _caption,imgs in rows]
    height=sum(row_heights)+26
    sheet=Image.new('RGB',(width,height),(34,37,42))
    d=ImageDraw.Draw(sheet)
    y=14
    for (caption,imgs),row_h in zip(rows,row_heights):
        d.text((16,y),state.upper().replace('_',' ')+' · '+caption,font=font,fill=(235,232,221))
        y+=30
        for i,(phase,label,im) in enumerate(zip(keys,labels,imgs)):
            x=15+12+i*(cell_w+12)+(cell_w-im.width)//2
            sheet.paste(im,(x,y))
            name=f'{phase:02d} {label}'
            tw=d.textlength(name,font=small)
            d.text((15+12+i*(cell_w+12)+(cell_w-tw)/2,y+max(z.height for z in imgs)+3),
                   name,font=small,fill=(221,214,201))
        y+=row_h-30
    out=HERE/'review'/f'{state}_sheet.png'
    if out.exists():
        n=1
        while out.with_name(out.name+f'.bak.v{n}').exists():n+=1
        out.rename(out.with_name(out.name+f'.bak.v{n}'))
    sheet.save(out)
    print(out,sheet.size)

hands=json.loads((HERE/'_work'/'hand_views.json').read_text('utf8'))
tile=420
hand_sheet=Image.new('RGB',(2*tile+48,2*tile+112),(34,37,42))
d=ImageDraw.Draw(hand_sheet)
d.text((20,14),'FIRE SIPHONER · TWO-HAND GRIP CLOSE-UP',font=font,fill=(235,232,221))
for row,state in enumerate(('rest','aim')):
    for col,side in enumerate(('r','l')):
        with Image.open(hands[state][side]) as src:
            im=src.convert('RGB')
        x=16+col*(tile+16);y=50+row*(tile+30)
        hand_sheet.paste(im,(x,y))
        d.text((x,y+tile+3),f'{state.upper()} · {"RIGHT POWER GRIP" if side=="r" else "LEFT SUPPORT GRIP"}',
               font=small,fill=(221,214,201))
out=HERE/'review'/'hand_grip_sheet.png'
if out.exists():
    n=1
    while out.with_name(out.name+f'.bak.v{n}').exists():n+=1
    out.rename(out.with_name(out.name+f'.bak.v{n}'))
hand_sheet.save(out)
print(out,hand_sheet.size)
