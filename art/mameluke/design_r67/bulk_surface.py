"""Same evaluated mesh/triangles, batched coordinate extraction only."""
import bpy,numpy as np

def surface(ob):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    try:
        me.calc_loop_triangles()
        coords=np.empty(len(me.vertices)*3,dtype=np.float32);me.vertices.foreach_get('co',coords);coords=coords.reshape(-1,3)
        matrix=np.asarray(ev.matrix_world,dtype=np.float32)
        world=(coords@matrix[:3,:3].T+matrix[:3,3]).astype(np.float64)
        tri=np.empty(len(me.loop_triangles)*3,dtype=np.int32);me.loop_triangles.foreach_get('vertices',tri)
        return world,tri.reshape(-1,3).tolist()
    finally:ev.to_mesh_clear()

def compare(old,objects):
    rows=[]
    for ob in objects:
        a,t=old(ob);b,u=surface(ob)
        error=float(np.max(np.abs(a-b)));assert np.array_equal(np.asarray(t),np.asarray(u)) and error<2e-6,(ob.name,error)
        rows.append(dict(object=ob.name,vertices=len(a),triangles=len(t),max_world_difference_m=error,triangle_indices_exact=True))
    return rows
