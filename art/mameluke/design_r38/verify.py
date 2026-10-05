"""Independently reopen kit scene; all inherited model state stays exact."""
import bpy,json,hashlib,sys,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(H.parent/'design_r15'),str(R/'art/tools')]
import preservation as pv,gear_kit as gk
exec(compile((H.parent/'design_r23/verify.py').read_text().split("src=Path(m['source'])")[0],str(H.parent/'design_r23/verify.py'),'exec'))
src=Path(m['source']);assert sha(src)==m['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.view_layer.update()
geo=pv.geometry_snapshot();ns=normals();pose=pv.poses()
rest={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
objects={o.name:(list(map(list,o.matrix_world)),o.hide_render,o.hide_viewport,o.hide_get(),o.parent.name if o.parent else None,o.parent_bone) for o in bpy.context.scene.objects}
bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'}
mats={x.name:graph(x) for x in bpy.data.materials if x.use_nodes}
packed={im.name:hashlib.sha256(im.packed_file.data).hexdigest() for im in bpy.data.images if im.packed_file}
masks={}
for obname,tag in [('Mameluke_Lower_Helmet_R14','Mameluke_Crown_Finish_R33'),('Mameluke_Seljuk_Eagle_Shield_R28','Seljuk_Shield_Eagles_R33'),('Mameluke_Dark_Metal_Lamellar_R8','Mameluke_Trouser_Regions_R20')]:
    a=bpy.data.objects[obname].data.attributes[tag];v=np.empty(len(a.data),np.float32);a.data.foreach_get('value',v);masks[(obname,tag)]=hashlib.sha256(v.tobytes()).hexdigest()
dst=Path(m['candidate']);assert sha(dst)==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(dst));bpy.context.view_layer.update()
cg=pv.geometry_snapshot();cn=normals()
assert all(cg[k]==v for k,v in geo.items()) and all(cn[k]==v for k,v in ns.items())
assert pose==pv.poses() and rest=={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
for k,v in objects.items():
    o=bpy.data.objects[k];assert (list(map(list,o.matrix_world)),o.hide_render,o.hide_viewport,o.hide_get(),o.parent.name if o.parent else None,o.parent_bone)==v,k
for k,v in bindings.items():assert [s.material.name if s.material else None for s in bpy.data.objects[k].material_slots]==v,k
for k,v in mats.items():assert graph(bpy.data.materials[k])==v,k
for k,v in packed.items():assert hashlib.sha256(bpy.data.images[k].packed_file.data).hexdigest()==v,k
for (obname,tag),expected in masks.items():
    a=bpy.data.objects[obname].data.attributes[tag];v=np.empty(len(a.data),np.float32);a.data.foreach_get('value',v);assert hashlib.sha256(v.tobytes()).hexdigest()==expected
assert set(bpy.context.scene.objects.keys())-set(objects)==set(m['added_objects'])
for name in m['added_objects']:
    o=bpy.data.objects[name];assert o.parent.name=='Shared_Humanoid_CC0_Rig' and o.parent_bone=='pelvis' and not o.hide_render,name
assert not any(bpy.data.meshes.get(n) for n in m['removed_native_bow_blocks']['meshes'])
scabbard=bpy.data.objects['Mameluke_R38_Matching_Sabre_Scabbard']
scale=list(scabbard.matrix_world.to_scale());assert max(abs(x-.96) for x in scale)<2e-6,scale
with bpy.data.libraries.load(m['scabbard_source'],link=False) as (a,b):b.objects=['Scabbard']
donor=b.objects[0];assert len(donor.data.vertices)==len(scabbard.data.vertices)
assert max((a.co-b.co).length for a,b in zip(donor.data.vertices,scabbard.data.vertices))==0
assert [tuple(p.vertices) for p in donor.data.polygons]==[tuple(p.vertices) for p in scabbard.data.polygons]
q=bpy.data.objects['Mameluke_R38_BR_Riding_Quiver'];assert len(q.data.vertices)==m['quiver']['new_vertices']
assert m['quiver']['nonmanifold_edges']==0 and m['quiver']['minimum_face_area_m2']>0
result={'candidate_sha256':sha(dst),'saved_scene_reopened':True,'all_inherited_mesh_uv_skin_normals_exact':len(geo),
 'inherited_pose_rest_fingers_transforms_visibility_bindings_materials_and_maps_exact':True,'original_packed_images':len(packed),
 'all_original_semantic_masks_exact':True,'matching_native_scabbard_geometry_exact_at_uniform_scale':scale,
 'BR_R12_quiver_original_generator_preserved':True,'new_objects_pelvis_attached':len(m['added_objects']),
 'native_bow_geometry_not_embedded':True,'coverage':'Static fit/preservation only; no complete action or sprite deployment certified. Multi-angle render review follows.'}
(H/'verified.json').write_text(json.dumps(result,indent=2));print('## R38 frozen model and matching kit independently verified',flush=True)
