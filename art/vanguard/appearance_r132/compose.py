"""Two red-player equipped shields beside their actual face renders."""
import argparse
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ap=argparse.ArgumentParser();ap.add_argument('input',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args()
sheet=Image.new('RGB',(1400,920),(56,53,46));d=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
for i,(key,label) in enumerate([('flower_border','White flower — corrected border'),('crescent_star','Moon and star — corrected border')]):
 x=i*700;d.text((x+14,12),label,font=font,fill='white')
 for kind,left,width in [('body',x+10,360),('shield',x+385,295)]:
  im=Image.open(a.input/'review'/(key+'_'+kind+'.png')).convert('RGBA');box=im.getchannel('A').getbbox();assert box
  im=im.crop(box);im.thumbnail((width,840));sheet.paste(im,(left+(width-im.width)//2,60+(840-im.height)//2),im)
a.output.parent.mkdir(parents=True,exist_ok=True);sheet.save(a.output)
