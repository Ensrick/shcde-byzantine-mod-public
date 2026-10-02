from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE/'out';font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
def tile(path):
    im=Image.open(path).convert('RGBA');im.thumbnail((400,466));bg=Image.new('RGBA',(400,466),(43,45,46,255));bg.alpha_composite(im,((400-im.width)//2,(466-im.height)//2));return bg.convert('RGB')
for view in ['side','front']:
    sheet=Image.new('RGB',(800,526),(43,45,46));draw=ImageDraw.Draw(sheet);draw.text((14,7),'Sentinel — reset to neutral source stance',font=font,fill='white')
    for i,(path,label) in enumerate([(HERE.parent/'relaxed_r5/out'/('after_'+view+'.png'),'Rejected: adapted idle'),(OUT/('after_'+view+'.png'),'Reset: neutral body, original idle arms')]):sheet.paste(tile(path),(400*i,32));draw.text((400*i+14,502),label,font=font,fill='white')
    sheet.save(OUT/(view+'_comparison.png'))
