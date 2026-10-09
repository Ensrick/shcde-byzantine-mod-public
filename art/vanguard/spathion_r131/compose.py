"""Only equipped views: no isolated props in the author's review sheets."""
from pathlib import Path
import argparse
from PIL import Image,ImageDraw,ImageFont
ap=argparse.ArgumentParser();ap.add_argument('input',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args()
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
def sheet(name,entries):
 w,h=650,820;im=Image.new('RGB',(w*2,h*2),(47,45,41));d=ImageDraw.Draw(im)
 for i,(kit,view,label) in enumerate(entries):
  p=Image.open(a.input/kit/(view+'.png')).convert('RGBA');box=p.getchannel('A').getbbox();assert box
  p=p.crop(box);p.thumbnail((w-30,h-65));x=(i%2)*w;y=(i//2)*h
  im.paste(p,(x+(w-p.width)//2,y+50+(h-65-p.height)//2),p);d.text((x+14,y+12),label,font=font,fill='white')
 a.output.mkdir(parents=True,exist_ok=True);im.save(a.output/(name+'.jpg'),quality=96)
sheet('sheathed_on_character',[('rest_javelin',v,l) for v,l in [('sheath_front','Front — sword sheathed'),('sheath_outer_side','Outer side — sword sheathed'),('sheath_rear','Rear — sword sheathed'),('mouth_closeup','Guard and pommel clearance')]])
sheet('drawn_on_character',[('rest_sword',v,l) for v,l in [('drawn_front','Front — sword in hand'),('drawn_outer_side','Side — sword in hand'),('drawn_rear','Rear — sword in hand'),('drawn_grip','Hand and hilt close-up')]])
sheet('empty_sheath_on_character',[('rest_sword',v,l) for v,l in [('sheath_front','Front — empty sheath'),('sheath_outer_side','Outer side — empty sheath'),('sheath_rear','Rear — empty sheath'),('mouth_closeup','Empty sheath mouth')]])
