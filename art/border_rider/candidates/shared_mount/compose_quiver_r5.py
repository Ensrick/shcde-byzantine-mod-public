"""Matched quiver fitting stills from actual Cycles renders."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2]/'review'/'quiver_r5'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
bg=(54,57,62,255)
views=[('right','Right side'),('front_right','Front-right'),('back_right','Back-right')]
sheet=Image.new('RGBA',(1920,1368),bg)
for row,prefix in enumerate(('before','after')):
    for col,(view,label) in enumerate(views):
        tile=Image.new('RGBA',(640,684),bg)
        tile.alpha_composite(Image.open(ROOT/f'{prefix}_{view}.png').convert('RGBA'))
        ImageDraw.Draw(tile).text((12,648),f'{prefix.capitalize()} — {label}',fill='white',font=font)
        sheet.alpha_composite(tile,(col*640,row*684))
sheet.convert('RGB').save(ROOT/'quiver_before_after.jpg',quality=95)
after=sheet.crop((0,684,1920,1368))
after.convert('RGB').save(ROOT/'quiver_three_angles.jpg',quality=95)
(ROOT/'changes.md').write_text(
    'Quiver leather body shortened 28% to 41.8 cm; arrows unchanged.\n'
    'Mouth lowered beside right thigh; body follows hip-to-knee direction.\n'
    'Rider pose, hands, textures and other gear preserved.\n'
    '32 idle samples checked; results and limitations in manifest.json.\n'
    'Retrieval/ride review and belt suspension fittings pending; not installed.\n')
