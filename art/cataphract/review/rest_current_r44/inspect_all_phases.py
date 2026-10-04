"""Whole-loop contact sheets for review without GIF playback."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;FRAMES=HERE/'frames'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
for label,facing in [('front_quarter',1),('rear_quarter',5)]:
    out=Image.new('RGB',(6*240,2*270),(28,30,34));d=ImageDraw.Draw(out)
    for phase in range(12):
        im=Image.open(FRAMES/f'close_f{facing}_p{phase:02d}.png').convert('RGBA')
        im.thumbnail((240,240),Image.Resampling.LANCZOS)
        x=phase%6*240;y=phase//6*270;out.paste(im,(x,y),im)
        d.text((x+7,y+244),f'Phase {phase+1}',font=font,fill='white')
    out.save(HERE/f'all_phases_{label}.jpg',quality=95,subsampling=0)
print('Complete twelve-phase motion sheets assembled')
