"""Pair native images without editing rendered helmet/body pixels."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import os,json
H=Path(__file__).resolve().parent;W=H/'_work/renders'
font=ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts/segoeui.ttf'),27)
def pair(names,labels,out,scale=1):
    images=[Image.open(W/n).convert('RGBA') for n in names]
    if scale!=1:images=[im.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST) for im in images]
    assert images[0].size==images[1].size
    w,h=images[0].size;canvas=Image.new('RGB',(w*2,h+55),(45,45,45));d=ImageDraw.Draw(canvas)
    for i,(im,label) in enumerate(zip(images,labels)):
        canvas.paste(im,(i*w,55),im);d.text((i*w+25,10),label,fill='white',font=font)
    assert not (H/out).exists();canvas.save(H/out)
for view,name in [('front_detail','armor_side_by_side.png'),('mounted','armor_full_body.png'),('weapon_side','armor_side.png'),('rear_detail','armor_rear.png')]:
    pair([f'after_{v}_{view}.png' for v in ['lamellar','scale']],['LAMELLAR — brighter steel helmet','SCALE — brighter steel helmet'],name)
for v in ['lamellar','scale']:
    pair([f'{stage}_{v}_front_detail.png' for stage in ['before','after']],['Before','Slightly brighter helmet'],f'{v}_before_after.png')
    for factor in [1,4]:
        pair([f'{stage}_{v}_game_density.png' for stage in ['before','after']],['Before','Brighter helmet'],f'{v}_native_{factor}x.png',factor)
print('Native review pairs saved; helmet pixels not repainted.')
