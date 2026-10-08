"""Decode every complete actual GIF frame for review, with native timestamps."""
from pathlib import Path
import json,hashlib,argparse
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/border_death_r68');receipt={}
parser=argparse.ArgumentParser();parser.add_argument('--view',choices=['game','right','opposite']);args=parser.parse_args()
for view in sorted((W/'full').iterdir()):
 if args.view and view.name!=args.view:continue
 paths=sorted(view.glob('p*.png'));assert len(paths)==97,(view,len(paths));frames=[]
 for p in paths:
  f=int(p.stem[1:]);im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,(40,42,44,255));bg.alpha_composite(im);bg=bg.convert('RGB');ImageDraw.Draw(bg).text((12,10),f'{view.name} / {(f-1)/40:.2f}s — ordinary death',fill='white');frames.append(bg)
 dest=H/f'ordinary_death_{view.name}_r68.gif'
 samples=Image.new('RGB',(900,900))
 for i,f in enumerate([0,12,24,36,48,60,72,84,96]):samples.paste(frames[f].resize((300,300)),(i%3*300,i//3*300))
 palette=samples.quantize(colors=128)
 for size in [540,480,432,384,360]:
  encoded=[im.resize((size,size),Image.Resampling.LANCZOS).quantize(palette=palette,dither=Image.Dither.NONE) for im in frames]
  encoded[0].save(dest,save_all=True,append_images=encoded[1:],duration=50,loop=0,optimize=False)
  if dest.stat().st_size<5_000_000:break
 sheet=Image.new('RGB',(1800,4080),(40,42,44));draw=ImageDraw.Draw(sheet);duration=0
 with Image.open(dest) as gif:
  assert gif.n_frames==97
  for i in range(97):
   gif.seek(i);duration+=gif.info['duration'];im=gif.convert('RGB').resize((225,225),Image.Resampling.LANCZOS);x=i%6*300;y=i//6*240;sheet.paste(im,(x+35,y+15));draw.text((x+10,y+3),f'{i*2+1:03d} / {i*.05:.2f}s',fill='white')
 sheet.save(H/f'timeline_{view.name}_r68.jpg',quality=94)
 receipt[view.name]={'gif':dest.name,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'frames':97,'duration_ms':duration,'bytes':dest.stat().st_size,'gif_pixels':[size,size],'native_render_pixels':[540,540]}
if not args.view:
 details=Image.new('RGB',(1800,3600),(40,42,44));d=ImageDraw.Draw(details)
 for row,f in enumerate([1,37,41,73,153,193]):
  for col,name in enumerate(['game','right','opposite']):
   im=Image.open(W/'details'/name/f'p{f:03d}.png').convert('RGB').resize((600,600),Image.Resampling.LANCZOS);details.paste(im,(col*600,row*600));d.text((col*600+10,row*600+10),f'{name}, {(f-1)/40:.2f}s',fill='white')
 details.save(H/'close_phases_r68.jpg',quality=94)
(H/('media_receipt_'+args.view+'.json' if args.view else 'media_receipt.json')).write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(json.dumps(receipt,indent=2))
