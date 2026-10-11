"""Label/arrange actual native renders; no model recoloring or image editing."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent
R=json.loads((H/'render_receipt.json').read_text());S=json.loads((H/'scene_receipt.json').read_text())
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert R['scene_sha256']==S['scene_sha256'] and sha(S['scene'])==S['scene_sha256']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23)
small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
frames={}
for row in R['rows']:
 assert sha(row['file'])==row['sha256'];im=Image.open(row['file']).convert('RGBA');assert im.getbbox()
 frames[row['name']]=im
def tile(name,label,size=800):
 im=frames[name];out=Image.new('RGB',(size,size+48),(235,231,220))
 im=im.resize((size,size),Image.Resampling.LANCZOS);out.paste(im,(0,48),im)
 ImageDraw.Draw(out).text((12,12),label,font=font if size>=700 else small,fill=(25,25,25));return out
outputs=[]
def save(im,name):
 dest=H/name;assert not dest.exists();im.save(dest,quality=95)
 outputs.append(dict(file=str(dest),sha256=sha(dest),size=im.size))
grid=Image.new('RGB',(1120,5*608),(235,231,220))
for index,finish in enumerate(['warm','blue_grey','ruddy','brass','charcoal']):
 row=[]
 for col,trim in enumerate(['gold','silver']):
  key=finish+'_'+trim;label=S['registry'][key]['palette']['label']+' / '+trim+' trim'
  t=tile(key+'_mounted',label);row.append(t)
  grid.paste(tile(key+'_mounted',label,560),(col*560,index*608))
 pair=Image.new('RGB',(1600,848),(235,231,220));pair.paste(row[0],(0,0));pair.paste(row[1],(800,0))
 save(pair,finish+'_gold_silver.jpg')
save(grid,'all_five_finishes.jpg')
views=[('neck_front','Neck and shoulders - front'),('neck_right','Right side'),('neck_left','Left side'),
 ('neck_back','Back'),('neck_quarter','Front quarter'),('neck_rear_quarter','Rear quarter')]
contact=Image.new('RGB',(1600,3*848),(235,231,220))
for index,(name,label) in enumerate(views):
 t=tile(name,label);contact.paste(t,((index%2)*800,(index//2)*848))
 if name in ['neck_front','neck_quarter','neck_back']:save(t,name+'.jpg')
save(contact,'neck_shoulders_six_angles.jpg')
pair=Image.new('RGB',(1600,848),(235,231,220));pair.paste(tile('neck_quarter_original_r88','R88 original steel - same geometry'),(0,0))
pair.paste(tile('neck_quarter','R89 dark ruddy / gold - same geometry'),(800,0));save(pair,'neck_material_before_after.jpg')
(H/'media_receipt.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],outputs=outputs,method='Original native alpha over neutral background with labels/arrangement only; no retouch, geometry edits or tinting.',author_review='pending'),indent=2))
print('Composed',len(outputs),'review images')
