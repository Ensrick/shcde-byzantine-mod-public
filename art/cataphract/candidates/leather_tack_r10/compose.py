from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/leather_tack_r10';BG=(45,47,50)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',25);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
def tile(name,size):
 im=Image.open(OUT/'frames'/(name+'.png')).convert('RGBA');im.thumbnail(size,Image.Resampling.LANCZOS)
 bg=Image.new('RGBA',size,(*BG,255));bg.alpha_composite(im,((size[0]-im.width)//2,(size[1]-im.height)//2));return bg.convert('RGB')
im=Image.new('RGB',(1440,1450),BG);d=ImageDraw.Draw(im)
for col,(key,label) in enumerate([('after_head_side_red','Leather blinders / team bridle and reins'),('after_head_front_red','Front / harness over preserved head armor')]):
 x=col*720;d.text((x+15,8),label,font=font,fill='white');im.paste(tile(key,(720,670)),(x,43))
d.text((15,725),'Brown leather binding along the lower front and hind armor skirts',font=font,fill='white')
im.paste(tile('after_hem',(1440,650)),(0,767));d.text((15,1423),'Source rider leather atlas reused in 3D; original armor geometry and body spacing retained.',font=small,fill='white')
im.save(OUT/'leather_tack_r10.jpg',quality=94)
im=Image.new('RGB',(1440,1450),BG);d=ImageDraw.Draw(im)
for col,(key,label) in enumerate([('after_head_side_red','Bridle / red team shader'),('after_head_side_blue','Bridle / blue team shader')]):
 x=col*720;d.text((x+15,8),label,font=font,fill='white');im.paste(tile(key,(720,670)),(x,43))
d.text((15,725),'Bridle-only material ID / white = team region',font=font,fill='white');im.paste(tile('after_bridle_material_id',(720,670)),(0,768))
d.text((735,725),'Reduced full-model preview / 96px tall',font=font,fill='white')
native=Image.open(OUT/'frames/after_full_red.png').convert('RGBA');bounds=native.getbbox()
if bounds:native=native.crop(bounds)
native.thumbnail((96,96),Image.Resampling.LANCZOS)
for x,mult in [(775,1),(935,4)]:
 n=native.resize((native.width*mult,native.height*mult),Image.Resampling.NEAREST);bg=Image.new('RGBA',n.size,(*BG,255));bg.alpha_composite(n)
 im.paste(bg.convert('RGB'),(x,870))
d.text((735,1335),'Existing outfit stays red in this bridle-only proof.',font=small,fill='white')
d.text((735,1370),'Blinders, reins and hem are excluded from team tint.',font=small,fill='white')
im.save(OUT/'bridle_team_colors_r10.jpg',quality=94)
im=Image.new('RGB',(760,1010),BG);d=ImageDraw.Draw(im);d.text((20,12),'Cataphract / leather tack and skirt edging',font=font,fill='white')
im.paste(tile('after_full_red',(760,900)),(0,55));d.text((20,980),'Static 3D review; motion and sprite export pending.',font=small,fill='white');im.save(OUT/'mounted_leather_tack_r10.jpg',quality=94)
im=Image.new('RGB',(1520,1010),BG);d=ImageDraw.Draw(im)
for col,(key,label) in enumerate([('after_full_side','Complete side / reins and lower hem'),('after_full_back','Complete rear / split and skirt edging')]):
 x=col*760;d.text((x+15,12),label,font=font,fill='white');im.paste(tile(key,(760,900)),(x,55))
d.text((20,980),'R9 head coverage, R8 neck armor, accepted body gap and saddle blanket remain unchanged.',font=small,fill='white')
im.save(OUT/'leather_tack_side_back_r10.jpg',quality=94)
im=Image.new('RGB',(1440,1270),BG);d=ImageDraw.Draw(im)
for col,(prefix,label) in enumerate([('before','R9 before'),('after','R10 leather tack')]):
 x=col*720;d.text((x+15,8),label+' / head',font=font,fill='white');im.paste(tile(prefix+'_head_side'+('_red' if prefix=='after' else ''),(720,670)),(x,43))
 d.text((x+15,725),label+' / lower hem',font=font,fill='white');im.paste(tile(prefix+'_hem',(720,470)),(x,767))
im.save(OUT/'leather_tack_before_after_r10.jpg',quality=94)
names=['leather_tack_r10.jpg','bridle_team_colors_r10.jpg','mounted_leather_tack_r10.jpg','leather_tack_side_back_r10.jpg','leather_tack_before_after_r10.jpg']
(OUT/'composed_media.json').write_text(json.dumps({n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in names},indent=2));print('Composed',*names)
