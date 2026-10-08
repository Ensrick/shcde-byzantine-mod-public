from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intake import *
import bpy,numpy as np,sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(R/'art/tools'))
import gear_kit as gk
def world(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();m.calc_loop_triangles()
 v=[ev.matrix_world@x.co for x in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles];ev.to_mesh_clear();return v,t
bpy.ops.wm.open_mainfile(filepath=str(S));s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
report={}
for name in ['Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_R6_Front_Quarter_Armor','R68_Donor_Ground_Blood']:
 o=bpy.data.objects[name];v,t=world(o);a=np.array(v);b=BVHTree.FromPolygons(v,t,all_triangles=True);hits=[]
 for y in [-.6,-.4,-.2]:
  for z in [1.15,1.35,1.5]:
   hit,n,i,dist=b.ray_cast(Vector((-2,y,z)),Vector((1,0,0)),5)
   if hit is not None:hits.append({'origin':[-2,y,z],'hit':list(hit),'normal':list(n),'triangle':t[i]})
 report[name]={'bounds':[a.min(0).tolist(),a.max(0).tolist()],'hits':hits,'visible':not o.hide_render,'scale':list(o.scale)}
(H/'probe.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## probes',json.dumps(report),flush=True)
