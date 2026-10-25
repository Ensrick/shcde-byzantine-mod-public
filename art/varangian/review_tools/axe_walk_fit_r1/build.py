"""Preserve the liked axe walk; transplant accepted left fist/support only."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
probe=json.loads((S/'source_probe.json').read_text());assert sha(WALK)==probe['walk']['sha256'] and sha(GUARD)==probe['guard']['sha256']
guard=probe['guard'];C=S/'candidate_a.blend';assert not C.exists()
bpy.ops.wm.open_mainfile(filepath=str(WALK),load_ui=False)
sc=bpy.context.scene;turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];arms=bpy.data.objects['Male_Peasant_Arms'];board=bpy.data.objects['Varangian_Core_sword_shield_Shield']
allowed=['hand_l']+[n for n in guard['finger_basis'] if n.endswith('_l')]
names=[b.name for b in rig.pose.bones];cloth=['Walk R2 cloak | Back mantle','Walk R2 cloak | Shoulder wrap'];weapon='Varangian_SharedRest_OneHand_Axe'
poses=[];world=[];props=[];cloth_values=[]
for i in range(121):
    f=i/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    poses.append(np.array([b.matrix_basis for b in rig.pose.bones]));world.append(np.array([rig.matrix_world@b.matrix for b in rig.pose.bones]));props.append(np.array(bpy.data.objects[weapon].matrix_world))
    cloth_values.append([[k.value for k in bpy.data.objects[n].data.shape_keys.key_blocks] for n in cloth])
np.savez_compressed(S/'source_motion.npz',basis=poses,world=world,weapon=props,cloth_values=cloth_values)
source_action=rig.animation_data.action;action=source_action.copy();action.name='Varangian axe walk R1 normal left fist and forearm shield'
for fc in list(action.fcurves):
    if any(fc.data_path.startswith('pose.bones["'+n+'"]') for n in allowed):action.fcurves.remove(fc)
rig.animation_data.action=action
basis={'hand_l':guard['left_hand_basis'],**{n:m for n,m in guard['finger_basis'].items() if n.endswith('_l')}}
for f in [0,60]:
    sc.frame_set(f)
    for n,m in basis.items():
        b=rig.pose.bones[n];assert b.rotation_mode=='QUATERNION';b.matrix_basis=Matrix(m)
        for p in ['location','rotation_quaternion','scale']:b.keyframe_insert(data_path=p,frame=f,group='Accepted normal left fist')
for fc in action.fcurves:
    if any(fc.data_path.startswith('pose.bones["'+n+'"]') for n in allowed):
        for k in fc.keyframe_points:k.interpolation='LINEAR'
mask=arms.vertex_groups['Varangian_Armour_Shown'];restored=[]
for v in arms.data.vertices:
    desired=guard['mask'].get(str(v.index),0);old=sum(g.weight for g in v.groups if g.group==mask.index)
    if abs(old-desired)>1e-7:
        restored.append(v.index)
        if desired:mask.add([v.index],desired,'REPLACE')
        else:mask.remove([v.index])
assert len(restored)==212
sc.frame_set(0);bpy.context.view_layer.update()
mount=Matrix(guard['shield_forearm_mount']);desired=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix@mount
board.animation_data_clear();board.parent=rig;board.parent_type='BONE';board.parent_bone='lowerarm_l';board.matrix_parent_inverse=Matrix.Identity(4);board.matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update();parent=board.matrix_world.copy();board.matrix_basis=parent.inverted()@desired;bpy.context.view_layer.update()
assert max(abs(a-b) for ar,br in zip(board.matrix_world,desired) for a,b in zip(ar,br))<2e-6
hardware=[o for o in guard['objects'] if o['name'].startswith('Left shield |')];assert len(hardware)==9
old_ids=set(bpy.data.objects)
with bpy.data.libraries.load(str(GUARD),link=False) as (src,dst):dst.objects=[o['name'] for o in hardware]
original_board=Matrix(next(o['matrix'] for o in guard['objects'] if o['name']==board.name));hardware_mounts={}
for row,o in zip(hardware,dst.objects):
    assert o.name==row['name'];sc.collection.objects.link(o);o.animation_data_clear();o.parent=board;o.parent_type='OBJECT';o.parent_bone='';o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=original_board.inverted()@Matrix(row['matrix']);o.hide_render=False;o.hide_viewport=False;hardware_mounts[o.name]=[list(v) for v in o.matrix_basis]
for o in list(bpy.data.objects):
    if o not in old_ids and o not in dst.objects and not o.users_scene:bpy.data.objects.remove(o,do_unlink=True)
sc.frame_start=0;sc.frame_end=60;sc.render.fps=30;sc.render.fps_base=1;sc.frame_set(0);bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(C),compress=True)
record('manifest.json',dict(state='PROPOSED_SAVED_FIT_CHECK_PENDING',source=str(WALK),source_sha256=sha(WALK),guard=str(GUARD),guard_sha256=sha(GUARD),candidate=str(C),candidate_sha256=sha(C),allowed_bones=allowed,bone_order=names,frames=[0,60],fps=30,weapon=weapon,shield=board.name,cloth=cloth,restored_mask_ids=restored,shield_forearm_mount=guard['shield_forearm_mount'],hardware_mounts=hardware_mounts,source_action=source_action.name,
    protected='Complete original gait/body/legs/head/right arm/wrist/fingers and axe transform, cloak/torso replay, original mesh vertices/UV/deform weights and rest rig.',
    changed='Only accepted21 left wrist/digit bases,212 original visibility weights, forearm-relative shield mount and9 accepted hardware parts.',author_review='pending',deployment='None'))
print('AXE_WALK_SAVED',sha(C),flush=True)
