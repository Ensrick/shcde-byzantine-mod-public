"""Compose the reviewed samples and release only their static sheets."""
import json

from PIL import Image,ImageDraw,ImageFont

from common import *

receipt = json.loads((WORK/'render_receipt.json').read_text(encoding='utf-8'))
assert receipt['source_sha256']==sha(SOURCE)
stills = MEDIA/'stills'
font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
title = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',21)
bg = (37,40,44)


def place(canvas, name, origin, box):
    path = stills/f'{name}.png'
    assert sha(path)==receipt['files'][name]
    with Image.open(path) as original:
        patch = original.convert('RGBA')
    patch.thumbnail(box,Image.Resampling.LANCZOS)
    canvas.paste(patch,(origin[0]+(box[0]-patch.width)//2,origin[1]),patch)


shield = Image.new('RGB',(1140,540),bg)
text = ImageDraw.Draw(shield)
columns = [('previous','Previous petal red'),('petals','Petal wheel'),('cross','Equal-armed cross'),
           ('chi_rho','Chi-Rho'),('four_discs','Four-disc cross')]
for i,(pattern,label) in enumerate(columns):
    x = 16+i*224
    text.text((x+10,13),label,font=font,fill='white')
    if pattern == 'previous':
        place(shield,'previous_red',(x,54),(212,212))
        continue
    for j,team in enumerate(('red','blue')):
        place(shield,f'{pattern}_{team}',(x,54+232*j),(212,212))
text.text((23,284),'Blue team examples →',font=font,fill=(207,215,223))
shield.save(MEDIA/'shield_designs.jpg',quality=94,subsampling=0)

armor = Image.new('RGB',(830,588),bg)
text = ImageDraw.Draw(armor)
for i,(name,label) in enumerate((('steel','Current steel'),('gilded','Fire-gilded with silver trim'))):
    x = 8+410*i
    text.text((x+14,12),label,font=title,fill='white')
    place(armor,name,(x,50),(402,527))
armor.save(MEDIA/'armor_finishes.jpg',quality=94,subsampling=0)
write('media_receipt.json',dict(source_sha256=receipt['source_sha256'],
      sheets={name:sha(MEDIA/name) for name in ('shield_designs.jpg','armor_finishes.jpg')}))
