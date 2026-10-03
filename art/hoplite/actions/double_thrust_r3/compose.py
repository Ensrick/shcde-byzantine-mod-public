"""Native-clock candidate sequence and matched elbow recovery proofs."""
from pathlib import Path
import sys,json,hashlib
from PIL import Image
HERE=Path(__file__).resolve().parent;HOP=HERE.parents[1]
sys.path.insert(0,str(HOP/'review/tools'));sys.dont_write_bytecode=True
from atlas_gif import tinted,TEAMS,with_bands,save_gif
OUT=HOP/'review/double_thrust_r3_2026-10-02';OUT.mkdir(parents=True,exist_ok=True)
def tile(key,still=False):
 root=HERE/('out/stills' if still else 'out/review')
 b=Image.open(root/(key+'.png'));m=Image.open(root/(key+'_mask.png'))
 box=b.getchannel('A').getbbox();assert box and box[0]>0 and box[1]>0 and box[2]<b.width and box[3]<b.height,(key,box)
 return tinted(b,m,TEAMS['red'])
def proof():
 im=Image.new('RGB',(1120,880))
 for i,view in enumerate(('front','side','close','unobstructed')):
  im.paste(tile(f'overhand_level_{view}_015',True),((i%2)*560,(i//2)*440))
 with_bands(im,'Hoplite | direct overhead recovery','Front / side / quarter / shield hidden for arm diagnosis only | candidate').save(OUT/'recovery_arm_proof.png')
 before=tile('before_level_side_066',True);after=tile('overhand_level_side_015',True)
 im=Image.new('RGB',(1120,440));im.paste(before,(0,0));im.paste(after,(560,0))
 with_bands(im,'Recovery | installed raised elbow (left), direct return (right)','Matched camera and look; comparable post-strike recovery point | candidate').save(OUT/'elbow_recovery_before_after.png')
if '--proof-only' in sys.argv:proof();raise SystemExit(0)
files={}
for pitch in ('level','up','down'):
 frames=[];delays=[];picks=[]
 for kind in ('low','overhand','high','overhand'):
  ticks=21 if kind=='overhand' else 45
  for t in range(0,ticks,2):
   im=Image.new('RGB',(864,352))
   for j,view in enumerate(('game','side')):im.paste(tile(f'{kind}_{pitch}_{view}_{t:03d}'),(j*432,0))
   frames.append(with_bands(im,f'Hoplite | {pitch} | two low pokes / overhead / two high pokes / overhead',
    'Game angle (left), true side (right) | proposed native cycle: 3.30 seconds | candidate'))
   # GIF centiseconds: the two adjacent odd-length actions round in opposite
   # directions. Each 66-update pair and the 132-update loop are exact.
   delays.append(20 if kind=='overhand' else 30 if t==ticks-1 else 50)
   if t!=ticks-1:delays[-1]=50
   if (kind!='overhand' and t in (4,10,22,30,40)) or (kind=='overhand' and t in (4,10,16)):picks.append(len(frames)-1)
 path=OUT/f'hoplite_combat_{pitch}.gif';size=save_gif(path,frames,delays);assert size<4.5e6
 with Image.open(path) as im:
  total=0
  for i in range(im.n_frames):im.seek(i);im.load();total+=im.info['duration']
  assert total==3300,(path,total)
  files[path.name]={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':size,'decoded_frames':im.n_frames,'duration_ms':total}
 sheet=Image.new('RGB',(864,204*len(picks)))
 for j,i in enumerate(picks):sheet.paste(frames[i].resize((432,204),Image.Resampling.LANCZOS),(216,j*204))
 sheet.save(OUT/f'sequence_{pitch}.png')
proof()
manifest={'files':files,'source_blend':str(HERE/'out/hoplite_double_thrusts.blend'),
 'source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [HERE/'out/hoplite_double_thrusts.blend',HERE/'audit.json',HERE/'edit_contract.json',*HERE.glob('low_*.json'),*HERE.glob('high_*.json'),*HERE.glob('overhand_*.json')]},
 'timing':'40Hz, 45-update double + 21-update overhead, repeated with higher double: 132 updates / 3.3s. Proposed paired-pass route, not installed playback.',
 'review':'Pending author review; installed sprites/runtime/audio unchanged. GIF decode/crop checks and scoped saved-file audit accompany these clips.'}
(OUT/'preview.json').write_text(json.dumps(manifest,indent=2)+'\n')
