"""Expose every original donor preview phase for still-image review."""
import argparse
from pathlib import Path
from PIL import Image

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
frames=[]
with Image.open(a.source) as gif:
    for i in range(gif.n_frames):
        gif.seek(i)
        frames.append(gif.convert('RGB').copy())
a.out.mkdir(parents=True,exist_ok=False)
for start in range(0,len(frames),6):
    w=540
    h=round(frames[0].height*w/frames[0].width)
    sheet=Image.new('RGB',(w*3,h*2),(22,25,27))
    for j,frame in enumerate(frames[start:start+6]):
        sheet.paste(frame.resize((w,h),Image.Resampling.LANCZOS),((j%3)*w,(j//3)*h))
    sheet.save(a.out/f'original_walk_{start//6:02d}.jpg',quality=93)
print('Complete original encoded donor phases',len(frames))
