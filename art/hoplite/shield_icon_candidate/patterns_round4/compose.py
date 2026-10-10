"""Compose actual Cycles beauty/mask proofs, never repaint rendered pixels."""
from pathlib import Path
import json, hashlib, sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent; HOPLITE=HERE.parents[1]; REPO=HOPLITE.parents[1]
sys.path.insert(0,str(HOPLITE/'review/tools'))
from atlas_gif import tinted, TEAMS, font
RAW=HOPLITE/'actions/_work/shield_patterns_r4'
OUT=HOPLITE/'review/shield_patterns_r4_2026-10-04';OUT.mkdir(exist_ok=True)
patterns=['tetragrammatic_cross','flower_border']; labels=['Cross + Bs','White flower + border']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
receipt={'status':'Preview candidate, not installed','changed_patterns':{},'runtime':'Plain excluded in source selector; six designs x two beard choices, stable legacy asset indices retained.'}
def render(pattern,stage,team):
    b=RAW/pattern/stage/'p22_f3.png';m=b.with_name('p22_f3_raw_m.png')
    return tinted(Image.open(b),Image.open(m),TEAMS[team])
def sheet(width,height,title):
    im=Image.new('RGB',(width,height),(45,48,53));d=ImageDraw.Draw(im)
    d.text((18,12),title,font=font(23),fill='white');return im,d

im,d=sheet(880,790,'Hoplite shield changes — red and blue teams')
for row,pattern in enumerate(patterns):
    for col,team in enumerate(TEAMS):
        image=render(pattern,'after',team)
        image.save(OUT/f'{pattern}_{team}.png')
        im.paste(image.crop((122,50,520,760)).resize((195,347),Image.Resampling.LANCZOS),(20+col*430,80+row*355))
        d.text((225+col*430,95+row*355),labels[row],font=font(19),fill='white')
        d.text((225+col*430,130+row*355),team.capitalize()+' team',font=font(17),fill=(195,200,207))
        note='Wider cross\nLarger, bolder Bs' if row==0 else 'White petals and border\nTeam-colored field'
        d.multiline_text((225+col*430,180+row*355),note,font=font(16),fill=(215,218,221),spacing=9)
im.save(OUT/'updated_red_blue.png')

im,d=sheet(1040,920,'Matched cameras, frame and lighting — before / after')
for row,pattern in enumerate(patterns):
    for col,(team,stage) in enumerate([('red','before'),('red','after'),('blue','before'),('blue','after')]):
        x=15+col*255;y=85+row*410
        im.paste(render(pattern,stage,team).crop((122,50,520,760)).resize((214,382),Image.Resampling.LANCZOS),(x,y))
        d.text((x,y-30),team.capitalize()+' '+stage,font=font(18),fill='white')
im.save(OUT/'before_after.png')

old=json.loads((HOPLITE/'review/shield_lineup_2026-10-04/receipt.json').read_text(encoding='utf-8'))
active=[p for p in old['patterns'] if p['id']!='plain']
for team in TEAMS:
    im,d=sheet(1040,1000,'Six eligible designs — '+team+' team (revised candidates included)')
    for i,p in enumerate(active):
        x=20+(i%3)*340;y=95+(i//3)*450
        if p['id'] in patterns: image=Image.open(OUT/f"{p['id']}_{team}.png")
        else:
            src=p['detail_sources'][team];path=REPO/src['path'];assert sha(path)==src['sha256'];image=Image.open(path)
        im.paste(image.crop((122,50,520,760)).resize((224,400),Image.Resampling.LANCZOS),(x,y))
        d.text((x,y-30),str(i+1)+'. '+p['label'],font=font(19),fill='white')
    im.save(OUT/f'eligible_{team}.png')

im,d=sheet(1800,1500,'Candidate native pixels — eight directions, red and blue teams; 1x and 2x')
for row,pattern in enumerate(patterns):
    d.text((15,50+row*720),labels[row],font=font(20),fill='white')
    for t,team in enumerate(TEAMS):
        for facing in range(8):
            b=RAW/pattern/'native'/f'p22_f{facing}.png';m=b.with_name(f'p22_f{facing}_raw_m.png')
            beauty=Image.open(b); mask=Image.open(m)
            bounds=beauty.getbbox();image=tinted(beauty,mask,TEAMS[team]).crop(bounds)
            x=15+facing*222; y=90+row*720+t*340
            d.text((x,y),team+' f'+str(facing),font=font(15),fill='white')
            im.paste(image,(x,y+24)); im.paste(image.resize((image.width*2,image.height*2),Image.Resampling.NEAREST),(x+image.width+4,y+24))
    receipt['changed_patterns'][pattern]={'scene':json.loads((HERE/pattern/'manifest.json').read_text(encoding='utf-8')),
        'render_receipts':{stage:json.loads((RAW/pattern/stage/'clip.json').read_text(encoding='utf-8')) for stage in ('before','after','native')}}
im.save(OUT/'native_all_facings.png')
receipt['proof_hashes']={p.name:sha(p) for p in OUT.glob('*.png')}
(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
print(OUT)
