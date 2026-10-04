"""Independent saved-scene and inherited metal/gold shader preservation."""
import bpy,sys,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(H.parent/'design_r15'),str(R/'art/tools')]
import preservation as pv,gear_kit as gk
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((H/'manifest.json').read_text())
def defaults(n):
 out=[]
 for i in n.inputs:
  if not hasattr(i,'default_value'):continue
  v=i.default_value
  if isinstance(v,(int,float,str,bool)):out.append((i.name,v))
  elif v is None:out.append((i.name,None))
  else:
   try:out.append((i.name,list(v)))
   except TypeError:out.append((i.name,v.name))
 return out
def nodes(mat):return {n.name:(n.bl_idname,defaults(n),n.image.name if n.type=='TEX_IMAGE' and n.image else None) for n in mat.node_tree.nodes}
def links(mat):return {(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in mat.node_tree.links if l.to_node.type!='OUTPUT_MATERIAL' and not (l.to_node.name=='Matte padded woven cloth R17' and l.to_socket.name=='Base Color')}
src=Path(m['source']);assert sha(src)==m['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.view_layer.update()
geometry=pv.geometry_snapshot();pose=pv.poses();world={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects};flags={o.name:(o.hide_render,o.hide_get()) for o in bpy.context.scene.objects}
rest={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'}
old=bpy.data.objects[m['changed_object']].material_slots[0].material;oldnodes=nodes(old);oldlinks=links(old)
unchanged_mats={s.material.name:nodes(s.material) for o in bpy.context.scene.objects if o.type=='MESH' for s in o.material_slots if s.material and s.material.use_nodes and s.material.name!=old.name}
candidate=Path(m['candidate']);assert sha(candidate)==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.view_layer.update()
assert pv.geometry_snapshot()==geometry and pv.poses()==pose
for name,v in world.items():assert gk.matrix_error(bpy.data.objects[name].matrix_world,v)<1e-6,name
assert flags=={o.name:(o.hide_render,o.hide_get()) for o in bpy.context.scene.objects}
assert rest=={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
for name,val in bindings.items():
 now=[s.material.name if s.material else None for s in bpy.data.objects[name].material_slots]
 if name==m['changed_object']:assert now[1:]==val[1:] and now[0]==m['changed_material']
 else:assert now==val,name
mat=bpy.data.materials[m['changed_material']];newnodes=nodes(mat)
for name,val in oldnodes.items():assert newnodes[name]==val,name
assert oldlinks.issubset(links(mat))
for name,val in unchanged_mats.items():assert nodes(bpy.data.materials[name])==val,name
assert mat.node_tree.nodes['Physical matte roughness map R17'].image.colorspace_settings.name=='Non-Color'
assert mat.node_tree.nodes['AI Arabic weave R17'].image.packed_file
cloth=mat.node_tree.nodes['Matte padded woven cloth R17'];assert cloth.inputs['Metallic'].default_value==0 and cloth.inputs['Coat Weight'].default_value==0
out={'candidate_sha256':sha(candidate),'saved_scene_reopened':True,'geometry_uv_weights':len(geometry),'rig_poses_and_rest_exact':True,'world_transforms':len(world),'visibility_exact':True,'unrelated_material_bindings_exact':True,'inherited_metal_gold_nodes_exact':len(oldnodes),'inherited_internal_links_retained':len(oldlinks),'unrelated_node_materials_exact':len(unchanged_mats),'cloth_images_packed':True,'roughness_color_space':'Non-Color'}
(H/'verified.json').write_text(json.dumps(out,indent=2));print('## independent R18 check',json.dumps(out),flush=True)
