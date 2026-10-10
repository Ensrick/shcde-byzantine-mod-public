"""Scale-body metal tone only, original packed PBR textures and all geometry retained."""
from pathlib import Path
import bpy,sys,json,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';W.mkdir(exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c,render_sprites as rs
source=json.loads((R/'art/cataphract/review/helmet_seat_r87/scene_receipt.json').read_text(encoding='utf-8'))['variants']['scale']
p=R/source['scene'];assert c.sha(p)==source['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
parts=[bpy.data.objects[n] for n in ['Cataphract_R83_Full_Original_Torso','Cataphract_R83_Full_Original_boots']]
assert all(not o.hide_render for o in parts)
meshes={o.name:c.mesh_hash(o) for o in scene.objects if o.type=='MESH'};states={o.name:c.state(o) for o in scene.objects};mats={m.name:c.material_hash(m) for m in bpy.data.materials};rigs={o.name:c.rig_hash(o) for o in scene.objects if o.type=='ARMATURE'}
def images():
 result={}
 for im in bpy.data.images:
  if im.type!='IMAGE':continue
  import hashlib
  # Hash original encoded payloads instead of decoding every unrelated packed
  # texture into RAM. Identical payloads retain all original pixel content.
  if im.packed_file:payload=bytes(im.packed_file.data)
  else:
   file=Path(bpy.path.abspath(im.filepath))
   if not file.is_file():continue
   payload=file.read_bytes()
  result[im.name]={'source_payload_sha256':hashlib.sha256(payload).hexdigest(),'packed':bool(im.packed_file),'color_space':im.colorspace_settings.name}
 return result
original_images=images();changes=[];copies={}
for o in parts:
 for slot in o.material_slots:
  old=slot.material;assert old and old.use_nodes
  if old.name not in copies:
   new=old.copy();new.name='Cataphract_R88_Dark_Steel_'+old.name
   nt=new.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
   base=bs.inputs['Base Color'].links[0].from_socket;metal=bs.inputs['Metallic'].links[0].from_socket;rough=bs.inputs['Roughness'].links[0].from_socket
   assert base.node.type=='TEX_IMAGE' and metal.node.type=='TEX_IMAGE' and rough.node.type=='TEX_IMAGE'
   mask_image=metal.node.image;pixels=np.empty(len(mask_image.pixels),dtype=np.float32);mask_image.pixels.foreach_get(pixels);a=pixels.reshape(-1,4)[:,:3].mean(axis=1)
   assert np.count_nonzero(a>.7)>100 and np.count_nonzero(a<.1)>100,'Metal/leather selection missing'
   tone=nt.nodes.new('ShaderNodeHueSaturation');tone.name='R88_Desaturate_Darken_Metal';tone.inputs['Saturation'].default_value=.12;tone.inputs['Value'].default_value=.62;nt.links.new(base,tone.inputs['Color'])
   blend=nt.nodes.new('ShaderNodeMixRGB');blend.name='R88_Metal_Only_Original_Leather';blend.blend_type='MIX';nt.links.new(metal,blend.inputs[0]);nt.links.new(base,blend.inputs[1]);nt.links.new(tone.outputs['Color'],blend.inputs[2]);nt.links.new(blend.outputs['Color'],bs.inputs['Base Color'])
   range_node=nt.nodes.new('ShaderNodeMapRange');range_node.name='R88_Worn_Steel_Roughness';range_node.inputs['From Min'].default_value=0;range_node.inputs['From Max'].default_value=1;range_node.inputs['To Min'].default_value=.35;range_node.inputs['To Max'].default_value=.58;nt.links.new(rough,range_node.inputs['Value'])
   rb=nt.nodes.new('ShaderNodeMixRGB');rb.name='R88_Metal_Only_Roughness';nt.links.new(metal,rb.inputs[0]);nt.links.new(rough,rb.inputs[1]);nt.links.new(range_node.outputs['Result'],rb.inputs[2]);nt.links.new(rb.outputs['Color'],bs.inputs['Roughness'])
   copies[old.name]=new
   changes.append({'source_material':old.name,'derived_material':new.name,'metal_mask_image':mask_image.name,'metal_pixels_above_point7':int(np.count_nonzero(a>.7)),'leather_pixels_below_point1':int(np.count_nonzero(a<.1)),'saturation':.12,'linear_value':.62,'metal_roughness_range':[.35,.58],'source_maps_unchanged':True})
  slot.material=copies[old.name]
after_images=images()
if after_images!=original_images:
 (H/'failed_image_check.json').write_text(json.dumps({'before':original_images,'after':after_images},indent=2)+'\n',encoding='utf-8')
 raise AssertionError('Source image pixels changed; see failed_image_check.json')
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in meshes.items())
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in mats.items())
assert all(c.rig_hash(bpy.data.objects[n])==v for n,v in rigs.items())
for n,v in states.items():
 now=c.state(bpy.data.objects[n]);allowed=dict(v)
 if n in [o.name for o in parts]:allowed['materials']=[(link,copies[mat].name) for link,mat in v['materials']]
 assert now==allowed,('Object state changed',n)
dest=W/'Cataphract_Full_Scale_Dark_Steel_R88.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
copy_names={n:m.name for n,m in copies.items()}
receipt={'status':'PROPOSED material-only static review','source_scene':source['scene'],'source_sha256':source['scene_sha256'],'scene':dest.relative_to(R).as_posix(),'scene_sha256':c.sha(dest),'changed_objects':[o.name for o in parts],'changes':changes,'original_mesh_hashes':meshes,'original_material_hashes':mats,'original_states':states,'original_rig_hashes':rigs,'images':original_images,'new_material_hashes':{m.name:c.material_hash(m) for m in copies.values()}}
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
print('## R88 SAVED',changes,flush=True)
# Reopen native scene: verify the complete protected assembly before rendering.
bpy.ops.wm.open_mainfile(filepath=str(dest));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in meshes.items());assert all(c.material_hash(bpy.data.materials[n])==v for n,v in mats.items());assert images()==original_images
assert all(c.rig_hash(bpy.data.objects[n])==v for n,v in rigs.items());assert all(c.material_hash(bpy.data.materials[n])==v for n,v in receipt['new_material_hashes'].items())
for n,v in states.items():
 allowed=json.loads(json.dumps(v))
 if n in receipt['changed_objects']:allowed['materials']=[[link,copy_names[mat]] for link,mat in v['materials']]
 assert json.loads(json.dumps(c.state(bpy.data.objects[n])))==allowed,n
(H/'saved_checks.json').write_text(json.dumps({'status':'PASS reopened material-only scope','all_meshes_shape_keys_uvs_weights_and_material_indices_preserved':True,'all_original_materials_preserved':True,'all_original_texture_pixels_preserved':True,'all_rigs_and_object_attachments_preserved':True,'only_changed_slots':receipt['changed_objects'],'coverage':'Saved static scene; no animation/export/game acceptance.'},indent=2)+'\n',encoding='utf-8')
variants=json.loads((R/'art/cataphract/review/shared_shield_drop_r72/scene_receipt.json').read_text())['variants']
for v in variants:
 for n in v['all_objects']:
  if v['key']!='sentinel_round/flower_border':bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);cam=gk.ensure_camera('R88 scale tone review');rows=[]
for label,target,d,ortho,res in [
 ('front',(0,-.335,2.245),(0,1,-.08),.78,(640,800)),
 ('side',(0,-.335,2.245),(-1,0,-.08),.78,(640,800)),
 ('rear',(0,-.335,2.245),(0,-1,-.08),.78,(640,800)),
 ('mounted',(0,-.3,1.18),(-.65,1,-.35),3.5,(800,800)),
 ('body',(0,-.28,1.65),(-.5,1,-.2),1.65,(800,900))]:
 gk.aim_camera(cam,target,d,ortho);f=H/(label+'.png');gk.render_png(cam,f,res);rows.append({'path':f.name,'sha256':c.sha(f),'target':target,'direction':d,'ortho':ortho});print('## R88 RENDERED',label,flush=True)
(H/'render_receipt.json').write_text(json.dumps({'method':'Native Cycles, same source pose/hoplite-b lighting and matched R87 cameras; no raster retouch','rows':rows},indent=2)+'\n',encoding='utf-8')
