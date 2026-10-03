"""Contact sheets and timed GIFs from actual headless renders only."""
import json
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent
r=json.loads((HERE/'final_receipt.json').read_text());allframes={}
def gif_durations(count,step_ms):
 # GIF stores centiseconds. Quantize cumulative time, rather than shortening
 # every 75ms walking sample to 70ms and accidentally speeding the gait up.
 boundaries=[round(i*step_ms/10)*10 for i in range(count+1)]
 return [boundaries[i+1]-boundaries[i] for i in range(count)]
for label,pair in r['pairs'].items():
 dirs=[HERE/'final_frames'/label/v for v in ('three_quarter','side')]
 if not all(d.exists() for d in dirs):continue
 seq=[sorted(d.glob('*.png')) for d in dirs]
 if not seq[0]:continue
 assert [p.name for p in seq[0]]==[p.name for p in seq[1]]
 frames=[]
 for paths in zip(*seq):
  canvas=Image.new('RGB',(672,398),(58,62,65));draw=ImageDraw.Draw(canvas)
  for i,p in enumerate(paths):
   im=Image.open(p).convert('RGBA');canvas.paste(im,(i*336,30),im);draw.text((i*336+10,10),label.replace('_',' ')+' / '+('3/4','side')[i]+' / '+p.stem,fill='white')
  frames.append(canvas)
 stride=int(seq[0][1].stem)-int(seq[0][0].stem);ms=1000*stride/pair['fps'];gifframes=frames[:-1] if pair.get('plume_loop') else frames;gifframes[0].save(HERE/(label+'.gif'),save_all=True,append_images=gifframes[1:],duration=gif_durations(len(gifframes),ms),loop=0,disposal=2);allframes[label]=(frames,ms)
 indices=[round(i*(len(frames)-1)/5) for i in range(6)]
 sheet=Image.new('RGB',(1344,1194),(58,62,65))
 for i,index in enumerate(indices):sheet.paste(frames[index],((i%2)*672,(i//2)*398))
 sheet.save(HERE/(label+'_motion.png'))
for name,parts in [('rest_ready_cycle',('rest_to_ready','ready_to_rest')),('hipfire_cycle',('rest_to_aim','aim_to_rest'))]:
 if all(p in allframes for p in parts):
  frames=[];durations=[]
  for p in parts:
   f,ms=allframes[p];frames.extend(f[:-1]);durations.extend(gif_durations(len(f)-1,ms))
  frames[0].save(HERE/(name+'.gif'),save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2)
folder=HERE/'final_frames/plume_detail/side';paths=sorted(folder.glob('*.png'))
if paths:
 frames=[]
 for p in paths:
  im=Image.open(p).convert('RGBA');canvas=Image.new('RGB',im.size,(58,62,65));canvas.paste(im,(0,0),im);frames.append(canvas)
 stride=int(paths[1].stem)-int(paths[0].stem)
 gifframes=frames[:-1] if r['pairs']['inspection'].get('plume_loop') else frames
 gifframes[0].save(HERE/'plume_detail.gif',save_all=True,append_images=gifframes[1:],duration=gif_durations(len(gifframes),1000*stride/r['pairs']['inspection']['fps']),loop=0,disposal=2)
 sheet=Image.new('RGB',(1080,840),(58,62,65));draw=ImageDraw.Draw(sheet)
 for i in range(6):
  index=round(i*(len(frames)-1)/5);x=(i%3)*360;y=(i//3)*420;sheet.paste(frames[index],(x,y+20));draw.text((x+10,y+4),'plume / '+paths[index].stem,fill='white')
 sheet.save(HERE/'plume_detail_motion.png')
folder=HERE/'join_proof'
for clip in sorted(folder.glob('*')):
 if not clip.is_dir():continue
 views=('three_quarter','side');seq=[sorted((clip/view).glob('*.png')) for view in views]
 if any(len(paths)!=3 for paths in seq):continue
 out=Image.new('RGB',(1008,796),(58,62,65));draw=ImageDraw.Draw(out)
 for y,paths in enumerate(seq):
  for x,p in enumerate(paths):
   im=Image.open(p).convert('RGBA');out.paste(im,(x*336,y*398+30),im);draw.text((x*336+6,y*398+10),clip.name+' / '+views[y]+' / '+p.stem,fill='white')
 out.save(HERE/(clip.name+'_join_proof.png'))
for label in ('rest_to_aim','walk','run'):
 folders=[HERE/'final_proof'/label/v for v in ('front','side','back','three_quarter')]
 if not all(f.exists() for f in folders):continue
 out=Image.new('RGB',(1008,1592),(58,62,65));draw=ImageDraw.Draw(out)
 for y,folder in enumerate(folders):
  for x,p in enumerate(sorted(folder.glob('*.png'))):
   im=Image.open(p).convert('RGBA');out.paste(im,(336*x,398*y+30),im);draw.text((336*x+10,398*y+10),f'{folder.name} / {p.stem}',fill='white')
 out.save(HERE/(label+'_four_angles.png'))
print('Real-frame GIFs and sheets assembled.')
