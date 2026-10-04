from PIL import Image,ImageDraw
from pathlib import Path
H=Path(__file__).resolve().parent/'review'
for name,files in [('sash_comparison',[('Before','before_detail.png'),('Deeper team color','after_detail.png')]),('blue_comparison',[('Before: blue','before_blue.png'),('Deeper blue','after_blue.png')]),('sash_angles',[('Front','after_front.png'),('Side','after_side.png'),('Back','after_rear.png')])]:
 ims=[Image.open(H/f).convert('RGB') for _,f in files];w=sum(i.width for i in ims);h=max(i.height for i in ims)+36;out=Image.new('RGB',(w,h),'#25272d');draw=ImageDraw.Draw(out);x=0
 for (label,_),im in zip(files,ims):out.paste(im,(x,36));draw.text((x+12,12),label,fill='white');x+=im.width
 out.save(H/f'{name}.jpg',quality=94)
