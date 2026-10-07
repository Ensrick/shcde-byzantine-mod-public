"""Label freshly rendered approved options without altering rendered pixels."""
import hashlib, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = Path('D:/CodexArtReviews/sentinel_shields_team_r62/out')
DEST = OUT.parent
LABELS = ['Chi-Rho', 'Flower / border', 'Crescent / star', 'Cross / four Bs', 'Cross / four discs', 'Eight-point star', 'Diamond ring']
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 18)
title = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 23)

def sheet(view, cell, filename):
    cw,ch = cell
    canvas = Image.new('RGB', (7*cw, 2*ch+78), (37,40,46))
    draw = ImageDraw.Draw(canvas)
    draw.text((16,12),'Sentinel — seven approved shield variants',font=title,fill='white')
    for row,color in enumerate(('red','blue')):
        for col,name in enumerate(LABELS):
            path=OUT/f'{col+1}_{color}_{view}.png'
            src=Image.open(path).convert('RGBA')
            assert src.getbbox() and src.getextrema()[3][1]==255
            if view=='full':
                src=src.crop(src.getbbox())
            src.thumbnail((cw-8,ch-42),Image.Resampling.LANCZOS)
            x=col*cw+(cw-src.width)//2;y=58+row*ch+30
            canvas.paste(src,(x,y),src)
            draw.text((col*cw+8,58+row*ch),f'{col+1}. {name}',font=font,fill='white')
    draw.text((16,2*ch+56),'Top: red team   ·   Bottom: blue team',font=font,fill=(218,222,229))
    canvas.save(DEST/filename)

sheet('close',(230,268),'shield_patterns_red_blue.jpg')
sheet('full',(200,312),'sentinel_all_variants_red_blue.jpg')
canvas=Image.new('RGB',(740,505),(37,40,46));draw=ImageDraw.Draw(canvas)
for i,color in enumerate(('red','blue')):
    src=Image.open(OUT/f'1_{color}_front.png').convert('RGBA')
    src=src.crop(src.getbbox())
    src.thumbnail((350,460),Image.Resampling.LANCZOS)
    canvas.paste(src,(i*370+(370-src.width)//2,40),src)
    draw.text((i*370+15,10),f'{color.capitalize()} team — front',font=title,fill='white')
canvas.save(DEST/'sentinel_front_red_blue.jpg')
checks=json.loads((HERE/'checks.json').read_text())
assert len(checks['patterns'])==7
checks['media']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(DEST.glob('*.jpg'))}
checks['raw_images']=len(list(OUT.glob('*.png')))
assert checks['raw_images']==30
(HERE/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
