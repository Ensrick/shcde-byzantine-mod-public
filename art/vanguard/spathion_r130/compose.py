"""Arrange actual rendered equipment views without painting/modifying them."""
from pathlib import Path
import argparse
from PIL import Image,ImageDraw,ImageFont
ap=argparse.ArgumentParser();ap.add_argument('input',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args()
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
def sheet(name,entries,cols,cell):
 w,h=cell;rows=(len(entries)+cols-1)//cols;im=Image.new('RGB',(w*cols,h*rows),(47,45,41));d=ImageDraw.Draw(im)
 for i,(kit,view,label) in enumerate(entries):
  p=Image.open(a.input/kit/(view+'.png')).convert('RGBA');box=p.getchannel('A').getbbox();assert box
  p=p.crop(box);p.thumbnail((w-30,h-65));x=(i%cols)*w;y=(i//cols)*h
  im.paste(p,(x+(w-p.width)//2,y+50+(h-65-p.height)//2),p);d.text((x+14,y+12),label,font=font,fill='white')
 a.output.mkdir(parents=True,exist_ok=True);im.save(a.output/(name+'.jpg'),quality=96)
sheet('sword_angles', [('rest_sword','sword_broad_face','Broad blade face'),('rest_sword','sword_oblique','Oblique'),('rest_sword','sword_edge','Edge profile'),('rest_sword','sword_hilt','Hilt close-up')],2,(650,800))
sheet('empty_sheath', [('rest_sword','isolated_sheath_face','Empty sheath — face'),('rest_sword','isolated_sheath_side','Empty sheath — side')],2,(550,1050))
sheet('sword_in_sheath', [('rest_javelin','sheath_front','Sheathed — front, shield hidden'),('rest_javelin','sheath_outer_side','Sheathed — outer side'),('rest_javelin','isolated_sheath_face','Complete sheathed sword'),('rest_javelin','mouth_closeup','Mouth and hilt close-up')],2,(650,820))
sheet('equipped_javelin', [('rest_javelin','equipped_unobstructed','Javelin pose — shield hidden')],1,(850,1100))
