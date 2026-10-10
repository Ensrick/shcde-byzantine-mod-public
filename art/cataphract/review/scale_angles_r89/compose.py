from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
H=Path(__file__).resolve().parent;f=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
for dest,names in [('front_angles.jpg',['front','front_left','front_right','right']),('rear_angles.jpg',['rear','rear_left','rear_right','left'])]:
 out=Image.new('RGB',(1200,1672),(46,49,52));d=ImageDraw.Draw(out)
 for i,n in enumerate(names):
  im=Image.open(H/(n+'.png')).convert('RGBA');assert im.size==(600,800);bg=Image.new('RGBA',im.size,(46,49,52,255));bg.alpha_composite(im);x=i%2*600;y=i//2*836;out.paste(bg.convert('RGB'),(x,y+36));d.text((x+12,y+5),n.replace('_',' ').title(),font=f,fill='white')
 out.save(H/dest,quality=95)
(H/'media_receipt.json').write_text(json.dumps({'method':'Unretouched native render pixels; labels/plain backgrounds only','files':{n:hashlib.sha256((H/n).read_bytes()).hexdigest() for n in ['front_angles.jpg','rear_angles.jpg']}},indent=2)+'\n',encoding='utf-8')
