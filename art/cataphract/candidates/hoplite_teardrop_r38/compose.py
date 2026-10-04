import json,hashlib,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/hoplite_teardrop_r38';rec=json.loads((OUT/'manifest.json').read_text())
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22);names={'plain':'Plain team field','flower_border':'Flower and border','crescent_star':'Crescent and star','scalloped_star':'Scalloped eight-point star'}
def sheet(role,name,cell):
 w,h=cell;im=Image.new('RGB',(4*w,h),(24,26,29));d=ImageDraw.Draw(im)
 for i,v in enumerate(rec['variants']):
  view=v['views'][role];p=R/view['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==view['sha256'];tile=Image.open(p).convert('RGBA');tile.thumbnail((w-12,h-40),Image.Resampling.LANCZOS);x=i*w
  im.paste(tile,(x+(w-tile.width)//2,(h-40-tile.height)//2),tile);d.text((x+8,h-33),names[v['pattern']],font=font,fill='white')
 im.save(OUT/name)
sheet('shield','new_designs.png',(390,540));sheet('mounted','new_designs_mounted.png',(370,450))
metrics=[]
for v in rec['variants']:
 if v['pattern']=='plain':continue
 red=np.array(Image.open(R/v['views']['shield']['path']).convert('RGBA'),dtype=float)
 blue=np.array(Image.open(OUT/(v['pattern']+'_blue.png')).convert('RGBA'),dtype=float)
 mask=np.array(Image.open(R/v['views']['mask']['path']).convert('RGBA'))
 opaque=(mask[:,:,3]>250);team=opaque&(mask[:,:,0]>250);fixed=opaque&(mask[:,:,0]<5)
 assert team.sum()>1000 and fixed.sum()>1000
 delta=np.abs(red[:,:,:3]-blue[:,:,:3]).mean(2)
 metrics.append({'pattern':v['pattern'],'opaque_team_pixels':int(team.sum()),'opaque_fixed_pixels':int(fixed.sum()),'mean_rgb_change_team':float(delta[team].mean()),'mean_rgb_change_fixed_including_rim':float(delta[fixed].mean())})
(OUT/'team_pixel_checks.json').write_text(json.dumps(metrics,indent=2))
old=json.loads((R/'art/cataphract/review/teardrop_designs_r37/manifest.json').read_text())
entries=[{'key':v['key'],'scene':v['candidate'],'scene_sha256':v['candidate_sha256'],'review':'R37 seven-design previews accepted'} for v in old['variants']]
entries.extend({'key':'almond_kite/'+v['pattern'],'scene':v['candidate'],'scene_sha256':v['candidate_sha256'],'review':'R38 additional Hoplite motifs pending author review'} for v in rec['variants'])
catalog=R/'art/cataphract/shields/teardrop_review_catalog.json'
# A historical rerender must not reinstate variants subsequently rejected by the author.
if catalog.exists() and json.loads(catalog.read_text()).get('excluded_by_author'):
 catalog=OUT/'historical_review_catalog.json'
catalog.write_text(json.dumps({'shape':'R31 approved pointed teardrop with localized shoulder fillet','team_depth_linear':.56,'entries':entries,'production':False,'installed':False},indent=2))
print('R38 new-design sheets assembled')
