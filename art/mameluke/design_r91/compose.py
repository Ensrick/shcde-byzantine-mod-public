from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;S=json.loads((H/'scene_receipt.json').read_text());R=json.loads((H/'render_receipt.json').read_text());B=json.loads((H.parent/'design_r89/render_receipt.json').read_text());A=json.loads((H/'before_receipt.json').read_text())
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(S['scene'])==S['scene_sha256']==R['scene_sha256']
frames={}
for prefix,receipt in [('new_',R),('old_',B),('original_',A)]:
 for row in receipt['rows']:
  assert sha(row['file'])==row['sha256'];frames[prefix+row['name']]=Image.open(row['file']).convert('RGBA')
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22);out=[]
def tile(key,label,size=640):
 im=frames[key].resize((size,size),Image.Resampling.LANCZOS);o=Image.new('RGB',(size,size+48),(235,231,220));o.paste(im,(0,48),im);ImageDraw.Draw(o).text((12,12),label,font=font,fill=(25,25,25));return o
def save(im,name):
 p=H/name;assert not p.exists();im.save(p,quality=95);out.append(dict(file=str(p),sha256=sha(p),size=im.size))
pair=Image.new('RGB',(1280,1376),(235,231,220))
for i,n in enumerate(['left','right']):
 pair.paste(tile('old_neck_'+n,'Before — '+n+' side'),(0,i*688));pair.paste(tile('new_'+n,'Raised upper suit — '+n+' side'),(640,i*688))
save(pair,'shoulders_before_after.jpg')
compare=Image.new('RGB',(1920,688),(235,231,220))
for i,(key,label) in enumerate([('original_lamellar_quarter','Original outfit / head'),('old_neck_quarter','Inherited full scale suit'),('new_quarter','Fitted scale / same head')]):compare.paste(tile(key,label),(i*640,0))
save(compare,'head_outfit_comparison.jpg');save(tile('new_quarter','R91 upper-outfit fitting'),'quarter.jpg');save(tile('new_full_mounted','R91 full mounted fitting',800),'full_mounted.jpg')
(H/'media_receipt.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],outputs=out,method='Actual original and saved-native Cycles frames arranged/labeled over a neutral background only. Same pose/head and matched side/quarter cameras; 12 samples current vs 24 original scale.',author_review='pending',installed=False),indent=2))
