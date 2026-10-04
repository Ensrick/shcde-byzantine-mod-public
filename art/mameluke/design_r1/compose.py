from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE/'review'
receipt=json.loads((OUT/'media_receipt.json').read_text());manifest=json.loads((HERE/'manifest.json').read_text());assert receipt['scene_sha256']==manifest['candidate_sha256']
for v in receipt['views']:
 p=HERE.parents[2]/v['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==v['sha256'],p
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23);bold=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',28)
sheet=Image.new('RGB',(1260,1560),(38,41,47));d=ImageDraw.Draw(sheet);d.text((25,20),'Mameluke — first mounted armor design',font=bold,fill='white')
for i,(name,title) in enumerate([('front','Front'),('threequarter','Three-quarter'),('left','Left side'),('rear','Rear')]):
 im=Image.open(OUT/f'{name}.png').convert('RGBA');im.thumbnail((590,670),Image.Resampling.LANCZOS);x=20+(i%2)*620;y=90+(i//2)*730;sheet.paste(im,(x+(600-im.width)//2,y),im);d.text((x+20,y+670),title,font=font,fill=(230,230,228))
d.text((25,1530),'Static prototype; original pose preserved. Weapons and horse finish remain provisional.',font=font,fill=(190,195,202));sheet.save(OUT/'mameluke_design_four_views.jpg',quality=94)
sheet=Image.new('RGB',(1400,820),(38,41,47));d=ImageDraw.Draw(sheet)
for i,(name,label) in enumerate([('armor_detail','Scale armor, sash and Seljuk helmet'),('blue_team','Blue cloth / shield preview')]):
 im=Image.open(OUT/f'{name}.png').convert('RGBA');im.thumbnail((690,745),Image.Resampling.LANCZOS);sheet.paste(im,(i*700+(700-im.width)//2,50),im);d.text((i*700+20,12),label,font=font,fill='white')
sheet.save(OUT/'armor_and_team_color.jpg',quality=94)
print('Composed two review sheets.')
