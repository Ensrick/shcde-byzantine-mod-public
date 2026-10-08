"""Collision-only board geometry; straps keep their open forearm cavity."""
import bpy,numpy as np

def physical_mesh(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
 excluded=[];triangles=[]
 for tri in me.loop_triangles:
  slot=me.polygons[tri.polygon_index].material_index
  name=me.materials[slot].name if slot<len(me.materials) and me.materials[slot] else ''
  if any(word in name.lower() for word in ['strap','grip','pad']):excluded.append(name);continue
  triangles.append(list(tri.vertices))
 raw=np.array([ev.matrix_world@v.co for v in me.vertices]);ev.to_mesh_clear()
 if not triangles:return np.zeros((0,3)),np.zeros((0,3),dtype=int),sorted(set(excluded))
 triangles=np.array(triangles,dtype=int);used,indices=np.unique(triangles,return_inverse=True)
 return raw[used],indices.reshape((-1,3)),sorted(set(excluded))
