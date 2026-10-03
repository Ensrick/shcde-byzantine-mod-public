import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_gold_r17'
receipt=json.loads((OUT/'media_receipt.json').read_text())
for v in receipt['views']:assert hashlib.sha256((R/v['path']).read_bytes()).hexdigest()==v['sha256']
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',26);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
bg=(44,46,49)
def sheet(name,title,rows,footer,w=470,h=670):
 im=Image.new('RGB',(2*w+60,len(rows)*(h+40)+110),bg);d=ImageDraw.Draw(im)
 d.text((20,12),title,font=font,fill='white')
 for row,items in enumerate(rows):
  for col,(path,label) in enumerate(items):
   x=20+col*(w+20);y=55+row*(h+40);d.text((x,y),label,font=small,fill='white')
   p=Image.open(path).convert('RGBA');p.thumbnail((w,h),Image.Resampling.LANCZOS)
   im.paste(p,(x+(w-p.width)//2,y+32+(h-p.height)//2),p)
 d.text((20,im.height-28),footer,font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16),fill=(225,225,225))
 im.save(OUT/name,quality=94)
sheet('gold_patterns_red_blue_r17.jpg','Cataphract / golden-yellow painted stripes',
 [[(OUT/'frames'/f'{pat}_red.png',f'{title} / red team'),(OUT/'frames'/f'{pat}_blue.png',f'{title} / blue team')]
  for pat,title in [('chevrons','Chevrons'),('diagonal','Diagonal stripes')]],
 'Worn paint and original fittings retained; yellow bands stay outside the team mask.')
old=R/'art/cataphract/review/shield_stripes_r16'
oldrec=json.loads((old/'media_receipt.json').read_text())
for pat in ['chevrons','stripes']:
 p=old/'frames'/f'{pat}_red.png'
 v=next(v for v in oldrec['views'] if Path(v['path']).name==p.name)
 assert hashlib.sha256(p.read_bytes()).hexdigest()==v['sha256']
sheet('white_vs_gold_patterns_r17.jpg','Cataphract / white and golden-yellow options',
 [[(old/'frames/chevrons_red.png','White chevrons'),(OUT/'frames/chevrons_red.png','Golden-yellow chevrons')],
  [(old/'frames/stripes_red.png','White diagonal stripes'),(OUT/'frames/diagonal_red.png','Golden-yellow diagonal stripes')]],
 'Matched cameras and production lights; original white variants preserved.')
# Small shield proof: 60 pixels high and a nearest-neighbor 4x enlargement.
im=Image.new('RGB',(740,340),bg);d=ImageDraw.Draw(im);d.text((20,10),'Shield detail / 60px high and 4x',font=font,fill='white')
for i,pat in enumerate(['chevrons','diagonal']):
 p=Image.open(OUT/'frames'/f'{pat}_red.png').convert('RGBA');p=p.crop(p.getbbox());p.thumbnail((60,60),Image.Resampling.LANCZOS)
 x=30+i*360;im.paste(p,(x,130),p);large=p.resize((p.width*4,p.height*4),Image.Resampling.NEAREST);im.paste(large,(x+80,75),large)
 d.text((x,300),pat.title(),font=small,fill='white')
im.save(OUT/'gold_patterns_small_r17.jpg',quality=94)
files=['gold_patterns_red_blue_r17.jpg','white_vs_gold_patterns_r17.jpg','gold_patterns_small_r17.jpg']
(OUT/'composed_media.json').write_text(json.dumps({'scene_sha256':{v['pattern']:v['scene_sha256'] for v in receipt['views']},'images':{n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in files}},indent=2))
