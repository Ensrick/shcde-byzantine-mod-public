"""Use the ready arm's own fitted throwing-weapon frame, not relaxed carry frame."""
import bpy,json,hashlib,gc,sys
from pathlib import Path
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
m=json.loads((HERE/'manifest.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();assert sha(m['hold_source_scene'])==m['hold_source_sha256'];bpy.ops.wm.open_mainfile(filepath=m['hold_source_scene']);rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[m['hold_source_action']]);bpy.context.scene.frame_set(1);bpy.context.view_layer.update();o=bpy.data.objects['Vanguard_Javelin_Throw'];relative=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@o.matrix_world
bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();assert sha(m['scene'])==m['sha256'];bpy.ops.wm.open_mainfile(filepath=m['scene']);rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[m['action']]);scene=bpy.context.scene;o=bpy.data.objects['Vanguard_Javelin_Throw'];o.animation_data_clear()
for c in list(o.constraints):o.constraints.remove(c)
o.parent=rig;o.parent_type='BONE';o.parent_bone='hand_r';o.matrix_parent_inverse=Matrix.Identity(4);o.rotation_mode='QUATERNION';o.matrix_basis=Matrix.Translation((0,-rig.pose.bones['hand_r'].length,0))@relative
scene.frame_set(1);bpy.context.view_layer.update();axis=o.matrix_world.to_3x3().col[2].normalized();print('## R107 ready source throwing axis',list(axis),flush=True);assert axis.z>.4,'Source ready weapon must point upward.'
out=Path(m['raw_render_root'])/'equipped_ready';out.mkdir(exist_ok=False);dest=out/'vanguard_alert_javelin3_r107.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
(HERE/'manifest_unfitted.json').write_text(json.dumps(m,indent=2)+'\n');m['unfitted_scene']=m['scene'];m['unfitted_sha256']=m['sha256'];m.update(scene=str(dest),sha256=sha(dest),raw_render_root=str(out),right_weapon_source='Original hand-relative equipment frame at R85 frame 1; accompanies the copied right-ready chain.')
m['mounts']['Vanguard_Javelin_Throw']['relative']=[list(r) for r in relative];(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R107 complete right ready assembly',m['sha256'],flush=True)
