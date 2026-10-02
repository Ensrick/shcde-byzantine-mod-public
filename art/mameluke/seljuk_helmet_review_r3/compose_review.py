"""Package four real Cycles views without editing source artwork."""
from pathlib import Path
import shutil
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;BG=(44,47,52,255)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
s=Image.new('RGBA',(1120,1180),BG)
for i,(view,label) in enumerate([('A','Front'),('B','Three-quarter'),('C','Side'),('D','Back')]):
    p=HERE/'_work/renders'/f'seljuk_{view}.png';im=Image.open(p).convert('RGBA');assert im.size==(560,560) and im.getchannel('A').getbbox()
    x=(i%2)*560;y=(i//2)*590;s.alpha_composite(im,(x,y));ImageDraw.Draw(s).text((x+12,y+563),label,font=font,fill='white');shutil.copy2(p,HERE/f'seljuk_{view}.png')
s.convert('RGB').save(HERE/'seljuk_helmet_four_views.jpg',quality=94)
print('Seljuk four-view sheet and transparent full-resolution previews written.')
