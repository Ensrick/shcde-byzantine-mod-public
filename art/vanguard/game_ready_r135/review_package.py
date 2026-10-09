"""Inspect actual finished gameplay pixels and retain a reproducible team-colour proof."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
ap = argparse.ArgumentParser()
ap.add_argument('--plan', type=Path, required=True)
a = ap.parse_args()
plan = json.loads(a.plan.read_text(encoding='utf-8'))
out = Path(plan['output']); review = out/'review'; review.mkdir(exist_ok=True)
palette = {'red':(.800,.109,.219),'blue':(.058,.572,.831),
           'yellow':(1,.823,.137),'green':(.301,.831,.129)}
evidence=[]

def image(pattern, group, phase, facing, colour):
    folder=out/'frames'/pattern/group
    record=json.loads((folder/'frames.json').read_text(encoding='utf-8'))
    row=next(r for r in record['frames'] if r['phase']==phase and r['facing']==facing)
    cp,mp=folder/row['image'],folder/row['mask']
    c=np.array(Image.open(cp).convert('RGBA'));m=np.array(Image.open(mp).convert('RGBA'))
    assert np.array_equal(c[:,:,3],m[:,:,3])
    # The 3D emission already contains the material's0.94 strength.
    amount=m[:,:,0:1].astype(float)/255
    c[:,:,:3]=np.rint(c[:,:,:3]*(1-amount+amount*np.array(palette[colour]))).clip(0,255).astype(np.uint8)
    evidence.append({'pattern':pattern,'group':group,'phase':phase,'facing':facing,'colour':colour,
                     'beauty':sha(cp),'mask':sha(mp)})
    im=Image.fromarray(c); return im.crop(im.getchannel('A').getbbox())

sheet=Image.new('RGB',(1100,630),(51,53,48));draw=ImageDraw.Draw(sheet)
for i,p in enumerate(plan['patterns']):
    x=(i%5)*220;y=(i//5)*310
    im=image(p['key'],'alert_javelin',0,3,'red');im=im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST)
    sheet.paste(im,(x+110-im.width//2,y+35),im);draw.text((x+5,y+5),p['key'],fill='white')
sheet.save(review/'nine_shields_red.png')
groups=['rest_javelin','walk_javelin','rest_sword','walk_sword','thrust','overhead','passing_cut','cheer']
actual={g['name']:g for g in plan['groups']}
# Names are authoritative in the production export plan; retain all matching attack names.
groups=['rest_javelin','walk_javelin','rest_sword','walk_sword']+[g['name'] for g in plan['groups'] if g.get('kind') not in ('idle','movement')]
for colour in ('red','blue'):
    sheet=Image.new('RGB',(1280,len(groups)*205),(51,53,48));draw=ImageDraw.Draw(sheet)
    for y,group in enumerate(groups):
        phase=len(actual[group]['samples'])//2
        for x,facing in enumerate((0,2,3,5,7)):
            im=image('flower_border',group,phase,facing,colour)
            sheet.paste(im,(x*256+128-im.width//2,y*205+25),im)
            draw.text((x*256+5,y*205+5),f'{group} / d{facing}',fill='white')
    sheet.save(review/f'actions_{colour}_native.png')
proof={'schema':'vanguard-r135-gameplay-review/1','planSha256':sha(a.plan),'formula':'sRGB * (1-maskR + maskR*paletteRGB); mask already contains model strength',
       'frames':evidence,'limits':'Offline finished pixels, not game activation. Human visual inspection recorded separately.'}
(review/'proof.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')
print('Wrote9 shield and action native-pixel proof sheets',flush=True)
