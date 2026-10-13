from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;receipts=[json.loads((H/n).read_text(encoding='utf-8')) for n in ['render_receipt.json','full_render_receipt.json']];rows=[row for r in receipts for row in r['images']];assert len(rows)==5
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();out=Path(rows[0]['path']).parent;bg=(35,38,44);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
def panel(path):
 im=Image.open(path).convert('RGBA');base=Image.new('RGB',im.size,bg);base.paste(im,mask=im.getchannel('A'));return base
for row in rows:
 assert sha(row['path'])==row['sha256'];panel(row['path']).save(out/(Path(row['path']).stem+'_dark.png'))
scale=Path('C:/Users/danjo/Downloads/Mameluke_R101_Sleeve_Fit_Review/final_review/arm_oblique.png');before=json.loads((H.parent/'design_r101/render_receipt.json').read_text(encoding='utf-8'));assert sha(scale)==next(r['sha256'] for r in before['images'] if r['view']=='arm_oblique')
sheet=Image.new('RGB',(1800,942),bg);sheet.paste(panel(scale),(0,42));sheet.paste(panel(out/'arm_oblique.png'),(900,42));draw=ImageDraw.Draw(sheet);draw.text((16,9),'R101 scale: approved wrist fit',font=font,fill='#ddd');draw.text((916,9),'R102 original lamellar: same pose, hand and grip',font=font,fill='#ddd');sheet.save(out/'scale_lamellar.jpg',quality=96)
html='''<!doctype html><meta charset="utf-8"><title>Mameluke R102 lamellar review</title>
<style>body{background:#23262c;color:#ddd;font:16px Segoe UI,Arial;max-width:1600px;margin:30px auto}img{max-width:100%;height:auto}.views{display:flex;align-items:flex-start}.views img{width:33.333%}.mounted img{width:50%}p{line-height:1.5}a{color:#b9d7ff}</style>
<h1>Mameluke — original lamellar outfit</h1><p>Approved R41 ruddy/gold lamellar body and matching horse shaders on the protected R101 actor. Original repaired wrist visibility, fist, fingers, limb pose, saber/shield mounts and head retained. Existing lamellar geometry/textures/skin weights unchanged; rig bindings verified. Native appearance preview for your review.</p>
<img src="scale_lamellar.jpg"><div class="views"><img src="arm_oblique_dark.png"><img src="arm_side_dark.png"><img src="grip_detail_dark.png"></div><div class="views mounted"><img src="mounted_quarter_dark.png"><img src="mounted_back_dark.png"></div>
<p>Five actual saved-scene Cycles renders, original lights/material nodes. Dark background and labels only. Nine source/candidate and saved/reopened phases verify unchanged hand surfaces, poses and equipment. Every donor-weighted bone and object-to-rig bind is checked.</p>
<p>The old lamellar cuff exposes a small glove edge in the close view; that local cuff fit remains a review item. Original underarm opening is visible from the side. This preview preserves the approved outfit geometry rather than revising those details. Full lamellar contact/motion testing, all variants, sprites and game integration remain open.</p>'''
(out/'index.html').write_text(html,encoding='utf-8');(H/'media_receipt.json').write_text(json.dumps({'review':str(out/'index.html'),'output':str(out),'native_images':5,'files':{p.name:sha(p) for p in out.iterdir() if p.is_file()},'presentation':'Original native images; alpha compositing to dark backdrop and labels only.','author_review':'pending','installed':False},indent=2),encoding='utf-8');print('Lamellar review composed from verified native images.')
