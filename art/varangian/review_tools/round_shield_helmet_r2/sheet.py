"""Publish verified static comparisons and remove their reproducible stills."""
from PIL import Image, ImageDraw, ImageFont

from common import *

record = json.loads((WORK/'render.json').read_text(encoding='utf-8'))
assert record['source_sha256']==sha(SOURCE)
stills = MEDIA/'stills'
background = (37,40,44)
white = (235,238,240)
font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)


def open_still(name):
    path = stills/f'{name}.png'
    assert sha(path)==record['files'][name]
    with Image.open(path) as source:
        return source.convert('RGBA')


def place(canvas, image, x, y, size):
    image = image.resize(size,Image.Resampling.LANCZOS)
    canvas.paste(image,(x,y),image)


shield = Image.new('RGB',(1250,552),background)
labels = ImageDraw.Draw(shield)
for column,(key,label) in enumerate([('before','Previous red')]+list(PATTERNS.items())):
    x = 12+column*207
    labels.text((x+7,11),label,font=font,fill=white)
    for row,team in enumerate(('red','blue')):
        y = 43+row*240
        if key=='before':
            name = 'petal_previous' if row==0 else 'chi_rho_angle'
        else:
            name = f'{key}_{team}'
        picture = open_still(name)
        place(shield,picture,x,y,(197,197))
        # Approximate actual face projection at 57.37 game pixels per metre.
        native = picture.resize((57,57),Image.Resampling.LANCZOS)
        shield.paste(native,(x+69,y+183),native)
labels.text((22,525),'Bossless Chi-Rho, angled',font=font,fill=white)
shield.save(MEDIA/'shield_comparison.jpg',quality=94,subsampling=0)

armor = Image.new('RGB',(1100,448),background)
labels = ImageDraw.Draw(armor)
for i,(name,label) in enumerate([('helmet_before','Previous gilded helmet'),
                                ('helmet_after','Matched gold shell'),
                                ('helmet_quarter','Silver trim, quarter view')]):
    x = 10+365*i
    labels.text((x+8,12),label,font=font,fill=white)
    color = open_still(name)
    color.thumbnail((355,398),Image.Resampling.LANCZOS)
    armor.paste(color,(x+(355-color.width)//2,45),color)
armor.save(MEDIA/'gilded_helmet.jpg',quality=94,subsampling=0)
save('media.json',dict(source_sha256=record['source_sha256'],
     images={name:sha(MEDIA/name) for name in ('shield_comparison.jpg','gilded_helmet.jpg')}))
