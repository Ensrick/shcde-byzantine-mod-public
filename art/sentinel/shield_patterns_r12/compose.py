"""Actual saved-scene review sheets plus seven-option art registry."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'shield_patterns_r11'
KEYS=['crescent_star','tetragrammatic_cross','four_discs_cross','diamond_ring']
LABELS=['3  Crescent / white ring','4  Cross and Bs / gold ring','5  Cross and discs / gold ring','7  Diamond ring']
FONT=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',19)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sheet(inputs,labels,path,columns=2,cell=(360,410)):
    w,h=cell;out=Image.new('RGB',(w*columns,h*((len(inputs)+columns-1)//columns)),(29,32,38));draw=ImageDraw.Draw(out)
    for i,(p,label) in enumerate(zip(inputs,labels)):
        src=Image.open(p).convert('RGBA');src.thumbnail((w-10,h-50),Image.Resampling.LANCZOS)
        x=i%columns*w;y=i//columns*h
        out.paste(src,(x+(w-src.width)//2,y+40),src);draw.text((x+12,y+10),label,font=FONT,fill=(241,242,244))
    out.save(path)
(HERE/'out').mkdir(exist_ok=True)
for color in ['red','blue']:
    for view in ['close','full','side','threequarter']:
        paths=[HERE/k/'out'/f'{color}_{view}.png' for k in KEYS]
        if all(p.exists() for p in paths):sheet(paths,LABELS,HERE/'out'/f'{color}_{view}_grid.png',cell=(360,410 if view=='close' else 485))
    comparison=[];labels=[]
    for key,label in zip(KEYS[:3],LABELS[:3]):
        comparison.extend([OLD/key/'out'/f'{color}_close.png',HERE/key/'out'/f'{color}_close.png']);labels.extend([label.split('  ')[0]+' Before',label.split('  ')[0]+' Now'])
    if all(p.exists() for p in comparison):sheet(comparison,labels,HERE/'out'/f'{color}_comparison.png',cell=(360,410))
    natives=[HERE/k/'out'/f'{color}_native.png' for k in KEYS]
    if all(p.exists() for p in natives):
        panel=Image.new('RGB',(1000,330),(29,32,38));draw=ImageDraw.Draw(panel)
        for i,(path,label) in enumerate(zip(natives,['3  Crescent','4  Cross / Bs','5  Cross / discs','7  Diamonds'])):
            raw=Image.open(path).convert('RGBA');raw=raw.crop(raw.getbbox())
            enlarged=raw.resize((raw.width*2,raw.height*2),Image.Resampling.NEAREST)
            panel.paste(raw,(i*250+8,50),raw);panel.paste(enlarged,(i*250+65,50),enlarged)
            draw.text((i*250+8,10),label[:22],font=FONT,fill=(241,242,244))
        panel.save(HERE/'out'/f'{color}_native_strip.png')
old=json.loads((OLD/'manifest.json').read_text());accepted=[p['key'] for p in old['patterns']]
items=[]
for number,key in enumerate(accepted+['diamond_ring'],1):
    revised=key in KEYS;folder=HERE/key if revised else OLD/key
    m=json.loads((folder/'manifest.json').read_text())
    assert sha(folder/f"Sentinel_{key}_{'R12' if revised else 'R11'}.blend")==m['candidate_sha256']
    item={'number':number,'key':key,'candidate':str(folder.relative_to(HERE.parent)).replace('\\','/')+f"/Sentinel_{key}_{'R12' if revised else 'R11'}.blend",'candidate_sha256':m['candidate_sha256'],'status':'pending revised/additional layout review' if revised else 'approved R11 pattern','previous_version_accepted':key in accepted,'excluded':False}
    if revised:
        audit=folder/'audit.json'
        if not audit.exists():continue
        assert all(json.loads(audit.read_text())['checks'].values())
        item['audit_sha256']=sha(audit);item['render_input_sha256']=m['candidate_sha256']
        item['previews']={p.name:sha(p) for p in sorted((folder/'out').glob('*.png'))}
        assert len(item['previews'])>=8
    items.append(item)
if len(items)==7:
    registry={'date':'2026-10-02','scope':'Seven Sentinel shield options. All six R11 layouts accepted; revised 3/4/5 and added 7 awaiting review. Native art inventory only; runtime randomizer and sprites untouched.',
              'author_words':'I like them all','retained_approved_numbers':[1,2,6],'revised_numbers':[3,4,5],'added_numbers':[7],'excluded':[],
              'patterns':items,'source_sha256':json.loads((HERE/'layout.json').read_text())['source_sha256'],
              'recipe_sha256':{n:sha(HERE/n) for n in ['prepare.py','pattern_common.py','build.py','review.py','audit.py','native.py']},
              'review_coverage':'Static saved-scene geometry/UV/rig/pose/material comparisons plus red/blue Cycles close/full/side/three-quarter proof. No new animation validation.'}
    (HERE/'manifest.json').write_text(json.dumps(registry,indent=2))
