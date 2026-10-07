"""Compose complete native-palette mounting reviews, retaining source/current proof."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont

p=argparse.ArgumentParser()
p.add_argument('--raw',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--palette',type=Path,required=True)
p.add_argument('--font',required=True)
p.add_argument('--before',type=Path)
a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=False)
receipt=json.loads((a.raw/'render.json').read_text())
assert receipt['production'] and receipt['renderer']=='CYCLES'
team=np.array(json.loads(a.palette.read_text())['colours'][1]['rgb'])
font=ImageFont.truetype(a.font,15)
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()

def panel(raw,view,frame):
    neutral=np.array(Image.open(raw/f'neutral_{view}_{frame:03d}.png').convert('RGBA'))
    mask=np.array(Image.open(raw/f'mask_{view}_{frame:03d}.png').convert('RGBA'))
    assert np.array_equal(neutral[:,:,3],mask[:,:,3])
    coverage=mask[:,:,:1].astype(float)/255
    result=neutral.copy()
    result[:,:,:3]=np.rint(neutral[:,:,:3]*(1-coverage+coverage*team)).clip(0,255).astype(np.uint8)
    assert np.array_equal(result[coverage[:,:,0]==0],neutral[coverage[:,:,0]==0])
    y,x=np.where(result[:,:,3]>0)
    assert len(x)>1500 and min(x.min(),y.min(),399-x.max(),439-y.max())>=2
    canvas=Image.new('RGBA',(400,440),(214,222,226,255))
    canvas.alpha_composite(Image.fromarray(result))
    return canvas.convert('RGB')

frames=receipt['frames']
views=receipt['views']
assert len(frames)==73
panels={(view,f):panel(a.raw,view,f) for view in views for f in frames}
times=[round(100*(f-frames[0])/24)*10 for f in frames]
durations=[times[i+1]-times[i] for i in range(72)]+[1000]
outputs=[]
for offset in (0,2):
    pair=views[offset:offset+2]
    sequence=[]
    for f in frames:
        canvas=Image.new('RGB',(800,486),(243,246,247))
        draw=ImageDraw.Draw(canvas)
        draw.text((12,8),f'Mount | R24 Saddle Palms And Belt Sword | {(f-1)/24:.2f}s',font=font,fill=(26,34,38))
        for i,view in enumerate(pair):
            canvas.paste(panels[view,f],(400*i,32))
            draw.text((400*i+12,467),view.replace('_',' ').title(),font=font,fill=(26,34,38))
        sequence.append(canvas)
    suffix='' if offset==0 else '_Rear_Right'
    target=a.out/f'Crusader_Mount_Saddle_Palms{suffix}_R24.gif'
    sequence[0].save(target,save_all=True,append_images=sequence[1:],duration=durations,loop=0,disposal=2,optimize=False)
    gif=Image.open(target)
    assert gif.n_frames==73 and target.stat().st_size<5_000_000
    for i,duration in enumerate(durations):
        gif.seek(i)
        assert gif.info['duration']==duration
    outputs.append(target)
if a.before:
    baseline=json.loads((a.before/'render.json').read_text())
    assert baseline['candidate_sha256']=='2509924359e6cc8c6092b0541e691e341a6723619e334d10839f1c0fc82d4148'
    chosen=[25,49,69,144]
    canvas=Image.new('RGB',(3200,1944),(243,246,247))
    draw=ImageDraw.Draw(canvas)
    for row,view in enumerate(views):
        for col,f in enumerate(chosen):
            canvas.paste(panel(a.before,view,f),(800*col,486*row+32))
            canvas.paste(panels[view,f],(800*col+400,486*row+32))
            draw.text((800*col+8,486*row+8),f'{view} f{f} | R23 before',font=font,fill=(26,34,38))
            draw.text((800*col+408,486*row+8),'R24 candidate',font=font,fill=(26,34,38))
    target=a.out/'Crusader_Mount_Support_Before_After_R24.png'
    canvas.save(target)
    outputs.append(target)
report=dict(candidate_sha256=receipt['candidate_sha256'],renderer='cycles-atlas',frames=frames,views=views,
    palette_sha256=sha(a.palette),native_tint_formula='sourceRGB*(1-maskR+maskR*rendererTeamRGB)',
    media={path.name:dict(sha256=sha(path),bytes=path.stat().st_size) for path in outputs})
(a.out/'media.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report['media']),flush=True)
