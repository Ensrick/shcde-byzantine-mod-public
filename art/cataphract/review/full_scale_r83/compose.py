from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
H=Path(__file__).resolve().parent
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
def tile(prefix,dest):
 w,h=720,960 if prefix else 900;out=Image.new('RGB',(w*2,(h+38)*2),(46,49,52));draw=ImageDraw.Draw(out)
 for i,name in enumerate(['front','threequarter','side','back']):
  p=H/(prefix+name+'.png');im=Image.open(p).convert('RGBA');assert im.size==(w,h)
  bg=Image.new('RGBA',im.size,(46,49,52,255));bg.alpha_composite(im);x=i%2*w;y=i//2*(h+38)
  out.paste(bg.convert('RGB'),(x,y+38));draw.text((x+12,y+8),('Original full set: ' if prefix else 'Mounted full set: ')+name,font=font,fill='white')
 out.save(H/dest,quality=94)
tile('original_','original_full_review.jpg');tile('','mounted_full_review.jpg')
(H/'media_receipt.json').write_text(json.dumps({'method':'Labels and plain background only; unchanged native 3D render pixels','files':{n:hashlib.sha256((H/n).read_bytes()).hexdigest() for n in ['original_full_review.jpg','mounted_full_review.jpg']}},indent=2)+'\n',encoding='utf-8')
