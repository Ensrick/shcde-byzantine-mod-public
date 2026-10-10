from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import hashlib,json
H=Path(__file__).resolve().parent;f=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
def sheet(items,dest):
 out=Image.new('RGB',(1280,1672),(46,49,52));d=ImageDraw.Draw(out)
 for i,(n,label) in enumerate(items):
  im=Image.open(H/(n+'.png')).convert('RGBA');assert im.size==(640,800);bg=Image.new('RGBA',im.size,(46,49,52,255));bg.alpha_composite(im);x=i%2*640;y=i//2*836;out.paste(bg.convert('RGB'),(x,y+36));d.text((x+12,y+5),label,font=f,fill='white')
 out.save(H/dest,quality=95)
sheet([('before_front','Previous front'),('after_front','Restored front'),('before_rear','Previous rear'),('after_rear','Restored rear')],'before_after.jpg')
sheet([('after_front_right','Front right'),('after_side','Left side'),('after_rear_left','Rear left'),('after_rear','Rear')],'restored_angles.jpg')
(H/'media_receipt.json').write_text(json.dumps({'method':'Native pixels unchanged; plain backgrounds and labels only','files':{n:hashlib.sha256((H/n).read_bytes()).hexdigest() for n in ['before_after.jpg','restored_angles.jpg']}},indent=2)+'\n',encoding='utf-8')
