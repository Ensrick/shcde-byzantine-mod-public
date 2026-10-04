"""Inspect onset, peak and complete recovery before committing full render time."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;F=H/'frames';BG=(28,30,34)
phases=[0,14,16,18,20,22,24,26]
out=Image.new('RGB',(8*240,3*274),BG);d=ImageDraw.Draw(out)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
for row,pattern in enumerate(['full_motion_p{p:02d}.png','close_f1_p{p:02d}.png','close_f2_p{p:02d}.png']):
 for col,p in enumerate(phases):
  im=Image.open(F/pattern.format(p=p)).convert('RGBA');im.thumbnail((240,240),Image.Resampling.LANCZOS)
  x=col*240;y=row*274
  out.paste(im,(x+(240-im.width)//2,y+(240-im.height)//2),im)
  d.text((x+8,y+243),f'{p/20:.2f}s',font=font,fill='white')
out.save(H/'probe_timeline.jpg',quality=95,subsampling=0)
