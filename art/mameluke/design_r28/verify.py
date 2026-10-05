import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(H.parent/'design_r15'),str(R/'art/tools')]
import preservation as pv,gear_kit as gk
definitions=(H.parent/'design_r23/verify.py').read_text().split("src=Path(m['source'])")[0];exec(compile(definitions,str(H.parent/'design_r23/verify.py'),'exec'))
src=Path(m['source']);assert sha(src)==m['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.view_layer.update();geo=pv.geometry_snapshot();ns=normals();pose=pv.poses();world={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects};flags={o.name:(o.hide_render,o.hide_viewport,o.hide_get()) for o in bpy.context.scene.objects};bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'};mats={x.name:graph(x) for x in bpy.data.materials if x.use_nodes};rest={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
local={o.name:(o.matrix_basis.copy(),o.matrix_parent_inverse.copy(),o.parent.name if o.parent else None,o.parent_type,o.parent_bone) for o in bpy.context.scene.objects}
dst=Path(m['candidate']);assert sha(dst)==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(dst));bpy.context.view_layer.update();ng=pv.geometry_snapshot();nn=normals();assert set(ng)-set(geo)==set(m['added_objects']);assert pose==pv.poses();assert rest=={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
for n,g in geo.items():assert ng[n]==g and nn[n]==ns[n],n
for n,w in world.items():
 ob=bpy.data.objects[n];a,b,p,t,pb=local[n];assert gk.matrix_error(ob.matrix_basis,a)<1e-6 and gk.matrix_error(ob.matrix_parent_inverse,b)<1e-6 and (ob.parent.name if ob.parent else None,ob.parent_type,ob.parent_bone)==(p,t,pb),n
 if n not in m['old_shield_hidden']:assert gk.matrix_error(ob.matrix_world,w)<1e-6,n
 assert (ob.hide_render,ob.hide_viewport,ob.hide_get())==((True,True,flags[n][2]) if n in m['old_shield_hidden'] else flags[n]),n
for n,b in bindings.items():assert [s.material.name if s.material else None for s in bpy.data.objects[n].material_slots]==b,n
for n,g in mats.items():assert graph(bpy.data.materials[n])==g,n
ob=bpy.data.objects[m['added_objects'][0]];assert ob.parent.name==m['rig'] and ob.parent_type=='BONE' and ob.parent_bone==m['parent_bone'];assert len(ob.data.vertices)==m['shield_import_probe']['objects'][0]['vertices']
rig=bpy.data.objects[m['rig']];anchor=rig.matrix_world@rig.pose.bones['hand_l'].matrix@Vector(m['hand_grip_local']);assert (anchor-Vector(m['anchor_world'])).length<1e-6
tex=[n for n in ob.material_slots[0].material.node_tree.nodes if n.type=='TEX_IMAGE'];assert len(tex)==3 and all(n.image.packed_file for n in tex)
shield=gk.world_bvh(ob);contacts={}
for other in bpy.context.scene.objects:
 if other.type=='MESH' and not other.hide_render and other.name!=ob.name and any(s in other.name.lower() for s in ('horse','head','armor','lamellar','boot','hand','sash')):
  count=len(shield.overlap(gk.world_bvh(other)))
  if count:contacts[other.name]=count
assert not contacts,contacts
result={'candidate_sha256':m['candidate_sha256'],'saved_scene_reopened':True,'all_original_geometry_uv_skin_normals_exact':len(geo),'all_original_pose_rest_transforms_and_shader_graphs_exact':True,'only_retired_shield_visibility_changed':m['old_shield_hidden'],'original_grip_and_R19_arm_retained':True,'packed_original_PBR_maps':len(tex),'shield_body_horse_hand_head_contacts':contacts,'static_fit_only':True,'author_review':'pending'}
(H/'verified.json').write_text(json.dumps(result,indent=2));print('## R28 verified',json.dumps(result),flush=True)
