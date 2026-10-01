"""Matched real Cycles views, retained tilt and clearly lowered forearm."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parents[2]/'review/lower_forearm_r23'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
for view in ('front','left','threequarter'):
    canvas=Image.new('RGBA',(1280,690),(45,48,52,255))
    for col,name in enumerate(('before','after')):
        canvas.alpha_composite(Image.open(OUT/f'{name}_{view}.png').convert('RGBA'),(col*640,0))
        ImageDraw.Draw(canvas).text((col*640+15,646),'Previous R22' if col==0 else 'Forearm lowered; reins removed; same bow tilt',font=font,fill='white')
    canvas.convert('RGB').save(OUT/f'{view}_comparison.jpg',quality=95)
print(OUT/'left_comparison.jpg')
