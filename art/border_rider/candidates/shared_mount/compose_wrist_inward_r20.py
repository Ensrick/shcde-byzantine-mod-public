"""Matched wrist-tilt layouts from unaltered headless Cycles renders."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parents[2]/'review/wrist_inward_r20'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
for view in ('front','left','threequarter','grip'):
    canvas=Image.new('RGBA',(1440,770),(45,48,52,255))
    for col,name in enumerate(('before','after')):
        canvas.alpha_composite(Image.open(OUT/f'{name}_{view}.png').convert('RGBA'),(col*720,0))
        ImageDraw.Draw(canvas).text((col*720+16,729),'Before: vertical bow' if col==0 else 'After: wrist tilted inward 8 degrees',font=font,fill='white')
    canvas.convert('RGB').save(OUT/f'{view}_comparison.jpg',quality=95)
print(OUT/'front_comparison.jpg')
