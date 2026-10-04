"""Reopen source/candidate; allow exactly two shader constant changes."""
import bpy,sys,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(H.parent/'design_r15'),str(R/'art/tools'),str(R/'art/cataphract/candidates/right_arm_guard_r1')]
import preservation as pv,gear_kit as gk,controls
controls.PREFIX='MAM_R19_';controls.ROT='Mameluke calibrated joint bounds';controls.LOC='Mameluke no joint translation';controls.SCALE='Mameluke no limb stretch'
m=json.loads((H/'manifest.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def val(v):
 if v is None or isinstance(v,(str,float,int,bool)):return v
 if hasattr(v,'name'):return v.name
 try:return list(v)
 except:return str(v)
def graph(mat):
 return {'nodes':{n.name:(n.bl_idname,[(i.name,val(i.default_value)) for i in n.inputs if hasattr(i,'default_value')],n.image.name if n.type=='TEX_IMAGE' and n.image else None) for n in mat.node_tree.nodes},'links':{(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in mat.node_tree.links}}
def appearance(mesh):
 attrs={}
 for a in mesh.attributes:
  attrs[a.name]=(a.data_type,a.domain,[val(v.value) if hasattr(v,'value') else list(v.vector) if hasattr(v,'vector') else list(v.color) if hasattr(v,'color') else str(v) for v in a.data])
 return attrs,[list(n.vector) for n in mesh.corner_normals]
src=Path(m['source']);assert sha(src)==m['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.view_layer.update()
geo=pv.geometry_snapshot();poses=pv.poses();rests={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
world={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects};flags={o.name:(o.hide_render,o.hide_viewport,o.hide_get()) for o in bpy.context.scene.objects}
bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'}
mats={mat.name:graph(mat) for mat in bpy.data.materials if mat.use_nodes};old=graph(bpy.data.materials[m['original_material']]);app=appearance(bpy.data.objects[m['changed_object']].data)
path=Path(m['candidate']);assert sha(path)==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));bpy.context.view_layer.update()
assert pv.geometry_snapshot()==geo and pv.poses()==poses
assert rests=={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
assert flags=={o.name:(o.hide_render,o.hide_viewport,o.hide_get()) for o in bpy.context.scene.objects}
for n,w in world.items():assert gk.matrix_error(bpy.data.objects[n].matrix_world,w)<1e-6,n
assert appearance(bpy.data.objects[m['changed_object']].data)==app
for n,g in mats.items():
 if n!=m['original_material']:assert graph(bpy.data.materials[n])==g,n
for n,b in bindings.items():assert [s.material.name if s.material else None for s in bpy.data.objects[n].material_slots]==([m['changed_material']]+b[1:] if n==m['changed_object'] else b),n
mat=bpy.data.materials[m['changed_material']];new=graph(mat);assert new['links']==old['links'];assert new['nodes'].keys()==old['nodes'].keys()
for n,definition in old['nodes'].items():
 if n not in m['changed_inputs']:assert new['nodes'][n]==definition,n
 else:
  change=m['changed_inputs'][n];idx=change['input_index'];before=mat.node_tree.nodes[n].inputs[idx].default_value
  assert max(abs(a-b) for a,b in zip(before,change['after']))<1e-7,n
  mat.node_tree.nodes[n].inputs[idx].default_value=change['before']
  assert graph(mat)['nodes'][n]==definition,n
  mat.node_tree.nodes[n].inputs[idx].default_value=change['after']
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];controls.validate(rig,json.loads(rig['mameluke_left_arm_r19']))
assert mat.node_tree.nodes[m['team_mask_node']]
out={'candidate_sha256':m['candidate_sha256'],'saved_scene_reopened':True,'geometry_uv_weights_and_all_rig_poses_rest_exact':len(geo),'transforms_exact':len(world),'original_appearance_attributes_normals_exact':True,'unrelated_node_materials_exact':len(mats)-1,'all_shader_links_exact':len(old['links']),'shader_nodes_with_only_two_allowed_constants':len(old['nodes']),'team_masks_roughness_bump_and_torso_unchanged':True,'R19_arm_guard_unchanged':True,'changed_inputs':m['changed_inputs'],'author_review':'pending'}
(H/'verified.json').write_text(json.dumps(out,indent=2));print('## R21 saved verification',json.dumps(out),flush=True)
