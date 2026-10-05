"""Reopen both scenes: bounded steel shader edits; all assembly preserved."""
import bpy,json,hashlib,sys,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(H.parent/'design_r15'),str(R/'art/tools')]
import preservation as pv,gear_kit as gk
definitions=(H.parent/'design_r23/verify.py').read_text().split("src=Path(m['source'])")[0];exec(compile(definitions,str(H.parent/'design_r23/verify.py'),'exec'))
def images():return {im.name:hashlib.sha256(im.packed_file.data).hexdigest() for im in bpy.data.images if im.packed_file}
src=Path(m['source']);assert sha(src)==m['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.view_layer.update()
geo=pv.geometry_snapshot();ns=normals();pose=pv.poses();world={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects};flags={o.name:(o.hide_render,o.hide_viewport,o.hide_get()) for o in bpy.context.scene.objects};bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'};mats={x.name:graph(x) for x in bpy.data.materials if x.use_nodes};packed=images();rest={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
allowed={(ob,i):c['candidate'] for c in m['changes'] for ob,i in c['bindings']}
dst=Path(m['candidate']);assert sha(dst)==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(dst));bpy.context.view_layer.update()
assert geo==pv.geometry_snapshot() and ns==normals() and pose==pv.poses();assert packed==images()
assert rest=={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
for n,w in world.items():assert gk.matrix_error(bpy.data.objects[n].matrix_world,w)<1e-6 and flags[n]==(bpy.data.objects[n].hide_render,bpy.data.objects[n].hide_viewport,bpy.data.objects[n].hide_get()),n
for n,b in bindings.items():assert [s.material.name if s.material else None for s in bpy.data.objects[n].material_slots]==[allowed.get((n,i),v) for i,v in enumerate(b)],n
for n,g in mats.items():assert graph(bpy.data.materials[n])==g,n
for c in m['changes']:
 old=mats[c['original']];new=graph(bpy.data.materials[c['candidate']]);palette=c.get('palette_node')
 for n,v in old['nodes'].items():
  if n==palette:
   a=new['nodes'][n];assert a[0]==v[0] and a[2:]==v[2:];assert a[1][0]==v[1][0]
  elif c['original']=='br_iron' and n=='Principled BSDF':
   a=new['nodes'][n];assert a[0]==v[0] and a[2:]==v[2:];assert [(k,x) for k,x in a[1] if k!='Base Color']==[(k,x) for k,x in v[1] if k!='Base Color']
  else:assert new['nodes'][n]==v,(c['original'],n)
 for l in new['links']-old['links']:assert l[0].endswith(' R32') or l[2].endswith(' R32'),l
 for l in old['links']-new['links']:assert l[2:] in [('Principled BSDF','Base Color'),('Gold only on leather armor bindings R15','Color1')],l
result={'candidate_sha256':m['candidate_sha256'],'saved_scene_reopened':True,'all_mesh_uv_skin_normals_exact':len(geo),'all_rig_pose_rest_transforms_flags_exact':True,'all_original_shader_graphs_retained_exact':len(mats),'all_original_packed_images_exact':len(packed),'only_allowed_material_bindings_changed':len(allowed),'copied_shader_changes_bounded_to_steel_albedo':True,'cloth_team_masks_gold_roughness_normal_metallic_maps_preserved':True,'installed':False}
(H/'verified.json').write_text(json.dumps(result,indent=2));print('## R32 verified',json.dumps(result),flush=True)
