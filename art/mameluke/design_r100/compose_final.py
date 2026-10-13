from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent
R=json.loads((H/'render_final_receipt.json').read_text(encoding='utf-8'));assert len(R['images'])==3
S=json.loads((H/'lining_v7_scene_receipt.json').read_text(encoding='utf-8'))
old=json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text(encoding='utf-8'))
out=Path(R['images'][0]['path']).parent;bg=(35,38,44)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
def panel(path):
 im=Image.open(path).convert('RGBA');base=Image.new('RGB',im.size,bg);base.paste(im,mask=im.getchannel('A'));return base
for row in R['images']:
 assert sha(row['path'])==row['sha256'];panel(row['path']).save(out/(row['view']+'_dark.png'))
before=next(r for r in old['images'] if r['name']=='grip_detail');assert sha(before['path'])==before['sha256']
after=next(r for r in R['images'] if r['view']=='grip_detail')
im=Image.new('RGB',(1800,942),bg);draw=ImageDraw.Draw(im);im.paste(panel(before['path']),(0,42));im.paste(panel(after['path']),(900,42));draw.text((16,9),'Before: clipping scale cuff',font=font,fill=(230,232,235));draw.text((916,9),'After: cuff clearance and fitted lining',font=font,fill=(230,232,235));im.save(out/'grip_before_after.jpg',quality=96)
html='''<!doctype html><meta charset="utf-8"><title>Mameluke wrist cuff review</title>
<style>body{background:#23262c;color:#ddd;font:16px Segoe UI,Arial;margin:30px auto;max-width:1500px}img{max-width:100%;height:auto}p{line-height:1.5}.views{display:flex}.views img{width:33.333%}</style>
<h1>Mameluke — right scale cuff clearance</h1>
<p>Both hard armor cuffs shortened locally; small glove lining fitted to the actual visible wrist section. Original hand/finger vertices, pose, saber mount and material graphs retained. No hidden palm geometry restored in this candidate.</p>
<img src="grip_before_after.jpg"><p>Same preceding cameras and production lighting. Before20 Cycles samples; after8 with denoising. Backdrop/labels are presentation only.</p>
<div class="views"><img src="arm_side_dark.png"><img src="arm_oblique_dark.png"><img src="grip_detail_dark.png"></div>
<p>Baseline29 armor/hand triangle crossings; cleared cuffs zero at289 half phases and saved reopen. Lining socket checked at37 phases and saved reopen. Three current static native views inspected; not a new full-loop playback. Pending author review. Other scale actions/appearances and sprite/game integration remain separate.</p>'''
(out/'index.html').write_text(html,encoding='utf-8')
(H/'media_final_receipt.json').write_text(json.dumps({'output':str(out),'review':str(out/'index.html'),'scene_sha256':S['scene_sha256'],'native_images_verified':3,'files':{p.name:sha(p) for p in out.iterdir() if p.name.endswith('_dark.png') or p.suffix in ['.jpg','.html']},'presentation':'Dark backdrop and labels only; no model retouching/manual sprite mask','author_review':'pending','installed':False},indent=2),encoding='utf-8')
print('Final wrist gallery composed from verified native images.')
