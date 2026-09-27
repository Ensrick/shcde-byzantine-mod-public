from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT=Path(__file__).resolve().parent / '_work'
SIZE=170
HEADER=29
MARGIN=18
WIDTH=2*MARGIN+8*SIZE
HEIGHT=HEADER+3*(SIZE+22)+MARGIN
sheet=Image.new('RGB',(WIDTH,HEIGHT),(31,32,35))
d=ImageDraw.Draw(sheet)
font=ImageFont.load_default()
d.text((MARGIN,8),'Naminoff body + native tack on Quaternius CC0 gait rig | true 57.37 px/m | proof only',fill='white',font=font)
for row,label in enumerate(('idle','walk','canter')):
    y=HEADER+row*(SIZE+22)
    d.text((MARGIN,y+5),label.upper(),fill=(245,245,245),font=font)
    for col in range(8):
        im=Image.open(OUT/f'native_{label}_{col}.png').convert('RGBA')
        x=MARGIN+col*SIZE
        background=Image.new('RGBA',(SIZE,SIZE),(62,62,67,255))
        background.alpha_composite(im)
        sheet.paste(background.convert('RGB'),(x,y+18))
        d.text((x+6,y+20),str(col),fill=(255,255,255),font=font)
path=OUT/'native_facing_contact_sheet.png'
sheet.save(path)
print(path)
