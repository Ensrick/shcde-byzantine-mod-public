"""Contact sheets of every final four-view time; native pixels kept separately."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;OUT=H/'out';ROOT=H.parents[3]
paths=sorted((OUT/'video_frames').glob('*.png'))+[OUT/'motion_4view_f00385.png'];assert len(paths)==97
folder=OUT/'overview';folder.mkdir(exist_ok=True);receipts=[]
for start in range(0,len(paths),9):
 board=Image.new('RGB',(960,1092),(225,224,215));draw=ImageDraw.Draw(board)
 for j,p in enumerate(paths[start:start+9]):
  x,y=j%3*320,j//3*364;draw.text((x+6,y+6),f'native frame {1+(start+j)*4}, t={(start+j)*4/120:.2f}s',fill=(20,20,20));board.paste(Image.open(p).convert('RGB').resize((320,336),Image.Resampling.LANCZOS),(x,y+28))
 p=folder/f'all_frames_{start//9+1:02}.jpg';board.save(p,quality=92);receipts.append({'path':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'native_frames':[1+i*4 for i in range(start,min(start+9,len(paths)))]})
(OUT/'overview_manifest.json').write_text(json.dumps({'scope':'Resized overview of all97 times in four native views, including recovery. Native unscaled renders and MP4 retained.','pages':receipts},indent=2)+'\n',encoding='utf-8')
