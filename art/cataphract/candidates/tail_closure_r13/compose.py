"""Review layout of original Cycles renders only."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/tail_closure_r13';FR=OUT/'frames';BG=(45,47,50)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',26);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
rec=json.loads((OUT/'manifest.json').read_text());receipt=json.loads((OUT/'media_receipt.json').read_text());assert rec['sha256']==receipt['scene_sha256']
for v in receipt['views']:assert hashlib.sha256((R/v['path']).read_bytes()).hexdigest()==v['sha256']
def sheet(name,title,rows,w=650,h=650,footer='Static 3D review; author verdict and motion checks pending.'):
 im=Image.new('RGB',(2*w+60,(h+42)*len(rows)+110),BG);d=ImageDraw.Draw(im);d.text((20,14),title,font=font,fill='white')
 for r,row in enumerate(rows):
  for col,(file,label) in enumerate(row):
   x=20+col*(w+20);y=60+r*(h+42);d.text((x,y),label,font=small,fill=(218,220,222));p=Image.open(FR/file).convert('RGBA');p.thumbnail((w,h),Image.Resampling.LANCZOS);im.paste(p,(x+(w-p.width)//2,y+32+(h-p.height)//2),p)
 d.text((20,im.height-32),footer,font=small,fill=(220,220,222));im.save(OUT/name,quality=92)
sheet('tail_closed_above_root_r13.jpg','Cataphract / rear opening closes above the tail',[[('before_rear.png','Before — gap continues over the rump'),('after_rear.png','After — closed lamellar, rounded tail opening')]],footer='Cloak hidden only for these matched diagnostic views; lower tail split retained.')
sheet('tail_closure_angles_r13.jpg','Cataphract / tail opening in context',[[('after_rear_quarter.png','Rear quarter — cloak hidden'),('after_full_back.png','Full back — cloak present')]])
sheet('mounted_tail_closure_r13.jpg','Cataphract / complete mounted outfit',[[('after_full_front.png','Front'),('after_full_side.png','Side')],[('after_full_quarter.png','Three-quarter'),('after_full_back.png','Back')]],w=490,h=575)
files=['tail_closed_above_root_r13.jpg','tail_closure_angles_r13.jpg','mounted_tail_closure_r13.jpg']
(OUT/'composed_media.json').write_text(json.dumps({'scene_sha256':rec['sha256'],'images':{n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in files}},indent=2));print('Review sheets created.')
