"""Match before/after contact close-ups with the game's exact palette tint."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont

p=argparse.ArgumentParser()
p.add_argument('--before',type=Path,required=True)
p.add_argument('--after',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--palette',type=Path,required=True)
p.add_argument('--font',required=True)
a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=False)
team=np.array(json.loads(a.palette.read_text())['colours'][1]['rgb'])
font=ImageFont.truetype(a.font,16)
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
before=json.loads((a.before/'render.json').read_text())
after=json.loads((a.after/'render.json').read_text())
assert before['production'] and after['production']
assert before['candidate_sha256']=='2509924359e6cc8c6092b0541e691e341a6723619e334d10839f1c0fc82d4148'

def panel(raw,view,f):
    color=np.array(Image.open(raw/f'neutral_{view}_{f:03d}.png').convert('RGBA'))
    mask=np.array(Image.open(raw/f'mask_{view}_{f:03d}.png').convert('RGBA'))
    assert np.array_equal(color[:,:,3],mask[:,:,3])
    coverage=mask[:,:,:1].astype(float)/255
    color[:,:,:3]=np.rint(color[:,:,:3]*(1-coverage+coverage*team)).clip(0,255).astype(np.uint8)
    bg=Image.new('RGBA',(640,600),(214,222,226,255))
    bg.alpha_composite(Image.fromarray(color))
    return bg.convert('RGB').resize((480,450),Image.Resampling.LANCZOS)

outputs=[]
for name,frames in (('Saddle_Palms',[24,48,69]),('Belt_Sword',[144])):
    views=['front_left','left','right']
    canvas=Image.new('RGB',(960*len(frames),486*len(views)),(243,246,247))
    draw=ImageDraw.Draw(canvas)
    for row,view in enumerate(views):
        for col,f in enumerate(frames):
            for offset,raw,label in ((0,a.before,'R23 before'),(480,a.after,'R24 candidate')):
                x=col*960+offset;y=row*486
                canvas.paste(panel(raw,view,f),(x,y+32))
                draw.text((x+8,y+8),f'{label} | {view} f{f}',font=font,fill=(26,34,38))
    path=a.out/f'Crusader_{name}_Close_R24.png'
    canvas.save(path);outputs.append(path)
(a.out/'media.json').write_text(json.dumps(dict(candidate_sha256=after['candidate_sha256'],
    source_sha256=before['candidate_sha256'],scope='Close proof with cloth/shields hidden, not complete outfit approval',
    media={path.name:dict(sha256=sha(path),bytes=path.stat().st_size) for path in outputs}),indent=2))
print([p.name for p in outputs],flush=True)
