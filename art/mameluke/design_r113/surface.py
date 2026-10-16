import bpy,numpy as np
def surface(ob):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    try:
        co=np.empty(len(me.vertices)*3,dtype=np.float32);me.vertices.foreach_get('co',co);m=np.array(ev.matrix_world);co=co.reshape(-1,3)@m[:3,:3].T+m[:3,3];me.calc_loop_triangles();tri=np.array([t.vertices[:] for t in me.loop_triangles],dtype=np.int32);return co,tri
    finally:ev.to_mesh_clear()
