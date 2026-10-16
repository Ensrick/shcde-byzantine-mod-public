from pathlib import Path
import json,hashlib,html
from PIL import Image,ImageDraw
H=Path(__file__).parent;O=Path(json.loads((H/'TASK.json').read_text())['output']);R=O/'review';assert not R.exists();R.mkdir();Q=O/'qa';Q.mkdir(exist_ok=True)
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def matte(path,size=None):
 im=Image.open(path).convert('RGBA');bg=Image.new('RGBA',im.size,(35,40,48,255));bg.alpha_composite(im);im=bg.convert('RGB')
 if size:im=im.resize((size,size),Image.Resampling.LANCZOS)
 return im
pieces=[];qa=[];media=[]
names=['Forward','Front right','Right','Rear right','Rear','Rear left','Left','Front left']
for case in ['scale_stationary','lamellar_stationary','scale_riding','lamellar_riding']:
 row=json.loads((H/(case+'_render.json')).read_text());images=row['images']
 for a in images:assert sha(a['path'])==a['sha256']
 loops=sorted([a for a in images if a['kind']=='loop'],key=lambda a:a['index']);assert len(loops)==40
 gif=R/(case+'.gif');frames=[matte(a['path']) for a in loops];frames[0].save(gif,save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=False);media.append(str(gif))
 sheet=Image.new('RGB',(1600,4*182),(35,40,48));d=ImageDraw.Draw(sheet)
 for i,a in enumerate(loops):xx=(i%10)*160;yy=(i//10)*182;sheet.paste(matte(a['path'],160),(xx,yy+20));d.text((xx+5,yy+3),f'{case} {a["index"]}',fill='white')
 path=Q/(case+'_timeline.jpg');sheet.save(path,quality=93);qa.append(str(path))
 proofs=[a for a in images if a['kind']=='proof' and a['weapon']=='lance'];assert len(proofs)==16
 sheet=Image.new('RGB',(1024,4*280),(35,40,48));d=ImageDraw.Draw(sheet);cards=[]
 for j,a in enumerate(proofs):
  name=f'{case}_{a["aim"]}_{a["view"]}.jpg';matte(a['path']).save(R/name,quality=94);media.append(str(R/name));xx=j%4*256;yy=j//4*280;sheet.paste(matte(a['path'],256),(xx,yy+22));d.text((xx+6,yy+4),f'{names[a["aim"]]} / {a["view"]}',fill='white');cards.append(f'<figure><a href="{name}"><img loading="lazy" src="{name}"></a><figcaption>{names[a["aim"]]} · {a["view"]}</figcaption></figure>')
 path=Q/(case+'_angles.jpg');sheet.save(path,quality=93);qa.append(str(path))
 pieces.append(f'<section><h2>{case.replace("_"," ").title()}</h2><p>Complete four-second leftward shooting loop. Close views focus on the shield and belt.</p><img class="loop" src="{case}.gif"><details><summary>All eight relative aiming directions — rear and quarter views</summary><div class="grid">'+''.join(cards)+'</div></details></section>')
compare=Image.new('RGB',(1280,690),(35,40,48));d=ImageDraw.Draw(compare)
for i,k in enumerate(['before','after']):compare.paste(matte(O/'pilotB'/f'pilot_{k}_back.png',640),(i*640,40));d.text((i*640+18,15),'Original strap over shield' if i==0 else 'Strap routed beneath shield',fill='white')
compare.save(R/'before_after.jpg',quality=95);media.append(str(R/'before_after.jpg'))
(R/'index.html').write_text('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Mameluke — belt beneath shield</title><style>body{margin:auto;max-width:1300px;padding:24px;background:#232830;color:#eee;font:17px system-ui}h1,h2{font-weight:600}a{color:#acd3ff}img{max-width:100%}.loop{width:560px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr))}figure{margin:8px}figcaption{font-size:14px}details{margin:20px 0}section{padding:12px 0 28px;border-bottom:1px solid #556}summary{cursor:pointer}</style><h1>Mameluke: belt beneath the shield</h1><p>The sling now passes beneath the shield. Its shaft cuff slides above the rim so its end remains attached. Shield, lance, rider, horse, appearance and source motion are preserved.</p><img src="before_after.jpg">'+''.join(pieces)+'<p>Native 3D correction for review. Four reusable equipped scenes with exact sampled replay; no game installation or continuous baked animation claim. The complete original R114 shooting review remains preserved.</p>',encoding='utf8')
(H/'media.json').write_text(json.dumps({'review':str(R/'index.html'),'qa':qa,'media':[{'path':p,'sha256':sha(p)} for p in media],'native_images':sum(len(json.loads((H/(c+'_render.json')).read_text())['images']) for c in ['scale_stationary','lamellar_stationary','scale_riding','lamellar_riding']),'gifs':4,'frames_per_gif':40,'duration_ms':4000},indent=2)+'\n')
print('Gallery and eight complete inspection sheets ready.')
