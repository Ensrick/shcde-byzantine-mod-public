"""Native final review presentation, dark backdrop and labels only."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent
R=json.loads((H/'render_lining_v3_receipt.json').read_text(encoding='utf-8'));assert len(R['images'])==5
S=json.loads((H/'lining_v3_scene_receipt.json').read_text(encoding='utf-8'))
P=json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text(encoding='utf-8'))
out=Path(R['images'][0]['path']).parent;bg=(35,38,44)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
def panel(path):
 im=Image.open(path).convert('RGBA');base=Image.new('RGB',im.size,bg);base.paste(im,mask=im.getchannel('A'));return base
for row in R['images']:
 assert sha(row['path'])==row['sha256']
 if row['frame']==1:panel(row['path']).save(out/(Path(row['path']).stem+'_dark.png'))
old=next(r for r in P['images'] if r['name']=='grip_detail');assert sha(old['path'])==old['sha256']
new=next(r for r in R['images'] if r['view']=='grip_detail' and r['frame']==1)
im=Image.new('RGB',(1800,942),bg);draw=ImageDraw.Draw(im);im.paste(panel(old['path']),(0,42));im.paste(panel(new['path']),(900,42));draw.text((16,9),'R99: clipping cuff',font=font,fill=(230,232,235));draw.text((916,9),'R100: trimmed cuff and restored lining',font=font,fill=(230,232,235));im.save(out/'grip_before_after.jpg',quality=96)
phase=[r for r in R['images'] if r['view']=='grip_detail'];im=Image.new('RGB',(3*600,642),bg);draw=ImageDraw.Draw(im)
for i,row in enumerate(phase):
 thumb=panel(row['path']);thumb.thumbnail((600,600),Image.Resampling.LANCZOS);im.paste(thumb,(i*600,42));draw.text((i*600+16,9),'Frame '+str(row['frame']),font=font,fill=(230,232,235))
im.save(out/'grip_phases.jpg',quality=96)
html='''<!doctype html><meta charset="utf-8"><title>Mameluke R100 wrist cuff review</title>
<style>body{background:#23262c;color:#ddd;font:16px Segoe UI,Arial;margin:30px auto;max-width:1500px}img{max-width:100%;height:auto}p{line-height:1.5}.views{display:flex}.views img{width:33.333%}details{margin:24px 0}</style>
<h1>Mameluke — scale cuff wrist clearance</h1>
<p>Both armor cuffs shortened locally. The original hidden CC0 wrist/short forearm surface restored as a separate glove lining to close the exposed mask seam. Original hand/fingers, limb pose, saber and material graphs retained.</p>
<img src="grip_before_after.jpg"><p>Same camera and lighting. Before20 Cycles samples; after8 with denoising. Backdrop and labels are presentation only.</p>
<div class="views"><img src="arm_side_dark.png"><img src="arm_oblique_dark.png"><img src="grip_detail_dark.png"></div>
<details><summary>Wrist through the current idle</summary><img src="grip_phases.jpg"><p>Beginning, middle and end of the unchanged3.6-second attentive idle. Trimmed armor checked and reopened at289 half phases; restored lining checked against the exact original forearm at37 phases and after saved reopen. This is static inspection, not new full-loop playback.</p></details>
<p>Original R99 had29 armor/hand triangle crossings. Cleared cuff geometry retains zero intersections with the original glove. First trim exposed missing wrist lining and was self-rejected; retained as evidence. This final candidate awaits your review. Other scale actions/variants, sprite export and game integration remain separate.</p>'''
(out/'index.html').write_text(html,encoding='utf-8')
(H/'media_lining_v3_receipt.json').write_text(json.dumps({'output':str(out),'review':str(out/'index.html'),'native_images_verified':5,'scene_sha256':S['scene_sha256'],'files':{p.name:sha(p) for p in out.iterdir() if p.suffix in ['.jpg','.html'] or p.name.endswith('_dark.png')},'presentation':'Background and labels only; no model pixel retouching or manual sprite masks','author_review':'pending','installed':False},indent=2),encoding='utf-8')
print('Final wrist review composed from verified native images.')
