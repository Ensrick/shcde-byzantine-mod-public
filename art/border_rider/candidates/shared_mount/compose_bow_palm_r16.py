"""Diagnostic layout/labels for real Cycles renders; does not paint unit art."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
REPO=Path(__file__).resolve().parents[4]
OUT=REPO/'art/border_rider/review/bow_palm_r16'
report=json.loads((OUT/'proof.json').read_text())
verified=json.loads((OUT/'verified.json').read_text())
assert len(verified['rows'])==32
for rel,sha in report['source_sha256'].items():assert hashlib.sha256((REPO/rel).read_bytes()).hexdigest()==sha,rel
for rel,sha in verified['source_sha256'].items():assert hashlib.sha256((REPO/rel).read_bytes()).hexdigest()==sha,rel
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
bg=(45,48,52,255)

def pair(view,name):
    im=Image.new('RGBA',(1600,850),bg)
    for i,prefix in enumerate(('before','after')):
        im.alpha_composite(Image.open(OUT/f'{prefix}_{view}.png').convert('RGBA'),(i*800,0))
        label='Previous bow position' if i==0 else 'Bow turned toward inner forearm'
        ImageDraw.Draw(im).text((i*800+18,807),label,fill='white',font=font)
    im.convert('RGB').save(OUT/name,quality=95)
pair('top','before_after.jpg');pair('front_left','front_left_comparison.jpg');pair('left','left_comparison.jpg')

# Independently labelled diagnostic. Surface markers come from actual Blender
# camera projection, not manually guessed pixels or recolored sprite masks.
im=Image.new('RGBA',(800,870),bg)
im.alpha_composite(Image.open(OUT/'after_top.png').convert('RGBA'))
draw=ImageDraw.Draw(im);points=report['screen_landmarks_px']['top']
colors={'volar_sleeve_surface':(95,218,255),'string_nearest':(255,216,88),'grip':(227,167,255)}
labels={'volar_sleeve_surface':('Palm-facing forearm',(15,655)),
        'string_nearest':('Bowstring beside forearm',(15,710)),
        'grip':('Unchanged grip centre',(420,755))}
for key,color in colors.items():
    x,y=points[key];text,pos=labels[key]
    draw.line([(x,y),pos],fill=color,width=2)
    draw.ellipse((x-5,y-5,x+5,y+5),outline=color,width=3)
    draw.rectangle((pos[0]-3,pos[1]-2,pos[0]+font.getlength(text)+5,pos[1]+32),fill=bg)
    draw.text(pos,text,fill=color,font=font)
draw.text((15,810),'Diagnostic labels only. Arm and fingers unchanged.',fill='white',font=small)
draw.text((15,839),'Facing awaits author review; no game installation.',fill='white',font=small)
im.convert('RGB').save(OUT/'anatomy_diagnostic.jpg',quality=95)

receipt={k:v for k,v in report.items() if k not in ('screen_landmarks_px','materials')}
receipt['fresh_load_verification']=verified
receipt['review_files_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob('*.jpg'))}
receipt['review_files_sha256'].update({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob('after_*.png'))})
receipt['compositor_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
(Path(__file__).parent/'bow_palm_r16_receipt.json').write_text(json.dumps(receipt,indent=2))
print('R16 close review:',OUT/'before_after.jpg')
