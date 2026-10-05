"""Independent exact preservation and rearward/flat orientation checks."""
import bpy,json,hashlib,sys,numpy as np
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(H.parent/'design_r15'),str(R/'art/tools')]
import preservation as pv,gear_kit as gk
exec(compile((H.parent/'design_r23/verify.py').read_text().split("src=Path(m['source'])")[0],str(H.parent/'design_r23/verify.py'),'exec'))
def curves():
    return {o.name:{'type':o.data.dimensions,'bevel':o.data.bevel_depth,'bevel_resolution':o.data.bevel_resolution,
                    'splines':[(s.type,[list(p.co) for p in s.points]) for s in o.data.splines]}
            for o in bpy.context.scene.objects if o.type=='CURVE'}
src=Path(m['source']);assert sha(src)==m['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.view_layer.update()
geo=pv.geometry_snapshot();ns=normals();pose=pv.poses();cv=curves()
rest={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
objects={o.name:(list(map(list,o.matrix_world)),o.hide_render,o.hide_viewport,o.hide_get(),o.parent.name if o.parent else None,o.parent_bone) for o in bpy.context.scene.objects}
bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type in ('MESH','CURVE')}
mats={x.name:graph(x) for x in bpy.data.materials if x.use_nodes}
packed={im.name:hashlib.sha256(im.packed_file.data).hexdigest() for im in bpy.data.images if im.packed_file}
dst=Path(m['candidate']);assert sha(dst)==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(dst));bpy.context.view_layer.update()
assert geo==pv.geometry_snapshot() and ns==normals() and pose==pv.poses()
assert rest=={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
assert set(objects)==set(bpy.context.scene.objects.keys())
for k,v in objects.items():
    o=bpy.data.objects[k];actual=(list(map(list,o.matrix_world)),o.hide_render,o.hide_viewport,o.hide_get(),o.parent.name if o.parent else None,o.parent_bone)
    if k in m['changed_world_objects']:assert actual[1:]==v[1:]
    else:assert actual==v,k
for k,v in bindings.items():assert [s.material.name if s.material else None for s in bpy.data.objects[k].material_slots]==v,k
for k,v in mats.items():assert graph(bpy.data.materials[k])==v,k
assert packed=={im.name:hashlib.sha256(im.packed_file.data).hexdigest() for im in bpy.data.images if im.packed_file}
newcurves=curves();assert set(cv)==set(newcurves)
for k,v in cv.items():
    if k in m['changed_curve_points']:
        assert {n:x for n,x in v.items() if n!='splines'}=={n:x for n,x in newcurves[k].items() if n!='splines'}
        assert len(newcurves[k]['splines'])==1 and len(newcurves[k]['splines'][0][1])==3
    else:assert v==newcurves[k],k
world=bpy.data.objects[m['bow_object']].matrix_world
for n in m['changed_world_objects']:assert gk.matrix_error(bpy.data.objects[n].matrix_world,world)<1e-6
normal=world.to_3x3().col[0].normalized();axis=world.to_3x3().col[2].normalized()
assert normal.dot(Vector((1,0,0)))>.99999 and axis.y>.90
assert not any(bpy.data.meshes.get(n) for n in m['removed_native_bow_blocks']['meshes'])
(H/'verified.json').write_text(json.dumps({'candidate_sha256':sha(dst),'reopened':True,
 'all_mesh_uv_skin_normals_exact':len(geo),'all_rigs_poses_fingers_materials_images_exact':True,
 'only_four_prop_world_transforms_and_two_strap_point_sets_changed':True,'bow_case_string_lip_share_exact_frame':True,
 'plane_normal_world':list(normal),'upper_limb_axis_world':list(axis),'native_bow_not_embedded':True,
 'coverage':'Static placement/preservation; actual surface audit and multi-angle visual review separate.'},indent=2))
print('## R39 rearward flank bow and preservation verified',flush=True)
