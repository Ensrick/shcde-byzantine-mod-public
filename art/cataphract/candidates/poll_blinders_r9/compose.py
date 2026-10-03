from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/poll_blinders_r9';BG=(45,47,50)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',25)
small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
def tile(name,size):
 im=Image.open(OUT/'frames'/(name+'.png')).convert('RGBA');im.thumbnail(size,Image.Resampling.LANCZOS)
 bg=Image.new('RGBA',size,(*BG,255));bg.alpha_composite(im,((size[0]-im.width)//2,(size[1]-im.height)//2));return bg.convert('RGB')
views=[('side','Side / curved eye blinder'),('front','Front / broader forehead'),('threequarter','Three-quarter / head coverage'),('poll','Top / two ear openings and filled poll')]
im=Image.new('RGB',(1440,1470),BG);d=ImageDraw.Draw(im)
for i,(key,label) in enumerate(views):
 x=(i%2)*720;y=(i//2)*720;d.text((x+15,y+8),label,font=font,fill='white');im.paste(tile('after_'+key,(720,670)),(x,y+43))
d.text((15,1443),'R9 static 3D review. Original rider, horse, neck and approved body spacing retained.',font=small,fill='white')
im.save(OUT/'head_blinders_r9.jpg',quality=94)
im=Image.new('RGB',(1440,2910),BG);d=ImageDraw.Draw(im)
for row,(key,label) in enumerate(views):
 for col,(prefix,caption) in enumerate([('before','R8 before'),('after','R9 candidate')]):
  x=col*720;y=row*720;d.text((x+15,y+8),caption+' / '+label,font=font,fill='white');im.paste(tile(prefix+'_'+key,(720,670)),(x,y+43))
d.text((15,2883),'Matched cameras and lighting. Lateral eye coverage is intentional. No sprite export or installation.',font=small,fill='white')
im.save(OUT/'head_blinders_before_after_r9.jpg',quality=94)
im=Image.new('RGB',(760,960),BG);d=ImageDraw.Draw(im)
d.text((20,12),'Complete mounted model / R9 head armor',font=font,fill='white');im.paste(tile('after_complete',(760,880)),(0,50))
d.text((20,936),'Single mounted rest; movement not yet checked.',font=small,fill='white');im.save(OUT/'mounted_blinders_r9.jpg',quality=94)
names=['head_blinders_r9.jpg','head_blinders_before_after_r9.jpg','mounted_blinders_r9.jpg']
(OUT/'composed_media.json').write_text(json.dumps({n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in names},indent=2))
print('Composed',*names)
