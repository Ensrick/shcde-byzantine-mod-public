"""Read actual model bounds to identify unnecessary review camera padding."""
from pathlib import Path
import sys,json
import bpy,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H),str(H.parent/'design_r93')]
import motion as a,fit
S=json.loads((H/'idle_scene_receipt.json').read_text())
bpy.ops.wm.open_mainfile(filepath=S['scene']);a.frame(1)
cam=fit.setup_render(1)
fit.old.gk.aim_camera(cam,(0,0,0),(-.7,1.,-.7047),1);bpy.context.view_layer.update()
inv=np.array(cam.matrix_world.inverted());rows=[]
for ob in bpy.context.scene.objects:
 if ob.type not in ['MESH','CURVE'] or ob.hide_render:continue
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
 points=np.array([tuple(e.matrix_world@Vector(p)) for p in e.bound_box])
 projected=points@inv[:3,:3].T+inv[:3,3]
 rows.append({'object':ob.name,'hidden_viewport':ob.hide_get(),'projected_min':projected[:,:2].min(0).tolist(),'projected_max':projected[:,:2].max(0).tolist(),'world_min':points.min(0).tolist(),'world_max':points.max(0).tolist(),'materials':[m.name for m in ob.data.materials if m]})
(H/'framing_inventory.json').write_text(json.dumps(rows,indent=2))
for row in sorted(rows,key=lambda r:max(np.array(r['projected_max'])-r['projected_min']),reverse=True)[:15]:print(json.dumps(row))
