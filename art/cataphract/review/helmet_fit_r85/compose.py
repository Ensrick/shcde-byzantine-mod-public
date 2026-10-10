from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import hashlib,json
H=Path(__file__).resolve().parent;font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
def sheet(items,dest,size):
 w,h=size;out=Image.new('RGB',(2*w,(h+36)*2),(46,49,52));draw=ImageDraw.Draw(out)
 for i,(n,label) in enumerate(items):
  im=Image.open(H/(n+'.png')).convert('RGBA');assert im.size==size
  bg=Image.new('RGBA',size,(46,49,52,255));bg.alpha_composite(im);x=i%2*w;y=i//2*(h+36);out.paste(bg.convert('RGB'),(x,y+36));draw.text((x+12,y+6),label,font=font,fill='white')
 out.save(H/dest,quality=94)
sheet([('scale_before_front','Previous: front'),('scale_after_front','Smaller/lower: front'),('scale_before_side','Previous: side'),('scale_after_side','Smaller/lower: side')],'helmet_before_after.jpg',(640,800))
sheet([('lamellar_after_front','Lamellar body: corrected helmet'),('scale_after_front','Scale body: corrected helmet'),('lamellar_after_side','Lamellar: side'),('scale_after_side','Scale: side')],'both_body_versions.jpg',(640,800))
(H/'media_receipt.json').write_text(json.dumps({'method':'Native pixels unchanged; background and labels only','files':{n:hashlib.sha256((H/n).read_bytes()).hexdigest() for n in ['helmet_before_after.jpg','both_body_versions.jpg']}},indent=2)+'\n',encoding='utf-8')
