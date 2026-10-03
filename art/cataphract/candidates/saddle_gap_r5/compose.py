from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/saddle_gap_r5';BG=(45,47,50)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',23);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
def tile(name,size):
 im=Image.open(OUT/'frames'/(name+'.png')).convert('RGBA');im.thumbnail(size,Image.Resampling.LANCZOS)
 bg=Image.new('RGBA',size,(*BG,255));bg.alpha_composite(im,((size[0]-im.width)//2,(size[1]-im.height)//2));return bg.convert('RGB')
im=Image.new('RGB',(1400,1250),BG);d=ImageDraw.Draw(im)
for row,key in enumerate(('side','top')):
 for col,prefix in enumerate(('before','after')):
  x=col*700;y=row*600;im.paste(tile(prefix+'_horse_'+key,(700,560)),(x,y+35))
  d.text((x+14,y+5),('Before: continuous armor' if col==0 else 'After: open saddle gap')+' / '+key,font=font,fill='white')
d.text((14,1215),'Rider hidden in both rows to expose the opening. Saddle, blanket, horse and plate textures unchanged.',font=small,fill='white')
im.save(OUT/'horse_saddle_gap_before_after_r5.jpg',quality=94)
im=Image.new('RGB',(1320,1200),BG);d=ImageDraw.Draw(im)
for i,(name,label) in enumerate([('after_horse_front','Front armor'),('after_horse_back','Hind armor / tail split'),('after_full_threequarter','Complete mounted unit')]):
 if i<2:
  x=i*660;im.paste(tile(name,(660,530)),(x,35));d.text((x+14,5),label,font=font,fill='white')
 else:
  im.paste(tile(name,(700,600)),(310,590));d.text((325,565),label,font=font,fill='white')
im.save(OUT/'cataphract_front_hind_armor_r5.jpg',quality=94)
names=['horse_saddle_gap_before_after_r5.jpg','cataphract_front_hind_armor_r5.jpg']
(OUT/'composed_media.json').write_text(json.dumps({n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in names},indent=2))
print('Composed',*names)
