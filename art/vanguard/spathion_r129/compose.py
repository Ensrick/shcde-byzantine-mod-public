"""Lay out real Cycles views without editing the rendered model or materials."""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ap=argparse.ArgumentParser();ap.add_argument('input',type=Path);ap.add_argument('output',type=Path)
a=ap.parse_args();font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
views=['front','three_quarter','side','back','grip','sheath']
for kit in ['rest_sword','rest_javelin']:
    sheet=Image.new('RGB',(1500,1070),(48,46,42));draw=ImageDraw.Draw(sheet)
    for i,name in enumerate(views):
        im=Image.open(a.input/kit/(name+'.png')).convert('RGBA');box=im.getchannel('A').getbbox();assert box
        im=im.crop(box);im.thumbnail((475,485))
        x=(i%3)*500;y=(i//3)*535
        sheet.paste(im,(x+(500-im.width)//2,y+35+(485-im.height)//2),im)
        draw.text((x+14,y+6),name.replace('_',' '),fill='white',font=font)
    a.output.mkdir(parents=True,exist_ok=True);sheet.save(a.output/(kit+'_angles.jpg'),quality=94)
