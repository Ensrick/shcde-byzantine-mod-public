"""Review sheets made only from the actual Blender renders."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/varangian_limbs_r2'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
def tile(name,size):
 im=Image.open(OUT/'frames'/f'{name}.png').convert('RGBA');im.thumbnail(size,Image.Resampling.LANCZOS)
 bg=Image.new('RGBA',size,(45,47,50,255));bg.alpha_composite(im,((size[0]-im.width)//2,(size[1]-im.height)//2))
 return bg.convert('RGB')
im=Image.new('RGB',(1200,1550),(45,47,50));d=ImageDraw.Draw(im)
for i,(key,label) in enumerate(zip(('front','right','back','threequarter'),('Front','Right side','Back','Three-quarter'))):
 x=(i%2)*600;y=(i//2)*755
 im.paste(tile('full_'+key,(600,730)),(x,y+30));d.text((x+15,y+2),label,font=font,fill='white')
d.text((14,1525),'Varangian limb armor and gloves; darker steel mace. Static review candidate.',font=small,fill='white')
im.save(OUT/'cataphract_varangian_limbs_angles_r2.jpg',quality=94)
im=Image.new('RGB',(1280,1690),(45,47,50));d=ImageDraw.Draw(im)
for row,prefix in enumerate(('before','after')):
 top=row*835;d.text((16,top+2),'Before: exposed underlayers' if row==0 else 'After: matching bracers and glove coverings',font=font,fill='white')
 for col,key in enumerate(('front','right')):
  im.paste(tile(prefix+'_sleeve_'+key,(640,800)),(640*col,top+35))
d.text((16,1668),'Shield and cloak hidden in both rows to expose the sleeve joins. Pose and fist unchanged.',font=small,fill='white')
im.save(OUT/'cataphract_sleeve_before_after_r2.jpg',quality=94)
im=Image.new('RGB',(1280,945),(45,47,50));d=ImageDraw.Draw(im)
for i,(key,label) in enumerate((('mace_dark_steel','Non-gilded: dark steel'),('mace_original_gold','Retained original gold finish'))):
 im.paste(tile(key,(640,900)),(i*640,35));d.text((i*640+15,3),label,font=font,fill='white')
im.save(OUT/'cataphract_mace_steel_gold_r2.jpg',quality=94)
names=['cataphract_varangian_limbs_angles_r2.jpg','cataphract_sleeve_before_after_r2.jpg','cataphract_mace_steel_gold_r2.jpg']
(OUT/'composed_media.json').write_text(json.dumps({n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in names},indent=2))
print('Composed',*names)
