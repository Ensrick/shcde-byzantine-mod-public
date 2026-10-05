from PIL import Image,ImageDraw
from pathlib import Path
H=Path(__file__).resolve().parent/'review'
for name,files in [('helmet_comparison',[('Before','before_quarter.png'),('Smaller helmet, fitted team wrap','after_quarter.png')]),('helmet_angles',[('Front','after_front.png'),('Side','after_side.png'),('Back','after_rear.png')]),('sash_comparison',[('Before: protruding liner','before_sash.png'),('After: clear cloth','after_sash.png')])]:
 ims=[Image.open(H/f).convert('RGB') for _,f in files];out=Image.new('RGB',(sum(i.width for i in ims),max(i.height for i in ims)+36),'#25272d');draw=ImageDraw.Draw(out);x=0
 for (label,_),im in zip(files,ims):out.paste(im,(x,36));draw.text((x+12,12),label,fill='white');x+=im.width
 out.save(H/f'{name}.jpg',quality=94)
