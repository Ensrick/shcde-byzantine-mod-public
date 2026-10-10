from pathlib import Path
import bpy,sys,json
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c,render_sprites as rs
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));rows=[];checked=[]
for phase,path,sha in [('before',rec['source_scene'],rec['source_sha256']),('after',rec['scene'],rec['scene_sha256'])]:
 p=R/path;assert c.sha(p)==sha;bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
 if phase=='after':
  assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['original_mesh_hashes'].items() if n not in rec['allowed_objects'])
  assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['new_mesh_hashes'].items());assert all(c.material_hash(bpy.data.materials[n])==v for n,v in rec['original_material_hashes'].items());assert all(c.rig_hash(bpy.data.objects[n])==v for n,v in rec['original_rig_hashes'].items())
  for n,v in rec['original_states'].items():assert json.loads(json.dumps(c.state(bpy.data.objects[n])))==(rec['new_states'][n] if n in rec['allowed_objects'] else v),n
  cape=bpy.data.objects[rec['allowed_objects'][0]];brooch=bpy.data.objects[rec['allowed_objects'][1]];assert brooch.parent_bone==cape.parent_bone=='spine_03';assert not brooch.animation_data or not brooch.animation_data.action
  checked.append({'scene_sha256':sha,'all_protected_mesh_material_rig_and_attachment_states_match':True,'cape_clasp_chest_attachments_present':True,'drape_height_m':rec['drape_height_m'],'actual_surface_pairs':rec['contact_triangle_pairs'],'scope':'Static full scale outfit only; not full-motion/other variants/author/game acceptance'})
 variants=json.loads((R/'art/cataphract/review/shared_shield_drop_r72/scene_receipt.json').read_text())['variants']
 for v in variants:
  for n in v['all_objects']:
   if v['key']!='sentinel_round/flower_border':bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
 cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);cam=gk.ensure_camera('R90 restored cape review')
 views=[('front',(0,1,-.09)),('rear',(0,-1,-.09))]
 if phase=='after':views+=[('front_right',(.7,.7,-.09)),('rear_left',(-.7,-.7,-.09)),('side',(-1,0,-.09))]
 for label,d in views:
  target=(0,-.21,1.69);gk.aim_camera(cam,target,d,1.9);f=H/(phase+'_'+label+'.png');gk.render_png(cam,f,(640,800));rows.append({'path':f.name,'sha256':c.sha(f),'phase':phase,'view':label,'target':target,'direction':d,'ortho':1.9});print('## R90 rendered',phase,label,flush=True)
 if phase=='after':
  gk.aim_camera(cam,(0,-.12,1.15),(-.7,-.7,-.32),3.4);f=H/'after_mounted.png';gk.render_png(cam,f,(800,800));rows.append({'path':f.name,'sha256':c.sha(f),'phase':phase,'view':'mounted rear quarter'});print('## R90 rendered mounted',flush=True)
(H/'saved_checks.json').write_text(json.dumps({'status':'PASS reopened protected static scope','rows':checked},indent=2)+'\n',encoding='utf-8');(H/'render_receipt.json').write_text(json.dumps({'method':'Actual saved-native Cycles views, fixed hoplite-b lighting; matching source before and proposed restoration, no raster retouch','rows':rows},indent=2)+'\n',encoding='utf-8')
