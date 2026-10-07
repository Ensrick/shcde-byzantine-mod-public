"""Native-RGB detail composition; keep render pairs and exact protected pixels."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont

parser=argparse.ArgumentParser()
parser.add_argument('--raw',type=Path,required=True)
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--palette',type=Path,required=True)
parser.add_argument('--font',required=True)
args=parser.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
rgb=np.array(json.loads(args.palette.read_text())['colours'][1]['rgb'])
receipt=json.loads((args.raw/'details_receipt.json').read_text())
font=ImageFont.truetype(args.font,18)
images={}
checks=[]
for job in receipt['jobs']:
    name=job['name']
    source=np.array(Image.open(args.raw/f'neutral_{name}.png').convert('RGBA'))
    mask=np.array(Image.open(args.raw/f'mask_{name}.png').convert('RGBA'))
    assert np.array_equal(source[:,:,3],mask[:,:,3]),name
    coverage=mask[:,:,:1].astype(float)/255
    tinted=source.copy()
    tinted[:,:,:3]=np.rint(source[:,:,:3]*(1-coverage+coverage*rgb)).clip(0,255).astype('uint8')
    assert np.array_equal(tinted[coverage[:,:,0]==0],source[coverage[:,:,0]==0])
    image=Image.fromarray(tinted)
    images[name]=image
    checks.append(dict(name=name,paired_alpha_equal=True,zero_mask_rgb_error=0))


def sheet(name,title,names,labels,size):
    canvas=Image.new('RGBA',(len(names)*(size+12)+12,size+112),(244,246,247,255))
    draw=ImageDraw.Draw(canvas)
    draw.text((16,16),title,font=font,fill=(28,37,42))
    for i,key in enumerate(names):
        p=Image.new('RGBA',(size,size),(215,223,228,255))
        p.alpha_composite(images[key].resize((size,size),Image.Resampling.LANCZOS))
        x=12+i*(size+12)
        canvas.alpha_composite(p,(x,62))
        draw.text((x+5,size+77),labels[i],font=font,fill=(38,50,56))
    canvas.convert('RGB').save(args.out/name)


sheet('Crusader_Shield_Pennant_Before_After_R18.png','R18 | Matched Before / After',
      ['before','after'],['R17 approved proportions','R18 shield +10%, pennant +25%'],620)
sheet('Crusader_Pennant_Prints_R18.png','R18 | Longer Swallowtail, Physical Cross UVs',
      ['pennant_hospitaller','pennant_templar','pennant_jerusalem'],['Hospitaller','Templar','Jerusalem'],450)
sheet('Crusader_Shield_Grip_Diagnostics_R18.png','R18 | Isolated Actual Arm, Grip And Board Back',
      ['grip_heater','grip_kite','grip_cataphract_kite_no_boss'],['Heater','Kite','Triangular Kite'],450)
(args.out/'details_tint_checks.json').write_text(json.dumps(checks,indent=2))
