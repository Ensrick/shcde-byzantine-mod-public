from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/saddle_fit_r6';BG=(45,47,50)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',23);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
def tile(name,size):
 im=Image.open(OUT/'frames'/(name+'.png')).convert('RGBA');im.thumbnail(size,Image.Resampling.LANCZOS)
 bg=Image.new('RGBA',size,(*BG,255));bg.alpha_composite(im,((size[0]-im.width)//2,(size[1]-im.height)//2));return bg.convert('RGB')
im=Image.new('RGB',(1400,1250),BG);d=ImageDraw.Draw(im)
for row,key in enumerate(('side','top')):
 for col,prefix in enumerate(('before','after')):
  x=col*700;y=row*600;im.paste(tile(prefix+'_horse_'+key,(700,560)),(x,y+35))
  d.text((x+14,y+5),('Before: large saddle gap' if col==0 else 'After: narrow gap / curved saddle')+' / '+key,font=font,fill='white')
d.text((14,1215),'Rider hidden to show the armor and saddle. Horse skin and Varangian plate textures retained.',font=small,fill='white')
im.save(OUT/'horse_gap_and_saddle_r6.jpg',quality=94)
im=Image.new('RGB',(1320,1200),BG);d=ImageDraw.Draw(im)
for i,(name,label) in enumerate([('after_horse_front','Front / shoulder coverage'),('after_horse_back','Rear armor to saddle / tail parting'),('after_full_threequarter','Complete mounted unit')]):
 if i<2:
  x=i*660;im.paste(tile(name,(660,530)),(x,35));d.text((x+14,5),label,font=font,fill='white')
 else:
  im.paste(tile(name,(700,600)),(310,590));d.text((325,565),label,font=font,fill='white')
im.save(OUT/'cataphract_model_r6.jpg',quality=94)
im=Image.new('RGB',(1400,1100),BG);d=ImageDraw.Draw(im)
rows=[('before_saddle_close','Before: block saddle / cream blanket'),('after_saddle_close_red','After: curved saddle / red team blanket'),('after_saddle_close_blue','Blue team blanket / leather stays brown'),('after_saddle_blanket_id','Native 3D blanket ID / white = team region')]
for i,(name,label) in enumerate(rows):
 x=(i%2)*700;y=(i//2)*530;im.paste(tile(name,(700,480)),(x,y+35));d.text((x+14,y+5),label,font=font,fill='white')
d.text((14,1070),'Team color is assigned to the cloth material on the model. The leather and metal are excluded.',font=small,fill='white')
im.save(OUT/'saddle_team_colour_r6.jpg',quality=94)
names=['horse_gap_and_saddle_r6.jpg','cataphract_model_r6.jpg','saddle_team_colour_r6.jpg']
(OUT/'composed_media.json').write_text(json.dumps({n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in names},indent=2))
print('Composed',*names)
