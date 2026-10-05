"""Reopened preservation, native sheath seating and static lance clearance."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r41'));import common as c
m=json.loads((H/'manifest.json').read_text());results=[]
for v in m['variants']:
 assert c.sha(v['source'])==v['source_sha256'];bpy.ops.wm.open_mainfile(filepath=v['source']);bpy.context.view_layer.update();old=c.snap()
 assert c.sha(v['candidate'])==v['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=v['candidate']);bpy.context.view_layer.update();new=c.snap()
 assert set(new['objects'])==set(old['objects'])|{m['lance_object']}
 for key in ('geo','normals','attrs','bindings','curves'):
  for name,x in old[key].items():
   if key=='curves' and name=='Mameluke_R38_Kit_Suspension_1':
    assert new[key][name][:3]==x[:3] and new[key][name][3][0][1][0]==x[3][0][1][0]
   else:assert new[key][name]==x,(key,name)
 assert old['rest']==new['rest'] and old['pose']==new['pose']
 assert old['images']==new['images']
 for name,g in old['mats'].items():assert new['mats'][name]==g,name
 for name,x in old['objects'].items():
  if name==c.SWORD:
   assert new['objects'][name][1:5]==x[1:5]
   assert new['objects'][name][-2:]==('BONE','pelvis')
  elif name in [c.CASE]+c.RINGS:
   assert c.gk.matrix_error(bpy.data.objects[name].matrix_world,Matrix.Translation(Vector((.06,0,0)))@Matrix(x[0]))<1e-6
   assert new['objects'][name][1:]==x[1:]
  else:
   assert c.gk.matrix_error(bpy.data.objects[name].matrix_world,Matrix(x[0]))<1e-6,name
   assert new['objects'][name][1:]==x[1:],name
 sword=bpy.data.objects[c.SWORD];case=bpy.data.objects[c.CASE];lance=bpy.data.objects[m['lance_object']]
 assert c.gk.matrix_error(sword.matrix_world,case.matrix_world@Matrix.Translation(Vector((-.028,0,0))))<1e-6
 assert max(abs(x-.96) for x in sword.matrix_world.to_scale())<1e-6
 mod=sword.modifiers['Mameluke_Stowed_Blade_R42'];assert mod.type=='NODES'
 attr=next(n for n in mod.node_group.nodes if n.bl_idname=='GeometryNodeInputNamedAttribute');assert attr.inputs['Name'].default_value==c.HILT
 assert sum(1 for n in mod.node_group.nodes if n.bl_idname=='GeometryNodeDeleteGeometry')==1
 grip=lance.matrix_world@Vector(m['lance_grip_local']);drift=(grip-Vector(v['lance_grip_world'])).length
 assert drift<1e-6
 assert lance.parent_bone=='hand_r' and lance.parent_type=='BONE'
 assert abs(max(v.co.z for v in lance.data.vertices)-min(v.co.z for v in lance.data.vertices)-3.2)<1e-6
 targets=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.name!=lance.name and o.name!=c.SWORD]
 tree=c.gk.world_bvh(lance);contacts={o.name:len(tree.overlap(c.gk.world_bvh(o))) for o in targets}
 # Original closed fingers are intended to surround the shaft: retain and
 # separately report that local hand contact instead of deforming fingers.
 nonzero={n:x for n,x in contacts.items() if x}
 sword_case_pairs=len(c.gk.world_bvh(sword).overlap(c.gk.world_bvh(case)))
 assert sword_case_pairs==0,sword_case_pairs
 assert not any(n!='Cataphract_Varangian_Gloved_Hands_R2' for n in nonzero),nonzero
 results.append({'trim':v['trim'],'candidate_sha256':v['candidate_sha256'],'all_original_mesh_uv_skin_normals_team_attributes_materials_maps_exact':True,'rigs_hands_pose_exact':True,'sabre_stowed_display_and_60mm_rigid_case_ring_shift_one_strap_refit_only':True,'lance_grip_drift_mm':drift*1000,'lance_triangle_contacts_nonzero':nonzero,'visible_sword_case_triangle_crossings':sword_case_pairs,'native_full_blade_retained_in_original_mesh':True,'coverage':'Static design, actual visible mesh surfaces; local fist contact is intended. Stowed blade display is hidden in 3D. Visual review separate; no action clearance or runtime spawn implementation.'})
 print('## R42 checked',v['trim'],'contacts',json.dumps(nonzero),'sword/case',sword_case_pairs,flush=True)
(H/'verified.json').write_text(json.dumps({'saved_scenes_reopened':True,'variants':results},indent=2)+'\n')
