from pathlib import Path
import bpy,sys,json
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c,render_sprites as rs
rec=json.loads((H/'scene_receipt.json').read_text());rows=[]
for phase,path,sha in [('before',rec['source_scene'],rec['source_sha256']),('after',rec['scene'],rec['scene_sha256'])]:
 p=R/path;assert c.sha(p)==sha;bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
 if phase=='after':
  assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['original_mesh_hashes'].items());assert all(c.material_hash(bpy.data.materials[n])==v for n,v in rec['original_material_hashes'].items());assert all(c.material_hash(bpy.data.materials[n])==v for n,v in rec['new_material_hashes'].items());assert all(c.rig_hash(bpy.data.objects[n])==v for n,v in rec['original_rig_hashes'].items())
  for n,v in rec['original_states'].items():assert json.loads(json.dumps(c.state(bpy.data.objects[n])))==(rec['new_states'][n] if n in rec['changed_objects'] else v),n
  (H/'saved_checks.json').write_text(json.dumps({'status':'PASS reopened horse material-only scope','scene_sha256':sha,'all_geometry_shape_keys_uvs_weights_poses_attachments_and_original_materials_preserved':True,'r90_approved_cloth_and_clasp_preserved':True,'changed_material_objects':rec['changed_objects'],'mesh_objects_checked':len(rec['original_mesh_hashes']),'materials_checked':len(rec['original_material_hashes']),'coverage':'Static appearance only; not all motions/variant wiring/export/game acceptance'},indent=2)+'\n')
 variants=json.loads((R/'art/cataphract/review/shared_shield_drop_r72/scene_receipt.json').read_text())['variants']
 for v in variants:
  for n in v['all_objects']:
   if v['key']!='sentinel_round/flower_border':bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
 cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);cam=gk.ensure_camera('R91 scale horse review')
 views=[('mounted',(0,-.3,1.13),(-.7,1,-.28),3.3,(800,800))]
 if phase=='after':views+=[('front',(0,-.3,1.13),(0,1,-.16),3.3,(800,800)),('side',(0,-.3,1.13),(-1,0,-.12),3.3,(800,800)),('rear',(0,-.3,1.13),(0,-1,-.16),3.3,(800,800)),('detail',(0,-.67,1.5),(-.65,1,-.12),1.75,(800,900))]
 for label,target,d,ortho,res in views:
  gk.aim_camera(cam,target,d,ortho);f=H/(phase+'_'+label+'.png');gk.render_png(cam,f,res);rows.append({'path':f.name,'sha256':c.sha(f),'phase':phase,'view':label,'target':target,'direction':d,'ortho':ortho});print('## R91 rendered',phase,label,flush=True)
(H/'render_receipt.json').write_text(json.dumps({'method':'Actual saved-native Cycles, fixed hoplite-b lighting and original steel/team shaders; no raster repaint','rows':rows},indent=2)+'\n')
