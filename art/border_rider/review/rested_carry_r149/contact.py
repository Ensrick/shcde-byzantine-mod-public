"""Resolve the exposed garment behind the preserved left shoulder each pose."""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy,geometry_reader as geo
BODY_IDS=(3639,3637,3641)
def exposed(rotation,offset=.023):
    body,_=geo.world(next(o for o in bpy.context.scene.objects if o.name.endswith('Warrior_Part_Upper')))
    seed=body[list(BODY_IDS)].mean(0);back=rotation@np.array([0.,1.,0.]);hits=[]
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH' or ob.hide_render or not ob.visible_camera:continue
        if not ('Cloth' in ob.name or 'Mantle' in ob.name or 'Warrior_Part_Upper' in ob.name):continue
        p,t=geo.world(ob);tree=BVHTree.FromPolygons(p,t,all_triangles=True)
        h=tree.ray_cast(Vector(seed+back*.6),Vector(-back),1.2)
        if h[0] is not None:hits.append((float((np.array(h[0])-seed)@back),ob.name,np.array(h[0]),np.array(h[1]),h[2]))
    assert hits,'Exposed shoulder/back ray contact absent'
    distance,name,p,n,face=max(hits,key=lambda h:h[0]);n=n if n@back>0 else -n
    return p+n*offset,{'object':name,'surface':p.tolist(),'normal':n.tolist(),'underlying_shoulder':seed.tolist(),'projection_distance_m':distance,'surface_offset_m':offset,'evaluated_face':int(face)}
