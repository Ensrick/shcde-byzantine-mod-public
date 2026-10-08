"""Labelled rejected/candidate production-colour comparison, same cameras/phases."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

p = argparse.ArgumentParser()
p.add_argument('--before', type=Path, required=True)
p.add_argument('--after', type=Path, required=True)
p.add_argument('--palette', type=Path, required=True)
p.add_argument('--font', required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
assert not a.out.exists()
reports = [json.loads((d/'render.json').read_text()) for d in (a.before,a.after)]
font = ImageFont.truetype(a.font,16)
team = np.array(json.loads(a.palette.read_text())['colours'][1]['rgb'])
frames, views = [1,49,103,144], ['back_left','left']
sheet = Image.new('RGB',(1600,476*len(frames)),(243,246,247))
draw = ImageDraw.Draw(sheet)
for row, frame in enumerate(frames):
    for col, view in enumerate(views):
        for side, (folder,label) in enumerate(((a.before,'R29 rejected'),(a.after,'R30 free cape'))):
            assert reports[side]['renderer']=='CYCLES'
            assert frame in reports[side]['frames'] and view in reports[side]['views']
            img = np.array(Image.open(folder/f'neutral_{view}_{frame:03d}.png').convert('RGBA'))
            mask = np.array(Image.open(folder/f'mask_{view}_{frame:03d}.png').convert('RGBA'))
            assert np.array_equal(img[:,:,3],mask[:,:,3])
            coverage = mask[:,:,:1].astype(float)/255
            img[:,:,:3] = np.rint(img[:,:,:3]*(1-coverage+coverage*team)).clip(0,255).astype(np.uint8)
            panel = Image.new('RGBA',(400,440),(214,222,226,255))
            panel.alpha_composite(Image.fromarray(img))
            x,y = 800*col+400*side,476*row
            sheet.paste(panel.convert('RGB'),(x,y+32))
            draw.text((x+8,y+8),f'{label} | {view} f{frame}',font=font,fill=(26,34,38))
a.out.parent.mkdir(parents=True,exist_ok=True)
sheet.save(a.out)
a.out.with_suffix('.json').write_text(json.dumps(dict(before_candidate=reports[0]['candidate_sha256'],
    after_candidate=reports[1]['candidate_sha256'],frames=frames,views=views,
    sha256=hashlib.sha256(a.out.read_bytes()).hexdigest()),indent=2)+'\n')
