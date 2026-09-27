"""Compose native-size review without scaling the individual sprite renders."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
R=HERE/'_work'/'renders'
S=170
M=16
TOP=42
ROW=S+22
rows=('idle','walk','canter','gallop')
sheet=Image.new('RGB',(M*2+S*8,TOP+ROW*len(rows)+M),(39,39,42))
d=ImageDraw.Draw(sheet)
font=ImageFont.load_default()
d.text((M,8),'Kenchoo horse body + Quaternius CC0 gait rig | 57.37 px/m | private proof',fill='white',font=font)
for yidx,label in enumerate(rows):
    y=TOP+yidx*ROW
    d.text((M,y),label.upper(),fill='white',font=font)
    for facing in range(8):
        im=Image.open(R/f'{label}_{facing}.png').convert('RGBA')
        bg=Image.new('RGBA',(S,S),(63,63,68,255))
        bg.alpha_composite(im)
        sheet.paste(bg.convert('RGB'),(M+S*facing,y+16))
        d.text((M+S*facing+4,y+19),str(facing),fill='white',font=font)
path=HERE/'_work'/'kenchoo_cc0_native_sheet.png'
sheet.save(path)
print(path)
