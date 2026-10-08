"""Decode every GIF frame into bounded pages for actual all-frame review."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image

p = argparse.ArgumentParser()
p.add_argument('--gifs',type=Path,nargs='+',required=True)
p.add_argument('--out',type=Path,required=True)
a = p.parse_args()
a.out.mkdir(parents=True,exist_ok=False)
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
records = []
for path in a.gifs:
    gif = Image.open(path)
    frames,durations = [],[]
    for frame in range(gif.n_frames):
        gif.seek(frame)
        frames.append(gif.convert('RGB').copy())
        durations.append(gif.info['duration'])
    pages = []
    width,height = frames[0].size
    for start in range(0,len(frames),9):
        sequence = frames[start:start+9]
        page = Image.new('RGB',(3*width,((len(sequence)+2)//3)*height),(243,246,247))
        for offset,frame in enumerate(sequence):
            page.paste(frame,((offset%3)*width,(offset//3)*height))
        target = a.out/f'{path.stem}_page_{start//9+1:02d}.png'
        page.save(target)
        pages.append(dict(name=target.name,first_index=start,last_index=start+len(sequence)-1,sha256=sha(target)))
    records.append(dict(gif=path.name,sha256=sha(path),frames=len(frames),durations_ms=durations,pages=pages))
(a.out/'manifest.json').write_text(json.dumps(dict(decoded=records,agent_opened_pending=True),indent=2)+'\n')
print([(r['gif'],r['frames'],len(r['pages'])) for r in records],flush=True)
