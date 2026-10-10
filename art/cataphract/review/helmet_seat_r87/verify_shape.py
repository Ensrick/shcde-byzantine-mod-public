"""Shape-preservation regression on saved rejected and proposed native scenes."""
from pathlib import Path
import bpy,json,sys,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'));import common as c
def test(a,b):
 a=np.asarray(a);b=np.asarray(b);a-=a.mean(0);b-=b.mean(0);s=float(np.sum(a*b)/np.sum(a*a));err=float(np.max(np.linalg.norm(b-a*s,axis=1)))
 return {'best_uniform_scale':s,'nonuniform_residual_max_m':err,'passes_2micrometer_bound':err<2e-6}
rows=[]
for label,rel in [('rejected_R85','art/cataphract/review/helmet_fit_r85/scene_receipt.json'),('proposed_R87','art/cataphract/review/helmet_seat_r87/scene_receipt.json')]:
 r=json.loads((R/rel).read_text(encoding='utf-8'))
 for body,ref in r['variants'].items():
  assert c.sha(R/ref['scene'])==ref['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/ref['scene']));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
  checks={}
  for part in ref['parts']:
   o=bpy.data.objects[part['object']];m=o.matrix_world;checks[o.name]=test([list(m@Vector(v)) for v in part['original_coords']],[list(m@v.co) for v in o.data.vertices])
   if o.data.shape_keys:
    for k in o.data.shape_keys.key_blocks:checks[o.name+'/'+k.name]=test([list(m@Vector(v)) for v in part['original_shape_coords'][k.name]],[list(m@v.co) for v in k.data])
  passes=all(x['passes_2micrometer_bound'] for x in checks.values());assert passes==(label=='proposed_R87'),(label,body,'wrong regression outcome')
  if label=='rejected_R85':assert not checks['Cataphract_Helmet']['passes_2micrometer_bound'] and not checks['Cataphract_Plume']['passes_2micrometer_bound']
  rows.append({'candidate':label,'body':body,'scene_sha256':ref['scene_sha256'],'expected_outcome':'GREEN' if passes else 'RED','checks':checks});print('##',label,body,'GREEN' if passes else 'RED expected',flush=True)
(H/'similarity_regression.json').write_text(json.dumps({'status':'PASS: rejected R85 fails; R87 passes on both bodies and every shape key','scope':'Similarity shape preservation only; no motion/game or author acceptance inferred','rows':rows},indent=2)+'\n',encoding='utf-8')
