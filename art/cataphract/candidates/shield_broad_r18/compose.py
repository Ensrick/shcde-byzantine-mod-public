import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_broad_r18'
receipt=json.loads((OUT/'media_receipt.json').read_text())
for v in receipt['views']:assert hashlib.sha256((R/v['path']).read_bytes()).hexdigest()==v['sha256']
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',26);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20);bg=(44,46,49)
def sheet(name,title,rows,footer,w=470,h=670):
 im=Image.new('RGB',(2*w+60,len(rows)*(h+40)+110),bg);d=ImageDraw.Draw(im);d.text((20,12),title,font=font,fill='white')
 for row,items in enumerate(rows):
  for col,(path,label) in enumerate(items):
   x=20+col*(w+20);y=55+row*(h+40);d.text((x,y),label,font=small,fill='white')
   p=Image.open(path).convert('RGBA');p.thumbnail((w,h),Image.Resampling.LANCZOS);im.paste(p,(x+(w-p.width)//2,y+32+(h-p.height)//2),p)
 d.text((20,im.height-28),footer,font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16),fill=(225,225,225));im.save(OUT/name,quality=94)
for color in ['gold','white']:
 sheet(f'broader_{color}_red_blue_r18.jpg',f'Cataphract / broader {color} bands',
  [[(OUT/'frames'/f'{pat}_{color}_red.png',f'{title} / red team'),(OUT/'frames'/f'{pat}_{color}_blue.png',f'{title} / blue team')]
   for pat,title in [('chevrons','Chevrons'),('diagonal','Straight diagonals')]],'Fewer bands; original proportions, worn paint and fittings retained.')
old=R/'art/cataphract/review/shield_gold_r17';oldrec=json.loads((old/'media_receipt.json').read_text())
for v in oldrec['views']:assert hashlib.sha256((R/v['path']).read_bytes()).hexdigest()==v['sha256']
sheet('narrow_vs_broad_r18.jpg','Cataphract / fewer, wider bands',
 [[(old/'frames/chevrons_red.png','Previous chevrons'),(OUT/'frames/chevrons_gold_red.png','Broader chevrons')],
  [(old/'frames/diagonal_red.png','Previous diagonals'),(OUT/'frames/diagonal_gold_red.png','Broader diagonals')]],'Chevron bands 31% wider; diagonal bands 71% wider; matched cameras/lights.')
im=Image.new('RGB',(740,340),bg);d=ImageDraw.Draw(im);d.text((20,10),'Broader bands / 60px shield and 4x',font=font,fill='white')
for i,pat in enumerate(['chevrons','diagonal']):
 p=Image.open(OUT/'frames'/f'{pat}_gold_red.png').convert('RGBA');p=p.crop(p.getbbox());p.thumbnail((60,60),Image.Resampling.LANCZOS);x=30+i*360;im.paste(p,(x,130),p)
 q=p.resize((p.width*4,p.height*4),Image.Resampling.NEAREST);im.paste(q,(x+80,75),q);d.text((x,300),pat.title(),font=small,fill='white')
im.save(OUT/'broader_small_r18.jpg',quality=94)
files=['broader_gold_red_blue_r18.jpg','broader_white_red_blue_r18.jpg','narrow_vs_broad_r18.jpg','broader_small_r18.jpg']
(OUT/'composed_media.json').write_text(json.dumps({'images':{n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in files}},indent=2))
