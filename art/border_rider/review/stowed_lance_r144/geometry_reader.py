"""Read-only vectorized evaluated mesh extraction, checked against original reader."""
import bpy,numpy as np
def world(ob):
 ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
 points=np.empty(len(me.vertices)*3,dtype=np.float32);me.vertices.foreach_get('co',points)
 tris=np.empty(len(me.loop_triangles)*3,dtype=np.int32);me.loop_triangles.foreach_get('vertices',tris)
 matrix=np.array(ev.matrix_world,dtype=np.float64);points=points.reshape(-1,3).astype(np.float64)@matrix[:3,:3].T+matrix[:3,3]
 ev.to_mesh_clear();return points,tris.reshape(-1,3)
def verify(original,objects):
 errors=[]
 for ob in objects:
  a,t=original(ob);b,u=world(ob);assert np.array_equal(t,u)
  error=float(np.abs(a-b).max());assert error<1e-6,(ob.name,'reader mismatch',error);errors.append(error)
 return max(errors)
