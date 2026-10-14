"""Present untouched native pixels on a dark background; decode the full loops."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont,ImageSequence
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r104');out=O/'review';out.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
bg=(35,38,44);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
def panel(p):
 im=Image.open(p).convert('RGBA');box=im.getchannel('A').getbbox();assert box is not None
 # A close-up may intentionally cut the body; full mounted views may not.
 if 'wrist' not in Path(p).name:assert min(box[0],box[1],im.width-box[2],im.height-box[3])>=4,(p,box,'framing cut')
 base=Image.new('RGB',im.size,bg);base.paste(im,mask=im.getchannel('A'));return base
proof=json.loads((H/'proofs_render_receipt.json').read_text(encoding='utf-8'))
for row in proof['images']:
 assert sha(row['path'])==row['sha256'];panel(row['path']).save(out/(row['view']+'_'+str(row['frame']).zfill(3)+'.jpg'),quality=95)
loops=json.loads((H/'loops_render_receipt.json').read_text(encoding='utf-8'));views=['game','quarter','side'];banks={}
for view in views:
 rows=[r for r in loops['images'] if r['view']==view];assert [r['frame'] for r in rows]==list(range(1,145,2))
 frames=[]
 for row in rows:
  assert sha(row['path'])==row['sha256'];im=panel(row['path']);base=Image.new('RGB',(416,448),bg);base.paste(im,(0,32));ImageDraw.Draw(base).text((10,7),view.title()+' — relaxed saber idle',font=font,fill='#ddd');frames.append(base)
 banks[view]=frames;p=out/(view+'.gif');frames[0].save(p,save_all=True,append_images=frames[1:],duration=50,loop=0,disposal=2,optimize=False)
 # Inspectable complete decoded playback bank, not only the GIF's first frame.
 with Image.open(p) as gif:
  decoded=[frame.convert('RGB').copy() for frame in ImageSequence.Iterator(gif)]
  assert len(decoded)==72 and sum(frame.info.get('duration',50) for frame in ImageSequence.Iterator(gif))==3600
 for page in range(2):
  sheet=Image.new('RGB',(6*208,6*238),bg);draw=ImageDraw.Draw(sheet)
  for cell,im in enumerate(decoded[page*36:(page+1)*36]):
   x=(cell%6)*208;y=(cell//6)*238;sheet.paste(im.resize((208,224),Image.Resampling.LANCZOS),(x,y));draw.text((x+5,y+221),f'{(page*36+cell)*.05:.2f}s',font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',12),fill='#ddd')
  sheet.save(out/(view+'_decoded_'+str(page+1)+'.jpg'),quality=95)
combined=[]
for i in range(72):
 im=Image.new('RGB',(3*360,388),bg)
 for j,v in enumerate(views):im.paste(banks[v][i].resize((360,388),Image.Resampling.LANCZOS),(j*360,0))
 combined.append(im)
combined[0].save(out/'relaxed_saber_three_views.gif',save_all=True,append_images=combined[1:],duration=50,loop=0,disposal=2,optimize=False)
before=next(r for r in json.loads((H.parent/'design_r103/render_receipt.json').read_text(encoding='utf-8'))['images'] if r['view']=='mounted_quarter');assert sha(before['path'])==before['sha256']
after=next(r for r in proof['images'] if r['view']=='quarter' and r['frame']==1);assert before['camera']==after['camera']
compare=Image.new('RGB',(1360,714),bg);compare.paste(panel(before['path']).resize((680,680),Image.Resampling.LANCZOS),(0,34));compare.paste(panel(after['path']),(680,34));draw=ImageDraw.Draw(compare);draw.text((12,7),'R103 attentive — approved cuff',font=font,fill='#ddd');draw.text((692,7),'R104 relaxed — same outfit and fist',font=font,fill='#ddd');compare.save(out/'attentive_vs_relaxed.jpg',quality=95)
html='''<!doctype html><meta charset="utf-8"><title>Mameluke — relaxed saber idle</title><style>body{background:#23262c;color:#ddd;font:16px Segoe UI,Arial;max-width:1500px;margin:24px auto;padding:0 18px}img{max-width:100%;height:auto}a{color:#b9d7ff}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}p{line-height:1.5}@media(max-width:800px){.grid{grid-template-columns:1fr}}</style>
<h1>Mameluke — current lamellar relaxed saber idle</h1><p>The complete existing approved relaxed motion, on the corrected R103 lamellar outfit. Original hand/fingers, cuffs, colors, metal shine and source timing retained. Native 3.6-second loop; 20fps review media. Author review pending.</p><img src="relaxed_saber_three_views.gif"><p><a href="game.gif">Game view</a> · <a href="quarter.gif">Quarter view</a> · <a href="side.gif">Side view</a> — click for full resolution.</p><img src="attentive_vs_relaxed.jpg"><div class="grid"><img src="quarter_001.jpg"><img src="side_001.jpg"><img src="back_001.jpg"></div><details><summary>Complete decoded phases</summary>'''
for v in views:
 for page in [1,2]:html+=f'<a href="{v}_decoded_{page}.jpg"><img src="{v}_decoded_{page}.jpg"></a>'
html+='</details><p>Both source and saved native checked at 289 half phases. Same native rest/constraints/attachment frames; all original meshes, materials, packed images and actions preserved. Metal cuff clears at37 sampled phases. Same-pose original lining172 versus fitted175 crossings at phase1: lining clearance remains OPEN, not a passed regression. Original underarm opening also remains tracked; this is not all-garment clearance. Demonstration horse is not the final five solid coat palette. No sprites, installation or game test.</p>'
(out/'index.html').write_text(html,encoding='utf-8');(out/'changes.md').write_text('Complete approved relaxed saber idle on current lamellar outfit.\nOriginal R103 geometry/materials/hand/fingers and grips preserved.\n289 whole-source and saved phase checks;37 same-pose cuff contact checks.\nFull3.6s three-angle production loops and eight static views.\nAuthor review pending; lining/underarm/other banks/variants/export/game remain open.\n',encoding='utf-8')
(H/'media_receipt.json').write_text(json.dumps({'review':str(out/'index.html'),'native_images':len(proof['images'])+len(loops['images']),'decoded_frames_per_view':72,'duration_ms':3600,'files':{p.name:sha(p) for p in out.iterdir() if p.is_file()},'presentation':'Native model pixels unchanged except resize, dark background, labels and GIF palette; no AI art or raster material/geometry masks.','author_review':'pending'},indent=2),encoding='utf-8');print('Complete three-view native loop composed.')
