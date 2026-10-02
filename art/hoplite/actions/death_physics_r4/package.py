"""Tint the actual Cycles/mask frames and assemble bounded review media."""
import sys,json
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'review/tools'))
import atlas_gif as ag
OUT=HERE.parents[1]/'review/death_physics_r4_2026-10-02';OUT.mkdir(parents=True,exist_ok=True)
def tile(root,view,index):
 k=f'{view}_{index:03d}'
 return ag.tinted(Image.open(root/(k+'.png')),Image.open(root/(k+'_mask.png')),ag.TEAMS['red'])
for kind in ['forward']:
 for mode in ['before','after','after_body','knees','knees_before','knees_body']:
  root=HERE/'out/review'/kind/mode
  if not (root/'still.json').exists():continue
  spec=json.loads((root/'still.json').read_text());idx=spec['indices'][0]
  ims=[ag.with_bands(tile(root,v,idx),f'{kind.replace("back_arrow","arrow")} / {mode} / {v}','Equipment hidden to inspect body landing' if mode=='after_body' else 'Cycles, current outfit, red team') for v in spec['views']]
  sheet=Image.new('RGB',(ims[0].width*len(ims),ims[0].height));
  for j,im in enumerate(ims):sheet.paste(im,(j*im.width,0))
  sheet.save(OUT/(kind+'_'+mode+'_landing.png'))
 before=OUT/(kind+'_before_landing.png');after=OUT/(kind+'_after_landing.png')
 if before.exists() and after.exists():
  a,b=Image.open(before),Image.open(after);pair=Image.new('RGB',(a.width,a.height+b.height));pair.paste(a,(0,0));pair.paste(b,(0,a.height))
  pair.resize((1008,595),Image.Resampling.LANCZOS).save(OUT/(kind+'_before_after.png'))
 before=OUT/(kind+'_knees_before_landing.png');after=OUT/(kind+'_knees_landing.png')
 if before.exists() and after.exists():
  a,b=Image.open(before),Image.open(after);pair=Image.new('RGB',(a.width,a.height+b.height));pair.paste(a,(0,0));pair.paste(b,(0,a.height))
  pair.resize((1008,595),Image.Resampling.LANCZOS).save(OUT/(kind+'_knees_before_after.png'))
 native=(HERE/'out/review'/kind/'after_native/clip.json').exists()
 root=HERE/'out/review'/kind/('after_native' if native else 'after')
 if not (root/'clip.json').exists():continue
 spec=json.loads((root/'clip.json').read_text());indices=spec['indices']
 views=list(spec['views']);frames=[]
 for idx in indices:
  ims=[tile(root,v,idx) for v in views];row=Image.new('RGB',(ims[0].width*len(ims),ims[0].height))
  for j,im in enumerate(ims):row.paste(im,(j*im.width,0))
  row=row.resize((896,352),Image.Resampling.LANCZOS)
  frames.append(ag.with_bands(row,f'Hoplite / {"arrow" if kind=="back_arrow" else "forward melee"} / Bullet ragdoll','Game angle | closer view - '+('native 24-phase timing, 75 ms/phase' if native else 'original physics time, 30 fps bake')))
 ag.save_gif(OUT/('hoplite_'+kind+'_ragdoll_r4.gif'),frames,ag.durations(len(frames),1000) if native else [100]*(len(frames)-1)+[1000])
 # A small contact sheet lets the reviewer see each important stage without scrubbing.
 selected=[0,3,6,9,12,16,20,len(frames)-1];cells=[frames[min(i,len(frames)-1)].resize((448,204)) for i in selected]
 sheet=Image.new('RGB',(896,816))
 for j,im in enumerate(cells):sheet.paste(im,((j%2)*448,(j//2)*204))
 sheet.save(OUT/(kind+'_motion_sheet.png'))
print(OUT)
