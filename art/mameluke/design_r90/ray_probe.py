from pathlib import Path
import bpy,json,sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H),str(H.parent/'design_r74')];import fit,idle as old
S=json.loads((H.parent/'design_r89/scene_receipt.json').read_text());bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
o=bpy.data.objects[fit.TORSO];ids=fit.selection(json.loads((H/'probe.json').read_text()))
def check():
 tree=BVHTree.FromPolygons([v.co for v in o.data.vertices],[p.vertices for p in o.data.polygons])
 out=[]
 for z in [1.380,1.385,1.390,1.395,1.400,1.405]:
  for x in [-.04,-.02,0,.02,.04]:
   hit=tree.ray_cast(Vector((x,.04,z)),Vector((0,-1,0)),.20)
   out.append(dict(x=x,z=z,hit=hit[0] is not None,point=list(hit[0]) if hit[0] else None))
 return out
before=check()
for i in ids:o.data.vertices[i].co=fit.corrected(o.data.vertices[i].co)
o.data.update();after=check()
(H/'ray_probe.json').write_text(json.dumps(dict(before=before,after=after),indent=2));print('## front neckline ray probe',json.dumps(dict(before=before,after=after)),flush=True)
