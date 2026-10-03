from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/head_coverage_r8';BG=(45,47,50)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',25)
small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
def tile(name,size):
 im=Image.open(OUT/'frames'/(name+'.png')).convert('RGBA');im.thumbnail(size,Image.Resampling.LANCZOS)
 bg=Image.new('RGBA',size,(*BG,255));bg.alpha_composite(im,((size[0]-im.width)//2,(size[1]-im.height)//2));return bg.convert('RGB')
im=Image.new('RGB',(1440,2190),BG);d=ImageDraw.Draw(im)
for row,(key,label) in enumerate((('side','Side / cheeks and throat'),('front','Front / between ears'),('threequarter','Three-quarter / head and neck'))):
 for col,(prefix,caption) in enumerate((('before','Before / R7'),('after','After / R8'))):
  x=col*720;y=row*720;d.text((x+15,y+8),caption+' - '+label,font=font,fill='white')
  im.paste(tile(prefix+'_'+key,(720,670)),(x,y+43))
d.text((15,2165),'Fitted native 3D lamellar; original horse and rider preserved. Static review; no game export.',font=small,fill='white')
im.save(OUT/'head_coverage_before_after_r8.jpg',quality=94)
im=Image.new('RGB',(760,960),BG);d=ImageDraw.Draw(im)
d.text((20,12),'Complete mounted model / revised head armor',font=font,fill='white')
im.paste(tile('after_complete',(760,880)),(0,50));d.text((20,937),'R7 body gap and saddle/team blanket retained.',font=small,fill='white')
im.save(OUT/'mounted_head_armor_r8.jpg',quality=94)
names=['head_coverage_before_after_r8.jpg','mounted_head_armor_r8.jpg']
(OUT/'composed_media.json').write_text(json.dumps({n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in names},indent=2))
print('Composed',*names)
