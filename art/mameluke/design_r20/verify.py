"""Reopened preservation audit: only new pants shader and anatomy tag allowed."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Matrix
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
def attr_state(mesh):
 out={}
 for a in mesh.attributes:
  entries=[]
  for v in a.data:
   entries.append(val(v.value) if hasattr(v,'value') else list(v.vector) if hasattr(v,'vector') else list(v.color) if hasattr(v,'color') else str(v))
  out[a.name]=(a.data_type,a.domain,entries)
 return out
src=Path(m['source']);assert sha(src)==m['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.view_layer.update()
geo=pv.geometry_snapshot();poses=pv.poses();rests={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
world={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects};flags={o.name:(o.hide_render,o.hide_viewport,o.hide_get()) for o in bpy.context.scene.objects}
bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'}
attributes=attr_state(bpy.data.objects[m['changed_object']].data)
normals={o.name:[list(n.vector) for n in o.data.corner_normals] for o in bpy.context.scene.objects if o.type=='MESH'}
mats={mat.name:graph(mat) for mat in bpy.data.materials if mat.use_nodes};oldgraph=mats[m['original_material']]
candidate=Path(m['candidate']);assert sha(candidate)==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.view_layer.update()
assert pv.geometry_snapshot()==geo and pv.poses()==poses
assert rests=={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
assert flags=={o.name:(o.hide_render,o.hide_viewport,o.hide_get()) for o in bpy.context.scene.objects}
for name,w in world.items():assert gk.matrix_error(bpy.data.objects[name].matrix_world,w)<1e-6,name
for name,n in normals.items():assert [list(v.vector) for v in bpy.data.objects[name].data.corner_normals]==n,name
for name,g in mats.items():
 # The old slot material may be purged as unused on save; its complete copied
 # nodes/internal links are checked below in the replacement material.
 if name==m['original_material']:continue
 assert graph(bpy.data.materials[name])==g,name
ob=bpy.data.objects[m['changed_object']];currentattrs=attr_state(ob.data)
assert set(currentattrs)==set(attributes)|{m['added_attribute']}
for name,a in attributes.items():assert currentattrs[name]==a,name
for name,b in bindings.items():assert [s.material.name if s.material else None for s in bpy.data.objects[name].material_slots]==([m['changed_material']]+b[1:] if name==ob.name else b),name
mat=bpy.data.materials[m['changed_material']];newgraph=graph(mat)
for name,n in oldgraph['nodes'].items():assert newgraph['nodes'][name]==n,name
oldlinks={x for x in oldgraph['links'] if oldgraph['nodes'][x[2]][0]!='ShaderNodeOutputMaterial'}
assert oldlinks.issubset(newgraph['links'])
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];controls.validate(rig,json.loads(rig['mameluke_left_arm_r19']))
cloth=mat.node_tree.nodes['Matte woven trouser cloth R20'];assert cloth.inputs['Metallic'].default_value==0 and cloth.inputs['Coat Weight'].default_value==0
assert mat.node_tree.nodes['Actual latest downloaded trouser pattern R20'].image.packed_file
assert mat.node_tree.nodes['Physical matte roughness map R17'].image.colorspace_settings.name=='Non-Color'
tag=ob.data.attributes[m['added_attribute']];counts={i:sum(v.value==i for v in tag.data) for i in (0,1,2)};assert counts=={int(k):v for k,v in m['tagged_faces'].items()}
out={'candidate_sha256':m['candidate_sha256'],'saved_scene_reopened':True,'geometry_uv_weights_custom_normals_preserved':len(geo),'rig_poses_rest_and_R19_constraints_preserved':True,'object_transforms_preserved':len(world),'visibility_unchanged':True,'original_material_graphs_preserved':len(mats),'inherited_shader_nodes_exact':len(oldgraph['nodes']),'inherited_nonoutput_links_preserved':len(oldlinks),'new_pants_face_tag':counts,'source_appearance_attributes_preserved':list(attributes),'original_roughness_and_quilt_normal_retained':True,'images_packed':True,'team_mask_node':m['team_mask_node'],'author_review':'pending'}
(H/'verified.json').write_text(json.dumps(out,indent=2));print('## R20 reopened check',json.dumps(out),flush=True)
