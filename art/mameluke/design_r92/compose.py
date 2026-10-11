"""Arrange real source/trial/saved Cycles frames; never modify model pixels."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent
S=json.loads((H/'scene_receipt.json').read_text());T=json.loads((H/'trial_receipt.json').read_text());D=json.loads((H/'diagnostic_receipt.json').read_text());N=json.loads((H/'render_receipt.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(S['scene'])==S['scene_sha256']==N['scene_sha256'];assert T['assembly']==S['assembly']
frames={}
for prefix,receipt in [('trial_',T),('old_',D),('native_',N)]:
 for row in receipt['rows']:
  assert sha(row['file'])==row['sha256'];frames[prefix+row['name']]=Image.open(row['file']).convert('RGBA')
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',21);outputs=[]
def tile(key,label,size):
 im=frames[key].resize((size,size),Image.Resampling.LANCZOS);out=Image.new('RGB',(size,size+48),(235,231,220));out.paste(im,(0,48),im);ImageDraw.Draw(out).text((12,12),label,font=font,fill=(25,25,25));return out
def save(im,name):
 p=H/name;assert not p.exists();im.save(p,quality=95);outputs.append(dict(file=str(p),sha256=sha(p),size=im.size))
pair=Image.new('RGB',(960,528),(235,231,220));pair.paste(tile('old_side','Before: open neck / recipient arm pose',480),(0,0));pair.paste(tile('native_unconcealed_neck','R92: continuous neck / original armor pose',480),(480,0));save(pair,'neck_before_after.jpg')
sheet=Image.new('RGB',(1120,1216),(235,231,220))
for i,(key,label) in enumerate([('front','Front'),('right','Right'),('back','Back'),('left','Left')]):sheet.paste(tile('trial_'+key,label+' - R92 original body assembly',560),(i%2*560,i//2*608))
save(sheet,'assembly_four_angles.jpg');save(tile('trial_quarter','R92 original body assembly - quarter',560),'quarter.jpg');save(tile('native_full_mounted','R92 complete mounted assembly',800),'full_mounted.jpg')
(H/'media_receipt.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],outputs=outputs,method='Actual native Cycles source/trial/saved-state images arranged and labeled only. Static trial equality checked against reopened candidate. Source diagnostic and saved neck use identical camera/480px; reduced samples8/12.',author_review='pending',installed=False),indent=2))
