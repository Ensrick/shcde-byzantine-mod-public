"""Independent exact preservation and rearward/flat orientation checks."""
import bpy,json,hashlib,sys,numpy as np,math
from pathlib import Path
from mathutils import Vector,Matrix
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
for n in m['bow_part_names']:assert gk.matrix_error(bpy.data.objects[n].matrix_world,world)<1e-6
normal=world.to_3x3().col[0].normalized();axis=world.to_3x3().col[2].normalized()
assert normal.dot(Vector((1,0,0)))>.99999
assert (axis-Vector((0,math.cos(math.radians(35)),math.sin(math.radians(35))))).length<1e-6
expected_origin=Matrix(objects[m['bow_object']][0]).translation+Vector((.020,0,0))
assert (world.translation-expected_origin).length<1e-6
case=bpy.data.objects['Mameluke_R38_Matching_Sabre_Scabbard'];old=Matrix(objects[case.name][0])
assert gk.matrix_error(case.matrix_world,old@Matrix.Rotation(math.radians(-90),4,'X'))<1e-6
assert (case.matrix_world.translation-old.translation).length<1e-6
assert (case.matrix_world.to_3x3().col[0]-old.to_3x3().col[0]).length<1e-6
delta=case.matrix_world@old.inverted()
for name in ('Mameluke_R38_Scabbard_Suspension_Ring_1','Mameluke_R38_Scabbard_Suspension_Ring_2'):
    assert gk.matrix_error(bpy.data.objects[name].matrix_world,delta@Matrix(objects[name][0]))<1e-6
assert 'gear_model' not in bpy.data.objects[m['bow_object']].data
(H/'verified.json').write_text(json.dumps({'candidate_sha256':sha(dst),'reopened':True,
 'all_mesh_uv_skin_normals_exact':len(geo),'all_rigs_poses_fingers_materials_images_exact':True,
 'only_seven_prop_world_transforms_and_two_strap_point_sets_changed':True,'bow_case_string_lip_share_exact_frame':True,
 'bow_yz_origin_preserved_20mm_outward_clearance_angle_35_deg':True,'scabbard_minus90_length_roll_mouth_axis_scale_fixed':True,'rings_share_scabbard_delta':True,
 'plane_normal_world':list(normal),'upper_limb_axis_world':list(axis),'native_bow_not_embedded':True,
 'coverage':'Static placement/preservation; actual surface audit and multi-angle visual review separate.'},indent=2))
print('## R40 bow elevation, scabbard roll and preservation verified',flush=True)
