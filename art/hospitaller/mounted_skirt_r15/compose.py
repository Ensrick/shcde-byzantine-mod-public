"""Matched source/candidate review, native team tint and untouched 1x pixels."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('native_tint',here.parent/'cosmetics_r12/compose.py')
tint=importlib.util.module_from_spec(spec);spec.loader.exec_module(tint)
p=argparse.ArgumentParser()
for name in ('candidate','baseline','palette','output','font'):
    p.add_argument(name,type=Path)
args=p.parse_args();args.output.mkdir(parents=True,exist_ok=False)
palette=json.loads(args.palette.read_text())
for folder in (args.candidate/'review',args.candidate/'native'):
    tint.tint(folder,palette)
font=ImageFont.truetype(str(args.font),21);title=ImageFont.truetype(str(args.font),27)
outputs=[]


def sheet(name,heading,rows,cell):
    w,h=cell;cols=len(rows[0]);canvas=Image.new('RGBA',(w*cols,62+len(rows)*(h+37)),(48,52,55,255))
    draw=ImageDraw.Draw(canvas);draw.text((16,14),heading,font=title,fill='white')
    for r,row in enumerate(rows):
        for c,(label,path) in enumerate(row):
            im=Image.open(path).convert('RGBA');im.thumbnail((w,h),Image.Resampling.LANCZOS)
            x,y=c*w,62+r*(h+37)
            canvas.alpha_composite(im,(x+(w-im.width)//2,y+(h-im.height)//2))
            draw.text((x+12,y+h+5),label,font=font,fill='white')
    out=args.output/name;canvas.convert('RGB').save(out);outputs.append(out)


old=args.baseline/'review/tinted';new=args.candidate/'review/tinted'
sheet('Crusader_Seated_Skirt_Before_After_R15.png','Close seated drape | same cameras / native red | static',[
    [('R14 | rejected inflated skirt',old/'red_mounted.png'),('R15 | closer drape / clear carry',new/'red_mounted.png')],
    [('R14 | broad hem / lance crossing',old/'red_legs.png'),('R15 | narrow hem / lance outside leg',new/'red_legs.png')]],(630,520))
sheet('Crusader_Seated_Skirt_Angles_R15.png','Seated tabard | unchanged waist / legs | static review',[
    [('Front / left',new/'red_mounted.png'),('Lance side',new/'red_right.png'),('Shield side',new/'red_left.png')],
    [('Front',new/'red_front.png'),('Back',new/'red_back.png'),('Blue | cape/shield removed',new/'blue_unobstructed.png')]],(520,450))
canvas=Image.new('RGBA',(2100,1210),(48,52,55,255));draw=ImageDraw.Draw(canvas)
draw.text((16,14),'Game density | 57.37 px/m | unaltered 1x + nearest 4x | static',font=title,fill='white')
for col,view in enumerate(('native','native_side')):
    im=Image.open(args.candidate/'native/tinted'/('red_'+view+'.png')).convert('RGBA')
    assert im.size==(300,300)
    canvas.alpha_composite(im,(20+1050*col,85))
    crop=im.crop(im.getbbox());big=crop.resize((crop.width*4,crop.height*4),Image.Resampling.NEAREST)
    assert big.width<700 and big.height<1050
    canvas.alpha_composite(big,(330+1050*col,85))
    draw.text((20+1050*col,1160),view+' | 1x left / 4x right',font=font,fill='white')
out=args.output/'Crusader_Seated_Skirt_Native_R15.png';canvas.convert('RGB').save(out);outputs.append(out)
(args.candidate/'compose_receipt.json').write_text(json.dumps(dict(palette_sha256=tint.sha(args.palette),
    outputs=[dict(name=f.name,sha256=tint.sha(f),bytes=f.stat().st_size) for f in outputs],
    native_1x_unchanged=True,enlargement='Nearest 4x; transparent border crop only'),indent=2))
for out in outputs:
    print(out)
