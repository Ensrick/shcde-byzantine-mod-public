from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/varangian_barding_r4'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',23);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
BG=(45,47,50)
def tile(name,size):
 im=Image.open(OUT/'frames'/(name+'.png')).convert('RGBA');im.thumbnail(size,Image.Resampling.LANCZOS)
 bg=Image.new('RGBA',size,(*BG,255));bg.alpha_composite(im,((size[0]-im.width)//2,(size[1]-im.height)//2));return bg.convert('RGB')
im=Image.new('RGB',(1400,650),BG);d=ImageDraw.Draw(im)
for i,(name,label) in enumerate([('before_horse_threequarter','Before: simple plate grid'),('after_horse_threequarter','After: original Varangian lamellar textures')]):
 im.paste(tile(name,(700,590)),(i*700,38));d.text((i*700+14,5),label,font=font,fill='white')
d.text((14,625),'Rider hidden for this comparison; horse armor geometry, camera and lights are unchanged.',font=small,fill='white')
im.save(OUT/'horse_lamellar_before_after_r4.jpg',quality=94)
im=Image.new('RGB',(1500,950),BG);d=ImageDraw.Draw(im)
for i,(key,label) in enumerate([('threequarter','Three-quarter'),('side','Side'),('back','Back / tail split')]):
 im.paste(tile('after_full_'+key,(500,870)),(i*500,38));d.text((i*500+14,5),label,font=font,fill='white')
d.text((14,915),'Static review: original plates, worn steel and normal detail; source-calibrated plate scale.',font=small,fill='white')
im.save(OUT/'cataphract_varangian_horse_angles_r4.jpg',quality=94)
im=Image.new('RGB',(800,470),BG);d=ImageDraw.Draw(im)
original=Image.open(R/'art/varangian/gear/_source/nordwar_armour/textures/Torso_albedo.jpeg').crop((560,846,1012,1133)).convert('RGB')
im.paste(original,(15,55));d.text((15,12),'Original Varangian plate crop',font=font,fill='white')
im.paste(tile('after_native_threequarter',(256,256)),(510,65));d.text((492,12),'Sprite-scale inspection',font=font,fill='white')
d.text((15,370),'Measured on original source: 26.6 mm plate width / 67.0 mm row height.',font=small,fill='white')
d.text((15,400),'Same source patch for albedo, metalness, roughness and normal maps.',font=small,fill='white')
d.text((510,330),'57.37 px/m; 30-degree camera',font=small,fill='white')
im.save(OUT/'lamellar_source_and_native_r4.jpg',quality=94)
paths=['horse_lamellar_before_after_r4.jpg','cataphract_varangian_horse_angles_r4.jpg','lamellar_source_and_native_r4.jpg']
(OUT/'composed_media.json').write_text(json.dumps({p:hashlib.sha256((OUT/p).read_bytes()).hexdigest() for p in paths},indent=2))
print('Composed',*paths)
