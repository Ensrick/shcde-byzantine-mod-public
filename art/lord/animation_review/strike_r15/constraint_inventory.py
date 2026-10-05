"""Read all active constraints rather than assuming one local rotation guard."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;data=json.loads((ROOT/'targets_shoulder.json').read_text());out={}
for s,a in data['frames'][0]['arms'].items():
 for key,n in a['setup']['names'].items():
  out[n]=[]
  for c in rig.pose.bones[n].constraints:
   out[n].append({p:getattr(c,p) for p in ['name','type','mute','influence','owner_space','subtarget','min_x','max_x','min_y','max_y','min_z','max_z','use_limit_x','use_limit_y','use_limit_z','euler_order','use_transform_limit'] if hasattr(c,p)})
(ROOT/'constraint_inventory.json').write_text(json.dumps(out,indent=2));print('## Shoulder constraints',json.dumps({n:rows for n,rows in out.items() if n.endswith('Shoulder')}),flush=True)
