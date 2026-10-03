"""Compose actual Blender renders for author review; no image generation."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/right_arm_guard_r1'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',25)
small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',21)
def tile(name,size=560):
 im=Image.open(OUT/'frames'/f'{name}.png').convert('RGBA');im.thumbnail((size,size),Image.Resampling.LANCZOS)
 bg=Image.new('RGBA',(size,size),(45,47,50,255));bg.alpha_composite(im,((size-im.width)//2,(size-im.height)//2))
 return bg.convert('RGB')
labels=['Front','Right side','Three-quarter']
im=Image.new('RGB',(1680,1220),(45,47,50));d=ImageDraw.Draw(im)
for row,version in enumerate(('before','after')):
 top=row*596
 d.text((18,top+5),'Earlier pose: rejected' if row==0 else 'Corrected guarded rest: awaiting your review',font=font,fill='white')
 for col,(key,label) in enumerate(zip(('front','right_side','threequarter'),labels)):
  im.paste(tile(f'{version}_{key}'),(560*col,top+42));d.text((560*col+15,top+44),label,font=small,fill='white')
d.text((18,1192),'Shield and cloak hidden in both rows to expose the joints. Original sleeve/texture layers retained.',font=small,fill='white')
im.save(OUT/'cataphract_arm_before_after.jpg',quality=94)
im=Image.new('RGB',(1600,1680),(45,47,50));d=ImageDraw.Draw(im)
for i,(key,label) in enumerate(zip(('front','right_side','threequarter','back'),('Front','Right side','Three-quarter','Back'))):
 x=(i%2)*800;y=(i//2)*830
 im.paste(tile(key,800),(x,y+30));d.text((x+18,y+2),label,font=font,fill='white')
d.text((18,1655),'Joint inspection: shield and cloak temporarily hidden. Static rest candidate; no game changes.',font=small,fill='white')
im.save(OUT/'cataphract_corrected_arm_angles.jpg',quality=94)
files=['cataphract_arm_before_after.jpg','cataphract_corrected_arm_angles.jpg']
(OUT/'composed_media.json').write_text(json.dumps({n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in files},indent=2))
print('Composed',*files)
