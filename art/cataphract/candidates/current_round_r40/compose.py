"""Review all current round styles and register them alongside approved teardrops."""
import hashlib,json,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/current_round_r40'
rec=json.loads((OUT/'manifest.json').read_text());font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
names={'chi_rho':'Chi Rho','flower_border':'White flower and border','crescent_star':'Crescent and star','tetragrammatic_cross':'Four-B cross','four_discs_cross':'Cross and four discs','scalloped_star':'Scalloped star','diamond_ring':'White diamond ring'}
def load(view):
    p=R/view['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==view['sha256']
    return Image.open(p).convert('RGBA')
def grid(role,name,w,h):
    im=Image.new('RGB',(4*w,2*h),(24,26,29));d=ImageDraw.Draw(im)
    for i,v in enumerate(rec['variants']):
        x,y=(i%4)*w,(i//4)*h;tile=load(v['views'][role]);tile.thumbnail((w-12,h-35),Image.Resampling.LANCZOS)
        im.paste(tile,(x+(w-tile.width)//2,y+(h-35-tile.height)//2),tile)
        d.text((x+7,y+h-29),names[v['key'].split('/')[1]],font=font,fill='white')
    im.save(OUT/name)
grid('mounted','mounted_options.png',300,385);grid('red','designs.png',275,315)
flower=next(v for v in rec['variants'] if v['key']=='sentinel_round/flower_border')
im=Image.new('RGB',(4*300,385),(24,26,29));d=ImageDraw.Draw(im)
for i,role in enumerate(['mounted','front','side','back']):
    tile=load(flower['views'][role]);tile.thumbnail((288,350),Image.Resampling.LANCZOS)
    im.paste(tile,(i*300+(300-tile.width)//2,(350-tile.height)//2),tile);d.text((i*300+7,356),role.capitalize(),font=font,fill='white')
im.save(OUT/'fitting_angles.png')
im=Image.new('RGB',(4*300,2*210),(24,26,29));d=ImageDraw.Draw(im);checks=[]
for i,v in enumerate(rec['variants']):
    x,y=(i%4)*300,(i//4)*210
    for j,role in enumerate(['red','blue']):
        tile=load(v['views'][role]);tile.thumbnail((146,174),Image.Resampling.LANCZOS);im.paste(tile,(x+j*150+(150-tile.width)//2,y),tile)
    d.text((x+7,y+179),names[v['key'].split('/')[1]],font=font,fill='white')
    red=np.array(load(v['views']['red']),dtype=float);blue=np.array(load(v['views']['blue']),dtype=float);mask=np.array(load(v['views']['mask']))
    opaque=mask[:,:,3]>250;team=opaque&(mask[:,:,0]>250);fixed=opaque&(mask[:,:,0]<5)
    assert team.sum()>1000 and fixed.sum()>1000,v['key']
    delta=np.abs(red[:,:,:3]-blue[:,:,:3]).mean(2)
    td,fd=float(delta[team].mean()),float(delta[fixed].mean())
    assert td>10 and fd<1,(v['key'],td,fd)
    checks.append({'key':v['key'],'team_pixels':int(team.sum()),'fixed_pixels':int(fixed.sum()),'team_rgb_change':td,'fixed_rgb_change':fd})
im.save(OUT/'team_colors.png');(OUT/'pixel_checks.json').write_text(json.dumps(checks,indent=2))
teardrop=json.loads((R/'art/cataphract/shields/teardrop_review_catalog.json').read_text())
assert len(teardrop['entries'])==9
for entry in teardrop['entries']:
    if entry['key']=='almond_kite/flower_border':entry['review']='R39 white flower and border accepted 2026-10-04'
(R/'art/cataphract/shields/teardrop_review_catalog.json').write_text(json.dumps(teardrop,indent=2))
entries=[dict(e,shape='teardrop') for e in teardrop['entries']]
entries.extend({k:v[k] for k in ['key','scene','scene_sha256']}|{'shape':'sentinel_small_round','review':'R40 current-rider round appearance accepted 2026-10-04'} for v in rec['variants'])
(R/'art/cataphract/shields/current_review_catalog.json').write_text(json.dumps({'appearance_only':True,'entries':entries,'teardrop_exclusions':teardrop['excluded_by_author'],'excluded_shield_family':'Original Hoplite shield shape','combination_rules':'art/cataphract/shields/VARIANT_RULES.md','production':False,'installed':False,'review':'Nine accepted teardrop and seven accepted current-rider round appearances; static review only'},indent=2))
print('R40 mounted round shields composed and registered; 16 total shape/design options')
