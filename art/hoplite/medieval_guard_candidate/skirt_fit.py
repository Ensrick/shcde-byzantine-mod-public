"""Fit the donor cloth around the approved tunic's rest envelope."""
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def fit(obj, indices, body, rig, clearance=.014):
    body.data.calc_loop_triangles()
    triangles=[tuple(t.vertices) for t in body.data.loop_triangles
               if body.data.polygons[t.polygon_index].material_index==0]
    transform=rig.matrix_world.inverted() @ body.matrix_world
    points=[transform @ v.co for v in body.data.vertices]
    tree=BVHTree.FromPolygons(points,triangles,all_triangles=True)
    displacements=[]
    for i in indices:
        v=obj.data.vertices[i]
        z=max(.615,min(.995,v.co.z))
        origin=Vector((0,.015,z))
        direction=Vector((v.co.x,v.co.y-.015,0)).normalized()
        hit,normal,face,distance=tree.ray_cast(origin,direction,1.)
        if hit is None:
            # The approved tunic has a front slit: borrow the adjacent surface envelope.
            hit,normal,face,_=tree.find_nearest(origin+direction*.24)
            distance=max(0.,direction.dot(hit-origin))
        old=v.co.copy()
        radius=max((Vector((v.co.x,v.co.y,z))-origin).length,distance+clearance)
        v.co.x=origin.x+direction.x*radius
        v.co.y=origin.y+direction.y*radius
        displacements.append((v.co-old).length)
    return {'envelope':'approved Male_Peasant_Body material 0, rest coordinates',
                    'clearance_m':clearance,'max_radial_expansion_m':max(displacements),
                    'skinning':'pelvis locked above z=.98; smooth thigh share reaching .90 at z=.80; cross-center blend x=-.08 to +.08'}
