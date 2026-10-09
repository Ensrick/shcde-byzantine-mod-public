"""Contact sheets of actual Blender renders; no generated or repainted art."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent/'r2'
FONT=ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf',22)

def board(items, columns, output):
    w,h=600,840
    canvas=Image.new('RGB',(columns*w,((len(items)+columns-1)//columns)*h),(230,232,230))
    draw=ImageDraw.Draw(canvas)
    for i,(filename,label) in enumerate(items):
        im=Image.open(HERE/filename).convert('RGBA')
        bg=Image.new('RGBA',im.size,(230,232,230,255));bg.alpha_composite(im)
        x,y=(i%columns)*w,(i//columns)*h
        canvas.paste(bg.convert('RGB'),(x,y+40))
        draw.text((x+16,y+8),label,fill=(24,28,30),font=FONT)
    canvas.save(HERE/output)

board([('before_front.png','Previous sword / scabbard'),('front.png','R11 Byzantine spathion / scabbard')],2,'before_after.png')
board([('front.png','Front'),('three_quarter.png','Three-quarter'),('right.png','Sword side'),
       ('left.png','Scabbard side'),('back.png','Back'),('game_angle.png','Game camera elevation')],3,'turnaround.png')
board([('grip_close.png','Palm grip — fingers unchanged'),('hip_close.png','Hip mount and suspension rings')],2,'attachments.png')
if (HERE/'red_side.png').exists():
    board([('red_before_front.png','Previous sword / scabbard'),('red_front.png','Byzantine spathion / scabbard'),
           ('red_quarter.png','New sword — three-quarter')],3,'red_comparison.png')
