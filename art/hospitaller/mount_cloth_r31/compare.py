"""Matched production-colour climb phases; source and candidate labels stay explicit."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

p = argparse.ArgumentParser()
p.add_argument('--before',type=Path,required=True)
p.add_argument('--after',type=Path,required=True)
p.add_argument('--palette',type=Path,required=True)
p.add_argument('--font',required=True)
p.add_argument('--out',type=Path,required=True)
a = p.parse_args()
assert not a.out.exists()
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
reports = [json.loads((d/'render.json').read_text()) for d in (a.before,a.after)]
for field in ('renderer','production','samples','target','ortho_scale','resolution','fps'):
    assert reports[0][field] == reports[1][field],field
assert reports[0]['renderer'] == 'CYCLES' and reports[0]['production']
font = ImageFont.truetype(a.font,16)
team = np.array(json.loads(a.palette.read_text())['colours'][1]['rgb'])
frames,views = [1,19,37,49,61,67,79,144],['back_left','left']
sheet = Image.new('RGB',(1600,476*len(frames)),(243,246,247))
draw = ImageDraw.Draw(sheet)
for row,frame in enumerate(frames):
    for col,view in enumerate(views):
        for side,(folder,label) in enumerate(((a.before,'R30 rejected'),(a.after,'R31 sewn candidate'))):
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
    palette_sha256=sha(a.palette),sha256=sha(a.out)),indent=2)+'\n')
