"""Label and arrange verified Blender renders; no pixel retouching."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/turnaround_r15';rec=json.loads((OUT/'media_receipt.json').read_text())
for v in rec['views']:assert hashlib.sha256((R/v['path']).read_bytes()).hexdigest()==v['sha256']
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',28);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
index={v['name']:v for v in rec['views']};outputs={}
def sheet(name,title,names,w,h):
 im=Image.new('RGB',(2*w+60,2*(h+46)+120),(45,47,50));d=ImageDraw.Draw(im);d.text((20,15),title,font=font,fill='white')
 for i,n in enumerate(names):
  v=index[n];x=20+(i%2)*(w+20);y=64+(i//2)*(h+46);d.text((x,y),v['label'],font=small,fill=(225,225,225));p=Image.open(R/v['path']).convert('RGBA');p.thumbnail((w,h),Image.Resampling.LANCZOS);im.paste(p,(x+(w-p.width)//2,y+35+(h-p.height)//2),p)
 d.text((20,im.height-30),'R15 saved rest • 3D render • steel / mace / bay horse • motion and deeper team colors pending',font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18),fill=(220,220,220));im.save(OUT/name,quality=94);outputs[name]=hashlib.sha256((OUT/name).read_bytes()).hexdigest()
sheet('cataphract_front_and_sides_r15.jpg','Cataphract / complete close-up views', ['full_0','full_1','full_2','full_7'],760,860)
sheet('cataphract_back_and_sides_r15.jpg','Cataphract / rear and left-side views', ['full_4','full_3','full_6','full_5'],760,860)
sheet('cataphract_rider_closeups_r15.jpg','Cataphract / rider, armor, grip and cloak', ['rider_0','rider_2','rider_4','rider_6'],740,780)
sheet('cataphract_horse_closeups_r15.jpg','Cataphract / horse armor, seams and harness', ['horse_0','horse_1','horse_4','horse_6'],840,690)
(OUT/'composed_media.json').write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'images':outputs},indent=2));print('Four close-up sheets created.')
