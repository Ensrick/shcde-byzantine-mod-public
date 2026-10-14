"""Native-only presentation, complete GIF decoding and matched idle comparison."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont,ImageSequence
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r105');out=O/'review';out.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
bg=(35,38,44);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
def panel(p,close=False):
 im=Image.open(p).convert('RGBA');box=im.getchannel('A').getbbox();assert box
 if not close:assert min(box[0],box[1],im.width-box[2],im.height-box[3])>=4,(p,box,'framing cut')
 base=Image.new('RGB',im.size,bg);base.paste(im,mask=im.getchannel('A'));return base
proof=json.loads((H/'proofs_render_receipt.json').read_text(encoding='utf-8'))
for row in proof['images']:
 assert sha(row['path'])==row['sha256'];panel(row['path'],row['view']=='wrist').save(out/(row['view']+'_'+str(row['frame']).zfill(3)+'.jpg'),quality=95)
loops=json.loads((H/'loops_render_receipt.json').read_text(encoding='utf-8'));views=['game','quarter','side'];banks={}
for view in views:
 rows=[r for r in loops['images'] if r['view']==view];assert [r['frame'] for r in rows]==list(range(1,145,2));frames=[]
 for row in rows:
  assert sha(row['path'])==row['sha256'];im=panel(row['path']);base=Image.new('RGB',(416,448),bg);base.paste(im,(0,32));ImageDraw.Draw(base).text((10,7),view.title()+' — attentive saber idle',font=font,fill='#ddd');frames.append(base)
 banks[view]=frames;p=out/(view+'.gif');frames[0].save(p,save_all=True,append_images=frames[1:],duration=50,loop=0,disposal=2,optimize=False)
 with Image.open(p) as gif:
  decoded=[f.convert('RGB').copy() for f in ImageSequence.Iterator(gif)]
  assert len(decoded)==72 and sum(f.info.get('duration',50) for f in ImageSequence.Iterator(gif))==3600
 for page in range(2):
  sheet=Image.new('RGB',(6*208,6*238),bg);draw=ImageDraw.Draw(sheet)
  for cell,im in enumerate(decoded[page*36:(page+1)*36]):
   x=(cell%6)*208;y=(cell//6)*238;sheet.paste(im.resize((208,224),Image.Resampling.LANCZOS),(x,y));draw.text((x+5,y+221),f'{(page*36+cell)*.05:.2f}s',font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',12),fill='#ddd')
  sheet.save(out/(view+'_decoded_'+str(page+1)+'.jpg'),quality=95)
combined=[]
for i in range(72):
 im=Image.new('RGB',(3*320,344),bg)
 for j,v in enumerate(views):im.paste(banks[v][i].resize((320,344),Image.Resampling.LANCZOS),(j*320,0))
 combined.append(im)
combined[0].save(out/'attentive_saber_three_views.gif',save_all=True,append_images=combined[1:],duration=50,loop=0,disposal=2,optimize=False)
# Use actual original matched-camera native images, not GIF frames as input.
relaxed=json.loads((H.parent/'design_r104/loops_render_receipt.json').read_text(encoding='utf-8'));old=[r for r in relaxed['images'] if r['view']=='quarter'];new=[r for r in loops['images'] if r['view']=='quarter'];assert len(old)==len(new)==72;comparison=[]
for before,after in zip(old,new):
 assert before['frame']==after['frame'] and before['camera']==after['camera'];assert sha(before['path'])==before['sha256'];im=Image.new('RGB',(832,448),bg);im.paste(panel(before['path']),(0,32));im.paste(panel(after['path']),(416,32));draw=ImageDraw.Draw(im);draw.text((10,7),'Approved relaxed',font=font,fill='#ddd');draw.text((426,7),'Attentive candidate',font=font,fill='#ddd');comparison.append(im)
comparison[0].save(out/'relaxed_vs_attentive.gif',save_all=True,append_images=comparison[1:],duration=50,loop=0,disposal=2,optimize=False)
html='''<!doctype html><meta charset="utf-8"><title>Mameluke — attentive saber idle</title><style>body{background:#23262c;color:#ddd;font:16px Segoe UI,Arial;max-width:1500px;margin:24px auto;padding:0 18px}img{max-width:100%;height:auto}a{color:#b9d7ff}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}p{line-height:1.5}@media(max-width:800px){.grid{grid-template-columns:1fr}}</style>
<h1>Mameluke — current lamellar attentive saber idle</h1><p>The existing complete attentive action on the corrected R103 lamellar outfit, inherited from R99/R78. No new posing, retarget or model changes. Original hand/fingers, cuffs, colors, metal shine and source timing retained. Native3.6s loop;20fps review media. Author review pending.</p><img src="attentive_saber_three_views.gif"><p><a href="game.gif">Game view</a> · <a href="quarter.gif">Quarter view</a> · <a href="side.gif">Side view</a> — full resolution.</p><h2>Relaxed and attentive, same camera and clock</h2><img src="relaxed_vs_attentive.gif"><details open><summary>All static proof views, including the wrist</summary><div class="grid">'''
for row in proof['images']:
 name=row['view']+'_'+str(row['frame']).zfill(3)+'.jpg';html+=f'<a href="{name}"><img src="{name}" alt="{row["view"]}, frame{row["frame"]}"></a>'
html+='</div></details><details><summary>Complete decoded phases</summary>'
for v in views:
 for page in [1,2]:html+=f'<a href="{v}_decoded_{page}.jpg"><img src="{v}_decoded_{page}.jpg"></a>'
html+='</details><p>289 fresh half-frame native replay checks against the immutable motion/gear/hand reference. All original geometry, materials, images, actions and rigs preserved; original finger bases and loop join checked.37 fixed cuff-face samples reproduce the existing metal0/lining170 contacts. Lining and original underarm fit remain OPEN; this is not all-garment clearance. The demonstration horse is not the final five solid coat palette. No sprite export, installation or game test.</p>'
(out/'index.html').write_text(html,encoding='utf-8');(out/'changes.md').write_text('Complete existing attentive saber idle on corrected lamellar model.\nNo model, pose, finger, grip, material or source timing edits.\n289 fresh native phases;37 existing cuff/contact observations reproduced.\nThree3.6s production loops, ten proofs, matched relaxed/attentive comparison.\nAuthor review pending; lining/underarm/other banks/variants/export/game open.\n',encoding='utf-8')
(H/'media_receipt.json').write_text(json.dumps({'review':str(out/'index.html'),'native_images':len(proof['images'])+len(loops['images']),'decoded_frames_per_view':72,'duration_ms':3600,'matched_comparison_phases':72,'files':{p.name:sha(p) for p in out.iterdir() if p.is_file()},'presentation':'Native model pixels; resize/dark background/labels/GIF palette only. No AI art or raster model/material correction.','author_review':'pending'},indent=2),encoding='utf-8');print('Complete attentive and matched comparison review composed.')
