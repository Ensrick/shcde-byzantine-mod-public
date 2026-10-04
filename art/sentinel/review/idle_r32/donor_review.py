from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent
src=HERE.parents[3]/'art/reference_workflow/cases/sentinel-idle-r32-donor/labelled/Idle_Loop'
files=sorted(src.glob('*.png'));assert len(files)==31
for first in range(0,len(files),8):
    chosen=files[first:first+8];frames=[Image.open(p).convert('RGB') for p in chosen]
    w,h=frames[0].size;sheet=Image.new('RGB',(w*2,(h+20)*4),(48,51,58));draw=ImageDraw.Draw(sheet)
    for j,im in enumerate(frames):
        x,y=j%2*w,j//2*(h+20);sheet.paste(im,(x,y));draw.text((x+5,y+h+3),f'Source {first+j}/30  {(first+j)/12:.3f}s',fill='white')
    sheet.save(HERE/'out'/f'donor_complete_{first:02}.jpg')
