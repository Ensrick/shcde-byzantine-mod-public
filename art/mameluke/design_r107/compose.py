from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont,ImageSequence
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r107');out=O/'review';out.mkdir(exist_ok=True);bg=(35,38,44);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def panel(p,close=False):
 im=Image.open(p).convert('RGBA');box=im.getchannel('A').getbbox();assert box
 if not close:assert min(box[0],box[1],im.width-box[2],im.height-box[3])>=4
 base=Image.new('RGB',im.size,bg);base.paste(im,mask=im.getchannel('A'));return base
proof=json.loads((H/'proofs_render_receipt.json').read_text(encoding='utf-8'));sheet=Image.new('RGB',(1280,6*350),bg)
for i,r in enumerate(proof['images']):
 assert sha(r['path'])==r['sha256'];im=panel(r['path'],r['view'].startswith('arm'));im.save(out/(r['view']+'_'+str(r['frame']).zfill(3)+'.jpg'),quality=96);x=i%4*320;y=i//4*350;sheet.paste(im.resize((320,320)),(x,y+30));ImageDraw.Draw(sheet).text((x+5,y+5),r['view']+f' {r["seconds"]:.2f}s',font=font,fill='#ddd')
sheet.save(out/'proofs_sheet.jpg',quality=96)
loop=json.loads((H/'loops_render_receipt.json').read_text(encoding='utf-8'));banks={};decoded_paths=[]
for view in ['game','quarter','side']:
 rows=[r for r in loop['images'] if r['view']==view];assert [r['frame'] for r in rows]==list(range(1,289,4));frames=[]
 for r in rows:
  assert sha(r['path'])==r['sha256'];base=Image.new('RGB',(416,448),bg);base.paste(panel(r['path']),(0,32));ImageDraw.Draw(base).text((8,7),view.title()+' — arm by side, wrist forward',font=font,fill='#ddd');frames.append(base)
 banks[view]=frames;p=out/(view+'.gif');frames[0].save(p,save_all=True,append_images=frames[1:],duration=100,loop=0,disposal=2,optimize=False)
 with Image.open(p) as gif:decoded=[f.convert('RGB').copy() for f in ImageSequence.Iterator(gif)]
 assert len(decoded)==72
 with Image.open(p) as gif:assert sum(f.info['duration'] for f in ImageSequence.Iterator(gif))==7200
 for page in range(2):
  s=Image.new('RGB',(6*208,6*238),bg);d=ImageDraw.Draw(s)
  for cell,im in enumerate(decoded[page*36:(page+1)*36]):
   x=cell%6*208;y=cell//6*238;s.paste(im.resize((208,224)),(x,y));d.text((x+4,y+222),f'{(page*36+cell)*.1:.1f}s',font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',12),fill='#ddd')
  name=view+'_decoded_'+str(page+1)+'.jpg';s.save(out/name,quality=96);decoded_paths.append(name)
combined=[]
for i in range(72):
 s=Image.new('RGB',(840,302),bg)
 for j,v in enumerate(['game','quarter','side']):s.paste(banks[v][i].resize((280,302)),(j*280,0))
 combined.append(s)
combined[0].save(out/'forward_wrist_rest_three_views.gif',save_all=True,append_images=combined[1:],duration=100,loop=0,disposal=2,optimize=False)
# Before/after at held rest: same native frame and frozen quarter camera.
old=json.loads((H.parent/'design_r106/proofs_render_receipt.json').read_text(encoding='utf-8'))
for phase in [69,193]:
 before=next(r for r in old['images'] if r['view']=='quarter' and r['frame']==phase);after=next(r for r in proof['images'] if r['view']=='quarter' and r['frame']==phase);assert before['camera']==after['camera'] and sha(before['path'])==before['sha256'];s=Image.new('RGB',(1280,674),bg);s.paste(panel(before['path']),(0,34));s.paste(panel(after['path']),(640,34));d=ImageDraw.Draw(s);d.text((8,8),'Rejected: arm out / forearm twist',font=font,fill='#ddd');d.text((648,8),'Corrected: arm beside hip / wrist forward',font=font,fill='#ddd');s.save(out/('before_after_'+str(phase)+'.jpg'),quality=96)
html='''<!doctype html><meta charset="utf-8"><title>Mameluke — forward wrist rest</title><style>body{background:#23262c;color:#ddd;font:16px Segoe UI,Arial;max-width:1500px;margin:24px auto;padding:0 18px}img{max-width:100%;height:auto}a{color:#b9d7ff}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}</style><h1>Arm beside hip, forward wrist tilt</h1><p>The arm eases down as the first side look starts, rests through both looks and their brief intervening pause, then returns smoothly. Original forearm roll and shoulder axial orientation stay fixed; only the measured forward wrist hinge tips the saber. Tiny shoulder countertravel keeps the hand clear of the quiver during the left look.7.2s native action at40fps;10fps review. Author review pending.</p><img src="forward_wrist_rest_three_views.gif"><p><a href="game.gif">Game view</a> · <a href="quarter.gif">Quarter</a> · <a href="side.gif">Side</a></p><h2>Held rest, same frame and camera</h2><img src="before_after_69.jpg"><img src="before_after_193.jpg"><h2>Full model and shoulder-to-hand proofs</h2><div class="grid">'''
for r in proof['images']:
 name=r['view']+'_'+str(r['frame']).zfill(3)+'.jpg';html+=f'<a href="{name}"><img src="{name}" alt="{r["view"]}, {r["seconds"]:.2f}s"></a>'
html+='</div><details><summary>All decoded loop phases</summary>'
for n in decoded_paths:html+=f'<img src="{n}">'
html+='</details><p>Old native reproduced the rejected axial twist/roll; new explicit movement contract rejects it.577 candidate and577 reopened half-frame checks;37 fixed-cuff and19 complete saber/hand gear samples per pass. Original model, materials, fingers, grip, guards, whole head/body/horse and shield motion retained. Original lining/underarm and wider unit/export/game work remain open. No game installation.</p>'
(out/'index.html').write_text(html,encoding='utf-8');(out/'changes.md').write_text('Arm lowered beside hip during paused side looks; wrist tips forward on one hinge.\nOriginal forearm/shoulder axial rotation fixed, original fist and rigid grip retained.\nWhole source head/body/horse/left shield motion and original wardrobe preserved.\n577 candidate/reopened pose checks,37 cuff and19 saber/hand gear checks per pass.\nAuthor review pending; inherited lining/underarm and wider game gates open.\n',encoding='utf-8')
(H/'media_receipt.json').write_text(json.dumps({'review':str(out/'index.html'),'native_images':len(proof['images'])+len(loop['images']),'decoded_frames_per_view':72,'duration_ms':7200,'matched_comparison_stills':2,'files':{p.name:sha(p) for p in out.iterdir() if p.is_file()},'author_review':'pending','installed':False},indent=2),encoding='utf-8');print('Complete corrected arm/wrist review composed.')
