"""All native phases for self-review; presentation only, sources unchanged."""
from pathlib import Path
from PIL import Image,ImageDraw
import json,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for rec_name,prefix in [('action_c_render.json','downward'),('medium_action_render.json','forward'),('fit_c_render.json','close_c'),('medium_d_close_render.json','close_d'),('comparison_render.json','comparison')]:
 if not (H/rec_name).exists():continue
 rec=json.loads((H/rec_name).read_text(encoding='utf8'));dest=H/'_work'/'audit'/prefix;dest.mkdir(parents=True,exist_ok=True)
 views=sorted({x.get('view','close') for x in rec['files']})
 for view in views:
  items=[x for x in rec['files'] if x.get('view','close')==view];step=25 if len(items)==100 else 13;cols=5 if step==25 else 4;tile=340
  for off in range(0,len(items),step):
   chunk=items[off:off+step];p=dest/f'{view}_{off//step+1}.jpg'
   if p.exists():continue
   out=Image.new('RGB',(cols*tile,((len(chunk)+cols-1)//cols)*(tile+24)),(52,53,55));draw=ImageDraw.Draw(out)
   for i,item in enumerate(chunk):
    raw=R/item['path'];assert sha(raw)==item['sha256'];im=Image.open(raw).convert('RGBA');bg=Image.new('RGBA',im.size,(52,53,55,255));bg.alpha_composite(im);bg=bg.convert('RGB');bg.thumbnail((tile,tile));x=(i%cols)*tile;y=(i//cols)*(tile+24);draw.text((x+5,y+5),f"{item.get('version','')} {view} phase {item['frame']}",fill='white');out.paste(bg,(x+(tile-bg.width)//2,y+24+(tile-bg.height)//2))
   out.save(p,quality=94)
 print('Audit sheets available',prefix)
