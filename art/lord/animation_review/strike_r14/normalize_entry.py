"""Remove a palm-residual offset from an early target trial; exact accepted entry."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;data=json.loads((ROOT/'targets.json').read_text())
approved=json.loads((ROOT.parent/'overhead_r13/raised/manifest.json').read_text());original=Matrix(approved['weapon_world_matrix'])
offset=Matrix(data['frames'][0]['weapon_world_matrix']).translation-original.translation
for row in data['frames']:
 f=row['frame'];t=max(0,min(1,(f-8)/11));weight=1-t*t*(3-2*t);shift=offset*weight
 W=Matrix(row['weapon_world_matrix']);W.translation-=shift;row['weapon_world_matrix']=[list(r) for r in W]
 for c in row['arms'].values():
  point=Vector(c['desired_palm_world'])-shift;c['desired_palm_world']=list(point);c['target_palm_rig_preheight']=list(rig.matrix_world.inverted()@bindings.inverse_height(point))
(ROOT/'targets.json').write_text(json.dumps(data,indent=2));print('## Entry target normalized',list(offset),flush=True)
