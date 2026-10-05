"""Verify one rigid shield transform and exact preservation of the rest."""
import bpy,json,sys,hashlib,numpy as np,math
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(H.parent/'design_r15'),str(R/'art/tools')];import preservation as pv,gear_kit as gk
definitions=(H.parent/'design_r23/verify.py').read_text().split("src=Path(m['source'])")[0];exec(compile(definitions,str(H.parent/'design_r23/verify.py'),'exec'))
src=Path(m['source']);assert sha(src)==m['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.view_layer.update();geo=pv.geometry_snapshot();ns=normals();pose=pv.poses();world={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects};local={o.name:(o.matrix_basis.copy(),o.matrix_parent_inverse.copy(),o.parent.name if o.parent else None,o.parent_type,o.parent_bone) for o in bpy.context.scene.objects};flags={o.name:(o.hide_render,o.hide_viewport,o.hide_get()) for o in bpy.context.scene.objects};bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'};mats={x.name:graph(x) for x in bpy.data.materials if x.use_nodes};rest={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
shield=bpy.data.objects[m['changed_object']];top=max((shield.matrix_world@v.co for v in shield.data.vertices),key=lambda p:p.z);center=Vector(m['pivot_world']);out=Vector(m['shield_outward_before']);axis=Vector(m['tilt_axis_world']);change=Matrix(m['transform_delta']);tilt=Matrix.Rotation(math.radians(-5),4,axis);newout=Vector(m['shield_outward_after']);shift=Vector(m['centering_shift_world']);assert gk.matrix_error(change,Matrix.Translation(shift+newout*m['extra_outward_clearance_m'])@Matrix.Translation(center)@tilt@Matrix.Translation(-center))<1e-6
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];b=rig.pose.bones['lowerarm_l'];mid=rig.matrix_world@((b.head+b.tail)*.5);assert (mid-Vector(m['forearm_midpoint_world'])).length<1e-6
rotated=Matrix.Translation(center)@tilt@Matrix.Translation(-center)@shield.matrix_world;d=mid-rotated.translation;projected=d-newout*d.dot(newout);assert (shift-projected*.60).length<1e-6
dst=Path(m['candidate']);assert sha(dst)==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(dst));bpy.context.view_layer.update();assert geo==pv.geometry_snapshot() and ns==normals() and pose==pv.poses();assert rest=={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
for n,w in world.items():
 ob=bpy.data.objects[n];a,b,p,t,pb=local[n];assert gk.matrix_error(ob.matrix_parent_inverse,b)<1e-6 and (ob.parent.name if ob.parent else None,ob.parent_type,ob.parent_bone)==(p,t,pb),n
 assert gk.matrix_error(ob.matrix_world,change@w if n==m['changed_object'] else w)<1e-6,n
 if n!=m['changed_object']:assert gk.matrix_error(ob.matrix_basis,a)<1e-6,n
 assert flags[n]==(ob.hide_render,ob.hide_viewport,ob.hide_get()),n
for n,b in bindings.items():assert [s.material.name if s.material else None for s in bpy.data.objects[n].material_slots]==b,n
for n,g in mats.items():assert graph(bpy.data.materials[n])==g,n
inward_travel=-(change@top-top).dot(out);assert inward_travel>.005
ob=bpy.data.objects[m['changed_object']];d=mid-ob.matrix_world.translation;after_dist=(d-newout*d.dot(newout)).length;before_dist=projected.length;assert abs(after_dist-before_dist*.40)<1e-6
shield=gk.world_bvh(bpy.data.objects[m['changed_object']]);contacts={}
for ob in bpy.context.scene.objects:
 if ob.type=='MESH' and not ob.hide_render and ob.name!=m['changed_object'] and any(s in ob.name.lower() for s in ('horse','head','armor','lamellar','boot','hand','sash')):
  c=len(shield.overlap(gk.world_bvh(ob)))
  if c:contacts[ob.name]=c
assert not contacts,contacts
result={'candidate_sha256':m['candidate_sha256'],'saved_scene_reopened':True,'all_geometry_uv_skin_normals_exact':len(geo),'all_shader_graphs_and_material_bindings_exact':len(mats),'all_rig_pose_rest_parent_bindings_flags_exact':True,'all_other_object_transforms_exact':len(world)-1,'shield_transform_matches_5deg_plus_forearm_centering_clearance':True,'top_vertex_inward_travel_m':inward_travel,'in_plane_distance_to_forearm_midpoint_before_m':before_dist,'in_plane_distance_to_forearm_midpoint_after_m':after_dist,'body_horse_hand_head_crossings':contacts,'coverage':'Static rest only; appearance pending author review, no new animation/sprite deployment.'};(H/'verified.json').write_text(json.dumps(result,indent=2));print('## R30 verified',json.dumps(result),flush=True)
