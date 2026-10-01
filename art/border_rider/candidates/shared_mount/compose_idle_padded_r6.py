"""Arrange actual matched Cycles renders for author review; no asset retouching."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[2]/'review'/'idle_padded_r6'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
views=[('front','Front'),('right','Right side'),('front_right','Front-right'),('back_right','Back-right')]
sheet=Image.new('RGBA',(2560,1368),(54,57,62,255))
for row,prefix in enumerate(('before','after')):
    for col,(view,label) in enumerate(views):
        tile=Image.new('RGBA',(640,684),(54,57,62,255))
        tile.alpha_composite(Image.open(ROOT/f'{prefix}_{view}.png').convert('RGBA'))
        ImageDraw.Draw(tile).text((12,648),f'{prefix.capitalize()} — {label}',fill='white',font=font)
        sheet.alpha_composite(tile,(col*640,row*684))
sheet.convert('RGB').save(ROOT/'before_after.jpg',quality=95)
sheet.crop((0,684,2560,1368)).convert('RGB').save(ROOT/'four_angles.jpg',quality=95)
if (ROOT/'loop/front_right/32.png').is_file() and (ROOT/'loop/right/32.png').is_file():
    report=json.loads((ROOT/'manifest.json').read_text())
    images={}
    for phase in range(1,33):
        frame=Image.new('RGBA',(768,420),(54,57,62,255))
        for col,view in enumerate(('front_right','right')):
            frame.alpha_composite(Image.open(ROOT/'loop'/view/f'{phase:02d}.png').convert('RGBA'),(col*384,0))
        ImageDraw.Draw(frame).text((10,389),f'Idle phase {phase:02d} — Front-right / Right side',fill='white',font=font)
        images[phase]=frame.convert('RGB').quantize(colors=256)
    timing=[images[p] for p in report['idle_table']]
    timing[0].save(ROOT/'idle.gif',save_all=True,append_images=timing[1:],
                   duration=report['entry_duration_ms'],loop=0,disposal=2,optimize=False)
    key=[1,6,12,16,20,24,28,32]
    contact=Image.new('RGB',(1536,840),(54,57,62))
    for i,p in enumerate(key):
        contact.paste(images[p].convert('RGB').crop((0,0,384,420)),((i%4)*384,(i//4)*420))
    contact.save(ROOT/'idle_keyframes.jpg',quality=95)
