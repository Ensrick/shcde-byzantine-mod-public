"""Fit the actual pre-throw arm and weapon as one assembly on the full idle."""
import bpy,json,hashlib,sys,gc,os
from pathlib import Path
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
hold=json.loads((AR/'shield_wrist_r85/manifest.json').read_text());assert sha(hold['scene'])==hold['sha256'];bpy.ops.wm.open_mainfile(filepath=hold['scene']);rig=bpy.data.objects[hold['rig']];ac.play(rig,bpy.data.actions[hold['action']]);frame=17;bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
names=['clavicle_r','upperarm_r','lowerarm_r','hand_r','VANGUARD_R55_ARM_R_Twist'];poses={n:rig.pose.bones[n].matrix_basis.copy() for n in names}
o=bpy.data.objects['Vanguard_Javelin_Throw'];relative=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@o.matrix_world
bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();source=json.loads((AR/'javelin_palm_r105/manifest.json').read_text());assert sha(source['scene'])==source['sha256'];bpy.ops.wm.open_mainfile(filepath=source['scene']);rig=bpy.data.objects[source['rig']];scene=bpy.context.scene
action=bpy.data.actions[source['action']].copy();action.name='Vanguard_R107_Equipped_Alert_Idle';action.use_fake_user=True;ac.play(rig,action);bag=ac.channelbag(action)
allowed={f'pose.bones["{n}"].{field}' for n in names for field in ('location','rotation_quaternion','scale')}
for c in list(bag.fcurves):
 if c.data_path in allowed:bag.fcurves.remove(c)
for n,pose in poses.items():
 p=rig.pose.bones[n];assert p.rotation_mode=='QUATERNION';p.matrix_basis=pose
 for f in (1,157):
  for field in ('location','rotation_quaternion','scale'):p.keyframe_insert(field,frame=f)
o=bpy.data.objects['Vanguard_Javelin_Throw'];o.animation_data_clear()
for c in list(o.constraints):o.constraints.remove(c)
o.parent=rig;o.parent_type='BONE';o.parent_bone='hand_r';o.matrix_parent_inverse=Matrix.Identity(4);o.rotation_mode='QUATERNION';o.matrix_basis=Matrix.Translation((0,-rig.pose.bones['hand_r'].length,0))@relative;o.hide_render=False;o.hide_set(False)
scene.frame_start=1;scene.frame_end=157;scene.render.fps=24;scene.frame_set(1);bpy.context.view_layer.update();axis=o.matrix_world.to_3x3().col[2].normalized();assert axis.z>-.15,'Ready shaft must not droop toward the floor';print('## ready hold world axis',list(axis),flush=True)
out=Path(os.environ.get('BYZANTINE_ART_WORK','D:/Codex-art-work/shcde-byzantine-mod'))/'vanguard-javelin-alert-r107/ready_hold';out.mkdir(parents=True,exist_ok=True);dest=out/'vanguard_alert_javelin3_r107.blend';assert not dest.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
old=json.loads((HERE/'manifest.json').read_text());assert old['hold_source_frame']==1;(HERE/'manifest_unfitted.json').write_text(json.dumps(old,indent=2)+'\n')
mounts=source['mounts'];mounts['Vanguard_Javelin_Throw']['relative']=[list(r) for r in relative]
m={'scene':str(dest),'sha256':sha(dest),'rig':rig.name,'action':action.name,'kit':'javelin3','frames':[1,157],'source_fps':24,'preview_fps':12,'raw_render_root':str(out),'baseline_scene':source['scene'],'baseline_sha256':source['sha256'],'baseline_action':source['action'],'hold_source_scene':hold['scene'],'hold_source_sha256':hold['sha256'],'hold_source_action':hold['action'],'hold_source_frame':frame,'allowed_local_pose_bones':names,'allowed_changed_paths':sorted(allowed),'source_chain_bases':{n:[list(r) for r in v] for n,v in poses.items()},'mounts':mounts,'palm_fit':source['palm_fit'],'status':'PROPOSED: R105 whole-body/left grip preserved; complete five-bone prethrow arm and actual held weapon from R85 frame17, no finger edits. Complete review pending; no export/install.'}
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R107 fitted prethrow alert hold',m['sha256'],flush=True)
