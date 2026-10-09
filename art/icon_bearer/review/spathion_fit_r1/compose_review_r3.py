"""Arrange actual 3D renders; no generated image content."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent/'r3'
FONT=ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf',22)
def board(items,cols,name):
    w,h=700,940
    result=Image.new('RGB',(w*cols,h*((len(items)+cols-1)//cols)),(230,232,230))
    draw=ImageDraw.Draw(result)
    for i,(src,label) in enumerate(items):
        im=Image.open(HERE/src).convert('RGBA');bg=Image.new('RGBA',im.size,(230,232,230,255));bg.alpha_composite(im)
        x,y=i%cols*w,i//cols*h;result.paste(bg.convert('RGB'),(x,y+40))
        draw.text((x+16,y+8),label,fill=(24,28,30),font=FONT)
    result.save(HERE/name)
assert (HERE/'receipt.json').exists(),'Render and preservation checks must finish first'
board([('grip_before.png','Previous grip'),('grip_after.png','20% shorter and narrower'),
       ('grip_other_side.png','Opposite hand angle')],3,'grip_comparison.png')
board([('sheath_front.png','Full sheath'),('sheath_oblique.png','Three-quarter'),
       ('sheath_side.png','Profile'),('sheath_back.png','Reverse')],4,'sheath_angles.png')
board([('sheath_opening.png','Opening and leather hanger'),('sheath_rings.png','Brass suspension rings'),
       ('sheath_tip.png','Brass chape / tip'),('sheath_on_hip.png','Fitted at the left hip')],2,'sheath_closeups.png')
