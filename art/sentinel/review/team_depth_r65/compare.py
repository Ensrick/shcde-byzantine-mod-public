"""Vanilla reference and exact matched R64/R65 mask/material comparisons."""
import hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
DEST=Path('D:/CodexArtReviews/sentinel_team_depth_r65')
OLD=Path('D:/CodexArtReviews/sentinel_team_palette_r64')
VANILLA=ROOT.parent/'ranger-sprite-prototype/output/vanilla-style-reference'
PALETTE=json.loads((HERE/'native_palette.json').read_text())
RGB={c['index']:c['rgb'] for c in PALETTE['colours']}
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
title=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rgba(p):return np.asarray(Image.open(p).convert('RGBA'))
def metrics(a,m):
    sel=(a[:,:,3]>=250)&(m[:,:,0]>=192)&(a[:,:,:3].max(2)>2)
    v=a[:,:,:3][sel].astype(float)@np.array([.2126,.7152,.0722])
    return {'pixels':int(sel.sum()),'encoded_luma_mean':round(float(v.mean()),3),'encoded_luma_p90':round(float(np.percentile(v,90)),3)}
vanilla=[]
for i in range(8):
    p=VANILLA/f'body_archer-{i}.png';m=VANILLA/f'body_archer-{i}_m.png'
    vanilla.append({'facing':i,'source_sha256':sha(p),'mask_sha256':sha(m),**metrics(rgba(p),rgba(m))})
rows=[]
for p in sorted((DEST/'raw').glob('*_neutral.png')):
    a,b=rgba(OLD/'raw'/p.name),rgba(p)
    name=p.name.replace('_neutral','_mask')
    m0,m=rgba(OLD/'raw'/name),rgba(DEST/'raw'/name)
    assert np.array_equal(a[:,:,3],b[:,:,3]),(p.name,'silhouette changed')
    mask_delta=np.abs(m0.astype(int)-m.astype(int))
    # One AA sample in R15 differs by one byte; exclude silhouette/eligibility
    # changes rather than claiming bit identity for that quantized interior.
    assert mask_delta[:,:,3].max()==0
    assert mask_delta.max()<=1 and np.any(mask_delta,2).sum()<=1,(p.name,'tint mask changed')
    before,after=metrics(a,m),metrics(b,m)
    assert after['encoded_luma_mean']<before['encoded_luma_mean']
    zero=(m[:,:,0]==0)&(a[:,:,3]>=250)
    delta=np.abs(a[:,:,:3].astype(int)-b[:,:,:3].astype(int))
    rows.append({'image':p.name,'alpha_exact':True,'mask_rgba_exact':bool(np.array_equal(m0,m)),'mask_max_byte_delta':int(mask_delta.max()),'mask_changed_pixels':int(np.any(mask_delta,2).sum()),'before':before,'after':after,'untinted_max_rgb_delta_from_indirect_light':int(delta[zero].max()),'untinted_mean_rgb_delta':round(float(delta[zero].mean()),4)})
assert len(rows)==15
canvas=Image.new('RGB',(960,640),(37,40,46));draw=ImageDraw.Draw(canvas)
draw.text((14,12),'Team fields: previous / deeper',font=title,fill='white')
for col,index in enumerate([1,4,6,7]):
    draw.text((col*240+12,48),['Red','Yellow','Black','Cyan'][col],font=title,fill='white')
    for row,(folder,label) in enumerate([(OLD,'Previous'),(DEST,'Deeper')]):
        src=Image.open(folder/'teams'/f'2_close_{index}.png').convert('RGBA');src.thumbnail((226,226))
        canvas.paste(src,(col*240+7,108+row*267),src)
        draw.text((col*240+12,80+row*267),label,font=font,fill='white')
canvas.save(DEST/'team_depth_before_after.jpg')
names=['Red','Blue','Orange','Yellow','Purple','Black','Cyan','Green']
canvas=Image.new('RGB',(960,690),(37,40,46));draw=ImageDraw.Draw(canvas)
draw.text((12,12),'Vanilla Archer / Sentinel - all eight team colors',font=title,fill='white')
draw.text((12,43),'Height-normalized sprite-size comparison (2x); native palette on both.',font=font,fill='white')
native=rgba(VANILLA/'body_archer-3.png');mask=rgba(VANILLA/'body_archer-3_m.png')[:,:,:1]/255
for i,name in enumerate(names,1):
    x=((i-1)%4)*240;y=83+((i-1)//4)*300
    draw.text((x+12,y),name,font=title,fill='white')
    n=native.copy();n[:,:,:3]=np.rint(native[:,:,:3]*(1-mask+mask*np.array(RGB[i]))).astype('uint8')
    for col,src in enumerate([Image.fromarray(n),Image.open(DEST/'teams'/f'1_front_{i}.png').convert('RGBA')]):
        src=src.crop(src.getbbox());src=src.resize((round(src.width*200/src.height),200),Image.Resampling.NEAREST)
        canvas.paste(src,(x+col*120+(120-src.width)//2,y+56),src)
        draw.text((x+col*120+10,y+32),['Vanilla','Sentinel'][col],font=font,fill='white')
canvas.save(DEST/'vanilla_sentinel_eight_teams.jpg')
report={'vanilla_reference':'../ranger-sprite-prototype/output/vanilla-style-reference/body_archer-0..7.png and matching _m.png; extracted resources.assets, provenance TEAM_COLOR_AUDIT.md and VANILLA_STYLE_FINDINGS.md',
        'vanilla':vanilla,'vanilla_mean_team_luma':round(float(np.mean([v['encoded_luma_mean'] for v in vanilla])),3),
        'pairs':rows,'media':{p.name:sha(p) for p in DEST.glob('*.jpg')},
        'limitations':'Encoded RGB luma proxy, fixed current idle and lighting. Native geometry and texture colors differ; comparison calibrates depth, not exact artistic equivalence. No game/export/install acceptance.'}
(HERE/'comparison_checks.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'matched_pairs':len(rows),'mask_max_delta':max(r['mask_max_byte_delta'] for r in rows),'vanilla_team_mean_luma':report['vanilla_mean_team_luma'],'front':next(r for r in rows if r['image']=='1_front_neutral.png'),'flower_close':next(r for r in rows if r['image']=='2_close_neutral.png')},indent=2))
