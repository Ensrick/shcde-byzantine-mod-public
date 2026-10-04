"""Arrange actual Blender renders; do not alter unit pixels."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE/'review'
receipt=json.loads((OUT/'media_receipt.json').read_text());m=json.loads((HERE/'manifest.json').read_text())
assert receipt['scene_sha256']==m['candidate_sha256']
for row in receipt['views']:
 p=HERE.parents[2]/row['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
sheet=Image.new('RGB',(1480,650),(38,41,47));d=ImageDraw.Draw(sheet)
for i,(name,title) in enumerate([('leather_sash_front','Leather scales / enlarged folded sash'),('leather_sash_quarter','Three-quarter material view')]):
 # Crop below the unresolved helmet; this sheet is a material review only.
 im=Image.open(OUT/f'{name}.png').convert('RGBA').crop((0,270,750,800))
 im.thumbnail((730,550),Image.Resampling.LANCZOS)
 sheet.paste(im,(i*740+(740-im.width)//2,60),im);d.text((i*740+15,15),title,font=font,fill='white')
d.text((15,615),'Partial design review: helmet and shield are still the rejected R1 placeholders.',font=font,fill=(205,210,218))
sheet.save(OUT/'leather_sash_review.jpg',quality=94)
sheet=Image.new('RGB',(1200,800),(38,41,47));d=ImageDraw.Draw(sheet)
for i,(name,title) in enumerate([('front','Front: sabre in native grip'),('sabre_grip_side','Side: handle and hand')]):
 im=Image.open(OUT/f'{name}.png').convert('RGBA');im.thumbnail((585,690),Image.Resampling.LANCZOS)
 sheet.paste(im,(i*600+(600-im.width)//2,60),im);d.text((i*600+15,15),title,font=font,fill='white')
d.text((15,770),'Static equipment fitting; mounted pose and original fists unchanged.',font=font,fill=(205,210,218))
sheet.save(OUT/'sabre_review.jpg',quality=94)
print('Composed material and sabre review sheets.')
