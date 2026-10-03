"""Regression check: loose death props keep their facing after scene re-evaluation."""
import bpy,sys,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2];sys.path.insert(0,str(REPO/'runtime/preview/tools'))
import unit_fire_siphoner_final as unit
p=unit.Posing();maximum=0.;samples=0
for block in ('death_arrow','death_forward'):
 for phase in (1,12,24):
  for facing in range(8):
   p.pose(block,phase,False);p.face(block,facing);bpy.context.view_layer.update();before={o.name:np.array(o.matrix_world.copy()) for o in p.loose};frame=bpy.context.scene.frame_current;sub=bpy.context.scene.frame_subframe;bpy.context.scene.frame_set(frame,subframe=sub);bpy.context.view_layer.update()
   for o in p.loose:
    error=float(np.max(np.abs(np.array(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world)-before[o.name])));maximum=max(maximum,error);assert error<1e-5,(block,phase,facing,o.name,error)
   samples+=1
p.restore();r=json.loads((HERE/'final_receipt.json').read_text());(HERE/'export_pose_checks.json').write_text(json.dumps({'candidate_sha256':r['candidate_sha256'],'complete':True,'samples':samples,'max_world_matrix_error_after_re_evaluation':maximum,'regression':'Freeze sampled loose death object animation before facing; beauty and projected shadow must use the same world transforms.'},indent=2));print('EXPORT FACING RE-EVALUATION PASSED',samples,maximum,flush=True)
