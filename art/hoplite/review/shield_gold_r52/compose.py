"""Compare unchanged Sentinel sources with the isolated Hoplite gold candidate."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).absolute().parent
ROOT=HERE.parents[3]
OUT=Path('C:/CodexArtReviews/hoplite_shield_gold_r52')
HOP=ROOT/'art/hoplite'
SEN=Path('D:/CodexArtReviews/sentinel_team_depth_r65')
PALETTE=json.loads((ROOT/'art/sentinel/review/team_depth_r65/native_palette.json').read_bytes())
TEAMS={'yellow':4,'blue':2,'red':1}
RGB={x['index']:np.array(x['rgb']) for x in PALETTE['colours']}
PATTERNS=['chi_rho','flower_border','crescent_star','tetragrammatic_cross','four_discs_cross','scalloped_star']
LABELS=['Chi-Rho','Flower + border','Crescent + star','Cross + four Bs','Cross + four discs','Compass / star']
CHANGED=['chi_rho','tetragrammatic_cross','four_discs_cross','scalloped_star']
BG=(37,40,46)
records={'schema':'hoplite_gold_r52_visual/1','status':'author review pending; not installed',
    'gold_reference_srgb':'#f1be6a','sentinel_changes':False,'teams':list(TEAMS),'source_hashes':{},'coverage':
    'Six common source shield designs on each of yellow/blue/red; unchanged Sentinel R65 Cycles reference. Four modified Hoplite sources, matched close camera and native facings 3/5, phase22. White designs reused unchanged. Not live game screenshots.'}
verification=json.loads((ROOT/'art/sentinel/review/team_depth_r65/verification.json').read_bytes())
checks={(x['key'],x['team']):x['sha256'] for x in verification['checks']}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def font(n):return ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',n)
def label(d,xy,s,n=18):d.text(xy,s,font=font(n),fill=(238,240,243))
def tinted(path,mask,team):
    records['source_hashes'][str(path)]=sha(path)
    records['source_hashes'][str(mask)]=sha(mask)
    a=np.array(Image.open(path).convert('RGBA'))
    m=np.array(Image.open(mask).convert('RGBA'))[:,:,0:1]/255
    a[:,:,:3]=np.rint(a[:,:,:3]*(1-m+m*RGB[TEAMS[team]])).astype(np.uint8)
    im=Image.fromarray(a)
    bg=Image.new('RGBA',im.size,BG+(255,));bg.alpha_composite(im)
    return bg.convert('RGB')
def hop(pattern,team,stage='after',native=False,facing=3):
    if stage=='after' and pattern in CHANGED:
        folder=OUT/f'raw/{pattern}'/('native' if native else 'close')
    else:
        root='shield_gold_r6' if pattern in CHANGED else 'shield_smooth_r5'
        folder=HOP/f'actions/_work/{root}/{pattern}'/('native' if native else 'after')
    p=folder/f'p22_f{facing}.png'
    return tinted(p,p.with_name(f'p22_f{facing}_raw_m.png'),team)

for team,index in TEAMS.items():
    sheet=Image.new('RGB',(1260,665),BG);d=ImageDraw.Draw(sheet)
    label(d,(12,8),f'{team.upper()} TEAM | Sentinel reference and Hoplite gold candidate',24)
    label(d,(12,43),'SOURCE PREVIEWS | warm gold matched; flower and crescent/star remain white',17)
    label(d,(12,75),'Sentinel',19)
    label(d,(12,316),'Hoplite — revised gold',19)
    for i,(pattern,name) in enumerate(zip(PATTERNS,LABELS)):
        x=i*210
        label(d,(x+8,104),f'{i+1}. {name}',16)
        p=SEN/f'teams/{i+1}_close_{index}.png'
        assert sha(p)==checks[(f'{i+1}_close',index)]
        records['source_hashes'][str(p)]=sha(p)
        with Image.open(p) as im:
            im=im.convert('RGBA');im.thumbnail((194,194),Image.Resampling.LANCZOS)
            sheet.paste(im,(x+8,127),im)
        im=hop(pattern,team).crop((122,50,520,760)).resize((157,280),Image.Resampling.LANCZOS)
        sheet.paste(im,(x+27,361))
        label(d,(x+8,340),f'{i+1}. {name}',16)
    sheet.save(OUT/f'sentinel_hoplite_{team}.png')

# Identical Hoplite source frame/camera/light: installed cream recipe vs warm gold.
comparison=Image.new('RGB',(1120,1025),BG);d=ImageDraw.Draw(comparison)
label(d,(12,10),'Hoplite | previous cream / Sentinel-matched gold | yellow, blue, red',23)
records['matched_comparison']={}
for row,team in enumerate(TEAMS):
    for col,p in enumerate(CHANGED):
        x=col*280;y=60+row*320
        label(d,(x+5,y),LABELS[PATTERNS.index(p)]+' / '+team,16)
        before=hop(p,team,stage='before').crop((122,50,520,760))
        after=hop(p,team).crop((122,50,520,760))
        a=np.asarray(after,dtype=int);b=np.asarray(before,dtype=int)
        changed=np.max(np.abs(a-b),axis=2)>4
        assert changed.sum()>1000
        records['matched_comparison'][p+'/'+team]={'pixels_changed_above_4':int(changed.sum()),
            'blue_minus_red_mean_shift':float(((a[:,:,2]-a[:,:,0])-(b[:,:,2]-b[:,:,0]))[changed].mean())}
        for j,im in enumerate((before,after)):
            comparison.paste(im.resize((135,241),Image.Resampling.LANCZOS),(x+j*140,y+45))
            label(d,(x+j*140+5,y+25),'Previous' if j==0 else 'Gold',15)
comparison.save(OUT/'hoplite_before_after_gold.png')

proof=Image.new('RGB',(2000,1040),BG);d=ImageDraw.Draw(proof)
label(d,(12,8),'Hoplite gold candidate | native pixels 1x/4x | facings 3 and 5',23)
for row,team in enumerate(TEAMS):
    for col,p in enumerate(CHANGED):
        x=col*500;y=60+row*325
        label(d,(x+5,y),LABELS[PATTERNS.index(p)]+' / '+team,16)
        for j,facing in enumerate((3,5)):
            im=hop(p,team,native=True,facing=facing)
            # Crop occupied native pixels, retaining the full shield and nearby kit.
            source=OUT/f'raw/{p}/native/p22_f{facing}.png'
            bounds=Image.open(source).convert('RGBA').getbbox()
            im=im.crop(bounds)
            # Keep the lower 60 pixels to focus on shield/arm rather than spear tip.
            im=im.crop((0,max(0,im.height-60),im.width,im.height))
            tile=im.resize((im.width*4,im.height*4),Image.Resampling.NEAREST)
            proof.paste(tile,(x+j*250,y+46))
            proof.paste(im,(x+j*250+5,y+290))
            label(d,(x+j*250+5,y+25),f'Facing {facing}',14)
proof.save(OUT/'native_gold_teams.png')
records['media']={p.name:sha(p) for p in OUT.glob('*.png')}
(HERE/'visual_checks.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
print('Source color comparisons complete:',OUT)
