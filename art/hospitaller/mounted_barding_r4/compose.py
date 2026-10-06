"""Actual rendered review pixels, correctly bounded; no painted fitting edits."""
import hashlib
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT,DEST=[Path(p) for p in sys.argv[1:3]]
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
SMALL=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
BG=(32,34,36)
DEST.mkdir(parents=True,exist_ok=True)
outputs=[]

def sheet(name,title,items,columns=2,cell=(620,590),footer='PROPOSED / static construction / author review pending'):
    rows=(len(items)+columns-1)//columns
    canvas=Image.new('RGB',(columns*cell[0],rows*(cell[1]+40)+105),BG)
    draw=ImageDraw.Draw(canvas)
    draw.text((18,12),title,font=FONT,fill='white')
    images=[Image.open(p).convert('RGBA') for label,p in items]
    for index,((label,path),im) in enumerate(zip(items,images)):
        box=im.getbbox()
        assert box is not None
        # Presentation-only crop/resize is relative to actual source dimensions.
        crop=im.crop((max(0,box[0]-10),max(0,box[1]-10),min(im.width,box[2]+10),min(im.height,box[3]+10)))
        crop.thumbnail((cell[0]-20,cell[1]-14),Image.Resampling.LANCZOS)
        x=(index%columns)*cell[0]
        y=58+(index//columns)*(cell[1]+40)
        draw.text((x+14,y),label,font=SMALL,fill=(224,227,230))
        canvas.paste(crop,(x+(cell[0]-crop.width)//2,y+32),crop)
    draw.text((18,canvas.height-32),footer,font=SMALL,fill=(200,205,210))
    path=DEST/name
    canvas.save(path)
    outputs.append(path)

t=ROOT/'templar-d/render-e';j=ROOT/'jerusalem-d/render-e';b=ROOT/'before-templar-e'
sheet('Mounted_Crusader_Barding_R4_Neckline.png','Connected neckline and open front parting',[
    ('Before: intersecting neck and front curtain',b/'construction_front.png'),
    ('After: sewn upper breast, unsewn split below',t/'construction_front.png'),
    ('Before: separate layers at the neck',b/'construction_quarter.png'),
    ('After: one connected neck / forepart',t/'construction_quarter.png')])
sheet('Mounted_Crusader_Barding_R4_Sides.png','Existing style retained / new garment construction',[
    ('Templar / left',t/'construction_left.png'),('Templar / right',t/'construction_right.png'),
    ('Jerusalem / left',j/'construction_left.png'),('Jerusalem / right',j/'construction_right.png')])
sheet('Mounted_Crusader_Barding_R4_Mounted.png','Mounted fitting / rider, saddle and weapons retained',[
    ('Templar / quarter',t/'mounted_quarter.png'),('Templar / opposite',t/'mounted_opposite.png'),
    ('Jerusalem / quarter',j/'mounted_quarter.png'),('Jerusalem / opposite',j/'mounted_opposite.png')],cell=(620,610))
sheet('Mounted_Crusader_Barding_R4_Collar.png','Collar and rear coverage / fitting details',[
    ('Connected collar / Templar',t/'collar_close.png'),('Connected collar / Jerusalem',j/'collar_close.png'),
    ('Rear / Templar',t/'construction_rear.png'),('Rear / Jerusalem',j/'construction_rear.png')])

g=ROOT/'gallop-f'
if (g/'gallop_receipt.json').exists():
    sheet('Mounted_Crusader_Barding_R4_Gallop_Phases.png','Horse-only native-cloth diagnostic / complete cycle',[
        (f'Phase {i+1}/8',g/f'quarter_{129+i*4:03}.png') for i in range(8)],columns=4,cell=(340,340),
        footer='PARTIAL DIAGNOSTIC / rider hidden / rear cloth rigid / front mail hidden / not production motion')
    frames=[]
    for f in range(129,161,2):
        canvas=Image.new('RGB',(1200,660),BG)
        draw=ImageDraw.Draw(canvas)
        draw.text((18,8),'Horse-only gallop / front split and neck attachment',font=FONT,fill='white')
        for index,label in enumerate(('front','quarter')):
            im=Image.open(g/f'{label}_{f:03}.png').convert('RGBA')
            canvas.paste(im,(index*600,38),im)
        draw.text((18,637),'Partial cloth test: rider / front mail hidden; rear cloth rigid. Not an approved loop.',font=SMALL,fill=(220,225,230))
        frames.append(canvas)
    path=DEST/'Mounted_Crusader_Barding_R4_Gallop.gif'
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=50,loop=0,optimize=True)
    outputs.append(path)
record={p.name:{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in outputs}
(ROOT/'media_receipt.json').write_text(json.dumps(record,indent=2))
print(json.dumps(record,indent=2))
