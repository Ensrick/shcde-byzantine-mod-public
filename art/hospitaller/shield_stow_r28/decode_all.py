"""Paginate every decoded GIF frame for complete visual inspection."""
import argparse
from pathlib import Path
from PIL import Image
p=argparse.ArgumentParser()
p.add_argument('--gifs',type=Path,nargs='+',required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=False)
for path in a.gifs:
    gif=Image.open(path)
    frames=[]
    for index in range(gif.n_frames):
        gif.seek(index)
        frames.append(gif.convert('RGB').copy())
    for start in range(0,len(frames),9):
        batch=frames[start:start+9]
        sheet=Image.new('RGB',(800*3,486*((len(batch)+2)//3)),(243,246,247))
        for index,frame in enumerate(batch):
            sheet.paste(frame,((index%3)*800,(index//3)*486))
        sheet.save(a.out/f'{path.stem}_page_{start//9+1:02d}.png')
    print(path.name,len(frames),'decoded frames',flush=True)
