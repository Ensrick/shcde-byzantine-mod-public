from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
H=Path(__file__).resolve().parent
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23)
outputs=[]
for shape in ['round','kite']:
 views=[('front','Shield in place: front'),('behind','Shield in place: rear-quarter'),('arm_cutaway','Shield hidden: shoulder, elbow and wrist'),('hand_cutaway','Shield hidden: hand and wrist detail')]
 if shape=='round' and (H/'round_grip_hand.png').exists():
  views=[('front','Shield in place: front'),('behind','Shield in place: rear-quarter'),('grip_arm','Board hidden; original handle retained'),('grip_hand','Hand and original shield handle')]
 canvas=Image.new('RGB',(1440,1680),(42,44,48));draw=ImageDraw.Draw(canvas)
 for i,(name,label) in enumerate(views):
  im=Image.open(H/(shape+'_'+name+'.png')).convert('RGBA');bg=Image.new('RGBA',im.size,(58,61,65,255));bg.alpha_composite(im)
  x=(i%2)*720;y=(i//2)*840;canvas.paste(bg.convert('RGB'),(x,y+40));draw.text((x+12,y+8),label,font=font,fill='white')
 dest=H/(shape+'_arm_review.jpg');canvas.save(dest,quality=94)
 outputs.append({'path':dest.name,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'source_views':[shape+'_'+n+'.png' for n,l in views]})
(H/'composition_receipt.json').write_text(json.dumps({'method':'Native PNG tiles; opaque background and labels only. No retouching or image generation.','outputs':outputs},indent=2)+'\n')
