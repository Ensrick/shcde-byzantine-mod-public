"""Actual evaluated mesh targets versus intended444-key fixture, not metadata."""
import bpy,json,sys,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;fixture=np.load(folder.parent/'shoulder_v1/audited_target_fixture.npz');pins=fixture['pins']
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth']
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=False
rows=[]
for frame in [1,50,120,140,180,250,444]:
 bpy.context.scene.frame_set(frame);bpy.context.view_layer.update();q,t=gk.world_mesh(cloth)
 error=np.linalg.norm(q[pins]-fixture['positions'][frame-1],axis=1)
 rows.append(dict(frame=frame,maximum_evaluated_target_error_m=float(error.max()),worst_vertex=int(pins[int(error.argmax())])))
record=dict(samples=len(rows),rows=rows,pass_evaluated_targets=all(r['maximum_evaluated_target_error_m']<1e-6 for r in rows),
 scope='Actual cloth-disabled evaluated world mesh versus nominal fixture at7 poses. No complete444/649 coverage or physical attachment claim.')
(folder/'evaluated_attachment_targets.json').write_text(json.dumps(record,indent=2));print('## Actual evaluated target checks',json.dumps(record),flush=True)
assert record['pass_evaluated_targets']
