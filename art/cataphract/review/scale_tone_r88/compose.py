from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
H=Path(__file__).resolve().parent;prev=H.parent/'helmet_seat_r87';font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
def sheet(items,path):
 w,h=640,800;out=Image.new('RGB',(2*w,2*(h+36)),(46,49,52));draw=ImageDraw.Draw(out)
 for i,(p,label) in enumerate(items):
  im=Image.open(p).convert('RGBA');assert im.size==(w,h);bg=Image.new('RGBA',(w,h),(46,49,52,255));bg.alpha_composite(im);x=i%2*w;y=i//2*(h+36);out.paste(bg.convert('RGB'),(x,y+36));draw.text((x+12,y+6),label,font=font,fill='white')
 out.save(H/path,quality=94)
sheet([(prev/'scale_after_front.png','Previous scale: front'),(H/'front.png','Darker steel: front'),(prev/'scale_after_side.png','Previous scale: side'),(H/'side.png','Darker steel: side')],'before_after.jpg')
sheet([(prev/'lamellar_after_front.png','Lamellar reference'),(H/'front.png','Scale armor: adjusted tone'),(prev/'lamellar_after_side.png','Lamellar reference: side'),(H/'side.png','Scale armor: adjusted tone')],'armor_comparison.jpg')
(H/'media_receipt.json').write_text(json.dumps({'method':'Unretouched native render pixels; background/labels only','files':{n:hashlib.sha256((H/n).read_bytes()).hexdigest() for n in ['before_after.jpg','armor_comparison.jpg']}},indent=2)+'\n',encoding='utf-8')
