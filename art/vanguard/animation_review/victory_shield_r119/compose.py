"""Complete GIFs with decoded-pixel/timing checks, including merged holds."""
import json,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageChops
HERE=Path(__file__).resolve().parent
m=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'))
root=Path(m['raw_render_root'])/'review';root.mkdir(parents=True,exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',15)
for view in ('front_quarter','sword_side','rear_quarter'):
 r=json.loads((HERE/f'{view}_receipt.json').read_text(encoding='utf-8'));assert r['sha256']==m['sha256']
 frames=[]
 for f in r['frames']:
  im=Image.open(Path(r['render_root'])/f'p{f:03d}.png').convert('RGB')
  canvas=Image.new('RGB',(512,540),(35,35,35));canvas.paste(im,(0,28));ImageDraw.Draw(canvas).text((8,5),f'Vanguard victory R119 / {view} / {f}',font=font,fill='white');frames.append(canvas)
 assert len(frames)==42
 atlas=Image.new('RGB',(512*7,540*6))
 for i,im in enumerate(frames):atlas.paste(im,(i%7*512,i//7*540))
 pal=atlas.quantize(colors=256,method=Image.Quantize.MAXCOVERAGE,dither=Image.Dither.NONE)
 qs=[im.quantize(palette=pal,dither=Image.Dither.NONE) for im in frames]
 durations=[round((i+1)*100/12)*10-round(i*100/12)*10 for i in range(len(qs))];assert sum(durations)==3500
 dest=root/f'vanguard_victory_{view}_r119.gif';assert not dest.exists()
 qs[0].save(dest,save_all=True,append_images=qs[1:],duration=durations,loop=0,disposal=2,optimize=False,palette=pal.getpalette())
 gif=Image.open(dest);i=0;total=0
 for k in range(gif.n_frames):
  gif.seek(k);wanted=gif.info['duration'];combined=0
  while combined<wanted:
   assert i<len(qs) and ImageChops.difference(qs[i].convert('RGB'),gif.convert('RGB')).getbbox() is None,(view,k,i)
   combined+=durations[i];i+=1
  assert combined==wanted;total+=wanted
 assert i==42 and total==3500 and dest.stat().st_size<5_000_000
 for band in range(3):
  sheet=Image.new('RGB',(1024,1350),(35,35,35))
  for j,im in enumerate(frames[band*20:(band+1)*20]):sheet.paste(im.resize((256,270)),(j%4*256,j//4*270))
  sheet.save(root/f'all_phases_{view}_{band+1}.jpg',quality=96)
 print(view,'42 checked phases;3500ms;',dest.stat().st_size,'bytes',flush=True)
