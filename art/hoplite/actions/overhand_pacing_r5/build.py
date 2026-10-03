"""Retiming only: longer 200-ms overhead drive, same full native cycle."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Quaternion,Vector
HERE=Path(__file__).resolve().parent;R3=HERE.parent/'double_thrust_r3'
sys.path.insert(0,str(HERE.parent));sys.dont_write_bytecode=True
import b1_common as b1
BASE=HERE.parent/'overhand_pacing_r4/out/hoplite_overhand_pacing.blend'
contract={'request':"Ok, the overhead jab is a bit fast still",'baseline':str(BASE),'baseline_sha256':hashlib.sha256(BASE.read_bytes()).hexdigest(),
 'allowed':'Retiming of three overhead aim actions only; no spatial pose edits.',
 'protected':'Approved low/high double-poke poses and timing; all original actions, geometry, materials, fingers, equipment mount, rest skeleton, scales and installed game files.',
 'timing':'Raise remains 5 updates; latest jab 5 -> 8 updates (125 -> 200 ms). Contact 10 -> 13. Recovery 11 -> 8 updates (275 -> 200 ms). Overall overhead 21 and full cycle 132 updates unchanged.',
 'runtime':'Still unimplemented. Proposed extra overhead sound moves from motif update55 to58. Native damage clock unchanged.',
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
 poses=[];frames=[i/4 for i in range(85)]
 for t in frames:
  s=t if t<=5 else 5+(t-5)*4/8 if t<=13 else 9+(t-13)*12/8
  x=s*4;i=min(len(source)-2,int(x));poses.append(ns['mix'](source[i],source[i+1],x-i))
 r=ns['rows'](poses);keys={}
 for prop,seqs in r.items():
  for n,seq in seqs.items():
   for j in range(len(seq[0])):keys[(f'pose.bones["{n}"].{prop}',j)]=[v for t,q in zip(frames,seq) for v in (t,q[j])]
 name=f'Hoplite_Overhand_{pitch}_R5';action=b1.ac.write_keys(name,ctx.rig,keys);action.use_fake_user=True
 d['actions']={name:{'frames':frames,**r}};d['meta']['events_ticks']['contacts']=[13]
 d['meta']['description']='200-ms overhead jab; same 21-update action; original path retained'
 (HERE/f'overhand_{pitch}.json').write_text(json.dumps(d,indent=1)+'\n')
ctx.scene.render.fps=40;ctx.scene.render.fps_base=1
(HERE/'out').mkdir(exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'out/hoplite_overhand_pacing.blend'))
