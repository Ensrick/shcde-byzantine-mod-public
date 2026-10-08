"""Scoped frozen shell helpers; importing this module performs no scene edits."""
import bpy
import numpy as np
from mathutils import Matrix


def linear(action):
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for key in fc.keyframe_points:
                        key.interpolation='LINEAR'


def basis(tri):
    tangent=tri[:,1]-tri[:,0]
    normal=np.cross(tangent,tri[:,2]-tri[:,0])
    tangent/=np.maximum(np.linalg.norm(tangent,axis=1),1e-12)[:,None]
    normal/=np.maximum(np.linalg.norm(normal,axis=1),1e-12)[:,None]
    return np.stack((tangent,np.cross(normal,tangent),normal),axis=2)


def freeze(scene,bank,role,midpoints,label):
    old=bpy.data.objects[bank['copies']['Hospitaller R11 | '+role]]
    protected=bpy.data.objects['R24 chest-carried '+role]
    n=len(protected.data.vertices)//2
    source=np.array([v.co[:] for v in protected.data.shape_keys.key_blocks[1].data])
    half=np.linalg.norm(source[:n]-source[n:],axis=1)/2
    assert np.isfinite(half).all() and .0002<half.min() and half.max()<.0025
    faces=[tuple(f.vertices) for f in protected.data.polygons if max(f.vertices)<n]
    triangles=np.array([(f[0],f[i],f[i+1]) for f in faces for i in range(1,len(f)-1)])
    display=[]
    for co in midpoints:
        normals=np.zeros_like(co)
        tri=co[triangles]
        normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        for corner in range(3):
            np.add.at(normals,triangles[:,corner],normal)
        normals/=np.maximum(np.linalg.norm(normals,axis=1),1e-12)[:,None]
        display.append(np.r_[co+normals*half[:,None],co-normals*half[:,None]])
    display=np.array(display,dtype=np.float32)
    obj=protected.copy()
    obj.data=protected.data.copy()
    scene.collection.objects.link(obj)
    obj.name=label+' '+role
    obj.parent=None
    obj.matrix_world=Matrix.Identity(4)
    obj.animation_data_clear()
    obj.shape_key_clear()
    for mod in list(obj.modifiers):
        obj.modifiers.remove(mod)
    obj.data.vertices.foreach_set('co',display[0].ravel())
    obj.shape_key_add(name='Basis')
    obj.data.shape_keys.use_relative=False
    for frame,co in enumerate(display,1):
        key=obj.shape_key_add(name=f'{label} {frame:03d}')
        key.interpolation='KEY_LINEAR'
        key.data.foreach_set('co',co.ravel())
        obj.data.shape_keys.eval_time=key.frame
        obj.data.shape_keys.keyframe_insert('eval_time',frame=frame)
    obj.data.shape_keys.animation_data.action.name=label+' '+role
    linear(obj.data.shape_keys.animation_data.action)
    obj.hide_render=False
    obj.hide_viewport=False
    obj.hide_set(False)
    old.hide_render=True
    bank['copies']['Hospitaller R11 | '+role]=obj.name
    return obj,display,dict(half_shell_thickness_m=[float(half.min()),float(half.max())],display_vertices=2*n)
