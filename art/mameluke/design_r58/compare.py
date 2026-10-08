"""Native before/after proof of the two discovered lance-contact phases."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
O=Path('D:/CodexArt/shcde-mameluke-design/design_r58')
OLD=O.parent/'design_r57'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
sheet=Image.new('RGB',(768,832),(35,38,42));d=ImageDraw.Draw(sheet)
for row,i in enumerate((48,75)):
    for col,root in enumerate((OLD,O)):
        im=Image.open(root/'frames/stationary/rear'/f'{i:03d}.png').convert('RGBA')
        bg=Image.new('RGBA',im.size,(208,210,212,255));bg.alpha_composite(im)
        x=col*384;y=row*416+32;sheet.paste(bg.convert('RGB'),(x,y))
        d.text((x+8,row*416+6),f'{"Before" if col==0 else "Corrected"} — {i/30:.2f} s',font=font,fill='white')
sheet.save(O/'rear_shot_lance_before_after.jpg',quality=95)
