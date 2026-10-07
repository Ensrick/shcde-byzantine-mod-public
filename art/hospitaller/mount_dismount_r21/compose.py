"""Compose inspected render sequences, using the game's own native pixel tint."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

parser=argparse.ArgumentParser()
parser.add_argument('--raw',type=Path,required=True)
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--palette',type=Path)
parser.add_argument('--font',required=True)
args=parser.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
receipt=json.loads((args.raw/'render.json').read_text())
font=ImageFont.truetype(args.font,16)
small=ImageFont.truetype(args.font,13)
team=np.array(json.loads(args.palette.read_text())['colours'][1]['rgb']) if args.palette else np.ones(3)
panels={}
checks=[]
for view in receipt['views']:
    for frame in receipt['frames']:
        stage='neutral' if receipt['production'] else 'diagnostic'
        neutral=np.array(Image.open(args.raw/f'{stage}_{view}_{frame:03d}.png').convert('RGBA'))
        if receipt['production']:
            mask=np.array(Image.open(args.raw/f'mask_{view}_{frame:03d}.png').convert('RGBA'))
            assert np.array_equal(neutral[:,:,3],mask[:,:,3]),(view,frame,'paired alpha differs')
            coverage=mask[:,:,:1].astype(float)/255
            colored=neutral.copy()
            colored[:,:,:3]=np.rint(neutral[:,:,:3]*(1-coverage+coverage*team)).clip(0,255).astype(np.uint8)
            assert np.array_equal(colored[coverage[:,:,0]==0],neutral[coverage[:,:,0]==0])
        else:
            colored=neutral
        y,x=np.where(colored[:,:,3]>0)
        assert len(x)>1500
        margin=min(int(x.min()),int(y.min()),399-int(x.max()),439-int(y.max()))
        assert margin>=2,(view,frame,margin)
        checks.append(dict(view=view,frame=frame,framing_margin_pixels=margin,covered_pixels=len(x)))
        image=Image.fromarray(colored)
        bg=Image.new('RGBA',image.size,(214,222,226,255))
        bg.alpha_composite(image)
        panels[view,frame]=bg.convert('RGB')
action=receipt['motion']['action'].title()
mode='R21 Draft' if receipt['production'] else 'R21 Geometry Diagnostic'
if receipt.get('unobstructed'):
    mode='R21 Arm Proof - cape/mantle/shield hidden for inspection'
views=receipt['views']
columns=2 if len(views)==4 else len(views)
rows=(len(views)+columns-1)//columns
strip=[]
for frame in receipt['frames']:
    canvas=Image.new('RGB',(400*columns,32+454*rows),(243,246,247))
    draw=ImageDraw.Draw(canvas)
    draw.text((12,8),f'{action} | {mode} | {frame/24:.2f}s',font=font,fill=(26,34,38))
    for i,view in enumerate(views):
        x,y=(i%columns)*400,32+(i//columns)*454
        canvas.paste(panels[view,frame],(x,y))
        draw.text((x+12,y+437),view.replace('_',' ').title(),font=small,fill=(26,34,38))
    strip.append(canvas)
if not receipt['production'] or len(strip)<25:
    durations=[200]*len(strip)
else:
    times=[round(100*(f-receipt['frames'][0])/24)*10 for f in receipt['frames']]
    durations=[times[i+1]-times[i] for i in range(len(times)-1)]+[1000]
    durations[-1]=1000
gifs=[]
groups=[(views[:2],'')] if len(views)<4 else [(views[:2],''),(views[2:],'_Rear_Right')]
for group,suffix in groups:
    sequence=[]
    for frame in receipt['frames']:
        canvas=Image.new('RGB',(400*len(group),486),(243,246,247))
        draw=ImageDraw.Draw(canvas)
        draw.text((12,8),f'{action} | {mode} | {frame/24:.2f}s',font=font,fill=(26,34,38))
        for col,view in enumerate(group):
            canvas.paste(panels[view,frame],(col*400,32))
            draw.text((col*400+12,469),view.replace('_',' ').title(),font=small,fill=(26,34,38))
        sequence.append(canvas)
    gif=args.out/f'Crusader_{action}{suffix}_R21.gif'
    sequence[0].save(gif,save_all=True,append_images=sequence[1:],duration=durations,loop=0,optimize=False,disposal=2)
    assert gif.stat().st_size<5_000_000,'Do not share an oversized GIF'
    gifs.append(gif)
chosen=[receipt['frames'][round(i*(len(strip)-1)/7)] for i in range(8)]
sheet=Image.new('RGB',(400*8,486*len(views)),(243,246,247))
draw=ImageDraw.Draw(sheet)
for row,view in enumerate(views):
    for col,frame in enumerate(chosen):
        sheet.paste(panels[view,frame],(400*col,486*row+32))
        draw.text((400*col+8,486*row+8),f'{view} f{frame} {frame/24:.2f}s',font=small,fill=(26,34,38))
sheet_path=args.out/f'Crusader_{action}_Phases_R21.png'
sheet.save(sheet_path)
strip[0].save(args.out/f'Crusader_{action}_Start_R21.png')
strip[-1].save(args.out/f'Crusader_{action}_End_R21.png')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
(args.out/f'{action.lower()}_media.json').write_text(json.dumps(dict(candidate_sha256=receipt['candidate_sha256'],
    production=receipt['production'],frames=len(strip),views=views,checks=checks,
    native_tint_formula='sourceRGB*(1-maskR+maskR*rendererTeamRGB)',
    palette_sha256=sha(args.palette) if args.palette else None,
    media={p.name:sha(p) for p in (*gifs,sheet_path)}),indent=2))
print([str(p) for p in gifs])
