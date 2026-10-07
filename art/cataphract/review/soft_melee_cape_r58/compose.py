"""Encode complete R58 views and decoded temporal sheets at native playback speed.
Usage: Python compose.py <render-subfolder> <suffix>.
"""
from pathlib import Path
import sys,json,hashlib
from PIL import Image,ImageDraw

W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_melee_cape_r58')
frames_root=W/sys.argv[1]; suffix=sys.argv[2]
out=W/'review';out.mkdir(exist_ok=True)
receipt={}
for view in sorted(p for p in frames_root.iterdir() if p.is_dir()):
 paths=sorted(view.glob('p*.png'));assert len(paths)==36,(view,len(paths))
 frames=[]; sheet=Image.new('RGB',(1536,1040),(43,45,48));d=ImageDraw.Draw(sheet)
 for i,path in enumerate(paths):
  frame=int(path.stem[1:]); rgba=Image.open(path).convert('RGBA')
  bg=Image.new('RGBA',rgba.size,(43,45,48,255));bg.alpha_composite(rgba)
  im=bg.convert('RGB').resize((600,600),Image.Resampling.LANCZOS)
  draw=ImageDraw.Draw(im);draw.text((10,8),f'{view.name}  {frame/40:.2f}s',fill='white')
  if frame in (28,64):draw.text((10,24),'HIT',fill=(255,210,80))
  frames.append(im)
  x=(i%8)*192;y=(i//8)*208
  sheet.paste(im.resize((192,192),Image.Resampling.LANCZOS),(x,y+16))
  d.text((x+3,y+2),f'{frame:02d} {frame/40:.2f}s',fill='white')
 gif=out/f'{view.name}_{suffix}.gif'
 frames[0].save(gif,save_all=True,append_images=frames[1:],duration=50,loop=0,optimize=False)
 sheet.save(out/f'timeline_{view.name}_{suffix}.jpg',quality=94)
 with Image.open(gif) as saved:
  assert saved.n_frames==36
  duration=sum((saved.seek(i) or saved.info['duration']) for i in range(saved.n_frames))
  assert duration==1800
 receipt[view.name]={'gif':str(gif),'sha256':hashlib.sha256(gif.read_bytes()).hexdigest(),
                    'frames':36,'duration_ms':duration}
(out/f'media_{suffix}.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps(receipt,indent=2))
