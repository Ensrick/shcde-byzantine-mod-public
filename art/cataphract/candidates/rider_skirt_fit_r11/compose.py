"""Review layout only: no sprite painting, geometry edits or generated art."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/rider_skirt_fit_r11';FR=OUT/'frames'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',26);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19);BG=(45,47,50)
def panel(file,size):
 im=Image.open(FR/file).convert('RGBA');im.thumbnail(size,Image.Resampling.LANCZOS);p=Image.new('RGB',size,BG);p.paste(im,((size[0]-im.width)//2,(size[1]-im.height)//2),im);return p
def sheet(name,title,rows,w=660,h=660,footer='Saved rest fit; motion and author review pending.'):
 im=Image.new('RGB',(w*2+60,(h+42)*len(rows)+110),BG);d=ImageDraw.Draw(im);d.text((20,14),title,font=font,fill='white')
 for r,row in enumerate(rows):
  for col,(file,label) in enumerate(row):
   x=20+col*(w+20);y=60+r*(h+42);d.text((x,y),label,font=small,fill=(218,220,222));im.paste(panel(file,(w,h)),(x,y+32))
 d.text((20,im.height-32),footer,font=small,fill=(220,220,222));im.save(OUT/name,quality=92)
sheet('skirt_fit_before_after_r11.jpg','Cataphract / trousers clear the padded skirt',[[('before_hip_right.png','Before — right flank'),('after_hip_right.png','After — same camera')],[('before_hip_quarter.png','Before — three-quarter'),('after_hip_quarter.png','After — lifted skirt, reduced upper-thigh bulk')]])
sheet('skirt_fit_left_back_r11.jpg','Fit diagnostics / shield and cloak hidden for these views',[[('before_hip_left_diagnostic.png','Before — left side'),('after_hip_left_diagnostic.png','After — left side')],[('before_hip_back_diagnostic.png','Before — rear'),('after_hip_back_diagnostic.png','After — rear')]])
sheet('mounted_skirt_fit_r11.jpg','Cataphract / complete mounted outfit',[[('after_mounted_front.png','Front'),('after_mounted_side.png','Right side')],[('after_mounted.png','Three-quarter'),('after_mounted_back.png','Back')]],w=490,h=575)
sheet('identified_regions_r11.jpg','Source surface identification / diagnostic colors only',[[('selection_f3.png','Front: cloth panels, trousers, inner skirt'),('selection_f1.png','Right flank: original crossing visible')]],w=660,h=660,footer='Source diagnostic, not final materials; existing UVs and team shaders preserved.')
hashes={n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in ['skirt_fit_before_after_r11.jpg','skirt_fit_left_back_r11.jpg','mounted_skirt_fit_r11.jpg','identified_regions_r11.jpg']}
(OUT/'composed_media.json').write_text(json.dumps(hashes,indent=2));print(json.dumps(hashes,indent=2))
