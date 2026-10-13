"""Backdrop and labelled comparison only; native model pixels are not retouched."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));R=json.loads((H/'render_receipt.json').read_text(encoding='utf-8'))
assert len(R['images'])==7 and len(S['saved_reopened_checks'])==289 and all(r['crossing_pairs']==0 for r in S['saved_reopened_checks'])
out=Path(R['images'][0]['path']).parent;bg=(35,38,44);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
def panel(path):
 im=Image.open(path).convert('RGBA');base=Image.new('RGB',im.size,bg);base.paste(im,mask=im.getchannel('A'));return base
for row in R['images']:
 assert sha(row['path'])==row['sha256'];panel(row['path']).save(out/(Path(row['path']).stem+'_dark.png'))
old=json.loads((H.parent/'design_r100/render_receipt.json').read_text(encoding='utf-8'));before=next(r for r in old['images'] if r['view']=='grip_detail' and r['frame']==1);assert sha(before['path'])==before['sha256']
after=next(r for r in R['images'] if r['view']=='grip_detail' and r['frame']==1)
sheet=Image.new('RGB',(1800,942),bg);draw=ImageDraw.Draw(sheet);sheet.paste(panel(before['path']),(0,42));sheet.paste(panel(after['path']),(900,42));draw.text((18,9),'Rejected R100: open wrist',font=font,fill='#ddd');draw.text((918,9),'R101: original wrist restored, cuff fitted',font=font,fill='#ddd');sheet.save(out/'grip_before_after.jpg',quality=96)
phases=[r for r in R['images'] if r['view']=='grip_detail'];sheet=Image.new('RGB',(2400,522),bg);draw=ImageDraw.Draw(sheet)
for i,row in enumerate(phases):
 im=panel(row['path']);im.thumbnail((480,480),Image.Resampling.LANCZOS);sheet.paste(im,(i*480,42));draw.text((i*480+12,9),'Frame '+str(row['frame']),font=font,fill='#ddd')
sheet.save(out/'grip_phases.jpg',quality=96)
html='''<!doctype html><meta charset="utf-8"><title>Mameluke R101 fitted wrist</title>
<style>body{background:#23262c;color:#ddd;font:16px Segoe UI,Arial;margin:30px auto;max-width:1500px}img{max-width:100%;height:auto}p{line-height:1.5}a{color:#a9cfff}.views{display:flex;align-items:flex-start}.views img{width:33.333%}details{margin:24px 0}</style>
<h1>Mameluke — fitted scale sleeve and original wrist</h1>
<p>R100's gaping wrist is rejected. This version restores the original local wrist faces hidden by the hand mask and fits both existing cuff layers around that complete wrist. No extra tube or glove; original fist coordinates, fingers, pose, skin weights and sword mount retained. Pending your review.</p>
<img src="grip_before_after.jpg"><p>Same camera and production lighting; both native renders use 8 Cycles samples. Dark background and labels are presentation only.</p>
<div class="views"><img src="arm_side_dark.png"><img src="arm_oblique_dark.png"><img src="grip_detail_dark.png"></div>
<details open><summary>Five actual views through the unchanged 3.6-second idle</summary><img src="grip_phases.jpg"></details>
<p>Actual source/candidate and saved/reopened checks each cover 289 half-frame phases. Both local cuff layers clear the checked hand surface throughout. Every newly visible hand vertex follows the original native surface; the original skeleton and equipment matrices remain unchanged. 134 inner-cuff and 190 outer-cuff vertices fitted; 80 visibility-group entries restored. Armor topology/UVs/deform weights, 122 other meshes, 28 actions, 469 material graphs and 97 packed images preserved.</p>
<p>This geometry review covers the attentive saber idle. Other actions, variant gallery, sprite export and game installation remain separate and open.</p>'''
(out/'index.html').write_text(html,encoding='utf-8')
(H/'media_receipt.json').write_text(json.dumps({'output':str(out),'review':str(out/'index.html'),'native_images':7,'presentation':'Dark backdrop and labels only; original render pixels unretouched.','files':{p.name:sha(p) for p in out.iterdir() if p.is_file()},'author_review':'pending','installed':False},indent=2),encoding='utf-8');print('Verified native review gallery composed.')
