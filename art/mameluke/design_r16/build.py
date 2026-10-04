"""Transfer accepted Cataphract shield fist and fit original round shield."""
import bpy,sys,json,hashlib,math,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent;R=H.parents[2];MAIN=R.parent/'shcde-byzantine-mod'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(H.parent/'design_r15')]
import gear_kit as gk,render_sprites as rs,preservation as pv
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
probe=json.loads((H/'probe.json').read_text());cp=Path(probe['cataphract']['scene']);assert sha(cp)==probe['cataphract']['sha256']
bpy.ops.wm.open_mainfile(filepath=str(cp));ref=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];rr=bpy.data.objects['Shared_Humanoid_CC0_Rig']
refco=[v.co.copy() for v in ref.data.vertices];refnorm=[n.vector.copy() for n in ref.data.corner_normals];reffaces=[tuple(p.vertices) for p in ref.data.polygons]
refweights=[{ref.vertex_groups[g.group].name:g.weight for g in v.groups} for v in ref.data.vertices]
refposes={b.name:b.matrix_basis.copy() for b in rr.pose.bones};refrests={b.name:b.matrix_local.copy() for b in rr.data.bones}
ids=set(json.loads((MAIN/'art/cataphract/review/shield_hand_r34/receipt.json').read_text())['changed_vertices'])
source=Path(probe['mameluke']['scene']);assert sha(source)==probe['mameluke']['sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];hand=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];bpy.context.view_layer.update()
assert [tuple(p.vertices) for p in hand.data.polygons]==reffaces
assert all(gk.matrix_error(b.matrix_local,refrests[b.name])<1e-6 for b in rig.data.bones)
original_geometry=pv.geometry_snapshot();poses=pv.poses();worlds={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects};bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'}
visibility={o.name:(o.hide_render,o.hide_viewport) for o in bpy.context.scene.objects}
original_co=[v.co.copy() for v in hand.data.vertices];norm=[n.vector.copy() for n in hand.data.corner_normals];oldweights=[{hand.vertex_groups[g.group].name:g.weight for g in v.groups} for v in hand.data.vertices]
weight_ids=set(ids)
for i,w in enumerate(refweights):
 if any(n.endswith('_l') and n.startswith(('hand','index','middle','ring','pinky','thumb','lowerarm')) and x>.02 for n,x in w.items()):weight_ids.add(i)
for i in ids:hand.data.vertices[i].co=refco[i]
for i in weight_ids:
 for group in list(hand.data.vertices[i].groups):hand.vertex_groups[group.group].remove([i])
 for n,w in refweights[i].items():hand.vertex_groups[n].add([i],w,'REPLACE')
for loop in hand.data.loops:
 if loop.vertex_index in ids:norm[loop.index]=refnorm[loop.index]
hand.data.update();hand.data.normals_split_custom_set(norm)
allowed_bones=['lowerarm_l','hand_l']+[n for n in refposes if n.endswith('_l') and n.startswith(('index','middle','ring','pinky','thumb'))]
old_wrist=rig.pose.bones['hand_l'].head.copy();old_elbow=rig.pose.bones['lowerarm_l'].head.copy()
for n in allowed_bones:rig.pose.bones[n].matrix_basis=refposes[n]
bpy.context.view_layer.update()
assert (rig.pose.bones['hand_l'].head-old_wrist).length<1e-6
assert (rig.pose.bones['lowerarm_l'].head-old_elbow).length<1e-6
oldshield=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and any(t in o.name.lower() for t in ('shield','round','variant_board','variant_paint'))]
print('## previous visible shields',[o.name for o in oldshield],flush=True);assert oldshield
for o in oldshield:o.hide_render=True;o.hide_viewport=True
shieldsource=Path(probe['shield']['prepared']);assert sha(shieldsource)==probe['shield']['prepared_sha256']
names=[o['name'] for o in probe['shield']['objects']]
with bpy.data.libraries.load(str(shieldsource),link=False) as (src,dst):dst.objects=names
new=[];matrix=rig.matrix_world@rig.pose.bones['hand_l'].matrix
shield_material=None
# Original handle is vertical in source Z, shield face/boss toward -Y.
# Fit all original parts rigidly, preserving relative shape/UVs/materials.
diam=.60;s=diam/.8602079153
landmarks=json.loads((H/'grip_landmarks.json').read_text())
axis=(matrix.to_3x3()@(-Vector(landmarks['channel_axis_hand_local']))).normalized()
out=(matrix.to_3x3()@Vector((-.9887530208,0,-.1495576203))).normalized()
out=(out-axis*out.dot(axis)).normalized();up=axis;right=up.cross(out).normalized()
rotation=Matrix((right,-out,up)).transposed().to_4x4()
grip_local=Vector(landmarks['channel_center_hand_local']);anchor=matrix@grip_local
fit=Matrix.Translation(anchor)@rotation@Matrix.Scale(s,4)@Matrix.Translation((0,.017,.008))
for ob in dst.objects:
 assert ob;bpy.context.scene.collection.objects.link(ob);old=ob.matrix_world.copy();ob.name='Mameluke_Original_Round_'+ob.name+'_R16'
 if shield_material is None:
  shield_material=ob.material_slots[0].material.copy();shield_material.name='Mameluke_Original_Round_PBR_R16'
  bs=next(n for n in shield_material.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
  assert not bs.inputs['Alpha'].is_linked;bs.inputs['Alpha'].default_value=1
 for slot in ob.material_slots:slot.link='OBJECT';slot.material=shield_material
 ob.parent=rig;ob.parent_type='BONE';ob.parent_bone='hand_l';bpy.context.view_layer.update();ob.matrix_world=fit@old;ob.hide_render=False;ob.hide_viewport=False;new.append(ob)
bpy.context.view_layer.update()
angle=math.degrees((rig.pose.bones['lowerarm_l'].tail-rig.pose.bones['lowerarm_l'].head).angle(rig.pose.bones['hand_l'].tail-rig.pose.bones['hand_l'].head))
assert angle<5
current_geometry=pv.geometry_snapshot()
for n,f in original_geometry.items():
 if n!=hand.name:assert current_geometry[n]==f,n
assert all((hand.data.vertices[i].co-original_co[i]).length<1e-8 for i in range(len(original_co)) if i not in ids)
for n,bones in poses.items():
 for bn,b in bones.items():
  if n==rig.name and bn in allowed_bones:continue
  assert gk.matrix_error(bpy.data.objects[n].pose.bones[bn].matrix_basis,Matrix(b))<1e-6,(n,bn)
for n,v in bindings.items():assert [s.material.name if s.material else None for s in bpy.data.objects[n].material_slots]==v,n
for n,v in worlds.items():assert gk.matrix_error(bpy.data.objects[n].matrix_world,v)<1e-6,n
dest=H/'_work/Mameluke_Cataphract_Fist_Original_Round_Shield_R16.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
manifest={'source':str(source),'source_sha256':sha(source),'cataphract_reference':str(cp),'cataphract_reference_sha256':sha(cp),'candidate':str(dest),'candidate_sha256':sha(dest),'hand_object':hand.name,'restored_hand_vertices':sorted(ids),'weights_mask_region_vertices':sorted(weight_ids),'allowed_pose_bones':allowed_bones,'shield_parts':[o.name for o in new],'old_shield_hidden':[o.name for o in oldshield],'shield_diameter_m':diam,'source_shield_fbx_sha256':probe['shield']['sha256'],'hand_grip_anchor_local':list(grip_local),'forearm_hand_axis_deg':angle,'elbow_origin_error_m':(rig.pose.bones['lowerarm_l'].head-old_elbow).length,'wrist_origin_error_m':(rig.pose.bones['hand_l'].head-old_wrist).length,'original_other_geometry_preserved':len(original_geometry)-1,'original_worlds_and_material_bindings_preserved':True,'right_hand_and_sabre_unchanged':True,'author_review':'pending','coverage':'Static source-shape, wrist, shield fitting only. No new animation or game export.'}
(H/'manifest.json').write_text(json.dumps(manifest,indent=2));print('## saved candidate',angle,manifest['candidate_sha256'],flush=True)
manifest['shield_opacity_import_repair']='FBX constant Alpha .2 corrected to 1 on copied shield material; original PBR map links retained'
manifest['hand_grip_channel_axis_local']=landmarks['channel_axis_hand_local'];manifest['shield_fit_matrix']=list(map(list,fit))
manifest['handle_mount_reference']='Authored UAL2 original closed-finger joint circles, measured in the source hand frame; actual render review still required'
manifest['retired_shield_parent_dependency']=['Cataphract_Shield']+manifest['old_shield_hidden']
manifest['original_worlds_and_material_bindings_preserved']='Unrelated original objects and all original material slots preserved; retired hidden shield chain naturally follows corrected left hand'
(H/'manifest.json').write_text(json.dumps(manifest,indent=2))
