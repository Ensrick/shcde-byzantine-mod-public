"""Side-by-side actual Cycles views; rejected R21 versus elbow hinge correction."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parents[2]/'review/elbow_open_r22'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
for view in ('front','left','threequarter'):
    canvas=Image.new('RGBA',(1280,690),(45,48,52,255))
    for col,name in enumerate(('before','after')):
        canvas.alpha_composite(Image.open(OUT/f'{name}_{view}.png').convert('RGBA'),(col*640,0))
        ImageDraw.Draw(canvas).text((col*640+15,646),'Rejected shoulder-lowered pose' if col==0 else 'Elbow opened; stronger inward wrist tilt',font=font,fill='white')
    canvas.convert('RGB').save(OUT/f'{view}_comparison.jpg',quality=95)
print(OUT/'left_comparison.jpg')
