import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_emblems_r19'
receipt=json.loads((OUT/'media_receipt.json').read_text())
for v in receipt['views']:assert hashlib.sha256((R/v['path']).read_bytes()).hexdigest()==v['sha256']
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',26);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20);bg=(44,46,49)
im=Image.new('RGB',(1000,1530),bg);d=ImageDraw.Draw(im);d.text((20,12),'Cataphract / existing Hoplite shield emblems',font=font,fill='white')
for row,(pat,title) in enumerate([('chi_rho','Chi-Rho'),('cross_bs','Cross with four Bs')]):
 for col,team in enumerate(['red','blue']):
  x=20+col*490;y=55+row*710;d.text((x,y),title+' / '+team+' team',font=small,fill='white')
  p=Image.open(OUT/'frames'/f'{pat}_{team}.png').convert('RGBA');p.thumbnail((470,670),Image.Resampling.LANCZOS);im.paste(p,(x+(470-p.width)//2,y+32+(670-p.height)//2),p)
d.text((20,1502),'Source symbols reused; original shield wear and fittings retained; fixed gold over team color.',font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16),fill=(225,225,225))
im.save(OUT/'hoplite_emblems_red_blue_r19.jpg',quality=94)
proof=Image.new('RGB',(740,340),bg);d=ImageDraw.Draw(proof);d.text((20,10),'Emblems / 60px shield and 4x',font=font,fill='white')
for i,(pat,title) in enumerate([('chi_rho','Chi-Rho'),('cross_bs','Cross with four Bs')]):
 p=Image.open(OUT/'frames'/f'{pat}_red.png').convert('RGBA');p=p.crop(p.getbbox());p.thumbnail((60,60),Image.Resampling.LANCZOS);x=30+i*360;proof.paste(p,(x,130),p)
 q=p.resize((p.width*4,p.height*4),Image.Resampling.NEAREST);proof.paste(q,(x+80,75),q);d.text((x,300),title,font=small,fill='white')
proof.save(OUT/'hoplite_emblems_small_r19.jpg',quality=94)
broad=R/'art/cataphract/review/shield_broad_r18'
broadrec=json.loads((broad/'media_receipt.json').read_text())
for v in broadrec['views']:assert hashlib.sha256((R/v['path']).read_bytes()).hexdigest()==v['sha256']
gallery=Image.new('RGB',(1000,1530),bg);d=ImageDraw.Draw(gallery);d.text((20,12),'Cataphract / four gold shield options',font=font,fill='white')
items=[(broad/'frames/chevrons_gold_red.png','Broader chevrons'),(broad/'frames/diagonal_gold_red.png','Broader straight diagonals'),(OUT/'frames/chi_rho_red.png','Hoplite Chi-Rho'),(OUT/'frames/cross_bs_red.png','Hoplite cross with four Bs')]
for i,(path,label) in enumerate(items):
 x=20+(i%2)*490;y=55+(i//2)*710;d.text((x,y),label,font=small,fill='white')
 p=Image.open(path).convert('RGBA');p.thumbnail((470,670),Image.Resampling.LANCZOS);gallery.paste(p,(x+(470-p.width)//2,y+32+(670-p.height)//2),p)
d.text((20,1502),'Golden motifs remain fixed; shield background uses team color. Original wear and fittings retained.',font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16),fill=(225,225,225))
gallery.save(OUT/'four_gold_options_r18_r19.jpg',quality=94)
(OUT/'composed_media.json').write_text(json.dumps({'images':{n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in ['hoplite_emblems_red_blue_r19.jpg','hoplite_emblems_small_r19.jpg','four_gold_options_r18_r19.jpg']}},indent=2))
