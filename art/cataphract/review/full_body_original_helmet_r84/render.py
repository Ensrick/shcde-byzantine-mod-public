from pathlib import Path
import bpy,sys,json,numpy as np,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c,render_sprites as rs
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));p=R/rec['scene'];assert c.sha(p)==rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
assert c.rig_hash(rig)==rec['original_rig_hash']
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['original_mesh_hashes'].items())
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in rec['original_material_hashes'].items())
for n,st in rec['original_object_states'].items():
 allowed=dict(st)
 if n in rec['old_outfit_hidden']:allowed['hide_render']=True;allowed['hide_viewport']=True
 assert json.loads(json.dumps(c.state(bpy.data.objects[n])))==allowed,n
source=json.loads((H/rec['original_armor_receipt']).read_text(encoding='utf-8'))
with bpy.data.libraries.load(str(R/source['scene']),link=False) as (src,dst):dst.objects=[x['source_object'] for x in rec['outfit_parts']]
topology=[]
for item,original in zip(rec['outfit_parts'],dst.objects):
 o=bpy.data.objects[item['object']];assert c.mesh_hash(o)==item['raw_mesh_sha256'];assert o.parent==rig
 assert len(o.data.vertices)==len(original.data.vertices)
 assert [tuple(f.vertices) for f in o.data.polygons]==[tuple(f.vertices) for f in original.data.polygons]
 assert [tuple(e.vertices) for e in o.data.edges]==[tuple(e.vertices) for e in original.data.edges]
 assert [[list(x.uv) for x in uv.data] for uv in o.data.uv_layers]==[[list(x.uv) for x in uv.data] for uv in original.data.uv_layers]
 assert len(o.data.materials)==len(original.data.materials)
 for m,om in zip(o.data.materials,original.data.materials):
  # Library loading adds .001 image names. Compare actual packed texture bytes
  # and color interpretation first, then the exact shader with aligned IDs.
  restore=[]
  for node in om.node_tree.nodes:
   if node.type!='TEX_IMAGE':continue
   actual=m.node_tree.nodes[node.name];assert actual.type=='TEX_IMAGE'
   assert actual.image and node.image and actual.image.packed_file and node.image.packed_file
   assert hashlib.sha256(actual.image.packed_file.data).digest()==hashlib.sha256(node.image.packed_file.data).digest()
   assert actual.image.colorspace_settings.name==node.image.colorspace_settings.name
   restore.append((node,node.image));node.image=actual.image
  assert c.material_hash(m)==c.material_hash(om),(item['source_object'],'shader mismatch')
  for node,image in restore:node.image=image
 topology.append({'part':item['source_object'],'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'edges_faces_uv_materials_original':True});bpy.data.objects.remove(original,do_unlink=True)
# R84 changes only three visibility flags; every mesh/material/rig is exact.
proof=rec['r84_preservation']
assert c.rig_hash(rig)==proof['rig_hash']
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in proof['mesh_hashes'].items())
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in proof['material_hashes'].items())
for name,st in proof['object_states'].items():
 allowed=dict(st)
 if name in proof['changed_visibility_only']:
  allowed['hide_render']=name==rec['inactive_donor_helmet'];allowed['hide_viewport']=name==rec['inactive_donor_helmet']
 assert json.loads(json.dumps(c.state(bpy.data.objects[name])))==allowed,name
assert not bpy.data.objects['Cataphract_Helmet'].hide_render
assert not bpy.data.objects['Cataphract_Plume'].hide_render
assert bpy.data.objects[rec['inactive_donor_helmet']].hide_render
# Renderer only: keep one actual equipped shield; stored variants untouched.
variants=json.loads((R/'art/cataphract/review/shared_shield_drop_r72/scene_receipt.json').read_text())['variants']
for v in variants:
 for n in v['all_objects']:
  if v['key']!='sentinel_round/flower_border':bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);cam=gk.ensure_camera('Full original mounted review');rows=[]
def render(name,target,d,ortho,res):
 gk.aim_camera(cam,target,d,ortho);f=H/(name+'.png');gk.render_png(cam,f,res);rows.append({'path':f.name,'sha256':c.sha(f),'target':target,'direction':d,'ortho':ortho});print('## rendered',name,flush=True)
render('mounted',(0,-.3,1.18),(-.65,1,-.35),3.5,(900,900))
for name,d in [('front',(0,1,-.12)),('side',(-1,0,-.12)),('back',(0,-1,-.12)),('threequarter',(-.8,1,-.18))]:render(name,(0,-.30,1.67),d,1.66,(720,900))
(H/'saved_checks.json').write_text(json.dumps({'status':'PASS reopened static preservation and original full-asset topology/UV/material checks','source_rig_and_fists_unchanged':True,'r84_only_three_visibility_flags_changed':True,'original_cataphract_helmet_and_plume_restored_exactly':True,'donor_helmet_hidden':True,'body_armor_vertices_unchanged':11680,'body_armor_components_retained':346,'original_actor_meshes_preserved':len(rec['original_mesh_hashes']),'original_actor_materials_preserved':len(rec['original_material_hashes']),'full_original_armor':topology,'all_original_source_components_retained':True,'rendered_glove_substitution':rec['source_glove_masks'],'limits':'Static prototype. No motion/cloth/contact certification or game installation; mounted skirt/cuff fitting needs visual review.'},indent=2)+'\n',encoding='utf-8')
(H/'render_receipt.json').write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'method':'Actual Cycles native geometry with hoplite-b lighting, 12 samples; no image generation, paint-over or Vanguard geometry.','rows':rows},indent=2)+'\n',encoding='utf-8')
