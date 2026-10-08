"""Matched four-camera starting comparison in the native palette."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont

p = argparse.ArgumentParser()
p.add_argument('--before',type=Path,required=True)
p.add_argument('--after',type=Path,required=True)
p.add_argument('--palette',type=Path,required=True)
p.add_argument('--font',required=True)
p.add_argument('--out',type=Path,required=True)
a = p.parse_args()
assert not a.out.exists()
reports = [json.loads((path/'render.json').read_text()) for path in (a.before,a.after)]
for field in ('renderer','production','samples','resolution','target','ortho_scale','mask','fps'):
    assert reports[0][field] == reports[1][field],field
team = np.array(json.loads(a.palette.read_text())['colours'][1]['rgb'])
font = ImageFont.truetype(a.font,16)
sheet = Image.new('RGB',(1600,980),(243,246,247))
draw = ImageDraw.Draw(sheet)
draw.text((8,7),'Starting shape only. Full mounting physics still fails; no corrected action selected.',font=font,fill=(26,34,38))
for index,view in enumerate(('front_left','left','back_left','right')):
    for stage,path in enumerate((a.before,a.after)):
        neutral = np.array(Image.open(path/f'neutral_{view}_001.png').convert('RGBA'))
        mask = np.array(Image.open(path/f'mask_{view}_001.png').convert('RGBA'))
        assert np.array_equal(neutral[:,:,3],mask[:,:,3])
        coverage = mask[:,:,:1].astype(float)/255
        rgb = neutral.copy()
        rgb[:,:,:3] = np.rint(neutral[:,:,:3]*(1-coverage+coverage*team)).clip(0,255).astype(np.uint8)
        panel = Image.new('RGBA',(400,440),(214,222,226,255))
        panel.alpha_composite(Image.fromarray(rgb))
        x,y = (index%2)*800+stage*400,(index//2)*475+30
        sheet.paste(panel.convert('RGB'),(x,y+30))
        label = ('R31 rejected start' if stage == 0 else 'R32 standing cape test')+' | '+view.replace('_',' ')
        draw.text((x+8,y+6),label,font=font,fill=(26,34,38))
sheet.save(a.out)
print(a.out.name,hashlib.sha256(a.out.read_bytes()).hexdigest())
