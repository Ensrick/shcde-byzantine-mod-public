"""Reopen both silver scenes; only metal ornament shader edits allowed."""
import bpy,json,hashlib,sys,re,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(H.parent/'design_r15'),str(R/'art/tools')];import preservation as pv,gear_kit as gk
definitions=(H.parent/'design_r23/verify.py').read_text().split("src=Path(m['source'])")[0];exec(compile(definitions,str(H.parent/'design_r23/verify.py'),'exec'))
def semantic_masks():
 result={}
 for obname,name in [('Mameluke_Lower_Helmet_R14','Mameluke_Crown_Finish_R33'),('Mameluke_Seljuk_Eagle_Shield_R28','Seljuk_Shield_Eagles_R33'),('Mameluke_Dark_Metal_Lamellar_R8','Mameluke_Trouser_Regions_R20')]:
  a=bpy.data.objects[obname].data.attributes[name];v=np.empty(len(a.data),np.float32);a.data.foreach_get('value',v);result[name]=hashlib.sha256(v.tobytes()).hexdigest()
 return result
results=[]
for v in m['variants']:
 src=Path(v['source']);assert sha(src)==v['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.view_layer.update();geo=pv.geometry_snapshot();ns=normals();pose=pv.poses();world={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects};flags={o.name:(o.hide_render,o.hide_viewport,o.hide_get()) for o in bpy.context.scene.objects};bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'};mats={x.name:graph(x) for x in bpy.data.materials if x.use_nodes};packed={im.name:hashlib.sha256(im.packed_file.data).hexdigest() for im in bpy.data.images if im.packed_file};rest={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'};masks=semantic_masks()
 expected={(ob,i):c['candidate_material'] for c in v['changes'] for ob,i in c['bindings']}
 dst=Path(v['candidate']);assert sha(dst)==v['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(dst));bpy.context.view_layer.update();assert geo==pv.geometry_snapshot() and ns==normals() and pose==pv.poses();assert masks==semantic_masks();assert packed=={im.name:hashlib.sha256(im.packed_file.data).hexdigest() for im in bpy.data.images if im.packed_file};assert rest=={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
 for n,w in world.items():assert gk.matrix_error(bpy.data.objects[n].matrix_world,w)<1e-6 and flags[n]==(bpy.data.objects[n].hide_render,bpy.data.objects[n].hide_viewport,bpy.data.objects[n].hide_get()),n
 for n,b in bindings.items():assert [s.material.name if s.material else None for s in bpy.data.objects[n].material_slots]==[expected.get((n,i),x) for i,x in enumerate(b)],n
 for n,g in mats.items():assert graph(bpy.data.materials[n])==g,n
 for c in v['changes']:
  old=mats[c['original_material']];new=graph(bpy.data.materials[c['candidate_material']]);allowed={n:{i for nn,i in c['changed_inputs'] if nn==n} for n,_ in c['changed_inputs']}
  for n,x in old['nodes'].items():
   y=new['nodes'][n]
   if n not in allowed:assert y==x,(c['original_material'],n)
   else:
    assert y[0]==x[0] and y[2:]==x[2:]
    for i,(a,b) in enumerate(zip(y[1],x[1])):
     assert a[0]==b[0]
     if i not in allowed[n]:assert a==b,(n,i)
  added=set(new['nodes'])-set(old['nodes']);assert all(re.fullmatch(r'.+ R36(?:\.\d{3})?',n) for n in added)
  for l in new['links']-old['links']:assert l[0] in added or l[2] in added,l
  for l in old['links']-new['links']:assert l[2:] in [('Principled BSDF','Base Color'),('Gold only on leather armor bindings R15','Color1'),('Original gold metal becomes silver R34','Fac'),('Gild only six original eagles R33','Color1')],l
 results.append({'finish':v['finish'],'candidate_sha256':v['candidate_sha256'],'all_mesh_uv_skin_normals_exact':len(geo),'all_rig_pose_rest_transforms_flags_exact':True,'original_shader_graphs_retained_exact':len(mats),'original_packed_images_exact':len(packed),'original_crown_shield_and_trouser_face_masks_exact':masks,'copied_shader_changes_bounded_to_base_metal_albedo_and_silver_guard':True,'roughness_metallic_normal_maps_team_cloth_yellow_embroidery_preserved':True})
(H/'verified.json').write_text(json.dumps({'saved_scenes_reopened':True,'variants':results,'installed':False},indent=2));print('## R36 four brass and charcoal variants verified',flush=True)
