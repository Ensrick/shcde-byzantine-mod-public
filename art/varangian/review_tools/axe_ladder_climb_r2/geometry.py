from mathutils.bvhtree import BVHTree
from fast_surface import geom
def overlap(a,b):
    if a is None or b is None or any(a['hi'][i]<b['lo'][i] or b['hi'][i]<a['lo'][i] for i in range(3)):return 0
    for x in (a,b):
        if x['tree'] is None:x['tree']=BVHTree.FromPolygons(x['v'],x['t'],all_triangles=True)
    return len(a['tree'].overlap(b['tree']))
