"""Label matched real-render comparisons; no changes to model/image pixels."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parents[2]/'review/source_fist_r19'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
for view in ('front_left','palm'):
    image=Image.new('RGBA',(1440,770),(45,48,52,255))
    for col,name in enumerate(('inherited','restored')):
        image.alpha_composite(Image.open(OUT/f'{name}_hand_{view}.png').convert('RGBA'),(col*720,0))
        text='Inherited experimental finger wrap' if col==0 else 'Restored source standing fist'
        ImageDraw.Draw(image).text((col*720+16,729),text,fill='white',font=font)
    image.convert('RGB').save(OUT/f'hand_{view}_comparison.jpg',quality=95)
print(OUT/'hand_front_left_comparison.jpg')
