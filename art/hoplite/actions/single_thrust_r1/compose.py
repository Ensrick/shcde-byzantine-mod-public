"""Team-tint Cycles frames and verify GIF timing/canvas bounds."""
from pathlib import Path
import sys,json,hashlib
from PIL import Image
HERE=Path(__file__).resolve().parent;HOP=HERE.parents[1];sys.path.insert(0,str(HOP/'review/tools'));sys.dont_write_bytecode=True
from atlas_gif import tinted,TEAMS,with_bands,save_gif
src=HERE/'out/review';out=HOP/'review/single_thrust_r1_2026-10-02';out.mkdir(parents=True,exist_ok=True)
manifest=json.loads((src/'clip.json').read_text(encoding='utf-8'));files={}
for pitch in ('level','up','down'):
 frames=[]
 for t in manifest['indices']:
  canvas=Image.new('RGB',(1120,440))
  for j,view in enumerate(('game','side')):
   key=f'{pitch}_{view}_{t:03d}';beauty=Image.open(src/(key+'.png'));mask=Image.open(src/(key+'_mask.png'))
   bounds=beauty.getchannel('A').getbbox();assert bounds and bounds[0]>0 and bounds[1]>0 and bounds[2]<560 and bounds[3]<440,(key,bounds)
   canvas.paste(tinted(beauty,mask,TEAMS['red']),(560*j,0))
  frames.append(with_bands(canvas,f'Hoplite | one deliberate thrust | {pitch} | proposed 1.65-second cycle',
    'Game angle (left) and side (right) | Cycles atlas look | full recovery | candidate, not installed'))
 path=out/f'hoplite_single_thrust_{pitch}.gif';size=save_gif(path,frames,[50]*len(frames));assert size<4.5e6
 with Image.open(path) as im:
  delay=0;decoded=im.n_frames
  for i in range(decoded):im.seek(i);im.load();delay+=im.info['duration']
  assert delay==1650,(pitch,delay)
 files[path.name]={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':size,'decoded_frames':decoded,'duration_ms':delay}
 frames[15].save(out/f'contact_{pitch}.png')
 # Sparse sequence for static inspection, at the exact same fixed camera/scale.
 tiles=[frames[i].resize((560,248),Image.Resampling.LANCZOS) for i in (0,8,12,15,20,29)]
 sheet=Image.new('RGB',(1120,744))
 for i,tile in enumerate(tiles):sheet.paste(tile,((i%2)*560,(i//2)*248))
 sheet.save(out/f'sequence_{pitch}.png')
manifest['files']=files;manifest['author_review']='pending';manifest['source_blend']=str(HERE/'out/hoplite_single_thrust.blend')
manifest['checks']='Every rendered beauty has nonempty alpha bounds within canvas; GIFs decode and total 1650 ms, fixed camera and original look. Not an installed/native playback preview.'
(out/'preview.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
