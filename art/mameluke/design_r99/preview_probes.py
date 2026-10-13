"""Present exact native proof images for inspection, no asset recoloring."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent
BG=(35,38,44);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
def images(tag):
 r=json.loads((H/('idle_probe_'+tag+'_render_receipt.json')).read_text(encoding='utf-8'))
 for row in r['images']:
  assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256']
 return r
def image(row):
 im=Image.open(row['path']).convert('RGBA');out=Image.new('RGB',im.size,BG);out.paste(im,mask=im.getchannel('A'));return out
r=images('v2');sheet=Image.new('RGB',(4*576,3*608),BG);draw=ImageDraw.Draw(sheet)
for i,row in enumerate(r['images']):
 x=(i//3)*576;y=(i%3)*608;sheet.paste(image(row),(x,y+28));draw.text((x+8,y+3),row['view']+' / phase '+str(row['frame']),font=font,fill=(220,223,230))
sheet.save(H/'_work/probes.jpg',quality=95)
if (H/'idle_probe_before_render_receipt.json').exists():
 b=images('before');a=images('arms');sheet=Image.new('RGB',(4*576,3*608),BG);draw=ImageDraw.Draw(sheet)
 for col,view in enumerate(['game','side','back','front']):
  for line,bank,title in [(0,b,'Relaxed'),(1,r,'Attentive'),(2,a,'Arm diagnostic — shield hidden for this view only')]:
   row=next(z for z in bank['images'] if z['view']==view and z['frame']==1.)
   x=col*576;y=line*608;sheet.paste(image(row),(x,y+28));draw.text((x+8,y+3),title,font=font,fill=(220,223,230))
 sheet.save(H/'_work/pose_comparison.jpg',quality=95)
print('Native proof sheets written for actual full-angle inspection')
