"""Retiming only: retain R5 drive, double its direct recovery to 400 ms."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Quaternion,Vector
HERE=Path(__file__).resolve().parent;R3=HERE.parent/'double_thrust_r3'
sys.path.insert(0,str(HERE.parent));sys.dont_write_bytecode=True
import b1_common as b1
BASE=HERE.parent/'overhand_pacing_r5/out/hoplite_overhand_pacing.blend'
contract={'request':"Too fast still, it's the recovery on it that's too fast",'baseline':str(BASE),'baseline_sha256':hashlib.sha256(BASE.read_bytes()).hexdigest(),
 'allowed':'Retiming of three overhead aim actions only; no spatial pose edits.',
 'protected':'Approved low/high double-poke poses and timing; all original actions, geometry, materials, fingers, equipment mount, rest skeleton, scales and installed game files.',
 'timing':'Raise5 and drive8 unchanged from R5; contact13 unchanged. Recovery8 -> 16 updates (200 -> 400 ms), with no guard hold. Overhead29 / 725 ms. Low45 + overhead29 + high45 + overhead29 = 148 updates / 3.7 sec.',
 'runtime':'Review only. Longer motion no longer fits the previous 132-update route; native cadence integration must be resolved separately after motion review. No runtime/damage/audio changes or automatic compression of this approved-candidate recovery.',
 'status':'Candidate for author review; no sprite export/install'}
(HERE/'edit_contract.json').write_text(json.dumps(contract,indent=2)+'\n')
ns={'__file__':str(R3/'build.py')}
# Read the source serialization helpers without executing either builder.
ref=R3.parent/'single_thrust_r2/build.py'
exec(compile(ref.read_text().split('bpy.ops.wm.open_mainfile(filepath=str(BASE))')[0],str(ref),'exec'),ns)
bpy.ops.wm.open_mainfile(filepath=str(BASE));ctx=b1.Ctx();ctx.detach()
for pitch in ('level','up','down'):
 d=json.loads((R3/f'overhand_{pitch}.json').read_text());a=next(iter(d['actions'].values()))
 source=[{n:(Quaternion(a['rotation_quaternion'][n][i]),Vector(a['location'][n][i]) if n in a['location'] else Vector()) for n in b1.BODY} for i in range(len(a['frames']))]
 poses=[];frames=[i/4 for i in range(117)]
 for t in frames:
  s=t if t<=5 else 5+(t-5)*4/8 if t<=13 else 9+(t-13)*12/16
  x=s*4;i=min(len(source)-2,int(x));poses.append(ns['mix'](source[i],source[i+1],x-i))
 r=ns['rows'](poses);keys={}
 for prop,seqs in r.items():
  for n,seq in seqs.items():
   for j in range(len(seq[0])):keys[(f'pose.bones["{n}"].{prop}',j)]=[v for t,q in zip(frames,seq) for v in (t,q[j])]
 name=f'Hoplite_Overhand_{pitch}_R6';action=b1.ac.write_keys(name,ctx.rig,keys);action.use_fake_user=True
 d['actions']={name:{'frames':frames,**r}};d['meta']['events_ticks']['contacts']=[13]
 d['meta']['duration_seconds']=.725;d['meta']['events_ticks']['loop']=29
 d['meta']['description']='R5 strike retained, recovery doubled to 400 ms; no guard hold; original path retained'
 (HERE/f'overhand_{pitch}.json').write_text(json.dumps(d,indent=1)+'\n')
ctx.scene.render.fps=40;ctx.scene.render.fps_base=1
(HERE/'out').mkdir(exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'out/hoplite_overhand_pacing.blend'))
