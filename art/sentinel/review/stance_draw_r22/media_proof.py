"""Decode all five GIFs independently for final palette/motion-phase inspection."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).parent;OUT=HERE/'out';BG=(48,51,58)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',15)
canvas=Image.new('RGB',(1600,1000),BG);draw=ImageDraw.Draw(canvas)
for row,view in enumerate(('close','front','side','unobstructed','game')):
    gif=Image.open(HERE/f'sentinel_body_bow_{view}_r22.gif')
    for col,index in enumerate((0,3,7,9,15,20,21,25,28,31)):
        gif.seek(index);frame=gif.convert('RGB');frame.thumbnail((160,176))
        x,y=col*160,row*200;canvas.paste(frame,(x+(160-frame.width)//2,y))
        draw.text((x+5,y+178),f'{view} {index+1}',font=font,fill='white')
canvas.save(OUT/'decoded_all_views.png')
