"""Hash native geometry, bindings, complete stored motion and packed artwork."""
import hashlib
from array import array
import bpy
def packed(collection,property,width,type='f'):
    values=array(type,[0])*(len(collection)*width)
    collection.foreach_get(property,values)
    return hashlib.sha256(values.tobytes()).hexdigest()
def fingerprint(selection=None,include_actions=True):
    objects={}
    meshes={}
    for o in selection if selection is not None else bpy.data.objects:
        entry={'type':o.type,'matrix':[list(row) for row in o.matrix_basis],'parent':o.parent.name if o.parent else None,'parent_bone':o.parent_bone}
        if o.type=='MESH':
            entry['mesh']=o.data.name
            if o.data.name not in meshes:
                d=o.data
                mesh={'vertices':packed(d.vertices,'co',3),'corner_vertices':packed(d.loops,'vertex_index',1,'i'),'face_sizes':packed(d.polygons,'loop_total',1,'i'),'material_indices':packed(d.polygons,'material_index',1,'i'),
                      'uv':[(u.name,packed(u.data,'uv',2)) for u in d.uv_layers],
                      'weights':hashlib.sha256(repr([[(g.group,g.weight) for g in v.groups] for v in d.vertices]).encode()).hexdigest()}
                if d.shape_keys:mesh['keys']=[(k.name,k.value,packed(k.data,'co',3)) for k in d.shape_keys.key_blocks]
                meshes[d.name]=mesh
        elif o.type=='ARMATURE':
            entry['rest']=[(b.name,[list(row) for row in b.matrix_local],b.length) for b in o.data.bones]
            entry['pose']=[(b.name,[list(row) for row in b.matrix_basis]) for b in o.pose.bones]
        objects[o.name]=entry
    actions={a.name:[(f.data_path,f.array_index,packed(f.keyframe_points,'co',2),packed(f.keyframe_points,'handle_left',2),packed(f.keyframe_points,'handle_right',2),[k.interpolation for k in f.keyframe_points]) for f in a.fcurves] for a in bpy.data.actions} if include_actions else {}
    images={im.name:hashlib.sha256(im.packed_file.data).hexdigest() for im in bpy.data.images if im.packed_file}
    details={'objects':objects,'meshes':meshes,'actions':actions,'images':images}
    result={'geometry_bindings_pose_actions_and_packed_images_sha256':hashlib.sha256(repr((objects,meshes,actions,images)).encode()).hexdigest(),'objects':len(objects),'meshes':len(meshes),'actions':len(actions),'packed_images':len(images)}
    result['components']={kind:{name:hashlib.sha256(repr(value).encode()).hexdigest() for name,value in data.items()} for kind,data in details.items()}
    return result
