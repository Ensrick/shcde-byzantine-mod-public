"""Labeled sheets from actual saved-candidate atlas-path renders."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
KEYS=['chi_rho','flower_border','crescent_star','tetragrammatic_cross','four_discs_cross','scalloped_star']
LABELS=['1  Chi-Rho','2  Flower and border','3  Crescent and star','4  Tetragrammatic cross','5  Cross with four discs','6  Eight-point star']
FONT=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
(HERE/'out').mkdir(exist_ok=True)
for color in ['red','blue']:
    for view in ['close','full','threequarter','side']:
        inputs=[HERE/k/'out'/f'{color}_{view}.png' for k in KEYS]
        if not all(p.exists() for p in inputs):continue
        cellw,cellh=360,410 if view=='close' else 485
        sheet=Image.new('RGB',(cellw*3,cellh*2),(29,32,38))
        draw=ImageDraw.Draw(sheet)
        for i,(path,label) in enumerate(zip(inputs,LABELS)):
            src=Image.open(path).convert('RGBA')
            src.thumbnail((350,cellh-50),Image.Resampling.LANCZOS)
            x=(i%3)*cellw;y=(i//3)*cellh
            sheet.paste(src,(x+(cellw-src.width)//2,y+40),src)
            draw.text((x+14,y+10),label,font=FONT,fill=(241,242,244))
        sheet.save(HERE/'out'/f'{color}_{view}_grid.png')
