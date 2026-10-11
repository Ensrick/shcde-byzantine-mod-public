from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;S=json.loads((H/'scene_receipt.json').read_text());RR=json.loads((H/'render_receipt.json').read_text())
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert S['scene_sha256']==RR['scene_sha256']==sha(S['scene'])
frames={}
for row in RR['rows']:
 assert sha(row['file'])==row['sha256'];frames[row['name']]=Image.open(row['file']).convert('RGBA')
old=json.loads((H.parent/'design_r89/render_receipt.json').read_text())
for row in old['rows']:
 if row['name'] in ['neck_front','neck_quarter','neck_back']:
  assert sha(row['file'])==row['sha256'];frames['old_'+row['name']]=Image.open(row['file']).convert('RGBA')
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23);out=[]
def tile(key,label):
 im=frames[key].resize((800,800),Image.Resampling.LANCZOS);o=Image.new('RGB',(800,848),(235,231,220));o.paste(im,(0,48),im);ImageDraw.Draw(o).text((12,12),label,font=font,fill=(25,25,25));return o
def save(im,name):
 p=H/name;assert not p.exists();im.save(p,quality=95);out.append(dict(file=str(p),sha256=sha(p),size=im.size))
pair=Image.new('RGB',(1600,848),(235,231,220));pair.paste(tile('old_neck_quarter','Before - R89'),(0,0));pair.paste(tile('neck_quarter','Fitted neckline - R90'),(800,0));save(pair,'neck_before_after.jpg')
grid=Image.new('RGB',(1600,2544),(235,231,220))
for i,(n,label) in enumerate([('neck_front','Front'),('neck_right','Right'),('neck_left','Left'),('neck_back','Back'),('neck_quarter','Front quarter'),('neck_rear_quarter','Rear quarter')]):grid.paste(tile(n,label),((i%2)*800,(i//2)*848))
save(grid,'neckline_six_angles.jpg');save(tile('neck_quarter','R90 fitted neckline'),'neck_quarter.jpg');save(tile('full_mounted','R90 complete mounted model'),'full_mounted.jpg')
(H/'media_receipt.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],outputs=out,method='Actual native frames arranged/labeled over neutral background only.',author_review='pending',installed=False),indent=2))
