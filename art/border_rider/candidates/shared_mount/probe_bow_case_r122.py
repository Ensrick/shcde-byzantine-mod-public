import bpy,json,sys,math
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import check_bow_case_r122 as c
O=c.OUT
results=[]
for y in (.025,.05,.075,.10,.125,.15,.175,.20,.225,.25):
 failures=[]
 for name in ('jab_r117','stab_r118','medium_r120','high_r121'):
  rec=json.loads((O/(name+'_receipt.json')).read_text());bpy.ops.wm.open_mainfile(filepath=str(c.R/rec['candidate']))
  root=bpy.data.objects['BR_R122_Horse_Saddle_Bow_Mount']
  parts=[bpy.data.objects[n] for n in rec['added_objects'] if 'Suspension' not in n]
  targets=[o for o in bpy.context.scene.objects if not o.hide_render and o.type=='MESH' and not o.name.startswith('BR_R122_')]
  for frame in range(rec['start'],rec['end']+1,3):
   bpy.context.scene.frame_set(frame);root.matrix_world=root.matrix_world@Matrix.Translation((0,y,0));bpy.context.view_layer.update()
   ts={o.name:c.surface(o) for o in targets};hit=0
   for o in parts:
    pb,pc=c.surface(o)
    for n,(tb,tc) in ts.items():
     if c.np.any(pc.max(0)<tc.min(0)) or c.np.any(tc.max(0)<pc.min(0)):continue
     hit+=len(pb.overlap(tb))
   if hit:failures.append((name,frame,hit));break
  if failures:break
 results.append({'rearward_offset_m':y,'first_failures':failures})
 print('## R122 bounded rearward fit',y,failures,flush=True)
 if not failures:break
(O/'rearward_fit_trials.json').write_text(json.dumps(results,indent=2))
