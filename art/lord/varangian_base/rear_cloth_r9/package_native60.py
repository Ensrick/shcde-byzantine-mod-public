"""Montage all exact native frames for review, without image-asset edits."""
from pathlib import Path
from PIL import Image,ImageDraw
import sys,json,hashlib
src=Path(sys.argv[-2]);out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
rows={}
for group,views in [('front',['front','quarter','right']),('rear',['left','rear'])]:
    target=out/group;target.mkdir();hashes=[]
    for f in range(120,301):
        page=Image.new('RGB',(360*len(views),508),(39,41,42));draw=ImageDraw.Draw(page)
        for j,view in enumerate(views):
            p=src/f'{view}_{f:03d}.png';assert p.exists(),p
            im=Image.open(p).convert('RGB');assert im.size==(360,480)
            page.paste(im,(j*360,28));draw.text((j*360+8,7),f'{view} | source {(f-120)/2:g} | native 60 fps',fill=(230,230,230))
        dest=target/f'frame_{f:03d}.png';page.save(dest)
        hashes.append(dict(native_frame=f,sha256=hashlib.sha256(dest.read_bytes()).hexdigest()))
    rows[group]=hashes
(out/'receipt.json').write_text(json.dumps(dict(source=str(src),fps=60,frame_range=[120,300],frames_per_video=181,groups=rows,scope='Preview montage of unmodified full native-frame renders. Labels/layout only; no palette quantization, frame synthesis or asset modifications.'),indent=2))
print('Exact native60 montages:',out)
