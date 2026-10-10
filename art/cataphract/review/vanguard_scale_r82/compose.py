from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3]
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
def tile(items,dest,size=(720,900)):
 w,h=size;out=Image.new('RGB',(w*2,(h+38)*2),(46,49,52));draw=ImageDraw.Draw(out)
 for i,(p,label) in enumerate(items):
  im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,(46,49,52,255));bg.alpha_composite(im)
  x=i%2*w;y=i//2*(h+38);out.paste(bg.convert('RGB'),(x,y+38));draw.text((x+12,y+8),label,font=font,fill='white')
 out.save(H/dest,quality=94)
tile([(H/'front.png','Scale variant: front'),(H/'threequarter.png','Scale variant: three-quarter'),(H/'side.png','Scale variant: side'),(H/'back.png','Scale variant: back')],'outfit_review.jpg')
items=[(R/'art/cataphract/review/shield_elbow_r81/mounted.png','Approved lamellar outfit'),(H/'mounted.png','Additional Vanguard scale outfit')]
out=Image.new('RGB',(1600,838),(46,49,52));draw=ImageDraw.Draw(out)
for i,(p,label) in enumerate(items):
 im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,(46,49,52,255));bg.alpha_composite(im);out.paste(bg.convert('RGB'),(i*800,38));draw.text((i*800+12,8),label,font=font,fill='white')
out.save(H/'outfit_comparison.jpg',quality=94)
(H/'media_receipt.json').write_text(json.dumps({'method':'Labels and background only, unretouched native 3D renders','files':{n:hashlib.sha256((H/n).read_bytes()).hexdigest() for n in ['outfit_review.jpg','outfit_comparison.jpg']}},indent=2)+'\n',encoding='utf-8')
