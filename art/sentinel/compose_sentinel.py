"""Label the Sentinel game-facing and three-quarter review samples."""
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
manifest=json.loads((HERE/'_work'/'review_manifest.json').read_text('utf8'))
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)


def backup(path):
    if not path.exists():return
    i=1
    while path.with_name(path.name+f'.bak.v{i}').exists():i+=1
    path.rename(path.with_name(path.name+f'.bak.v{i}'))


for state,spec in manifest.items():
    keys=spec['keys'];labels=spec['labels'];rows=[]
    for view,title,scale in (('g1','GAME CAMERA · FACING 1 · 57.37 PX/M · 3×',3),
                             ('g3','GAME CAMERA · FACING 3 · 57.37 PX/M · 3×',3),
                             ('3q','THREE QUARTER · KEY PHASES',1)):
        imgs=[]
        for phase in keys:
            with Image.open(spec['views'][view][str(phase)]) as src:
                im=src.convert('RGB')
            if scale>1:im=im.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST)
            imgs.append(im)
        rows.append((title,imgs))
    cell_w=max(im.width for _title,imgs in rows for im in imgs)
    width=len(keys)*(cell_w+12)+42
    heights=[max(im.height for im in imgs)+68 for _title,imgs in rows]
    height=sum(heights)+26
    sheet=Image.new('RGB',(width,height),(34,37,42));d=ImageDraw.Draw(sheet)
    y=14
    for (title,imgs),row_h in zip(rows,heights):
        d.text((16,y),state.upper().replace('_',' ')+' · '+title,font=font,fill=(235,232,221))
        y+=30
        image_h=max(im.height for im in imgs)
        for i,(phase,label,im) in enumerate(zip(keys,labels,imgs)):
            x=27+i*(cell_w+12)+(cell_w-im.width)//2
            sheet.paste(im,(x,y))
            name=f'{phase:02d} {label}'
            tw=d.textlength(name,font=small)
            d.text((27+i*(cell_w+12)+(cell_w-tw)/2,y+image_h+3),name,
                   font=small,fill=(221,214,201))
        y+=row_h-30
    out=HERE/'review'/f'{state}_sheet.png';backup(out);sheet.save(out)
    print(out,sheet.size)

hands=json.loads((HERE/'_work'/'hand_views.json').read_text('utf8'))
sheet=Image.new('RGB',(860,475),(34,37,42));d=ImageDraw.Draw(sheet)
d.text((15,12),'SENTINEL · NEW BOW AND ARROW GRIPS · FULL DRAW',font=font,fill=(235,232,221))
for i,(side,path) in enumerate(hands.items()):
    with Image.open(path) as src:sheet.paste(src.convert('RGB'),(10+i*430,45))
    d.text((20+i*430,449),side.upper(),font=small,fill=(221,214,201))
out=HERE/'review'/'hand_grip_sheet.png';backup(out);sheet.save(out)
print(out,sheet.size)
