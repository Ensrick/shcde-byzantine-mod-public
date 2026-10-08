"""Montage complete native action at its declared clock; layout only."""
from pathlib import Path
from PIL import Image,ImageDraw
import sys,json,hashlib
src=Path(sys.argv[-2]);out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
report=json.loads((src.parent/'report.json').read_text());start,end=report['review_frames'];assert end-start+1==181
groups={}
for group,views in [('front',['front','quarter','right']),('rear',['left','rear'])]:
 target=out/group;target.mkdir();rows=[]
 for ordinal,f in enumerate(range(start,end+1),1):
  page=Image.new('RGB',(360*len(views),508),(39,41,42));draw=ImageDraw.Draw(page)
  for j,view in enumerate(views):
   p=src/f'{view}_{f:03d}.png';assert p.exists(),p;im=Image.open(p).convert('RGB');assert im.size==(360,480)
   page.paste(im,(j*360,28));draw.text((j*360+8,7),f'{view} | source {(f-start)/2:g} | native {f}',fill=(230,230,230))
  dest=target/f'frame_{ordinal:03d}.png';page.save(dest)
  rows.append(dict(video_frame=ordinal,native_frame=f,sha256=hashlib.sha256(dest.read_bytes()).hexdigest()))
 groups[group]=rows
(out/'receipt.json').write_text(json.dumps(dict(fps=report['fps'],native_frames=[start,end],frames=181,candidate=report['candidate'],candidate_sha256=report['candidate_sha256'],groups=groups,scope='Exact native rendered action; labels and layout only, no frame synthesis or asset changes'),indent=2))
print('Complete native action montages:',out)
