"""Bulk evaluated coordinates; actual triangles and overlap rules unchanged."""
import bpy,numpy as np

def geom(o):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    if not me.vertices or not me.loop_triangles:
        ev.to_mesh_clear();return None
    co=np.empty(len(me.vertices)*3,dtype=np.float32);me.vertices.foreach_get('co',co);co=co.reshape(-1,3)
    matrix=np.array(ev.matrix_world,dtype=np.float64);world=co@matrix[:3,:3].T+matrix[:3,3]
    triangles=np.empty(len(me.loop_triangles)*3,dtype=np.int32);me.loop_triangles.foreach_get('vertices',triangles)
    result=dict(v=world,t=triangles.reshape(-1,3),lo=world.min(axis=0),hi=world.max(axis=0),tree=None)
    ev.to_mesh_clear();return result
