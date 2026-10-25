import bpy,numpy as np
from mathutils.bvhtree import BVHTree
def surface(o,weights=False):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    a=np.empty(len(me.vertices)*3,dtype=np.float32);me.vertices.foreach_get('co',a);a=a.reshape(-1,3)
    matrix=np.array(ev.matrix_world,dtype=np.float64);v=a@matrix[:3,:3].T+matrix[:3,3]
    t=np.empty(len(me.loop_triangles)*3,dtype=np.int32);me.loop_triangles.foreach_get('vertices',t);t=t.reshape(-1,3)
    out=dict(v=v,t=t,lo=v.min(axis=0),hi=v.max(axis=0),tree=None)
    if weights:
        names={g.index:g.name for g in o.vertex_groups};out['w']=[{names[g.group]:g.weight for g in p.groups} for p in me.vertices]
    ev.to_mesh_clear();return out
def tree(g):
    if g['tree'] is None:g['tree']=BVHTree.FromPolygons(g['v'].tolist(),g['t'].tolist(),all_triangles=True)
    return g['tree']
def overlap(a,b):
    if np.any(a['lo']>b['hi']) or np.any(b['lo']>a['hi']):return 0
    return len(tree(a).overlap(tree(b)))
def hand(g,side):
    ids=[i for i,w in enumerate(g['w']) if sum(v for n,v in w.items() if n=='hand_'+side or (n.endswith('_'+side) and n.startswith(('index','middle','ring','pinky','thumb'))))>=.99999]
    assert len(ids)>500
    return g['v'][ids]
