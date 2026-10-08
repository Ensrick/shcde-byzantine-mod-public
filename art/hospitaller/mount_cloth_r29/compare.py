"""Matched fixed-phase native tint comparison without modifying either raw bank."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont

p=argparse.ArgumentParser()
p.add_argument('--before',type=Path,required=True)
p.add_argument('--after',type=Path,required=True)
p.add_argument('--palette',type=Path,required=True)
p.add_argument('--font',required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--frames',type=int,nargs='+',default=[1,49,103,144])
p.add_argument('--views',nargs='+',default=['front_left','left'])
a=p.parse_args()
assert not a.out.exists()
before=json.loads((a.before/'render.json').read_text())
after=json.loads((a.after/'render.json').read_text())
font=ImageFont.truetype(a.font,16)
team=np.array(json.loads(a.palette.read_text())['colours'][1]['rgb'])
sheet=Image.new('RGB',(800*len(a.views),476*len(a.frames)),(243,246,247))
draw=ImageDraw.Draw(sheet)
for row,frame in enumerate(a.frames):
    for col,view in enumerate(a.views):
        for side,(folder,label) in enumerate(((a.before,'R28 frozen'),(a.after,'R29 baked'))):
            report=before if side==0 else after
            assert frame in report['frames'] and view in report['views']
            img=np.array(Image.open(folder/f'neutral_{view}_{frame:03d}.png').convert('RGBA'))
            mask=np.array(Image.open(folder/f'mask_{view}_{frame:03d}.png').convert('RGBA'))
            assert np.array_equal(img[:,:,3],mask[:,:,3])
            cov=mask[:,:,:1].astype(float)/255
            img[:,:,:3]=np.rint(img[:,:,:3]*(1-cov+cov*team)).clip(0,255).astype(np.uint8)
            panel=Image.new('RGBA',(400,440),(214,222,226,255))
            panel.alpha_composite(Image.fromarray(img))
            x,y=800*col+400*side,476*row
            sheet.paste(panel.convert('RGB'),(x,y+32))
            draw.text((x+8,y+8),f'{label} | {view} f{frame}',font=font,fill=(26,34,38))
a.out.parent.mkdir(parents=True,exist_ok=True)
sheet.save(a.out)
a.out.with_suffix('.json').write_text(json.dumps(dict(before_candidate=before['candidate_sha256'],
    after_candidate=after['candidate_sha256'],frames=a.frames,views=a.views,
    sha256=hashlib.sha256(a.out.read_bytes()).hexdigest()),indent=2))
print(a.out.name,flush=True)
