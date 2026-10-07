"""Complete four-angle production mounting review and belt before/after proof."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont

p=argparse.ArgumentParser()
p.add_argument('--raw',type=Path,required=True)
p.add_argument('--detail',type=Path,required=True)
p.add_argument('--before-detail',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--palette',type=Path,required=True)
p.add_argument('--font',required=True)
a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=False)
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
team=np.array(json.loads(a.palette.read_text())['colours'][1]['rgb'])
font=ImageFont.truetype(a.font,15)
receipt=json.loads((a.raw/'render.json').read_text())
assert receipt['production'] and receipt['renderer']=='CYCLES'
assert json.loads((a.detail/'render.json').read_text())['candidate_sha256']==receipt['candidate_sha256']
assert json.loads((a.before_detail/'render.json').read_text())['candidate_sha256']=='7e42ff70cf592640a825cbbe2222517f2a139585bf466fc8f14bf5e95965d635'

def panel(raw,view,frame):
    n=np.array(Image.open(raw/f'neutral_{view}_{frame:03d}.png').convert('RGBA'))
    m=np.array(Image.open(raw/f'mask_{view}_{frame:03d}.png').convert('RGBA'))
    assert np.array_equal(n[:,:,3],m[:,:,3])
    coverage=m[:,:,:1].astype(float)/255
    result=n.copy()
    result[:,:,:3]=np.rint(n[:,:,:3]*(1-coverage+coverage*team)).clip(0,255).astype(np.uint8)
    assert np.array_equal(result[coverage[:,:,0]==0],n[coverage[:,:,0]==0])
    if n.shape[:2]==(440,400):
        y,x=np.where(result[:,:,3]>0)
        assert len(x)>1500 and min(x.min(),y.min(),399-x.max(),439-y.max())>=2
    canvas=Image.new('RGBA',(n.shape[1],n.shape[0]),(214,222,226,255))
    canvas.alpha_composite(Image.fromarray(result))
    return canvas.convert('RGB')

frames=receipt['frames'];views=receipt['views']
assert len(frames)==73
panels={(v,f):panel(a.raw,v,f) for v in views for f in frames}
times=[round(100*(f-frames[0])/24)*10 for f in frames]
durations=[times[i+1]-times[i] for i in range(72)]+[1000]
outputs=[]
for offset in (0,2):
    sequence=[]
    for f in frames:
        canvas=Image.new('RGB',(800,486),(243,246,247))
        draw=ImageDraw.Draw(canvas)
        draw.text((12,8),f'Mount | R25 Standing Belt Angle | {(f-1)/24:.2f}s',font=font,fill=(26,34,38))
        for i,v in enumerate(views[offset:offset+2]):
            canvas.paste(panels[v,f],(400*i,32))
            draw.text((400*i+12,467),v.replace('_',' ').title(),font=font,fill=(26,34,38))
        sequence.append(canvas)
    suffix='' if offset==0 else '_Rear_Right'
    path=a.out/f'Crusader_Mount_Belt{suffix}_R25.gif'
    sequence[0].save(path,save_all=True,append_images=sequence[1:],duration=durations,loop=0,disposal=2,optimize=False)
    gif=Image.open(path)
    assert gif.n_frames==73 and path.stat().st_size<5_000_000
    for i,d in enumerate(durations):
        gif.seek(i);assert gif.info['duration']==d
    outputs.append(path)
close_views=['front_left','left','right']
canvas=Image.new('RGB',(1920,1264),(243,246,247))
draw=ImageDraw.Draw(canvas)
for col,v in enumerate(close_views):
    for row,raw in enumerate((a.before_detail,a.detail)):
        canvas.paste(panel(raw,v,144),(640*col,632*row+32))
        draw.text((640*col+10,632*row+8),f'{v.replace("_"," ")} | '+('R24 before' if row==0 else 'R25 standing angle'),font=font,fill=(26,34,38))
target=a.out/'Crusader_Belt_Before_After_R25.png'
canvas.save(target);outputs.append(target)
report=dict(candidate_sha256=receipt['candidate_sha256'],renderer='cycles-atlas',frames=frames,views=views,
    palette_sha256=sha(a.palette),native_tint_formula='sourceRGB*(1-maskR+maskR*rendererTeamRGB)',
    close_proof='Cloth and transfer shields hidden only in close proof; full outfit in both GIFs',
    media={path.name:dict(sha256=sha(path),bytes=path.stat().st_size) for path in outputs})
(a.out/'media.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report['media']),flush=True)
