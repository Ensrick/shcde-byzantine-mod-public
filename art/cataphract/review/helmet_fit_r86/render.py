"""Reopen both outfits, verify bounded geometry edit and compare actual head fit."""
from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c,render_sprites as rs
receipts=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rows=[];checked=[]
for key,rec in receipts['variants'].items():
 scene_path=R/rec['scene'];assert c.sha(scene_path)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(scene_path));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];parts={x['object']:x for x in rec['parts']}
 assert c.rig_hash(rig)==rec['original_rig_hash']
 assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['original_mesh_hashes'].items() if n not in parts)
 assert all(c.material_hash(bpy.data.materials[n])==v for n,v in rec['original_material_hashes'].items())
 assert all(json.loads(json.dumps(c.state(bpy.data.objects[n])))==dict(st,hide_render=True) if n=='CC0_Head_Only' else json.loads(json.dumps(c.state(bpy.data.objects[n])))==st for n,st in rec['original_object_states'].items())
 assert bpy.data.objects['CC0_Head_Only'].hide_render
 for name,part in parts.items():
  o=bpy.data.objects[name];assert c.mesh_hash(o)==part['new_mesh_hash']
  signature={'edges':[list(e.vertices) for e in o.data.edges],'faces':[list(p.vertices) for p in o.data.polygons],'uv':[[list(x.uv) for x in uv.data] for uv in o.data.uv_layers],'weights':[[[g.group,g.weight] for g in v.groups] for v in o.data.vertices],'materials':[p.material_index for p in o.data.polygons]}
  assert c.digest(signature)==part['topology_uv_weights_material_indices_sha256']
 variants=json.loads((R/'art/cataphract/review/shared_shield_drop_r72/scene_receipt.json').read_text())['variants']
 for v in variants:
  for n in v['all_objects']:
   if v['key']!='sentinel_round/flower_border':bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
 rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);cam=gk.ensure_camera('R86 helmet fit close review')
 def render(label,target,d,ortho,res=(640,800)):
  gk.aim_camera(cam,target,d,ortho);f=H/(key+'_'+label+'.png');gk.render_png(cam,f,res);rows.append({'path':f.name,'sha256':c.sha(f),'variant':key,'label':label,'target':target,'direction':d,'ortho':ortho});print('## R86 rendered',key,label,flush=True)
 for name,d in [('front',(0,1,-.08)),('side',(-1,0,-.08))]:render('after_'+name,(0,-.335,2.245),d,.78)
 render('after_mounted',(0,-.3,1.18),(-.65,1,-.35),3.5,(800,800))
 render('after_rear',(0,-.335,2.245),(0,-1,-.08),.78)
 # Restore exact original coordinates in the renderer only for matched baseline.
 bpy.data.objects['CC0_Head_Only'].hide_render=rec['original_object_states']['CC0_Head_Only']['hide_render']
 backups={}
 for name,part in parts.items():
  o=bpy.data.objects[name];backups[name]=[v.co.copy() for v in o.data.vertices]
  for vertex,original in zip(o.data.vertices,part['original_coords']):vertex.co=Vector(original)
  if o.data.shape_keys:
   backups[name+'_shape_keys']={s.name:[v.co.copy() for v in s.data] for s in o.data.shape_keys.key_blocks}
   for s in o.data.shape_keys.key_blocks:
    for vertex,original in zip(s.data,part['original_shape_coords'][s.name]):vertex.co=Vector(original)
  assert c.mesh_hash(o)==part['original_mesh_hash']
 bpy.context.view_layer.update()
 for name,d in [('front',(0,1,-.08)),('side',(-1,0,-.08))]:render('before_'+name,(0,-.335,2.245),d,.78)
 for name,coords in backups.items():
  if name.endswith('_shape_keys'):continue
  for vertex,co in zip(bpy.data.objects[name].data.vertices,coords):vertex.co=co
  if bpy.data.objects[name].data.shape_keys:
   for s in bpy.data.objects[name].data.shape_keys.key_blocks:
    for vertex,co in zip(s.data,backups[name+'_shape_keys'][s.name]):vertex.co=co
  assert c.mesh_hash(bpy.data.objects[name])==parts[name]['new_mesh_hash']
 bpy.context.view_layer.update()
 bpy.data.objects['CC0_Head_Only'].hide_render=True
 checked.append({'variant':key,'scene_sha256':rec['scene_sha256'],'original_rig_fists_body_horse_armor_and_equipment_preserved':True,'all_original_materials_unchanged':True,'all_object_attachment_transforms_unchanged':True,'original_head_hidden_per_author':True,'helmet_plume_topology_uv_weights_material_indices_preserved':True,'helmet_plume_similarity_and_original_head_visibility_only':True,'actual_surface_diagnostics':rec['surface_diagnostics_after'],'scope':'Static phase; not complete-action containment/cloth or game certification.'})
(H/'saved_checks.json').write_text(json.dumps({'status':'PASS reopened scope and exact matched-before coordinate checks','variants':checked},indent=2)+'\n',encoding='utf-8')
(H/'render_receipt.json').write_text(json.dumps({'method':'Actual native Cycles geometry with hoplite-b lighting; original coordinates restored only in renderer for matched before views. No image generation or retouch.','rows':rows},indent=2)+'\n',encoding='utf-8')
