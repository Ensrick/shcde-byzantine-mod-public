import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_cross_border_r23';F=OUT/'frames'
for v in json.loads((OUT/'media_receipt.json').read_text())['views']:assert hashlib.sha256((R/v['path']).read_bytes()).hexdigest()==v['sha256']
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
def sheet(name,title,stages):
 im=Image.new('RGB',(1060,1540),(44,46,49));d=ImageDraw.Draw(im);d.text((20,12),title,font=font,fill='white')
 for row,(shape,label) in enumerate([('long_kite','Triangular kite'),('almond_kite','Almond kite')]):
  for col,(stage,team,text) in enumerate(stages):
   x=10+col*520;y=55+row*735;d.text((x+12,y),label+' / '+text,font=small,fill='white')
   p=Image.open(F/f'{shape}_{stage}_{team}.png').convert('RGBA');p.thumbnail((505,695),Image.Resampling.LANCZOS)
   im.paste(p,(x+(520-p.width)//2,y+33+(695-p.height)//2),p)
 im.save(OUT/name,quality=95)
sheet('cross_before_after_r23.jpg','Cross extended to shield borders',[('before','red','Before'),('after','red','Updated')])
sheet('cross_both_shapes_r23.jpg','Cataphract / border-to-border four-B crosses',[('after','red','Red team'),('after','blue','Blue team')])
(OUT/'composed_media.json').write_text(json.dumps({n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in ['cross_before_after_r23.jpg','cross_both_shapes_r23.jpg']},indent=2))
