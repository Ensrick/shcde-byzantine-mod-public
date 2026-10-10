from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import hashlib,json
H=Path(__file__).resolve().parent;font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',21)
def tile(items,dest):
 out=Image.new('RGB',(1280,1520),(45,48,51));draw=ImageDraw.Draw(out)
 for i,(name,label) in enumerate(items):
  im=Image.open(H/(name+'.png')).convert('RGBA');bg=Image.new('RGBA',im.size,(56,59,63,255));bg.alpha_composite(im)
  x=(i%2)*640;y=(i//2)*760;out.paste(bg.convert('RGB'),(x,y+40));draw.text((x+10,y+8),label,font=font,fill='white')
 out.save(H/dest,quality=94)
tile([('before_arm','Previous near-straight elbow'),('arm_outer','Candidate bent elbow: outer side'),('arm_front','Candidate: front (shield board hidden)'),('arm_inner','Candidate: inner/front quarter')],'elbow_review.jpg')
items=['elbow_review.jpg','mounted.png','shield_on.png','hand.png']
(H/'media_receipt.json').write_text(json.dumps({'method':'Native images, background and labels only; no retouching','files':{x:hashlib.sha256((H/x).read_bytes()).hexdigest() for x in items}},indent=2)+'\n',encoding='utf-8')
