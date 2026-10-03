import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_no_boss_r20'
rec=json.loads((OUT/'media_receipt.json').read_text());old=R/'art/cataphract/review/shield_emblems_r19';before=json.loads((old/'media_receipt.json').read_text())
for v in rec['views']+before['views']:assert hashlib.sha256((R/v['path']).read_bytes()).hexdigest()==v['sha256']
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',26);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20);bg=(44,46,49)
def sheet(name,title,rows):
 im=Image.new('RGB',(1000,1530),bg);d=ImageDraw.Draw(im);d.text((20,12),title,font=font,fill='white')
 for row,items in enumerate(rows):
  for col,(path,label) in enumerate(items):
   x=20+col*490;y=55+row*710;d.text((x,y),label,font=small,fill='white');p=Image.open(path).convert('RGBA');p.thumbnail((470,670),Image.Resampling.LANCZOS);im.paste(p,(x+(470-p.width)//2,y+32+(670-p.height)//2),p)
 d.text((20,1502),'Central steel boss and front boss rivets removed; paint, worn surface and edge fittings retained.',font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16),fill=(225,225,225));im.save(OUT/name,quality=94)
sheet('emblems_without_boss_red_blue_r20.jpg','Cataphract / unobstructed shield emblems',[[ (OUT/'frames'/f'{pat}_red.png',title+' / red team'),(OUT/'frames'/f'{pat}_blue.png',title+' / blue team')] for pat,title in [('chi_rho','Chi-Rho'),('cross_bs','Cross with four Bs')]])
sheet('boss_before_after_r20.jpg','Cataphract / central boss removed',[[ (old/'frames'/f'{pat}_red.png',title+' / before'),(OUT/'frames'/f'{pat}_red.png',title+' / after')] for pat,title in [('chi_rho','Chi-Rho'),('cross_bs','Cross with four Bs')]])
sheet('no_boss_quarter_r20.jpg','Cataphract / front and quarter views',[[ (OUT/'frames'/f'{pat}_red.png',title+' / front'),(OUT/'frames'/f'{pat}_quarter.png',title+' / quarter')] for pat,title in [('chi_rho','Chi-Rho'),('cross_bs','Cross with four Bs')]])
(OUT/'composed_media.json').write_text(json.dumps({'images':{n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in ['emblems_without_boss_red_blue_r20.jpg','boss_before_after_r20.jpg','no_boss_quarter_r20.jpg']}},indent=2))
