"""Three primary clips, aimed counterparts, matched pullback and unobstructed proofs."""
from pathlib import Path
import sys,json,hashlib
from PIL import Image
HERE=Path(__file__).resolve().parent;HOP=HERE.parents[1];sys.path.insert(0,str(HOP/'review/tools'));sys.dont_write_bytecode=True
from atlas_gif import tinted,TEAMS,with_bands,save_gif
src=HERE/'out/review';out=HOP/'review/single_thrust_r2_2026-10-02';out.mkdir(parents=True,exist_ok=True)
manifests={p:json.loads((src/('clip_'+p+'.json')).read_text(encoding='utf-8')) for p in ('level','up','down')}
W,H=432,352;files={};captions={'low':'1. Deep underarm stab','high':'2. Higher thrust','overhand':'3. Deliberate overhand stab'}
def tile(key,still=False):
 folder=HERE/'out/stills' if still else src
 beauty=Image.open(folder/(key+'.png'));mask=Image.open(folder/(key+'_mask.png'));bounds=beauty.getchannel('A').getbbox()
 assert bounds and bounds[0]>0 and bounds[1]>0 and bounds[2]<beauty.width and bounds[3]<beauty.height,(key,bounds)
 return tinted(beauty,mask,TEAMS['red'])
for kind in captions:
 for pitch in ('level','up','down'):
  d=json.loads((HERE/f'{kind}_{pitch}.json').read_text(encoding='utf-8'));ticks=d['meta']['events_ticks']['loop'];ms=round(d['meta']['duration_seconds']*1000);indices=list(range(0,ticks,2));frames=[]
  for t in indices:
   im=Image.new('RGB',(2*W,H))
   for j,view in enumerate(('game','side')):im.paste(tile(f'{kind}_{pitch}_{view}_{t:03d}'),(j*W,0))
   frames.append(with_bands(im,f'Hoplite | {captions[kind]} | {pitch} | {ms/1000:g} seconds',
    'Game angle (left), true side (right) | Cycles atlas look | candidate, not installed'))
  path=out/f'hoplite_stab_{kind}_{pitch}.gif';size=save_gif(path,frames,[50]*len(frames));assert size<4.5e6
  with Image.open(path) as im:
   total=0;count=im.n_frames
   for i in range(count):im.seek(i);im.load();total+=im.info['duration']
   assert total==ms,(path,total,ms)
  files[path.name]={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':size,'decoded_frames':count,'duration_ms':total}
  picks=[0,d['meta']['events_ticks']['chamber']//2,d['meta']['events_ticks']['extension']//2,round(.7*len(frames)),len(frames)-2]
  sheet=Image.new('RGB',(864,204*len(picks)))
  for i,k in enumerate(picks):sheet.paste(frames[k].resize((432,204),Image.Resampling.LANCZOS),(216,i*204))
  sheet.save(out/f'sequence_{kind}_{pitch}.png')
# The matched side pullback proof uses the same scene, fit/camera/lighting/team tint.
before=tile('before_level_side_016',True);after=tile('low_level_side_016',True);assert before.size==after.size
im=Image.new('RGB',(1120,440));im.paste(before,(0,0));im.paste(after,(560,0))
with_bands(im,'Pullback comparison | previous candidate (left), revised stab 1 (right)','Existing fingers and spear mount retained | hand draws back an additional 14 cm').save(out/'pullback_before_after.png')
for kind in captions:
 t=26 if kind=='overhand' else 16
 im=Image.new('RGB',(1120,880))
 for i,view in enumerate(('front','side','close','unobstructed')):im.paste(tile(f'{kind}_level_{view}_{t:03d}',True),((i%2)*560,(i//2)*440))
 with_bands(im,captions[kind]+' | chamber inspection','Front / true side / three-quarter / front with shield hidden for diagnosis only').save(out/f'arm_proof_{kind}.png')
manifest={'files':files,'renders':manifests,'source_blend':str(HERE/'out/hoplite_three_thrusts.blend'),
 'source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [HERE/'out/hoplite_three_thrusts.blend',HERE/'audit.json',HERE/'edit_contract.json',*HERE.glob('*_level.json'),*HERE.glob('*_up.json'),*HERE.glob('*_down.json')]},
 'checks':'Nine GIFs decode at the intended durations; every beauty has nonempty alpha bounds inside its fixed camera. Matched before/after and original atlas look. Sampled saved-file checks in audit.json.',
 'review':'Pending human review; no sprites/runtime/audio/install changes'}
(out/'preview.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
