"""Original Cataphract fitted-body carrier plus existing Mameluke head/kit.

This is an isolated static assembly, not a replacement for the approved motion
banks. Existing meshes/UVs and all original actions are retained. Only the actual
lower neck surface is extended into the original, undeformed collar.
"""
from pathlib import Path
import json,numpy as np,bpy,sys
from mathutils import Matrix
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H.parent/'design_r88'),str(H.parent/'design_r74')]
import guard as g,idle as old
TORSO='Mameluke_R88_Cataphract_R83_Full_Original_Torso'
def apply():
 A=json.loads((H.parent/'design_r88/scene_receipt.json').read_text());S=json.loads((H.parent/'design_r89/scene_receipt.json').read_text());D=json.loads((H/'anatomy.json').read_text())
 assert g.sha(A['donor_scene'])==A['donor_sha256'];assert g.sha(S['scene'])==S['scene_sha256']
 bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();r=bpy.data.objects['Shared_Humanoid_CC0_Rig']
 fingers={n:p.matrix_basis.copy() for n,p in r.pose.bones.items() if any(k in n.lower() for k in ['thumb','index','middle','ring','pinky','finger'])};assert len(fingers)==40
 head=bpy.data.objects['CC0_Head_Only'];base=np.array([v.co[:] for v in head.data.vertices],np.float32)
 old_hand=r.matrix_world@r.pose.bones['hand_r'].matrix;old_fore=r.matrix_world@r.pose.bones['lowerarm_l'].matrix
 weapon=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10'];shield=bpy.data.objects['Mameluke_Seljuk_Eagle_Shield_R28']
 weapon_rel=old_hand.inverted()@weapon.matrix_world;shield_rel=old_fore.inverted()@shield.matrix_world
 before=set(bpy.data.objects)
 with bpy.data.libraries.load(A['donor_scene'],link=False) as (a,b):b.objects=['Shared_Humanoid_CC0_Rig']
 nr=b.objects[0];assert nr and nr.type=='ARMATURE';nr.name='Mameluke_R92_Cataphract_Assembly_Rig';s.collection.objects.link(nr);nr.matrix_world=Matrix(D['cataphract']['rig_world']);nr.hide_render=False;nr.hide_viewport=False;nr.hide_set(False)
 bpy.context.view_layer.update()
 # Confirm actual source deformation carrier, not only identical rest matrices.
 errors={n:float(np.max(np.abs(np.array(nr.matrix_world@nr.pose.bones[n].matrix)-D['cataphract']['bones'][n]['world']))) for n in D['cataphract']['bones']}
 assert max(errors.values())<2e-6,errors
 # Freeze the actual complete donor pose for this static assembly; motion remains
 # on the preserved original rig/actions until the new body receives author review.
 basis={n:p.matrix_basis.copy() for n,p in nr.pose.bones.items()};nr.animation_data_clear()
 for n,p in nr.pose.bones.items():p.matrix_basis=basis[n]
 for n,m in fingers.items():assert n in nr.pose.bones;nr.pose.bones[n].matrix_basis=m
 bpy.context.view_layer.update()
 assert max(float(np.max(np.abs(np.array(nr.matrix_world@nr.pose.bones[n].matrix)-D['cataphract']['bones'][n]['world']))) for n in D['cataphract']['bones'])<2e-6
 # Mameluke gloves use a real additional forearm twist skin bone. Preserve its
 # bind and lower-arm-relative correction rather than dropping those weights.
 twist='MAM_R19_ARM_L_Twist';tb=r.data.bones[twist];twist_rel=r.pose.bones['lowerarm_l'].matrix.inverted()@r.pose.bones[twist].matrix
 bpy.context.view_layer.objects.active=nr;nr.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
 eb=nr.data.edit_bones.new(twist);eb.head=tb.head_local;eb.tail=tb.tail_local;eb.matrix=tb.matrix_local;eb.parent=nr.data.edit_bones['lowerarm_l'];eb.use_deform=tb.use_deform
 bpy.ops.object.mode_set(mode='OBJECT');bpy.context.view_layer.update()
 nr.pose.bones[twist].matrix=nr.pose.bones['lowerarm_l'].matrix@twist_rel;bpy.context.view_layer.update()
 assert np.max(np.abs(np.array(tb.matrix_local)-np.array(nr.data.bones[twist].matrix_local)))<2e-6
 reparent=[];retarget=[]
 for o in list(s.objects):
  if o==nr:continue
  if o.hide_render:continue # Keep inactive original outfits on the preserved rig.
  if o.parent==r:
   # Setting the parent does not change native local TRS or parent inverse.
   # Reassigning matrix_basis needlessly decomposes/recomposes those exact TRS.
   o.parent=nr;reparent.append(o.name)
  for m in o.modifiers:
   if m.type=='ARMATURE' and m.object==r:
    names={o.vertex_groups[q.group].name for v in o.data.vertices for q in v.groups if o.vertex_groups[q.group].name in r.data.bones}
    incompatible={n:float(np.max(np.abs(np.array(r.data.bones[n].matrix_local)-np.array(nr.data.bones[n].matrix_local)))) if n in nr.data.bones else None for n in names if n not in nr.data.bones or np.max(np.abs(np.array(r.data.bones[n].matrix_local)-np.array(nr.data.bones[n].matrix_local)))>=2e-6}
    assert not incompatible,('Actual weighted bind incompatibility',o.name,incompatible)
    m.object=nr;retarget.append(o.name)
 bpy.context.view_layer.update()
 # The visible scale body, including shoulder/arm setup, must now equal the
 # actual Cataphract surface, not a custom raised or warped approximation.
 torso=bpy.data.objects[TORSO];v,t=old.gk.world_mesh(torso);expected=np.array(D['cataphract']['objects']['Cataphract_R83_Full_Original_Torso']['face_world_vertices']);assert v.shape==expected.shape==(5994,3)
 source_body_error=float(np.max(np.abs(v-expected)));assert source_body_error<2e-6,source_body_error
 assert g.geo(torso)==A['parts'][0]['geometry']
 ids=json.loads((H/'neck_selection.json').read_text())['ids'];changed=[]
 for i in ids:
  p=base[i].astype(float);t=float(np.clip((1.435-p[2])/.040,0,1));t=t*t*(3-2*t)
  if t<1e-8:continue
  p[0]*=1-.12*t;p[1]+=.022*t;p[2]-=.060*t;head.data.vertices[i].co=p;changed.append(i)
 assert 30<len(changed)<len(ids)
 head.data.update();bpy.context.view_layer.update()
 # Actual face-bearing geometry only, and exact unchanged face/scalp coordinates.
 fixed=sorted(set(range(len(base)))-set(changed));assert np.array_equal(base[fixed],np.array([v.co[:] for v in head.data.vertices],np.float32)[fixed])
 # Held kit retains its calibrated palm/forearm mount under the donor posture.
 # Separate static pose: clear only the held rigid props' motion, never old actions.
 for o,frame,rel in [(weapon,nr.matrix_world@nr.pose.bones['hand_r'].matrix,weapon_rel),(shield,nr.matrix_world@nr.pose.bones['lowerarm_l'].matrix,shield_rel)]:
  o.animation_data_clear();o.parent=None;o.matrix_world=frame@rel
 bpy.context.view_layer.update()
 grip_error=float(np.max(np.abs(np.array((nr.matrix_world@nr.pose.bones['hand_r'].matrix).inverted()@weapon.matrix_world)-np.array(weapon_rel))))
 shield_error=float(np.max(np.abs(np.array((nr.matrix_world@nr.pose.bones['lowerarm_l'].matrix).inverted()@shield.matrix_world)-np.array(shield_rel))))
 assert max(grip_error,shield_error)<2e-6
 assert max(float(np.max(np.abs(np.array(nr.pose.bones[n].matrix_basis)-np.array(m)))) for n,m in fingers.items())<2e-6
 s['Mameluke_R92_actor_rig']=nr.name;s['Mameluke_R92_scope']='Static complete Cataphract body/armature assembly with lower-neck fit; previous Mameluke motion remains preserved, not revalidated.'
 return dict(actor_rig=nr.name,source_scene=S['scene'],source_sha256=S['scene_sha256'],donor_scene=A['donor_scene'],donor_sha256=A['donor_sha256'],source_body_world_max_error_m=source_body_error,source_carrier_bone_errors=errors,reparented_objects=reparent,retargeted_skin_objects=retarget,lower_neck_changed=changed,lower_neck_original=base[changed].tolist(),original_head_other_vertices_exact=len(fixed),neck_recipe='Actual existing neck surface only: taper below bind Z1.435 to full fit at1.395, lower60mm, rearward22mm, width-12%. Face/scalp fixed. Original raw topology/UVs/weights unchanged.',palm_relative_weapon_error=grip_error,forearm_relative_shield_error=shield_error,original_finger_bases_exact=40,original_rig_preserved=r.name,static_only=True,author_review='pending',installed=False)
