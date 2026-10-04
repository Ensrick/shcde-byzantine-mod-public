"""Publish only author-approved/pending choices, preserving rejected history."""
import hashlib, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np
R=Path(__file__).resolve().parents[4]; OUT=R/'art/cataphract/review/white_flower_r39'
rec=json.loads((OUT/'manifest.json').read_text())
old=json.loads((R/'art/cataphract/review/hoplite_teardrop_r38/manifest.json').read_text())
crescent=next(v for v in old['variants'] if v['pattern']=='crescent_star')
flower=next(v for v in old['variants'] if v['pattern']=='flower_border')
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
def load(view):
    p=R/view['path']; assert hashlib.sha256(p.read_bytes()).hexdigest()==view['sha256']
    return Image.open(p).convert('RGBA')
def sheet(name, options, w=390, h=540):
    im=Image.new('RGB',(len(options)*w,h),(24,26,29));d=ImageDraw.Draw(im)
    for i,(view,label) in enumerate(options):
        tile=load(view);tile.thumbnail((w-12,h-40),Image.Resampling.LANCZOS)
        im.paste(tile,(i*w+(w-tile.width)//2,(h-40-tile.height)//2),tile)
        d.text((i*w+8,h-33),label,font=font,fill='white')
    im.save(OUT/name)
sheet('review.png',[(rec['views']['red'],'White flower and border'),(crescent['views']['shield'],'Crescent and star')])
sheet('comparison.png',[(flower['views']['shield'],'Before: gold paint'),(rec['views']['red'],'After: white paint')])
sheet('team_colors.png',[(rec['views']['red'],'Red team'),(rec['views']['blue'],'Blue team')])
sheet('mounted_options.png',[(rec['views']['mounted'],'White flower and border'),(crescent['views']['mounted'],'Crescent and star')],370,450)
red=np.array(load(rec['views']['red']),dtype=float);blue=np.array(load(rec['views']['blue']),dtype=float)
mask=np.array(load(rec['views']['team_mask']));opaque=mask[:,:,3]>250
team=opaque&(mask[:,:,0]>250);fixed=opaque&(mask[:,:,0]<5)
assert team.sum()>1000 and fixed.sum()>1000
delta=np.abs(red[:,:,:3]-blue[:,:,:3]).mean(2)
team_delta=float(delta[team].mean());fixed_delta=float(delta[fixed].mean())
assert team_delta>10 and fixed_delta<.1
(OUT/'team_pixel_checks.json').write_text(json.dumps({'opaque_team_pixels':int(team.sum()),'opaque_fixed_pixels':int(fixed.sum()),'mean_rgb_change_team':team_delta,'mean_rgb_change_fixed_including_rim':fixed_delta,'scope':'This static camera only; future complete actions and atlas output separate'},indent=2))
r37=json.loads((R/'art/cataphract/review/teardrop_designs_r37/manifest.json').read_text())
entries=[{'key':v['key'],'scene':v['candidate'],'scene_sha256':v['candidate_sha256'],'review':'R37 seven-design previews accepted'} for v in r37['variants']]
entries.extend([
    {'key':'almond_kite/crescent_star','scene':crescent['candidate'],'scene_sha256':crescent['candidate_sha256'],'review':'R38 crescent/star accepted 2026-10-04'},
    {'key':'almond_kite/flower_border','scene':rec['candidate'],'scene_sha256':rec['candidate_sha256'],'review':'R39 white flower and border pending author review'}
])
assert len(entries)==9 and len({v['key'] for v in entries})==9
(R/'art/cataphract/shields/teardrop_review_catalog.json').write_text(json.dumps({
    'shape':'R31 approved pointed teardrop with localized shoulder fillet','team_depth_linear':.56,'entries':entries,
    'excluded_by_author':['almond_kite/plain','almond_kite/scalloped_star'],
    'superseded_paint':'R38 gold flower; use R39 white flower instead',
    'production':False,'installed':False
},indent=2))
print('R39 review assembled; nine eligible options, rejected star/blank excluded')
