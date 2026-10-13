"""Matched native-material before/after proof frames from existing raw renders."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from compose import ART,sha

p=argparse.ArgumentParser()
p.add_argument('--before',type=Path,required=True)
p.add_argument('--after',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--index',type=int,default=96)
a=p.parse_args()
old,new=[json.loads((folder/'render.json').read_text()) for folder in (a.before,a.after)]
for key in ('frames','dimensions','views','states','samples','ortho_scale','lighting','denoising','preview_fps'):
    assert old[key]==new[key],key
assert new['views']==['front','right'] and new['states']==['clothed']
palette=ART/'sentinel/review/team_palette_r64/native_palette.json'
assert sha(palette)=='b75f8ed4d0b9e99d7efbf002212c967abe9511d6e365487d647ff78fb7c55321'
rgb=np.array(json.loads(palette.read_text())['colours'][1]['rgb'])
w,h=new['dimensions']
canvas=Image.new('RGB',(w*2,42+(h+28)*2),(36,40,42))
draw=ImageDraw.Draw(canvas)
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',19)
draw.text((12,10),f'Alert idle | same pose, camera, light and native RGB | {(new["frames"][a.index]-new["frames"][0])/30:.2f}s',font=font,fill='#eceff0')
inputs=[]
for row,(folder,label) in enumerate(((a.before,'before R21'),(a.after,'after R23'))):
    for column,view in enumerate(new['views']):
        paths=[folder/f'{stage}_clothed_{view}_{a.index:03d}.png' for stage in ('neutral','mask')]
        neutral,mask=[np.array(Image.open(path).convert('RGBA')) for path in paths]
        assert np.array_equal(neutral[:,:,3],mask[:,:,3])
        amount=mask[:,:,:1]/255
        neutral[:,:,:3]=np.rint(neutral[:,:,:3]*(1-amount+amount*rgb)).clip(0,255).astype('uint8')
        panel=Image.new('RGBA',(w,h),(36,40,42,255))
        panel.alpha_composite(Image.fromarray(neutral))
        y=42+(h+28)*row
        draw.text((w*column+12,y+4),label+' | '+view,font=font,fill='#eceff0')
        canvas.paste(panel.convert('RGB'),(w*column,y+28))
        inputs += [dict(path=str(path),sha256=sha(path)) for path in paths]
assert not a.out.exists()
canvas.save(a.out)
a.out.with_suffix('.json').write_text(json.dumps(dict(path=str(a.out),sha256=sha(a.out),
    baseline_sha256=old['candidate_sha256'],candidate_sha256=new['candidate_sha256'],frame=new['frames'][a.index],
    dimensions=list(canvas.size),inputs=inputs,comparison='same native camera/material/light/tint'),indent=2)+'\n')
print('R23 MATCHED PROOF',a.out,sha(a.out),flush=True)
