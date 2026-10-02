from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE/'out';font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
def tile(file,size):
    im=Image.open(OUT/file).convert('RGBA');im.thumbnail(size);bg=Image.new('RGBA',size,(43,45,46,255));bg.alpha_composite(im,((size[0]-im.width)//2,(size[1]-im.height)//2));return bg.convert('RGB')
for name,view,size in [('head_comparison','head_side',(400,400)),('standing_comparison','threequarter',(400,466))]:
    w,h=size;sheet=Image.new('RGB',(2*w,h+76),(43,45,46));draw=ImageDraw.Draw(sheet);draw.text((14,10),'Sentinel — head aligned with chest',font=font,fill='white')
    for i,(which,label) in enumerate([('before','Before: looking across shoulder'),('after','After: level, forward gaze')]):sheet.paste(tile(which+'_'+view+'.png',size),(i*w,42));draw.text((i*w+14,h+46),label,font=font,fill='white')
    sheet.save(OUT/(name+'.png'))
