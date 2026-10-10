from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
H=Path(__file__).resolve().parent;font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',25)
def panel(names,dest,columns=2):
 out=Image.new('RGB',(800*columns,840*((len(names)+columns-1)//columns)),(46,49,52));d=ImageDraw.Draw(out)
 for i,(n,label) in enumerate(names):
  im=Image.open(H/n).convert('RGBA');assert im.size==(800,800);bg=Image.new('RGBA',im.size,(46,49,52,255));bg.alpha_composite(im);x=i%columns*800;y=i//columns*840;out.paste(bg.convert('RGB'),(x,y+40));d.text((x+12,y+7),label,font=font,fill='white')
 out.save(H/dest,quality=94)
panel([('before_mounted.png','Previous lamellar horse'),('after_mounted.png','Matching scale horse')],'before_after.jpg')
panel([('after_mounted.png','Scale rider and horse'),('after_front.png','Front'),('after_side.png','Side'),('after_rear.png','Rear')],'all_angles.jpg')
(H/'media_receipt.json').write_text(json.dumps({'method':'Unchanged native pixels, plain backgrounds and captions only','sha256':{n:hashlib.sha256((H/n).read_bytes()).hexdigest() for n in ['before_after.jpg','all_angles.jpg']}},indent=2)+'\n')
