import bpy,json,hashlib,sys,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(H.parent/'design_r15'),str(R/'art/tools')];import preservation as pv,gear_kit as gk
# Shared exact shader/geometry fingerprint helpers, without R23's builder.
definitions=(H.parent/'design_r23/verify.py').read_text().split("src=Path(m['source'])")[0];exec(compile(definitions,str(H.parent/'design_r23/verify.py'),'exec'))
allresults=[]
for v in m['variants']:
 src=Path(v['source']);assert sha(src)==v['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.view_layer.update();geo=pv.geometry_snapshot();ns=normals();pose=pv.poses();world={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects};flags={o.name:(o.hide_render,o.hide_viewport,o.hide_get()) for o in bpy.context.scene.objects};bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'};mats={x.name:graph(x) for x in bpy.data.materials if x.use_nodes};packed={im.name:sha_data for im in bpy.data.images if im.packed_file for sha_data in [hashlib.sha256(im.packed_file.data).hexdigest()]};rest={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
 attrs={o.name:{a.name:(a.data_type,a.domain,len(a.data)) for a in o.data.attributes} for o in bpy.context.scene.objects if o.type=='MESH'}
 dst=Path(v['candidate']);assert sha(dst)==v['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(dst));bpy.context.view_layer.update();assert geo==pv.geometry_snapshot() and ns==normals() and pose==pv.poses();assert packed=={im.name:hashlib.sha256(im.packed_file.data).hexdigest() for im in bpy.data.images if im.packed_file};assert rest=={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
 for n,w in world.items():assert gk.matrix_error(bpy.data.objects[n].matrix_world,w)<1e-6 and flags[n]==(bpy.data.objects[n].hide_render,bpy.data.objects[n].hide_viewport,bpy.data.objects[n].hide_get()),n
 changes={c['object']:c for c in v['changes']}
 for n,b in bindings.items():assert [s.material.name if s.material else None for s in bpy.data.objects[n].material_slots]==([changes[n]['candidate_material']]+b[1:] if n in changes else b),n
 for n,g in mats.items():assert graph(bpy.data.materials[n])==g,n
 for c in v['changes']:
  ob=bpy.data.objects[c['object']];a=ob.data.attributes[c['attribute']];values=np.empty(len(a.data),np.float32);a.data.foreach_get('value',values);assert hashlib.sha256(values.tobytes()).hexdigest()==c['attribute_values_sha256'];assert a.domain=='FACE' and a.data_type=='FLOAT';old=mats[c['original_material']];new=graph(bpy.data.materials[c['candidate_material']]);assert all(new['nodes'][n]==x for n,x in old['nodes'].items());assert all(n.endswith(' R33') for n in set(new['nodes'])-set(old['nodes']))
  for l in new['links']-old['links']:assert l[0].endswith(' R33') or l[2].endswith(' R33'),l
  for l in old['links']-new['links']:assert l[2:] in [('Principled BSDF','Base Color'),('Principled BSDF','Metallic')],l
 for n,a in attrs.items():
  now={x.name:(x.data_type,x.domain,len(x.data)) for x in bpy.data.objects[n].data.attributes};assert all(now[k]==x for k,x in a.items());assert set(now)-set(a)==({changes[n]['attribute']} if n in changes else set()),n
 allresults.append({'finish':v['finish'],'candidate_sha256':v['candidate_sha256'],'all_mesh_uv_skin_normals_exact':len(geo),'all_rig_pose_rest_transforms_visibility_exact':True,'all_original_shader_graphs_retained_exact':len(mats),'all_original_packed_images_exact':len(packed),'only_two_material_bindings_and_semantic_face_attributes_changed':True,'existing_nodes_roughness_normal_maps_and_team_masks_preserved':True})
(H/'verified.json').write_text(json.dumps({'variants':allresults,'saved_scenes_reopened':True,'installed':False},indent=2));print('## R33 both variants verified',flush=True)
