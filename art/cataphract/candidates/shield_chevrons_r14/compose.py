import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_chevrons_r14';receipt=json.loads((OUT/'media_receipt.json').read_text());rec=json.loads((OUT/'manifest.json').read_text());assert rec['sha256']==receipt['scene_sha256']
for v in receipt['views']:assert hashlib.sha256((R/v['path']).read_bytes()).hexdigest()==v['sha256']
im=Image.new('RGB',(1120,890),(44,46,49));draw=ImageDraw.Draw(im);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
draw.text((20,12),'Cataphract shield / white chevrons and team color',font=font,fill='white')
for x,n,title in [(10,'red_shield','Red team'),(570,'blue_shield','Blue team')]:
 draw.text((x+20,48),title,font=font,fill='white');p=Image.open(OUT/'frames'/f'{n}.png').convert('RGBA');p.thumbnail((540,780),Image.Resampling.LANCZOS);im.paste(p,(x+(540-p.width)//2,85),p)
draw.text((20,850),'Original board, rim, wear and grip preserved; white paint is outside the team mask.',font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19),fill=(220,220,220));im.save(OUT/'shield_team_colors_r14.jpg',quality=93)
(OUT/'composed_media.json').write_text(json.dumps({'scene_sha256':rec['sha256'],'image':'shield_team_colors_r14.jpg','sha256':hashlib.sha256((OUT/'shield_team_colors_r14.jpg').read_bytes()).hexdigest()},indent=2))
