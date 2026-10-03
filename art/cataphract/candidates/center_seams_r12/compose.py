"""Layout of actual Cycles review frames; no image-generated or repainted gear."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/center_seams_r12';FR=OUT/'frames'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',26);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19);BG=(45,47,50)
receipt=json.loads((OUT/'media_receipt.json').read_text());manifest=json.loads((OUT/'manifest.json').read_text())
assert receipt['scene_sha256']==manifest['sha256']
for v in receipt['views']:assert hashlib.sha256((R/v['path']).read_bytes()).hexdigest()==v['sha256']
def panel(file,size):
 im=Image.open(FR/file).convert('RGBA');im.thumbnail(size,Image.Resampling.LANCZOS);p=Image.new('RGB',size,BG);p.paste(im,((size[0]-im.width)//2,(size[1]-im.height)//2),im);return p
def sheet(name,title,rows,w=660,h=660,footer='Static rest review; motion checks and author approval pending.'):
 im=Image.new('RGB',(w*2+60,(h+42)*len(rows)+110),BG);d=ImageDraw.Draw(im);d.text((20,14),title,font=font,fill='white')
 for r,row in enumerate(rows):
  for col,(file,label) in enumerate(row):
   x=20+col*(w+20);y=60+r*(h+42);d.text((x,y),label,font=small,fill=(218,220,222));im.paste(panel(file,(w,h)),(x,y+32))
 d.text((20,im.height-32),footer,font=small,fill=(220,220,222));im.save(OUT/name,quality=92)
sheet('leather_seams_before_after_r12.jpg','Cataphract / front joining seam and tail opening',[[('before_front.png','Before — front center'),('after_front.png','After — paired leather joining edges')],[('before_rear.png','Before — rear parting, cloak hidden'),('after_rear.png','After — tail-width leather edges, cloak hidden')]])
sheet('leather_seams_quarters_r12.jpg','Cataphract / fitted leather edges',[[('after_front_quarter.png','Front quarter'),('after_rear_quarter.png','Rear quarter — cloak hidden for inspection')]])
sheet('mounted_leather_seams_r12.jpg','Cataphract / complete mounted outfit',[[('after_full_front.png','Front'),('after_full_side.png','Side')],[('after_full_quarter.png','Three-quarter'),('after_full_back.png','Back — cloak present')]],w=490,h=575)
files=['leather_seams_before_after_r12.jpg','leather_seams_quarters_r12.jpg','mounted_leather_seams_r12.jpg']
(OUT/'composed_media.json').write_text(json.dumps({'scene_sha256':manifest['sha256'],'images':{n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in files}},indent=2));print('Review sheets created.')
