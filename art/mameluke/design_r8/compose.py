import json, hashlib
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
H=Path(__file__).resolve().parent;out=H/'review'
m=json.loads((H/'manifest.json').read_text());r=json.loads((out/'media_receipt.json').read_text())
assert r['candidate_sha256']==m['candidate_sha256']
for x in r['views']:assert hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']
f=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
for name,views in [('front_side',['front','side']),('rear_quarter',['rear','quarter'])]:
 im=Image.new('RGB',(1440,855),(38,41,47));d=ImageDraw.Draw(im)
 for i,v in enumerate(views):
  p=Image.open(out/(v+'.png')).convert('RGBA');im.paste(p,(720*i,55),p)
  d.text((720*i+18,16),v.capitalize(),fill='white',font=f)
 im.save(out/(name+'.jpg'),quality=93)
p=Image.open(out/'mounted.png').convert('RGBA');im=Image.new('RGB',p.size,(38,41,47));im.paste(p,(0,0),p);im.save(out/'mounted.jpg',quality=93)
before=json.loads((out/'before_receipt.json').read_text())
assert before['source_sha256']==m['source_sha256']
assert hashlib.sha256(Path(before['path']).read_bytes()).hexdigest()==before['sha256']
im=Image.new('RGB',(1440,855),(38,41,47));d=ImageDraw.Draw(im)
for i,(file,label) in enumerate([('before_quarter.png','Before'),('quarter.png','After')]):
 p=Image.open(out/file).convert('RGBA');im.paste(p,(720*i,55),p);d.text((720*i+18,16),label,fill='white',font=f)
im.save(out/'finish_comparison.jpg',quality=93)
print('Verified actual R8 render receipt; composed review images.')
