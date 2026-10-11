import bpy,json,sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();tr=[tuple(x.vertices) for x in m.loop_triangles];tree=BVHTree.FromPolygons([e.matrix_world@v.co for v in m.vertices],tr,all_triangles=True);e.to_mesh_clear();return tree,tr
o=bpy.data.objects['Lord_R12_Articulated_Lamellar_Skirt'];d=[]
for f in range(240,361):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();a,tr=surface(o);b,_=surface(bpy.data.objects['Lord_R14_Waist_Cushion']);pairs=a.overlap(b)
 if pairs:
  ids={i for j,k in pairs for i in tr[j]};p=np.array([o.data.vertices[i].co for i in ids]);d.append(dict(frame=f,count=len(pairs),ids=sorted(ids),bounds=[p.min(axis=0).tolist(),p.max(axis=0).tolist()]))
(out/'locations.json').write_text(json.dumps(d,indent=2));print('## R28 waist contacts by frame',json.dumps(d[:4]),flush=True)
