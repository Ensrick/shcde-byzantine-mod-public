import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/front_split_r15';receipt=json.loads((OUT/'media_receipt.json').read_text());rec=json.loads((OUT/'manifest.json').read_text());assert rec['sha256']==receipt['scene_sha256']
for v in receipt['views']:assert hashlib.sha256((R/v['path']).read_bytes()).hexdigest()==v['sha256']
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
def sheet(file,title,items,w,h,footer):
 im=Image.new('RGB',(2*w+60,h+145),(44,46,49));d=ImageDraw.Draw(im);d.text((20,12),title,font=font,fill='white')
 for i,(name,label) in enumerate(items):
  x=20+(w+20)*i;d.text((x,52),label,font=small,fill=(225,225,225));p=Image.open(OUT/'frames'/f'{name}.png').convert('RGBA');p.thumbnail((w,h),Image.Resampling.LANCZOS);im.paste(p,(x+(w-p.width)//2,82+(h-p.height)//2),p)
 d.text((20,im.height-33),footer,font=small,fill=(225,225,225));im.save(OUT/file,quality=93)
sheet('front_split_before_after_r15.jpg','Cataphract / front armor opens at its real seam',[('before_front_close','Before: leather over continuous metal'),('after_front_close','After: independent leather-lined edges')],600,620,'Saved rest fit only; heavy-cloth movement has not been simulated.')
sheet('front_split_mounted_r15.jpg','Cataphract / front opening in the mounted outfit',[('after_full_front','Front'),('after_full_quarter','Three-quarter')],500,620,'Horse contour, rear closure and rider fit retained; author review pending.')
files=['front_split_before_after_r15.jpg','front_split_mounted_r15.jpg']
(OUT/'composed_media.json').write_text(json.dumps({'scene_sha256':rec['sha256'],'images':{n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in files}},indent=2))
