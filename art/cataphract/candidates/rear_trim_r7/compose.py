from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/rear_trim_r7';BG=(45,47,50)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',23)
small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
def tile(name,size):
 im=Image.open(OUT/'frames'/(name+'.png')).convert('RGBA');im.thumbnail(size,Image.Resampling.LANCZOS)
 bg=Image.new('RGBA',size,(*BG,255));bg.alpha_composite(im,((size[0]-im.width)//2,(size[1]-im.height)//2));return bg.convert('RGB')
checks=json.loads((OUT/'saved_checks.json').read_text())
im=Image.new('RGB',(1440,1090),BG);d=ImageDraw.Draw(im)
for col,(prefix,label) in enumerate((('before','Before: 210 mm gap'),('after','After: 241 mm gap / rear edge trimmed'))):
 x=col*720;d.text((x+15,10),label,font=font,fill='white')
 im.paste(tile(prefix+'_horse_side',(720,565)),(x,45))
 im.paste(tile(prefix+'_side_close',(720,410)),(x,640))
 d.text((x+15,615),'Matched close view of the saddle opening',font=small,fill='white')
d.text((15,1060),'Front armor, saddle and team blanket unchanged. Rider hidden here to show the gap.',font=small,fill='white')
im.save(OUT/'rear_gap_before_after_r7.jpg',quality=94)
im=Image.new('RGB',(1320,1200),BG);d=ImageDraw.Draw(im)
for i,(name,label) in enumerate((('after_horse_front','Front armor retained'),('after_horse_back','Rear hem and tail split retained'))):
 x=i*660;d.text((x+15,8),label,font=font,fill='white');im.paste(tile(name,(660,505)),(x,45))
d.text((325,565),'Complete mounted model / current rest',font=font,fill='white')
im.paste(tile('after_full_threequarter',(700,590)),(310,600))
im.save(OUT/'mounted_review_r7.jpg',quality=94)
names=['rear_gap_before_after_r7.jpg','mounted_review_r7.jpg']
(OUT/'composed_media.json').write_text(json.dumps({n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in names},indent=2))
print('Composed',*names)
