"""Pre-save complete control continuity; no geometry approval inferred."""
import importlib.util,json,math,sys
from pathlib import Path
from mathutils import Matrix
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r40_recipe',HERE/'motion.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
sen=a.setup();full=json.loads((HERE/'fitted.json').read_text());data=full['basis'];records={}
if '--raise-run-floor' in sys.argv:
 assert 'extra_run_floor_margin_m' not in full
 for b in data['run']:
  p=a.c.br.Pose(sen.rig).fk({n:Matrix(x) for n,x in b.items()});p.apply('pelvis',Matrix.Translation((0,0,.0015)))
  b['pelvis']=a.c.shot.plain(p.basis()['pelvis'])
 full['extra_run_floor_margin_m']=.0015;a.write('fitted.json',full)
for kind,rows in data.items():
 prev=None;details=[];finger=0
 for j,b in enumerate(rows):
  p=a.c.br.Pose(sen.rig).fk({n:Matrix(x) for n,x in b.items()})
  if prev:
   angles={n:math.degrees(prev.m[n].to_quaternion().rotation_difference(mat.to_quaternion()).angle) for n,mat in p.m.items()};angles={n:min(x,360-x) for n,x in angles.items()};details.append({'key':j,'joint':max(angles,key=angles.get),'deg':max(angles.values())})
  for side in 'lr':
   for name in set(p.subtree('hand_'+side))-{'hand_'+side}:
    finger=max(finger,max(abs(b[name][i][k]-a.MOUNT['basis'][name][i][k]) for i in range(4) for k in range(4)))
  prev=p
 records[kind]={'largest_step_deg':max(x['deg'] for x in details),'worst':sorted(details,key=lambda x:x['deg'],reverse=True)[:10],'original_hand_descendant_error':finger};print('## recipe',kind,records[kind],flush=True)
a.write('recipe_check.json',records)
assert all(r['largest_step_deg']<25 and r['original_hand_descendant_error']<2e-5 for r in records.values())
