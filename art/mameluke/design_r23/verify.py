"""Independent reopened preservation checks: one copied sash shader only."""
import bpy,json,hashlib,sys,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(H.parent/'design_r15'),str(R/'art/tools')]
import preservation as pv,gear_kit as gk
m=json.loads((H/'manifest.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def val(v):
 if isinstance(v,(str,float,int,bool)) or v is None:return v
 if hasattr(v,'name'):return v.name
 return list(v)
def graph(mat):
 return {'nodes':{n.name:(n.bl_idname,[(i.name,val(i.default_value)) for i in n.inputs if hasattr(i,'default_value')],[(o.name,val(o.default_value)) for o in n.outputs if hasattr(o,'default_value')],getattr(n,'blend_type',None),n.image.name if n.type=='TEX_IMAGE' and n.image else None) for n in mat.node_tree.nodes},'links':{(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in mat.node_tree.links}}
def normals():
 cache={};result={}
 for o in bpy.context.scene.objects:
  if o.type!='MESH':continue
  key=o.data.as_pointer()
  if key not in cache:
   a=np.empty(len(o.data.loops)*3,dtype=np.float32);o.data.corner_normals.foreach_get('vector',a);cache[key]=hashlib.sha256(a.tobytes()).hexdigest()
  result[o.name]=cache[key]
 return result
src=Path(m['source']);assert sha(src)==m['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.view_layer.update()
geo=pv.geometry_snapshot();pose=pv.poses();ns=normals();rest={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'};world={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects};flags={o.name:(o.hide_render,o.hide_viewport,o.hide_get()) for o in bpy.context.scene.objects};bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'};mats={x.name:graph(x) for x in bpy.data.materials if x.use_nodes};old=mats[m['original_material']]
dst=Path(m['candidate']);assert sha(dst)==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(dst));bpy.context.view_layer.update()
assert geo==pv.geometry_snapshot() and pose==pv.poses() and ns==normals();assert rest=={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'};assert flags=={o.name:(o.hide_render,o.hide_viewport,o.hide_get()) for o in bpy.context.scene.objects}
for n,w in world.items():assert gk.matrix_error(bpy.data.objects[n].matrix_world,w)<1e-6,n
for n,g in mats.items():assert graph(bpy.data.materials[n])==g,n
for n,b in bindings.items():assert [s.material.name if s.material else None for s in bpy.data.objects[n].material_slots]==([m['changed_material']]+b[1:] if n==m['changed_object'] else b),n
mat=bpy.data.materials[m['changed_material']];g=graph(mat);assert all(g['nodes'][n]==v for n,v in old['nodes'].items());assert set(g['nodes'])-set(old['nodes'])=={m['depth_node']}
removed={('Mix (Legacy)','Color','Principled BSDF','Base Color')};added={('Mix (Legacy)','Color',m['depth_node'],'Color1'),(m['depth_node'],'Color','Principled BSDF','Base Color')};assert g['links']==(old['links']-removed)|added
node=mat.node_tree.nodes[m['depth_node']];assert node.blend_type=='MULTIPLY' and node.inputs[0].default_value==1;assert max(abs(x-.68) for x in node.inputs[2].default_value[:3])<1e-7
result={'candidate_sha256':m['candidate_sha256'],'saved_scene_reopened':True,'geometry_uv_weights_exact':len(geo),'all_custom_normals_exact':True,'all_rig_pose_rest_exact':True,'transforms_preserved':len(world),'original_material_graphs_exact':len(mats),'inherited_sash_nodes_exact':len(old['nodes']),'only_added_sash_depth_node':True,'R22_boots_and_R21_trouser_accents_preserved':True,'author_review':'pending'}
(H/'verified.json').write_text(json.dumps(result,indent=2));print('## R23 verification',json.dumps(result),flush=True)
