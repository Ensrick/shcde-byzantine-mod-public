import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_stripes_r16';rec=json.loads((OUT/'media_receipt.json').read_text());manifest=json.loads((OUT/'manifest.json').read_text());assert rec['scene_sha256']==manifest['sha256']
for v in rec['views']:assert hashlib.sha256((R/v['path']).read_bytes()).hexdigest()==v['sha256']
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',25);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20);bg=(44,46,49)
def sheet(file,title,rows,w,h):
 im=Image.new('RGB',(2*w+60,len(rows)*(h+40)+110),bg);d=ImageDraw.Draw(im);d.text((20,12),title,font=font,fill='white')
 for row,items in enumerate(rows):
  for col,(n,label) in enumerate(items):
   x=20+col*(w+20);y=55+row*(h+40);d.text((x,y),label,font=small,fill=(225,225,225));p=Image.open(OUT/'frames'/f'{n}.png').convert('RGBA');p.thumbnail((w,h),Image.Resampling.LANCZOS);im.paste(p,(x+(w-p.width)//2,y+32+(h-p.height)//2),p)
 d.text((20,im.height-28),'Original worn surface and fittings retained; white paint stays outside the team mask.',font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17),fill=(225,225,225));im.save(OUT/file,quality=94)
sheet('diagonal_stripes_red_blue_r16.jpg','Cataphract / straight diagonal stripes',[ [('stripes_red','Red team'),('stripes_blue','Blue team')] ],520,740)
sheet('chevrons_vs_diagonal_stripes_r16.jpg','Cataphract / two shield patterns',[ [('chevrons_red','Chevron pattern'),('stripes_red','Straight diagonal stripes')] ],520,740)
sheet('diagonal_stripes_mounted_r16.jpg','Cataphract / diagonal stripe shield in context',[ [('stripes_red','Shield close-up'),('mounted_stripes','Mounted appearance')] ],600,740)
files=['diagonal_stripes_red_blue_r16.jpg','chevrons_vs_diagonal_stripes_r16.jpg','diagonal_stripes_mounted_r16.jpg'];(OUT/'composed_media.json').write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'images':{n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in files}},indent=2))
