"""Slower overhead recovery, preserved strike and double pokes; actual review timing."""
from pathlib import Path
import sys,json,hashlib
from PIL import Image
HERE=Path(__file__).resolve().parent;HOP=HERE.parents[1];R3=HERE.parent/'double_thrust_r3'
sys.path.insert(0,str(HOP/'review/tools'));sys.dont_write_bytecode=True
from atlas_gif import tinted,TEAMS,with_bands,save_gif
OUT=HOP/'review/overhand_pacing_r6_2026-10-03';OUT.mkdir(parents=True,exist_ok=True)
files={}
for pitch in ('level','up','down'):
 frames=[];delays=[];picks=[]
 for kind in ('low','overhand','high','overhand'):
  ticks=29 if kind=='overhand' else 45;root=(HERE if kind=='overhand' else R3)/'out/review'
  indices=sorted({*range(0,ticks,2),13}) if kind=='overhand' else list(range(0,ticks,2))
  for t in indices:
   im=Image.new('RGB',(864,352))
   for j,view in enumerate(('game','side')):
    key=f'{kind}_{pitch}_{view}_{t:03d}';b=Image.open(root/(key+'.png'));m=Image.open(root/(key+'_mask.png'))
    box=b.getchannel('A').getbbox();assert box and 0<box[0] and 0<box[1] and box[2]<b.width and box[3]<b.height
    im.paste(tinted(b,m,TEAMS['red']),(432*j,0))
   frames.append(with_bands(im,f'Hoplite | {pitch} | overhead return: 400 ms',
    'Game angle (left), true side (right) | 3.70-second review cycle | strike unchanged'))
   delays.append(30 if kind=='overhand' and t==12 else 20 if kind=='overhand' and t==13 else 50 if t!=ticks-1 else 20 if kind=='overhand' else 30)
   if kind=='overhand':picks.append(len(frames)-1)
 path=OUT/f'hoplite_combat_{pitch}.gif';size=save_gif(path,frames,delays);assert size<4.5e6
 with Image.open(path) as im:
  total=0
  for i in range(im.n_frames):im.seek(i);im.load();total+=im.info['duration']
  assert total==3700
  files[path.name]={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'decoded_frames':im.n_frames,'duration_ms':total}
 sheet=Image.new('RGB',(864,408*16))
 for j,i in enumerate(picks[:16]):sheet.paste(frames[i],(0,408*j))
 sheet.save(OUT/f'overhead_sequence_{pitch}.png')
(OUT/'preview.json').write_text(json.dumps({'files':files,'approved_baseline_commit':'9c51df6',
 'source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [HERE/'out/hoplite_overhand_pacing.blend',HERE/'audit.json',HERE/'edit_contract.json',*HERE.glob('overhand_*.json')]},
 'timing':'R5 preparation5 and drive8/contact13 retained; recovery8 -> 16 updates; overhead29 and full review cycle148 / 3.7 sec. Low/high renders reused from approved R3. Native cadence integration is pending; no automatic compression of recovery.',
 'status':'Overhead recovery adjustment pending author review; no export/install'},indent=2)+'\n')
