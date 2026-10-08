"""Complete action at 20fps with fixed-view, decoded timestamped review sheets."""
from pathlib import Path
import json,hashlib,shutil
from PIL import Image,ImageDraw
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/downward_lance_r67');H=Path(__file__).resolve().parent
out=W/'review';out.mkdir(exist_ok=True);receipt={}
for view in sorted((W/'full').iterdir()):
 if not view.is_dir():continue
 paths=sorted(view.glob('p*.png'));assert len(paths)==50,(view,len(paths));frames=[]
 for p in paths:
  f=int(p.stem[1:]);im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,(43,45,48,255));bg.alpha_composite(im);bg=bg.convert('RGB');d=ImageDraw.Draw(bg);d.text((10,8),f'{view.name} / {f/40:.2f}s',fill='white');frames.append(bg)
 gif=out/f'lance_{view.name}_r67.gif';frames[0].save(gif,save_all=True,append_images=frames[1:],duration=50,loop=0,optimize=False)
 sheet=Image.new('RGB',(1800,2200),(43,45,48));d=ImageDraw.Draw(sheet)
 with Image.open(gif) as g:
  assert g.n_frames==50
  duration=0
  for i in range(g.n_frames):
   g.seek(i);duration+=g.info['duration'];im=g.convert('RGB');im.thumbnail((300,300));x=(i%6)*300;y=(i//6)*242;im=im.resize((225,225),Image.Resampling.LANCZOS);sheet.paste(im,(x+37,y+17));d.text((x+8,y+3),f'{i*2:02d} / {i*.05:.2f}s',fill='white')
 assert duration==2500
 sheet.save(out/f'timeline_{view.name}_r67.jpg',quality=94)
 shutil.copyfile(gif,H/gif.name);shutil.copyfile(out/f'timeline_{view.name}_r67.jpg',H/f'timeline_{view.name}_r67.jpg')
 receipt[view.name]={'gif':str(H.relative_to(H.parents[3])/gif.name),'sha256':hashlib.sha256(gif.read_bytes()).hexdigest(),'frames':len(frames),'duration_ms':duration}
(H/'media_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(json.dumps(receipt,indent=2))
