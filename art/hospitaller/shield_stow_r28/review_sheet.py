"""Decode the complete native-tinted review into fixed-phase inspection sheets."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
p=argparse.ArgumentParser()
p.add_argument('--raw', type=Path, required=True)
p.add_argument('--palette', type=Path, required=True)
p.add_argument('--font', required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--frames',type=int,nargs='+')
p.add_argument('--views',nargs='+')
a=p.parse_args()
report=json.loads((a.raw/'render.json').read_text())
team=np.array(json.loads(a.palette.read_text())['colours'][1]['rgb'])
font=ImageFont.truetype(a.font,15)
frames,views=a.frames or report['frames'],a.views or report['views']
assert set(frames)<=set(report['frames']) and set(views)<=set(report['views'])
sheet=Image.new('RGB',(400*len(frames),470*len(views)),(243,246,247))
draw=ImageDraw.Draw(sheet)
for row,view in enumerate(views):
    for col,frame in enumerate(frames):
        source=np.array(Image.open(a.raw/f'neutral_{view}_{frame:03d}.png').convert('RGBA'))
        mask=np.array(Image.open(a.raw/f'mask_{view}_{frame:03d}.png').convert('RGBA'))
        assert np.array_equal(source[:,:,3],mask[:,:,3])
        coverage=mask[:,:,:1].astype(float)/255
        source[:,:,:3]=np.rint(source[:,:,:3]*(1-coverage+coverage*team)).clip(0,255).astype(np.uint8)
        panel=Image.new('RGBA',(400,440),(214,222,226,255))
        panel.alpha_composite(Image.fromarray(source))
        sheet.paste(panel.convert('RGB'),(400*col,470*row+30))
        draw.text((400*col+8,470*row+7),f'R28 | {view} | f{frame}',font=font,fill=(26,34,38))
a.out.parent.mkdir(parents=True,exist_ok=True)
sheet.save(a.out)
print(a.out,flush=True)
