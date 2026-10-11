"""Presentation only: pair untouched native renders, add neutral backing/labels."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,os
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
font=ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts/segoeui.ttf'),27)
def pair(view,out):
    src=[W/'comparison'/f'{v}_{view}.png' for v in ['lamellar','scale']]
    ims=[Image.open(p).convert('RGBA') for p in src];assert ims[0].size==ims[1].size
    w,h=ims[0].size;canvas=Image.new('RGB',(w*2,h+55),(45,45,45));draw=ImageDraw.Draw(canvas)
    for i,im in enumerate(ims):
        canvas.paste(im,(i*w,55),im);draw.text((i*w+25,10),['LAMELLAR — current steel','SCALE — current steel'][i],font=font,fill='white')
    canvas.save(H/out)
for view,out in [('mounted','armor_full_body.png'),('front_detail','armor_side_by_side.png'),('weapon_side','armor_weapon_side.png'),('rear_detail','armor_rear.png')]:pair(view,out)
print('Matched native armor pairs saved; no repaint/recolor/scene edits.')
