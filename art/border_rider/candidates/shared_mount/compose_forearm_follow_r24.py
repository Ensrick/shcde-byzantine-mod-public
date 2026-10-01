"""Label genuine matched Cycles renders; no model-image modifications."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
OUT = Path(__file__).resolve().parents[2] / 'review/forearm_follow_r24'
font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 22)
for view in ('front', 'left', 'threequarter'):
    canvas = Image.new('RGBA', (1280, 690), (45, 48, 52, 255))
    for col, name in enumerate(('before', 'after')):
        canvas.alpha_composite(Image.open(OUT / f'{name}_{view}.png').convert('RGBA'), (col * 640, 0))
        label = 'R23: wrist held in actor space' if col == 0 else 'R24: wrist and bow follow forearm'
        ImageDraw.Draw(canvas).text((col * 640 + 15, 646), label, font=font, fill='white')
    canvas.convert('RGB').save(OUT / f'{view}_comparison.jpg', quality=95)
print(OUT / 'left_comparison.jpg')
