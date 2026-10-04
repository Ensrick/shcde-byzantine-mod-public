"""Restore left fist from original CC0 mesh and human-authored UAL2 grip."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_hand_r34'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
source=R/'art/cataphract/review/rider_cleanup_r33/_work/cataphract_rider_cleanup_r33_mounted.blend'
bpy.ops.wm.open_mainfile(filepath=str(source));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];hand=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];bone=rig.data.bones['hand_l']
before=c.mesh_hash(hand);orig_co=np.array([v.co[:] for v in hand.data.vertices]);before_rig=c.rig_hash(rig)
original_normals=[n.vector.copy() for n in hand.data.corner_normals]
protected={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH' and o!=hand}
first=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(R/'art/shared_humanoid/assets/Male_Peasant.gltf'));parts=set(bpy.data.objects)-first
ref=next(o for o in parts if o.type=='MESH' and o.name.startswith('Male_Peasant_Arms'));ref_rig=next(m.object for m in ref.modifiers if m.type=='ARMATURE')
assert [tuple(p.vertices) for p in ref.data.polygons]==[tuple(p.vertices) for p in hand.data.polygons],'Source hand topology differs; refuse index transplant'
guide=json.loads((OUT/'source_grip.json').read_text())
for name,m in guide['source_digit_bases'].items():ref_rig.pose.bones[name].matrix_basis=Matrix(m)
ref_rig.animation_data_clear();bpy.context.view_layer.update()
ev=ref.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();fist_co=[v.co.copy() for v in me.vertices];fist_normals=[n.vector.copy() for n in me.corner_normals];ev.to_mesh_clear()
names={g.index:g.name for g in ref.vertex_groups}
def relevant(name):return name.endswith('_l') and name.startswith(('hand','index','middle','ring','pinky','thumb'))
weights=[sum(g.weight for g in v.groups if relevant(names[g.group])) for v in ref.data.vertices]
# Preserve the native wrist socket and whole arm pose. Transfer the actual
# original closed hand through its wrist frame, keeping the existing cuff rim.
src_wrist=ref_rig.pose.bones['hand_l'].matrix
dst_wrist=bone.matrix_local
scale=bone.length/ref_rig.data.bones['hand_l'].length
mapping=dst_wrist@Matrix.Scale(scale,4)@src_wrist.inverted()
changed=[];full=[];blend=[];amount={}
for i,w in enumerate(weights):
 if w<=.02:continue
 # At the proximal blended ring retain the existing arm and gradually meet
 # the restored palm. No edit to the right hand or upper/lower-arm joints.
 t=max(0,min(1,(w-.02)/.88));t=t*t*(3-2*t)
 if t<=0:continue
 hand.data.vertices[i].co=Vector(orig_co[i]).lerp(mapping@fist_co[i],t)
 changed.append(i);amount[i]=t
 if t>.9999:full.append(i)
 else:blend.append(i)
 # The original closed pose is baked once. Bind the fist rigidly to the
 # palm so subsequent library finger channels cannot curl it a second time.
 total=sum(g.weight for g in hand.data.vertices[i].groups if hand.vertex_groups[g.group].name in rig.data.bones)
 old={hand.vertex_groups[g.group].name:g.weight for g in hand.data.vertices[i].groups if hand.vertex_groups[g.group].name in rig.data.bones}
 for name,w0 in old.items():hand.vertex_groups[name].add([i],w0*(1-t),'REPLACE')
 hand.vertex_groups['hand_l'].add([i],old.get('hand_l',0)*(1-t)+total*t,'REPLACE')
assert changed and full
hand.data.update()
normal_mapping=mapping.to_3x3().inverted().transposed()
for loop in hand.data.loops:
 if loop.vertex_index in amount:
  i=loop.index;t=amount[loop.vertex_index]
  original_normals[i]=original_normals[i].lerp((normal_mapping@fist_normals[i]).normalized(),t).normalized()
hand.data.normals_split_custom_set(original_normals)
for o in list(parts):bpy.data.objects.remove(o,do_unlink=True)
assert c.rig_hash(rig)==before_rig
assert all(c.mesh_hash(bpy.data.objects[name])==h for name,h in protected.items())
work=OUT/'_work';work.mkdir(exist_ok=True);dest=work/'cataphract_source_fist_r34.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest))
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,18);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.threads=2;cam=gk.ensure_camera('R34_Fist_Review')
shield=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and any(k in o.name.lower() for k in ['shield','variant_board','variant_paint','four_discs','long_kite'])]
for o in shield:o.hide_render=True
center=rig.matrix_world@rig.pose.bones['hand_l'].head
for label,d in ([] if '--no-render' in sys.argv else [('hand_outer',(-.94,.34,-.1)),('hand_inner',(.85,.45,-.1)),('hand_front',(0,1,-.1))]):
 gk.aim_camera(cam,center,d,.34);gk.render_png(cam,OUT/(label+'.png'),(700,700));print('## R34 fist',label,flush=True)
receipt={'source':str(source.relative_to(R)),'source_sha256':c.sha(source),'candidate':str(dest.relative_to(R)),'candidate_sha256':c.sha(dest),'reference_mesh':'art/shared_humanoid/assets/Male_Peasant.gltf','reference_mesh_sha256':c.sha(R/'art/shared_humanoid/assets/Male_Peasant.gltf'),'reference_clip':'UAL2_Standard.glb / Idle_Shield_Loop frame12','reference_clip_sha256':c.sha(R/'art/shared_humanoid/assets/UAL2_Standard.glb'),'same_topology':True,'wrist_frame_scale':scale,'changed_vertices':changed,'rigid_fist_vertices':full,'cuff_transition_vertices':blend,'rig_and_all_other_meshes_unchanged':True,'original_hand_hash':before,'candidate_hand_hash':c.mesh_hash(hand),'review':'pending','coverage':'Static source-shape replacement with native wrist/arm unchanged. All actions still need checks; no game export.'}
(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2));print('## R34 saved',len(changed),len(full),len(blend),flush=True)
