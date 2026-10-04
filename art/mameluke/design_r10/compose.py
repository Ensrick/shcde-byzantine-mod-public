import json,hashlib
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
H=Path(__file__).resolve().parent;out=H/'review'
m=json.loads((H/'manifest.json').read_text());r=json.loads((out/'media_receipt.json').read_text())
assert r['candidate_sha256']==m['candidate_sha256']
for row in r['views']:assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256']
f=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
for name,views in [('sabre_comparison',[('before_front','Before'),('after_front','After')]),('sabre_other_views',[('after_side','Sword side'),('after_quarter','Quarter')])]:
 im=Image.new('RGB',(1440,855),(38,41,47));d=ImageDraw.Draw(im)
 for i,(p,label) in enumerate(views):
  src=Image.open(out/(p+'.png')).convert('RGBA');im.paste(src,(720*i,55),src);d.text((720*i+18,16),label,fill='white',font=f)
 im.save(out/(name+'.jpg'),quality=93)
print('Verified R10 media receipt; review composed.')
