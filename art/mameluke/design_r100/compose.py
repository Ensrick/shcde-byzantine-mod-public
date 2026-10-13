"""Review layout/background only; native model pixels remain unretouched."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent
R=json.loads((H/'render_receipt.json').read_text(encoding='utf-8'))
S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))
P=json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text(encoding='utf-8'))
assert len(R['images'])==7 and len(S['saved_reopened_checks'])==289
assert all(r['crossing_pairs']==0 for r in S['saved_reopened_checks'])
out=Path(R['images'][0]['path']).parent;bg=(35,38,44)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
def panel(path):
 im=Image.open(path).convert('RGBA');base=Image.new('RGB',im.size,bg);base.paste(im,mask=im.getchannel('A'));return base
for r in R['images']:
 assert sha(r['path'])==r['sha256']
 if r['frame']==1:
  name=Path(r['path']).stem+'_dark.png';panel(r['path']).save(out/name)
before=next(r for r in P['images'] if r['name']=='grip_detail')
assert sha(before['path'])==before['sha256']
after=next(r for r in R['images'] if r['view']=='grip_detail' and r['frame']==1)
sheet=Image.new('RGB',(1800,942),bg);draw=ImageDraw.Draw(sheet)
sheet.paste(panel(before['path']),(0,42));sheet.paste(panel(after['path']),(900,42))
draw.text((18,9),'Before: R99 cuff',font=font,fill=(230,232,235));draw.text((918,9),'After: R100 cuff trim',font=font,fill=(230,232,235));sheet.save(out/'grip_before_after.jpg',quality=96)
phases=[r for r in R['images'] if r['view']=='grip_detail']
sheet=Image.new('RGB',(5*480,522),bg);draw=ImageDraw.Draw(sheet)
for i,row in enumerate(phases):
 im=panel(row['path']);im.thumbnail((480,480),Image.Resampling.LANCZOS);sheet.paste(im,(i*480,42));draw.text((i*480+12,9),'Frame '+str(row['frame']),font=font,fill=(230,232,235))
sheet.save(out/'grip_phases.jpg',quality=96)
html='''<!doctype html><meta charset="utf-8"><title>Mameluke R100 cuff clearance</title>
<style>body{background:#23262c;color:#ddd;font:16px Segoe UI,Arial;margin:30px auto;max-width:1500px}img{max-width:100%;height:auto}p{line-height:1.5}a{color:#a9cfff}.views{display:flex}.views img{width:33.333%}details{margin:24px 0}</style>
<h1>Mameluke — right scale cuff trim</h1>
<p>Both armor layers shortened at the wrist; original hand, fingers, limb pose, saber mount, textures and materials retained. Baseline29 cuff/hand triangle crossings; candidate and saved reopen zero crossings at289 half-frame phases each. This is the unchanged attentive saber idle with local armor geometry corrected. Pending your review; other actions and game integration remain separate.</p>
<img src="grip_before_after.jpg"><p>Exact preceding camera and lighting. Before20 Cycles samples; after8 with denoising. Background and labels are presentation only.</p>
<div class="views"><img src="arm_side_dark.png"><img src="arm_oblique_dark.png"><img src="grip_detail_dark.png"></div>
<details><summary>Cuff through the idle cycle</summary><img src="grip_phases.jpg"><p>Five actual native key views covering the3.6-second cycle. Geometry contact and unchanged-pose checks cover every half-frame; this is static inspection, not a new full-loop playback claim.</p></details>
<p>Source R99 retained. Armor topology, UVs, skin weights and all other mesh coordinates are preserved. Only131 scale-suit cuff and159 additional-gauntlet cuff vertices moved.123 other original meshes,28 actions, original rig structures/constraints,469 material graphs and97 packed images retained.</p>'''
(out/'index.html').write_text(html,encoding='utf-8')
(H/'media_receipt.json').write_text(json.dumps({'output':str(out),'review':str(out/'index.html'),'source_images_verified':True,'native_images':7,'presentation':'Dark backdrop and labels only; no retouching/model recoloring/manual sprite masks','files':{p.name:sha(p) for p in out.iterdir() if p.suffix in ['.jpg','.html'] or p.name.endswith('_dark.png')},'author_review':'pending','installed':False},indent=2),encoding='utf-8')
print('Cuff review gallery composed from verified native pixels.')
