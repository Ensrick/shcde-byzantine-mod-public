from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE/'out';font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
def tile(path,size):
    im=Image.open(path).convert('RGBA');im.thumbnail(size);bg=Image.new('RGBA',size,(43,45,46,255));bg.alpha_composite(im,((size[0]-im.width)//2,(size[1]-im.height)//2));return bg.convert('RGB')
sheet=Image.new('RGB',(800,526),(43,45,46));draw=ImageDraw.Draw(sheet)
draw.text((14,7),'Sentinel — relaxed upright standing',font=font,fill='white')
for i,(which,label) in enumerate([('before','Before: archer stance'),('after','After: upright, arms lowered')]):sheet.paste(tile(OUT/(which+'_front.png'),(400,466)),(i*400,32));draw.text((i*400+14,502),label,font=font,fill='white')
sheet.save(OUT/'standing_comparison.png')
for view in ['game','close']:
    files=sorted(OUT.glob(view+'_*.png'))
    if not files:continue
    frames=[tile(p,(360,440)).quantize(colors=128) for p in files]
    frames[0].save(OUT/(view+'_idle.gif'),save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=True)
