"""Label native renders using one shared crop/scale; never recolour the pixels."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
O=Path(__file__).resolve().parent
manifest=json.loads((O/'manifest.json').read_text())
coats=manifest['coats'];labels={'IronGrey':'Iron Grey'}
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
title=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',31)
small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
files={}
for view in ('front_flank','rear_flank'):
 images=[Image.open(O/'frames'/(coat+'_'+view+'.png')).convert('RGBA') for coat in coats]
 bounds=[im.getchannel('A').getbbox() for im in images];assert all(bounds)
 assert all(min(b[:2])>8 and max(b[2:])<792 for b in bounds),'Render clipped'
 crop=(min(b[0] for b in bounds)-12,min(b[1] for b in bounds)-12,max(b[2] for b in bounds)+12,max(b[3] for b in bounds)+12)
 w,h=crop[2]-crop[0],crop[3]-crop[1];cell=(480,610)
 scale=min((cell[0]-26)/w,(cell[1]-67)/h)
 size=(round(w*scale),round(h*scale))
 sheet=Image.new('RGB',(cell[0]*3,cell[1]*2+100),(224,222,215));d=ImageDraw.Draw(sheet)
 d.text((25,12),'Border Rider — six horse coats',font=title,fill=(30,33,37))
 d.text((26,56),'Current equipped idle · same pose, scale and lighting · '+view.replace('_',' '),font=small,fill=(75,77,79))
 for i,(coat,im) in enumerate(zip(coats,images)):
  x=(i%3)*cell[0];y=100+(i//3)*cell[1]
  panel=Image.new('RGBA',cell,(237,235,228,255));part=im.crop(crop).resize(size,Image.Resampling.LANCZOS)
  panel.alpha_composite(part,((cell[0]-size[0])//2,12))
  pd=ImageDraw.Draw(panel);label=labels.get(coat,coat);box=pd.textbbox((0,0),label,font=font)
  pd.text(((cell[0]-(box[2]-box[0]))//2,cell[1]-45),label,font=font,fill=(30,33,37))
  sheet.paste(panel.convert('RGB'),(x,y))
 dest=O/('all_six_'+view+'.jpg');sheet.save(dest,quality=95,subsampling=0)
 files[dest.name]={'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'shared_crop':crop,'shared_display_scale':scale,'size':sheet.size}
(O/'comparison_manifest.json').write_text(json.dumps(files,indent=2)+'\n')
print('Two native comparison sheets created; six coats each.')
