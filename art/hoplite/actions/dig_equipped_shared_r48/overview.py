"""Every equipped Hoplite time in four views, with unscaled pixels retained."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;OUT=H/'out';ROOT=H.parents[3]
paths=sorted((OUT/'video_frames').glob('*.png'))+[OUT/'motion_4view_f00385.png'];assert len(paths)==49
folder=OUT/'overview';folder.mkdir(exist_ok=True);pages=[]
for start in range(0,len(paths),9):
 board=Image.new('RGB',(960,1092),(225,224,215));draw=ImageDraw.Draw(board)
 for j,p in enumerate(paths[start:start+9]):
  x,y=j%3*320,j//3*364;draw.text((x+6,y+6),f'native frame {1+(start+j)*8}, t={(start+j)*8/120:.2f}s',fill=(20,20,20));board.paste(Image.open(p).convert('RGB').resize((320,336),Image.Resampling.LANCZOS),(x,y+28))
 p=folder/f'all_frames_{start//9+1:02}.jpg';board.save(p,quality=92);pages.append({'path':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'native_frames':[1+i*8 for i in range(start,min(start+9,len(paths)))]})
(OUT/'overview_manifest.json').write_text(json.dumps({'scope':'All49 times in four views including recovery. Overview resized; unscaled native frames/video retained.','pages':pages},indent=2)+'\n',encoding='utf-8')
