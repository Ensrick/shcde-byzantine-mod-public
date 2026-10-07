"""White-cloth diagnosis, all appearance choices, and native-size material proof."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('native_tint',here.parent/'cosmetics_r12/compose.py')
tint=importlib.util.module_from_spec(spec);spec.loader.exec_module(tint)
p=argparse.ArgumentParser()
for name in ('candidate','baseline','palette','output','font'):
    p.add_argument(name,type=Path)
args=p.parse_args();args.output.mkdir(parents=True,exist_ok=False)
palette=json.loads(args.palette.read_text());comparisons=[]
for mode in ('proof','styles'):
    for root in (args.candidate,args.baseline):
        tint.tint(root/mode,palette)
    for mask in sorted((args.candidate/mode).glob('mask_*.png')):
        old=np.array(Image.open(args.baseline/mode/mask.name));new=np.array(Image.open(mask))
        assert np.array_equal(old,new),mask.name
        filename=mask.name.replace('mask_','neutral_')
        old=np.array(Image.open(args.baseline/mode/filename));new=np.array(Image.open(args.candidate/mode/filename))
        assert np.array_equal(old[:,:,3],new[:,:,3]),filename
        if mode=='styles' or filename in ('neutral_white_mounted.png','neutral_white_front.png','neutral_white_side.png','neutral_white_back.png'):
            assert not np.any(new[0,:,3]) and not np.any(new[-1,:,3]) and not np.any(new[:,0,3]) and not np.any(new[:,-1,3]),filename
        comparisons.append(dict(mode=mode,view=mask.stem,team_mask_difference_pixels=0,beauty_alpha_difference_pixels=0))
font=ImageFont.truetype(str(args.font),20);title=ImageFont.truetype(str(args.font),27);outputs=[]


def sheet(name,heading,rows,cell):
    w,h=cell;canvas=Image.new('RGBA',(w*len(rows[0]),62+len(rows)*(h+37)),(48,52,55,255))
    draw=ImageDraw.Draw(canvas);draw.text((16,14),heading,font=title,fill='white')
    for r,row in enumerate(rows):
        for c,(label,path) in enumerate(row):
            im=Image.open(path).convert('RGBA');im=im.crop(im.getbbox())
            im.thumbnail((w,h),Image.Resampling.LANCZOS)
            x,y=c*w,62+r*(h+37);canvas.alpha_composite(im,(x+(w-im.width)//2,y+(h-im.height)//2))
            draw.text((x+12,y+h+5),label,font=font,fill='white')
    path=args.output/name;canvas.convert('RGB').save(path);outputs.append(path)


old=args.baseline/'proof/tinted';new=args.candidate/'proof/tinted'
sheet('Crusader_Cross_Cleanup_Before_After_R16.png','Old donor cross removed | same scene and light | native red',[
    [('Before | chest has a grey second cross',old/'red_white_body.png'),('R16 | new cross only',new/'red_white_body.png')],
    [('Before | white mantle / chest',old/'red_white_shoulder.png'),('R16 | cleaned cloth / unchanged new print',new/'red_white_shoulder.png')]],(630,560))
sheet('Crusader_Cross_Cleanup_Bare_Cloth_R16.png','Diagnostic: new print hidden | pigment and stitched ghost removed',[
    [('Before | original print survives underneath',old/'red_bare_body.png'),('R16 | unprinted cloth',new/'red_bare_body.png')],
    [('Before | mantle / chest',old/'red_bare_shoulder.png'),('R16 | mantle / chest',new/'red_bare_shoulder.png')]],(630,560))
for team in ('red','blue'):
    folder=args.candidate/'styles/tinted'
    rows=[[(c.title()+' | '+p.replace('_',' '),folder/(team+'_'+c+'_'+p+'.png'))
           for p in ('white_on_team','team_on_white','quartered')] for c in ('hospitaller','templar','jerusalem')]
    sheet('Crusader_Cross_Cleanup_'+team.title()+'_Styles_R16.png','All nine choices | cleaned maps | native '+team+' | static',rows,(480,460))
sheet('Crusader_Cross_Cleanup_Angles_R16.png','R16 | white cloth from four angles | native blue | static',[
    [('Three-quarter',new/'blue_white_mounted.png'),('Front',new/'blue_white_front.png')],
    [('Side',new/'blue_white_side.png'),('Back',new/'blue_white_back.png')]],(630,520))
canvas=Image.new('RGBA',(2100,1210),(48,52,55,255));draw=ImageDraw.Draw(canvas)
draw.text((16,14),'Material-only change | 57.37 px/m | unaltered 1x + nearest 4x',font=title,fill='white')
for col,(label,folder) in enumerate((('Before',old),('R16',new))):
    im=Image.open(folder/'red_white_native.png').convert('RGBA');assert im.size==(300,300)
    canvas.alpha_composite(im,(20+1050*col,85));crop=im.crop(im.getbbox())
    big=crop.resize((crop.width*4,crop.height*4),Image.Resampling.NEAREST);assert big.width<700 and big.height<1050
    canvas.alpha_composite(big,(330+1050*col,85));draw.text((20+1050*col,1160),label+' | 1x left / 4x right',font=font,fill='white')
path=args.output/'Crusader_Cross_Cleanup_Native_R16.png';canvas.convert('RGB').save(path);outputs.append(path)
(args.candidate/'compose_receipt.json').write_text(json.dumps(dict(palette_sha256=tint.sha(args.palette),
    comparisons=comparisons,native_1x_unchanged=True,outputs=[dict(name=f.name,sha256=tint.sha(f),bytes=f.stat().st_size) for f in outputs]),indent=2))
for out in outputs:
    print(out)
