"""Reopen static variant, verify preservation, render actual complete outfit."""
from pathlib import Path
import bpy,json,sys,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c,render_sprites as rs
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));p=R/rec['scene'];assert c.sha(p)==rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
assert c.rig_hash(rig)==rec['original_rig_hash']
assert all(c.mesh_hash(bpy.data.objects[n])==x for n,x in rec['original_mesh_hashes'].items())
assert all(c.material_hash(bpy.data.materials[n])==x for n,x in rec['original_material_hashes'].items())
for n,st in rec['original_object_states'].items():
 allowed=dict(st)
 if n in rec['old_outfit_hidden']:allowed['hide_render']=True;allowed['hide_viewport']=True
 now=json.loads(json.dumps(c.state(bpy.data.objects[n])))
 assert now==allowed,(n,'saved original state changed',{k:[allowed[k],now[k]] for k in allowed if now[k]!=allowed[k]})
for item in rec['outfit_parts']:
 o=bpy.data.objects[item['candidate_object']];assert c.mesh_hash(o)==item['raw_mesh_sha256'];assert o.parent==rig
 assert all(m.object==rig for m in o.modifiers if m.type=='ARMATURE')
 for im in {n.image for m in o.data.materials if m.node_tree for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image}:assert im.packed_file,(o.name,im.name,'unpacked texture')
# Hide unused shield library assemblies only in the review renderer, never the saved scene.
variants=json.loads((R/'art/cataphract/review/shared_shield_drop_r72/scene_receipt.json').read_text())['variants']
for v in variants:
 for n in v['all_objects']:
  if v['key']!='sentinel_round/flower_border':bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.render.threads=2
cam=gk.ensure_camera('R82 scale outfit review');rows=[]
def render(name,target,direction,ortho,res):
 gk.aim_camera(cam,target,direction,ortho);f=H/(name+'.png');gk.render_png(cam,f,res);rows.append({'path':f.name,'sha256':c.sha(f),'camera_target':target,'camera_direction':direction,'ortho':ortho,'frame':1});print('## R82 rendered',name,flush=True)
render('mounted',(0,-.3,1.2),(-.65,1,-.45),3.7,(800,800))
for name,d in [('front',(0,1,-.12)),('side',(-1,0,-.12)),('back',(0,-1,-.12)),('threequarter',(-.8,1,-.18))]:render(name,(0,-.30,1.61),d,1.80,(720,900))
# Outfit-only blue tint proof. The rest of the rider remains source red in this diagnostic.
changed=[];restore=[]
for m in {m for x in rec['outfit_parts'] for m in bpy.data.objects[x['candidate_object']].data.materials if m and m.get('team_colour')}:
 node=m.node_tree.nodes.get('R125_TeamTint');assert node,(m.name,'missing original tint node')
 restore.append((node,list(node.inputs[2].default_value)));strength=float(m.get('team_mask_strength',.94));rgb=(.109,.29,.80);node.inputs[2].default_value=(*(((1-strength)+strength*v)**2.2 for v in rgb),1);changed.append(m.name)
assert changed
render('sleeves_blue',(0,-.30,1.75),(0,1,-.10),1.35,(720,840))
for node,val in restore:node.inputs[2].default_value=val
assert c.rig_hash(rig)==rec['original_rig_hash']
(H/'saved_checks.json').write_text(json.dumps({'status':'PASS static saved source preservation and bind checks','scene_sha256':rec['scene_sha256'],'source_rig_pose_rest_unchanged':True,'original_meshes_preserved':len(rec['original_mesh_hashes']),'original_materials_preserved':len(rec['original_material_hashes']),'original_object_states_preserved_except_two_outfit_visibility_flags':True,'new_outfit_parts_bound_to_receiving_rig':len(rec['outfit_parts']),'original_fist_mesh_weights_and_joints_preserved':True,'texture_maps_packed':True,'scope':'Static opening pose only. Surface intersections, moving skirt/cloth and all-action fitting need further inspection; not game readiness.'},indent=2)+'\n',encoding='utf-8')
(H/'render_receipt.json').write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'native_samples':8,'method':'Actual Cycles sprite lighting; cameras only. Last frame changes only imported sleeve tint in memory, restored after render. No image generation/retouch.','blue_outfit_materials':changed,'rows':rows},indent=2)+'\n',encoding='utf-8')
