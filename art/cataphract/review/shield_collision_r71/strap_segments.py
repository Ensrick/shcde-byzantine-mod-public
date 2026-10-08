"""Local convex cells for a compound strap/pad shape, retaining its hollow grip."""
import bpy,numpy as np

def cells(parts,size=.035):
 result=[]
 for o in parts:
  ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
  raw=np.array([ev.matrix_world@v.co for v in me.vertices]);groups={}
  for tri in me.loop_triangles:
   index=me.polygons[tri.polygon_index].material_index
   name=me.materials[index].name if index<len(me.materials) and me.materials[index] else ''
   if not any(word in name.lower() for word in ['strap','grip','pad']):continue
   points=raw[list(tri.vertices)];key=tuple(np.floor(points.mean(0)/size).astype(int))
   groups.setdefault((name,key),[]).extend(points.tolist())
  ev.to_mesh_clear()
  for (name,key),points in groups.items():
   points=np.unique(np.array(points),axis=0)
   if len(points)<4 or np.linalg.matrix_rank(points-points.mean(0),tol=1e-7)<3:
    # A ribbon can be an open surface; a 2mm envelope gives it a valid volume.
    points=np.concatenate([points+np.array([0,0,.001]),points-np.array([0,0,.001])])
   result.append((name,points))
 return result
