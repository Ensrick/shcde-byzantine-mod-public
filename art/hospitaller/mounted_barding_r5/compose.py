"""Compose matched static fitting proofs; never retouch the model renders."""
import hashlib
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root,before,dest=map(Path,sys.argv[1:4])
font_path=Path(sys.argv[4])
dest.mkdir(parents=True,exist_ok=True)
font=ImageFont.truetype(str(font_path),23)
small=ImageFont.truetype(str(font_path),18)
bg=(31,34,35,255)
media=[]

def sheet(name,title,items,cols=2,cell=(600,620)):
    rows=(len(items)+cols-1)//cols
    w,h=cell
    canvas=Image.new('RGBA',(cols*w+40,rows*h+100),bg)
    draw=ImageDraw.Draw(canvas)
    draw.text((20,17),title,font=font,fill='white')
    for k,(path,label) in enumerate(items):
        x=20+(k%cols)*w
        y=66+(k//cols)*h
        draw.text((x,y),label,font=small,fill=(215,218,220))
        im=Image.open(path).convert('RGBA')
        im.thumbnail((w-20,h-45),Image.Resampling.LANCZOS)
        canvas.alpha_composite(im,(x+(w-20-im.width)//2,y+31))
    draw.text((20,canvas.height-27),'PROPOSED / static fitting / gallop cloth not rebaked',font=small,fill=(180,188,191))
    path=dest/(name+'.png')
    canvas.convert('RGB').save(path)
    media.append({'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                  'bytes':path.stat().st_size,'dimensions':list(canvas.size)})

t=root/'templar-e/render'
j=root/'jerusalem-e/render'
sheet('Mounted_Crusader_Barding_R5_Centre_Seam','One centre-front seam: clasps above, free split below',[
    (t/'construction_front.png','Templar: plain head, straight hanging front'),
    (t/'collar_close.png','Clasps run up the throat, not around the neck')],cell=(600,720))
sheet('Mounted_Crusader_Barding_R5_Comparison','Matched R4 / R5 fitting comparison',[
    (before/'construction_front.png','Before: flared front and head cross'),
    (t/'construction_front.png','After: close hanging front and centre clasps'),
    (before/'construction_quarter.png','Before: radial neck-to-hem loft'),
    (t/'construction_quarter.png','After: shoulder transition, then vertical drape')])
sheet('Mounted_Crusader_Barding_R5_Turnaround','Static fitting: both colour variants',[
    (t/'construction_left.png','Templar: left'),(t/'construction_right.png','Templar: right'),
    (t/'construction_rear.png','Templar: rear'),(j/'construction_left.png','Jerusalem: left'),
    (j/'construction_right.png','Jerusalem: right'),(j/'construction_rear.png','Jerusalem: rear')],cols=3,cell=(480,510))
sheet('Mounted_Crusader_Barding_R5_Mounted','Mounted assembly: rider, saddle, shield and lance retained',[
    (t/'mounted_quarter.png','Templar'),(t/'mounted_opposite.png','Templar: opposite'),
    (j/'mounted_quarter.png','Jerusalem'),(j/'mounted_opposite.png','Jerusalem: opposite')],cell=(600,530))
(root/'media_receipt.json').write_text(json.dumps({'media':media,'retouching':'None; resize/layout only'},indent=2))
print(json.dumps(media),flush=True)
