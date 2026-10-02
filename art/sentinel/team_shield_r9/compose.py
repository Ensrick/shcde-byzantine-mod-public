from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE/'out'
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
def pair(name,files,labels):
    ims=[Image.open(OUT/p).convert('RGBA') for p in files];w=max(i.width for i in ims);h=max(i.height for i in ims)
    sheet=Image.new('RGB',(w*len(ims),h+44),(24,24,28));d=ImageDraw.Draw(sheet)
    for n,(im,label) in enumerate(zip(ims,labels)):sheet.paste(im,(n*w,44),im);d.text((n*w+12,12),label,font=font,fill='white')
    sheet.save(OUT/name)
pair('paint_comparison.png',['before_back.png','red_back.png'],['Previous wood face','Team paint; steel preserved'])
pair('team_full.png',['red_back.png','blue_back.png'],['Red team','Blue team'])
pair('team_close.png',['red_close.png','blue_close.png'],['Red paint','Blue paint'])
pair('team_threequarter.png',['red_threequarter.png','blue_threequarter.png'],['Red team','Blue team'])
pair('selection_labeled.png',['selection.png'],['Paint region: 114 faces / 89 verts'])
ims=[]
for color in ['red','blue']:
    im=Image.open(OUT/f'{color}_native.png').convert('RGBA');bbox=im.getchannel('A').getbbox();assert bbox
    ims.append(im.crop(bbox))
cw=max(im.width*5+36 for im in ims);ch=max(im.height*4+60 for im in ims)
native=Image.new('RGB',(cw*2,ch),(24,24,28));d=ImageDraw.Draw(native)
for n,(color,im) in enumerate(zip(['red','blue'],ims)):
    large=im.resize((im.width*4,im.height*4),Image.Resampling.NEAREST)
    native.paste(large,(n*cw+im.width+24,50),large);d.text((n*cw+12,10),f'{color.title()} native / 4x',font=font,fill='white')
    native.paste(im,(n*cw+12,50),im)
native.save(OUT/'native_strip.png')
