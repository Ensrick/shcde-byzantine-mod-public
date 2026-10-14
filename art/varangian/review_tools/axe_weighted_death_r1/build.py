"""Approved body/connected native cloak with current normal hands and axe gear."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
assert sha(SOURCE)=='517d7a0a1127a5db04db771abfc81ca6f3cf723bfcb20980278b858ad9cb464b'
assert sha(APPEARANCE)=='b7d380a4275afd75774680b5fb13d91f7fc15994d4822b608dfabea80006bed8'
assert not (O/'body.blend').exists()
bpy.ops.wm.open_mainfile(filepath=str(APPEARANCE),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects[TURN].rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects[RIG];board=bpy.data.objects[BOARD]
hands={b.name:mat(b.matrix_basis) for b in rig.pose.bones if b.name.startswith(('hand_','index_','middle_','ring_','pinky_','thumb_'))};hardware=[o.name for o in sc.objects if o.name.startswith('Left shield |')]
mounts={'shield':mat((rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix).inverted()@board.matrix_world)}
approved_axe=json.loads((R/'art/varangian/review/axe_sword_horizontal_r1/build_receipt.json').read_text());mounts['axe']=approved_axe['mounts'][AXE]
hardware_world={n:mat(bpy.data.objects[n].matrix_world) for n in hardware};hardware_local={n:mat(board.matrix_world.inverted()@bpy.data.objects[n].matrix_world) for n in hardware}
band=bpy.data.objects['Left shield | fitted forearm band'];band_center=sum((band.matrix_world@v.co for v in band.data.vertices),Vector())/len(band.data.vertices);pivot_arm=(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix).inverted()@band_center;pivot_board=board.matrix_world.inverted()@band_center
band_mount=mat((rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix).inverted()@band.matrix_world)
current_rest={b.name:mat(b.matrix_local) for b in rig.data.bones};current_arm=np.array([v.co[:] for v in bpy.data.objects['Male_Peasant_Arms'].data.vertices]);current_arm_weights=[[(g.group,g.weight) for g in v.groups] for v in bpy.data.objects['Male_Peasant_Arms'].data.vertices]
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects[RIG];turn=bpy.data.objects[TURN];turn.rotation_euler.z=0;sc.frame_set(0);bpy.context.view_layer.update()
rest_error=max(error(b.matrix_local,Matrix(current_rest[b.name])) for b in rig.data.bones);assert rest_error<2e-6
assert np.max(np.abs(np.array([v.co[:] for v in bpy.data.objects['Male_Peasant_Arms'].data.vertices])-current_arm))==0
weight_probe=read('weight_probe.json');assert len(weight_probe['semantic_differences'])==212
for d in weight_probe['semantic_differences']:
 assert all(d['current'].get(n,0)==d['fall'].get(n,0) for n in (set(d['current'])|set(d['fall']))-{'Varangian_Armour_Shown'})
 arms=bpy.data.objects['Male_Peasant_Arms'];arms.vertex_groups['Varangian_Armour_Shown'].add([d['vertex']],d['current']['Varangian_Armour_Shown'],'REPLACE')
actual_weights=[{arms.vertex_groups[g.group].name:g.weight for g in v.groups} for v in arms.data.vertices]
expected_weights=[{weight_probe['current_groups'][str(k)]:v for k,v in row} for row in current_arm_weights]
assert actual_weights==expected_weights,'Actual current visibility and deform weights must match'
source_action=rig.animation_data.action;right0=rig.pose.bones['hand_r'].matrix_basis.copy();source_pose=[];source_basis=[];shield_matrices=[];cloth=[]
names=list(rig.pose.bones.keys())
for i in range(325):
 t=i/2;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();source_pose.append([mat(rig.pose.bones[n].matrix) for n in names]);source_basis.append([mat(rig.pose.bones[n].matrix_basis) for n in names]);shield_matrices.append(mat(bpy.data.objects[BOARD].matrix_world))
 if i%2==0:
  o=bpy.data.objects[CAPE];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();cloth.append(np.array([e.matrix_world@v.co for v in me.vertices]));e.to_mesh_clear()
np.savez_compressed(O/'protected_source.npz',pose=np.array(source_pose),basis=np.array(source_basis),cloth=np.array(cloth),shield=np.array(shield_matrices),names=np.array(names))
action=source_action.copy();action.name='Axe weighted fall - protected R5 body and normal hands';rig.animation_data.action=action
left=[n for n in hands if n.endswith('_l')];changed=left+['hand_r']
for fc in list(action.fcurves):
 if any(fc.data_path.startswith('pose.bones["'+n+'"]') for n in changed):action.fcurves.remove(fc)
for n in left:rig.pose.bones[n].matrix_basis=Matrix(hands[n])
keys={};prev=None
for i,row in enumerate(source_basis):
 q=(Matrix(row[names.index('hand_r')])@right0.inverted()@Matrix(hands['hand_r'])).to_quaternion();q.make_compatible(prev or q);prev=q.copy()
 for j,v in enumerate(q):keys.setdefault(('pose.bones["hand_r"].rotation_quaternion',j),[]).extend([i/2,float(v)])
ac.replace_keys(action,keys);sc.frame_set(0);bpy.context.view_layer.update()
if AXE in bpy.data.objects:
 old_axe=bpy.data.objects[AXE];old_axe.hide_render=True;old_axe.name='Protected old source axe (unused)'
with bpy.data.libraries.load(str(APPEARANCE),link=False) as (a,b):b.objects=[AXE]+hardware
for o in b.objects:sc.collection.objects.link(o)
assert {o.name for o in b.objects}=={AXE,*hardware},'Refuse ambiguous imported equipment names'
axe=bpy.data.objects[AXE];board=bpy.data.objects[BOARD];board.animation_data_clear();board.parent=turn;board.parent_type='OBJECT';board.parent_bone='';board.matrix_parent_inverse=Matrix.Identity(4);board.matrix_world=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix@Matrix(mounts['shield'])
axe.animation_data_clear();axe.parent=turn;axe.parent_type='OBJECT';axe.parent_bone='';axe.matrix_parent_inverse=Matrix.Identity(4);axe.matrix_world=rig.matrix_world@rig.pose.bones['hand_r'].matrix@Matrix(mounts['axe']);axe.hide_render=False
for n in hardware:
 o=bpy.data.objects[n];o.animation_data_clear();o.parent=board;o.parent_type='OBJECT';o.parent_bone='';o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix(hardware_local[n]);o.hide_render=False
bpy.data.objects['Varangian_Core_sword_shield_Weapon'].hide_render=True
for o in sc.objects:
 if o.rigid_body:o.rigid_body.kinematic=True
for mod in bpy.data.objects[CAPE].modifiers:assert mod.type!='CLOTH','Selected R10 must be a frozen native solve'
maximum=0;handerror=0
for i,row in enumerate(source_pose):
 sc.frame_set(i//2,subframe=(i%2)/2);bpy.context.view_layer.update()
 for j,n in enumerate(names):
  if n not in hands:maximum=max(maximum,error(rig.pose.bones[n].matrix,Matrix(row[j])))
 for n in left:handerror=max(handerror,error(rig.pose.bones[n].matrix_basis,Matrix(hands[n])))
assert maximum<3e-6 and handerror<3e-6,(maximum,handerror)
sc.frame_set(0);sc.frame_start=0;sc.frame_end=162;sc.render.fps=30;bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(O/'body.blend'),compress=True)
write('build_receipt.json',{'body':'body.blend','body_sha256':sha(O/'body.blend'),'source':SOURCE.relative_to(R).as_posix(),'source_sha256':sha(SOURCE),'appearance':APPEARANCE.relative_to(R).as_posix(),'appearance_sha256':sha(APPEARANCE),'body_pose_error':maximum,'normal_left_hand_basis_error':handerror,'rest_error':rest_error,'normal_local_hands':hands,'mounts':mounts,'hardware':hardware,'hardware_board_mounts':hardware_local,'band_forearm_mount':band_mount,'pivot_forearm_local':list(pivot_arm),'pivot_board_local':list(pivot_board),'frames':[0,162],'fps':30,'body_policy':'Exact approved R5 body/upper and lower limbs retained. Current normal left wrist/fingers replace historical warped keys; right wrist retains original dynamic delta from current neutral, right finger release curves unchanged.','cloth_policy':'Exact selected R10 connected frozen native sewn cloak replay. No fresh solve yet; contacts with changed props are separately checked.','author_approved':False})
print('WEIGHTED_BODY_SAVED',maximum,handerror,flush=True)
