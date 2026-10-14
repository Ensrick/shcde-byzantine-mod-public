"""Native pixels only; complete decoded loops and same-clock source comparison."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont,ImageSequence
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r106');out=O/'review';out.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
bg=(35,38,44);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
def panel(p,close=False):
 im=Image.open(p).convert('RGBA');box=im.getchannel('A').getbbox();assert box
 if not close:assert min(box[0],box[1],im.width-box[2],im.height-box[3])>=4,(p,box,'Framing cut')
 base=Image.new('RGB',im.size,bg);base.paste(im,mask=im.getchannel('A'));return base
proof=json.loads((H/'proofs_render_receipt.json').read_text(encoding='utf-8'));sheet=Image.new('RGB',(4*320,5*350),bg)
for i,row in enumerate(proof['images']):
 assert sha(row['path'])==row['sha256'];im=panel(row['path'],row['view'].startswith('arm'));name=row['view']+'_'+str(row['frame']).zfill(3)+'.jpg';im.save(out/name,quality=96)
 x=(i%4)*320;y=(i//4)*350;sheet.paste(im.resize((320,320),Image.Resampling.LANCZOS),(x,y+30));ImageDraw.Draw(sheet).text((x+5,y+5),f'{row["view"]} · {row["seconds"]:.2f}s',font=font,fill='#ddd')
sheet.save(out/'proofs_sheet.jpg',quality=96)
loops=json.loads((H/'loops_render_receipt.json').read_text(encoding='utf-8'));views=['game','quarter','side'];banks={};decoded_files=[]
for view in views:
 rows=[r for r in loops['images'] if r['view']==view];assert [r['frame'] for r in rows]==list(range(1,289,3));frames=[]
 for row in rows:
  assert sha(row['path'])==row['sha256'];im=panel(row['path']);base=Image.new('RGB',(416,448),bg);base.paste(im,(0,32));ImageDraw.Draw(base).text((10,7),view.title()+' — look-around rest',font=font,fill='#ddd');frames.append(base)
 banks[view]=frames;file=out/(view+'.gif');frames[0].save(file,save_all=True,append_images=frames[1:],duration=70,loop=0,disposal=2,optimize=False)
 # GIF stores centiseconds; alternate70/80ms exactly matches75ms phase clock.
 durations=[70 if i%2==0 else 80 for i in range(96)];frames[0].save(file,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2,optimize=False)
 with Image.open(file) as gif:
  decoded=[f.convert('RGB').copy() for f in ImageSequence.Iterator(gif)];assert len(decoded)==96
 with Image.open(file) as gif:assert sum(f.info['duration'] for f in ImageSequence.Iterator(gif))==7200
 for page in range(3):
  sheet=Image.new('RGB',(8*180,4*210),bg);draw=ImageDraw.Draw(sheet)
  for cell,im in enumerate(decoded[page*32:(page+1)*32]):
   x=cell%8*180;y=cell//8*210;sheet.paste(im.resize((180,194),Image.Resampling.LANCZOS),(x,y));draw.text((x+5,y+194),f'{(page*32+cell)*.075:.3f}s',font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',12),fill='#ddd')
  file=out/(view+'_decoded_'+str(page+1)+'.jpg');sheet.save(file,quality=96);decoded_files.append(str(file))
combined=[]
for i in range(96):
 im=Image.new('RGB',(840,302),bg)
 for j,v in enumerate(views):im.paste(banks[v][i].resize((280,302),Image.Resampling.LANCZOS),(j*280,0))
 combined.append(im)
combined[0].save(out/'look_around_saber_three_views.gif',save_all=True,append_images=combined[1:],duration=durations,loop=0,disposal=2,optimize=False)
old=json.loads((H.parent/'design_r104/loops_render_receipt.json').read_text(encoding='utf-8'));old={r['frame']:r for r in old['images'] if r['view']=='quarter'};new=[r for r in loops['images'] if r['view']=='quarter'][::2];comparison=[]
for row in new:
 before=old[1+(row['frame']-1)%144];assert before['camera']==row['camera'] and sha(before['path'])==before['sha256'];im=Image.new('RGB',(832,448),bg);im.paste(panel(before['path']),(0,32));im.paste(panel(row['path']),(416,32));d=ImageDraw.Draw(im);d.text((8,7),'Approved relaxed (same horse phase)',font=font,fill='#ddd');d.text((424,7),'Additional look-around / saber down',font=font,fill='#ddd');comparison.append(im)
comparison[0].save(out/'source_vs_look_around.gif',save_all=True,append_images=comparison[1:],duration=150,loop=0,disposal=2,optimize=False)
html='''<!doctype html><meta charset="utf-8"><title>Mameluke — looking-around rest idle</title><style>body{background:#23262c;color:#ddd;font:16px Segoe UI,Arial;max-width:1500px;margin:24px auto;padding:0 18px}img{max-width:100%;height:auto}a{color:#b9d7ff}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}p{line-height:1.5}@media(max-width:800px){.grid{grid-template-columns:1fr}}</style><h1>Mameluke — additional looking-around rest idle</h1><p>Right glance, hold, return and pause; left glance, hold, return and pause. Small coordinated torso/neck movement over the complete approved horse/rider cycle. Saber points downward; the original hand shape and rigid grip remain. A separate7.2s action, preserving approved relaxed and attentive idles. Native40fps; review96 phases/7.2s. Author review pending.</p><img src="look_around_saber_three_views.gif"><p><a href="game.gif">Game view</a> · <a href="quarter.gif">Quarter view</a> · <a href="side.gif">Side view</a> — full resolution.</p><h2>Same camera, synchronized original horse phase</h2><img src="source_vs_look_around.gif"><details open><summary>Static views and complete right arm</summary><div class="grid">'''
for row in proof['images']:
 name=row['view']+'_'+str(row['frame']).zfill(3)+'.jpg';html+=f'<a href="{name}"><img src="{name}" alt="{row["view"]} {row["seconds"]:.2f}s"></a>'
html+='</div></details><details><summary>Complete decoded loop phases</summary>'
for file in decoded_files:html+=f'<a href="{Path(file).name}"><img src="{Path(file).name}"></a>'
html+='</details><p>All original geometry, materials, packed images, actions, rig limits and40 finger bases retained.577 half-phase native checks before save and577 after reopen;37 fixed-cuff samples and19 whole-saber surface observations per pass. Metal cuff and saber clearance are scoped sample checks; inherited lining contacts and original underarm fit remain open. Not continuous/all-body clearance or game acceptance. No sprite/runtime/install changes.</p>'
(out/'index.html').write_text(html,encoding='utf-8');(out/'changes.md').write_text('Additional7.2s look-around rest idle, saber down; accepted idles preserved.\nComplete original mounted cycle with coupled neck/head/torso glances and holds.\nOriginal fist, rigid grip, armor/cloth/materials and native joint guards retained.\n577 native/reopened phase checks;37 cuff and19 saber samples per pass.\nAuthor review pending; inherited lining/underarm and broader game gates open.\n',encoding='utf-8')
(H/'media_receipt.json').write_text(json.dumps({'review':str(out/'index.html'),'native_images':len(proof['images'])+len(loops['images']),'decoded_frames_per_view':96,'duration_ms':7200,'matched_comparison_phases':48,'files':{p.name:sha(p) for p in out.iterdir() if p.is_file()},'presentation':'Actual native model pixels, resizing/background/labels/GIF only;70/80ms alternating represents75ms review phases exactly. No AI or manual raster material/model edits.','author_review':'pending'},indent=2),encoding='utf-8');print('Complete7.2s loop and same-phase comparison composed.')
