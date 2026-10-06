"""Native RGB review sheets with matched comparison and untouched 1x pixels."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont

sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('inherited_tint',Path(__file__).resolve().parent.parent/'cosmetics_r12/compose.py')
inherited=importlib.util.module_from_spec(spec);spec.loader.exec_module(inherited)
p=argparse.ArgumentParser()
for name in ('candidate','baseline','palette','output','font'):
    p.add_argument(name,type=Path)
args=p.parse_args()
args.output.mkdir(parents=True,exist_ok=False)
palette=json.loads(args.palette.read_text())
for folder in (args.candidate/'review',args.candidate/'native',args.candidate/'attachment_final',args.baseline):
    inherited.tint(folder,palette)
title=ImageFont.truetype(str(args.font),27);font=ImageFont.truetype(str(args.font),21)
written=[]


def sheet(name,heading,rows,cell=(580,480)):
    w,h=cell;cols=len(rows[0]);canvas=Image.new('RGBA',(cols*w,62+len(rows)*(h+37)),(48,52,55,255))
    draw=ImageDraw.Draw(canvas);draw.text((16,14),heading,font=title,fill='white')
    for r,row in enumerate(rows):
        for c,(label,path) in enumerate(row):
            im=Image.open(path).convert('RGBA');im.thumbnail((w,h),Image.Resampling.LANCZOS)
            x=c*w;y=62+r*(h+37)
            canvas.alpha_composite(im,(x+(w-im.width)//2,y+(h-im.height)//2))
            draw.text((x+12,y+h+5),label,font=font,fill='white')
    out=args.output/name;canvas.convert('RGB').save(out);written.append(out)


current=args.candidate/'review/tinted';old=args.baseline/'tinted'
sheet('Crusader_Mounted_Fit_R14.png','Mounted fit | native red | static candidate',[
    [('Front / left',current/'red_mounted.png'),('Lance side',current/'red_right.png'),('Shield side',current/'red_left.png')],
    [('Front',current/'red_front.png'),('Back',current/'red_back.png'),('Cape/shield removed for posture',current/'red_unobstructed.png')]],(520,450))
sheet('Crusader_Mounted_Before_After_R14.png','Before / after | matching cameras | native red',[
    [('R13 | higher carrying arms',old/'red_mounted.png'),('R14 | relaxed mounted carry',current/'red_mounted.png')],
    [('R13 | leg/mail through tabard',old/'red_legs.png'),('R14 | seated layered skirt',current/'red_legs.png')]],(630,520))
sheet('Crusader_Mounted_Details_R14.png','Fit details | actual arms / legs | static, not gait approval',[
    [('Lance arm below mantle',current/'red_right_arm.png'),('Heater rear | other meshes removed',args.candidate/'attachment_final/tinted/red_shield_attachment.png')],
    [('Right leg / skirt',current/'red_legs.png'),('Left leg / skirt',current/'red_legs_left.png')],
    [('40 mm round fittings',current/'red_head.png'),('Native blue comparison',current/'blue_mounted.png')]],(650,510))
canvas=Image.new('RGBA',(1700,1210),(48,52,55,255));draw=ImageDraw.Draw(canvas)
draw.text((18,14),'Game density | 57.37 px/m | unaltered 1x and nearest 4x | static',font=title,fill='white')
for c,view in enumerate(('native','native_side')):
    im=Image.open(args.candidate/'native/tinted'/('red_'+view+'.png')).convert('RGBA')
    assert im.size==(300,300)
    canvas.alpha_composite(im,(20+c*850,85))
    box=im.getbbox();assert box
    # Crop only empty framing for the enlargement; never rescale the 1x sprite.
    crop=im.crop(box);enlarged=crop.resize((crop.width*4,crop.height*4),Image.Resampling.NEAREST)
    assert enlarged.width<515 and enlarged.height<1050,(view,enlarged.size)
    canvas.alpha_composite(enlarged,(325+c*850,85))
    draw.text((20+c*850,1160),view+' | 1x at left; 4x at right',font=font,fill='white')
out=args.output/'Crusader_Mounted_Native_R14.png';canvas.convert('RGB').save(out);written.append(out)
for path in written:
    print(path)
(args.candidate/'compose_receipt.json').write_text(json.dumps(dict(palette_sha256=inherited.sha(args.palette),
    outputs=[dict(name=p.name,sha256=inherited.sha(p),bytes=p.stat().st_size) for p in written],
    native_1x_unchanged=True,enlargement='nearest 4x; transparent-border crop only'),indent=2))
