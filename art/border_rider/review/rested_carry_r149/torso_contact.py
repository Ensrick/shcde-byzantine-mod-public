"""Exposed left-back contact in the torso frame, avoiding arm-following drift."""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy,geometry_reader as geo
REFERENCE=np.array([.22,-.10,2.01])
def exposed(rotation,translation,offset=.023):
    seed=rotation@REFERENCE+translation;back=rotation@np.array([0.,1.,0.]);hits=[]
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH' or ob.hide_render or not ob.visible_camera:continue
        if not ('Cloth' in ob.name or 'Mantle' in ob.name or 'Warrior_Part_Upper' in ob.name):continue
        p,t=geo.world(ob);tree=BVHTree.FromPolygons(p,t,all_triangles=True)
        h=tree.ray_cast(Vector(seed+back*.65),Vector(-back),1.3)
        if h[0] is not None:hits.append((float((np.array(h[0])-seed)@back),ob.name,np.array(h[0]),np.array(h[1]),h[2]))
    assert hits,'Actual left-back garment contact absent'
    distance,name,p,n,face=max(hits,key=lambda h:h[0]);n=n if n@back>0 else -n
    assert -.25<distance<.22,('Back selection too far from named torso region',distance)
    return p+n*offset,{'object':name,'surface':p.tolist(),'normal':n.tolist(),'torso_seed':seed.tolist(),'projection_distance_m':distance,'surface_offset_m':offset,'evaluated_face':int(face)}
