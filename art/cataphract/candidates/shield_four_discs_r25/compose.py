import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_four_discs_r25';F=OUT/'frames';OLD=R/'art/cataphract/review/shield_four_discs_r24'
for folder in [OUT,OLD]:
 for v in json.loads((folder/'media_receipt.json').read_text())['views']:assert hashlib.sha256((R/v['path']).read_bytes()).hexdigest()==v['sha256']
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
def sheet(name,title,items):
 im=Image.new('RGB',(1060,1540),(44,46,49));d=ImageDraw.Draw(im);d.text((20,12),title,font=font,fill='white')
 for i,(path,label) in enumerate(items):
  x=10+(i%2)*520;y=55+(i//2)*735;d.text((x+12,y),label,font=small,fill='white');p=Image.open(path).convert('RGBA');p.thumbnail((505,695),Image.Resampling.LANCZOS);im.paste(p,(x+(520-p.width)//2,y+33+(695-p.height)//2),p)
 im.save(OUT/name,quality=95)
shapes=[('long_kite','Triangular kite'),('almond_kite','Almond kite')]
sheet('discs_before_after_r25.jpg','Four-disc design only / smaller discs and narrower cross',[(p,label+' / '+version) for shape,label in shapes for p,version in [(OLD/'frames'/f'{shape}_red.png','Before'),(F/f'{shape}_red.png','Updated')]])
sheet('discs_smaller_red_blue_r25.jpg','Smaller four-disc design / B design unchanged',[(F/f'{shape}_{team}.png',label+' / '+team.capitalize()) for shape,label in shapes for team in ['red','blue']])
(OUT/'composed_media.json').write_text(json.dumps({n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in ['discs_before_after_r25.jpg','discs_smaller_red_blue_r25.jpg']},indent=2))
