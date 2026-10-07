"""Approved R85 left-arm assembly on R37 complete body idle/current appearance."""
import bpy,json,hashlib,sys,os
from pathlib import Path
from mathutils import Matrix,Quaternion
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
appearance=json.loads((AR/'javelin_sprint_r102/manifest.json').read_text());r37=json.loads((AR/'CURRENT_REVIEW.json').read_text())['relaxed_idle_review'];source=AR/r37['scene'];probe=json.loads((HERE/'probe.json').read_text());grip=probe['approved_r85'];walk=probe['approved_walk_r101']
assert sha(appearance['scene'])==appearance['sha256'];assert sha(source)==r37['sha256'];assert sha(grip['scene'])==grip['sha256'];assert max(v['shaft_distance_m'] or 0 for v in grip['props'].values())<.013
bpy.ops.wm.open_mainfile(filepath=appearance['scene']);rig=bpy.data.objects[appearance['rig']];scene=bpy.context.scene
with bpy.data.libraries.load(str(source),link=False) as (src,dst):dst.actions=[r37['action']]
action=dst.actions[0];action.name='Vanguard_R104_Approved_Javelin_Carry_Relaxed_Idle';action.use_fake_user=True;ac.play(rig,action)
allowed={f'pose.bones["{n}"].rotation_quaternion' for n in ('upperarm_l','lowerarm_l','hand_l')}
bag=ac.channelbag(action)
for c in list(bag.fcurves):
    if c.data_path in allowed:bag.fcurves.remove(c)
for n in ('upperarm_l','lowerarm_l','hand_l'):
    rig.pose.bones[n].rotation_quaternion=Quaternion(grip['bones'][n]['q'])
    for f in (1,157):rig.pose.bones[n].keyframe_insert('rotation_quaternion',frame=f)
extra=rig.pose.bones['VANGUARD_R55_ARM_R_Twist'];extra.matrix_basis=Matrix.Identity(4)
for f in (1,157):
    for field in ('rotation_quaternion','location','scale'):extra.keyframe_insert(field,frame=f)
scene.frame_start=1;scene.frame_end=157;scene.render.fps=24;scene.frame_set(1);bpy.context.view_layer.update()
mounts={}
for name,bone in [('Vanguard_Kite_Shield','lowerarm_l'),('Vanguard_Javelin_Left_B','hand_l'),('Vanguard_Javelin_Left_C','hand_l')]:
    o=bpy.data.objects[name];relative=Matrix(grip['props'][name]['forearm_relative' if bone=='lowerarm_l' else 'hand_relative']);o.animation_data_clear()
    for c in list(o.constraints):o.constraints.remove(c)
    o.parent=rig;o.parent_type='BONE';o.parent_bone=bone;o.matrix_parent_inverse=Matrix.Identity(4);o.rotation_mode='QUATERNION';o.matrix_basis=Matrix.Translation((0,-rig.pose.bones[bone].length,0))@relative;o.hide_render=False;o.hide_set(False)
    mounts[name]={'bone':bone,'relative':[list(r) for r in relative]}
# Right hand hold/body remains the R37 idle; reuse R103's rigid right-hand mount.
right=json.loads((AR/'javelin_idle_r103/manifest_unfitted.json').read_text())['mounts']['javelin'];o=bpy.data.objects[right['object']];o.animation_data_clear()
for c in list(o.constraints):o.constraints.remove(c)
o.parent=rig;o.parent_type='BONE';o.parent_bone='hand_r';o.matrix_parent_inverse=Matrix.Identity(4);o.rotation_mode='QUATERNION';o.matrix_basis=Matrix.Translation((0,-rig.pose.bones['hand_r'].length,0))@Matrix(right['hand_relative']);o.hide_render=False;o.hide_set(False);mounts[o.name]={'bone':'hand_r','relative':right['hand_relative']}
for name,hidden in [('Vanguard_Sword',True),('Vanguard_Javelin_Left_A',True),('Vanguard_Sword_Sheathed',False)]:bpy.data.objects[name].hide_render=hidden;bpy.data.objects[name].hide_set(hidden)
out=Path(os.environ.get('BYZANTINE_ART_WORK','D:/Codex-art-work/shcde-byzantine-mod'))/'vanguard-javelin-grip-r104';out.mkdir(parents=True,exist_ok=True);dest=out/'vanguard_relaxed_javelin3_r104.blend';assert not dest.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m={'scene':str(dest),'sha256':sha(dest),'rig':rig.name,'action':action.name,'kit':'javelin3','body_source_scene':str(source.relative_to(REPO)),'body_source_sha256':r37['sha256'],'body_source_action':r37['action'],'body_source_rig':'Shared_Humanoid_CC0_Rig','appearance_source_scene':appearance['scene'],'appearance_source_sha256':appearance['sha256'],'approved_grip_source_scene':grip['scene'],'approved_grip_source_sha256':grip['sha256'],'grip_source_frame':1,'allowed_changed_quaternion_paths':sorted(allowed),'mounts':mounts,'frames':[1,157],'source_fps':24,'preview_fps':12,'raw_render_root':str(out),'status':'Correction candidate: R85 arm/grip assembly restored, saved verification and complete visual review pending; no export/install.'}
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R104 restored complete approved carry',m['sha256'],flush=True)
