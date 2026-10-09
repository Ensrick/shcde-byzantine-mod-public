"""Dense native temporal strips for root visual inspection and compact media."""
import json,hashlib,importlib.util,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out';source=OUT/'motion_review_b';m=json.loads((source/'render_manifest.json').read_bytes());assert m['status']=='complete'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
groups=[(r'press','right',[49,61,73,85,97,109,121,133]),(r'recover','right',[241,249,257,265,273,281,289,1]),(r'game','game',[1,49,97,145,193,241,269,289])]
receipt={'scope':'Native unscaled frames with labels only, for temporal root review.','source_sha256':m['source_sha256'],'outputs':{}}
for name,view,frames in groups:
 board=Image.new('RGB',(480*4,504*2),(225,224,215));d=ImageDraw.Draw(board)
 for i,f in enumerate(frames):
  row=next(r for r in m['records'] if r['frame']==f);r=row['views'][view];p=source/r['image'];assert sha(p)==r['sha256'];im=Image.open(p).convert('RGB');x,y=(i%4)*480,(i//4)*504;board.paste(im,(x,y+24));d.text((x+8,y+6),f'{view} | frame {f} | {(f-1)/60:.2f}s',fill=(20,20,20))
 p=OUT/f'temporal_{name}.png';board.save(p);receipt['outputs'][p.relative_to(ROOT).as_posix()]=sha(p)
print('imageio_ffmpeg',bool(importlib.util.find_spec('imageio_ffmpeg')))
(OUT/'temporal_review.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
