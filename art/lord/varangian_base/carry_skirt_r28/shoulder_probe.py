import bpy,json,sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path.insert(0,str(repo/'art/tools'));import gear_kit as gk
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);bpy.context.scene.frame_set(240);bpy.context.view_layer.update();rows=[]
for o in bpy.data.objects:
 if o.type!='MESH' or o.hide_render:continue
 V,T=gk.world_mesh(o)
 if not len(T):continue
 tree=BVHTree.FromPolygons(V,T,all_triangles=True)
 for y in [.08,.10,.12,.14,.16]:
  for z in [1.23,1.25,1.27,1.29,1.31]:
   hit,normal,index,distance=tree.ray_cast(Vector((2,y,z)),Vector((-1,0,0)))
   if hit is not None:rows.append(dict(object=o.name,y=y,z=z,x=float(hit.x),triangle=int(index)))
front=[]
for y in [.08,.10,.12,.14,.16]:
 for z in [1.23,1.25,1.27,1.29,1.31]:
  hits=sorted([r for r in rows if r['y']==y and r['z']==z],key=lambda r:-r['x']);front.append(dict(y=y,z=z,hits=hits[:3]))
(out/'shoulder.json').write_text(json.dumps(front,indent=2));print('## R28 shoulder actual front surfaces',json.dumps(front),flush=True)
