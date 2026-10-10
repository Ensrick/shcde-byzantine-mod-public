"""Unscaled close native Hoplite pixels with labels only."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out';M=ROOT/'art/hoplite/actions/dig_equipped_shared_r48/out/r49_shield_keys_b/render_manifest.json'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads(M.read_bytes());assert m['status']=='complete';outputs=[]
for row in m['records']:
 images={}
 for v,r in row['views'].items():
  p=M.parent/r['image'];assert sha(p)==r['sha256'];images[v]=Image.open(p).convert('RGB');assert images[v].size==(600,600)
 for name,views,columns in [('4view',('front','back','left','right'),2),('proof',('right','back34'),2)]:
  b=Image.new('RGB',(columns*600,(len(views)//columns)*628),(225,224,215));d=ImageDraw.Draw(b)
  for i,v in enumerate(views):
   x,y=i%columns*600,i//columns*628;d.text((x+8,y+7),v+' | '+row['phase'],fill=(20,20,20));b.paste(images[v],(x,y+28))
  p=OUT/f'hoplite_shield_{name}_f{row["frame"]:05}.png';b.save(p);outputs.append({'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)})
r={'source_scene':m['source_scene'],'source_sha256':m['source_sha256'],'render_manifest':str(M.relative_to(ROOT)),'render_manifest_sha256':sha(M),'camera_wrapper_sha256':sha(H/'render_close.py'),'outputs':outputs,'scope':'Native600px Cycles close four-cardinal and side/rear-quarter proof frames; labels only, no bitmap repair or scene edits.'}
(OUT/'media.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print('CLOSE_HOPLITE_PIXELS',len(outputs))
