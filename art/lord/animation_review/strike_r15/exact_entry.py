"""Freeze the accepted entry's original basis, avoiding decomposition shear loss."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;data=json.loads((ROOT/'targets.json').read_text());assert sha(bpy.data.filepath)==data['body_sha256']
for f in range(9):
 scene.frame_set(f)
 for n in data['allowed_body_joints']:
  pb=rig.pose.bones[n];pb.matrix_basis=Matrix(data['protected']['joints'][n])
  for prop in ['location','rotation_quaternion','scale']:pb.keyframe_insert(prop,frame=f)
 bpy.context.view_layer.update();row=data['frames'][f]
 for s,c in row['arms'].items():
  M=Matrix(data['source_hand_matrices'][s]);point=bindings.forward_height(rig.matrix_world@M@Vector(c['palm_hand_local_m']))
  width=bindings.height_direction(point,rig.matrix_world.to_3x3()@M.to_3x3()@Vector(c['palm_axes']['width_hand_local']))
  c['desired_palm_world']=list(point);c['desired_channel_world']=list(width);c['target_palm_rig_preheight']=list(rig.matrix_world.inverted()@bindings.inverse_height(point));c['target_shaft_rig_preheight']=list(rig.matrix_world.inverted().to_3x3()@bindings.height_direction(point,width,True))
  c['fixed_parent_pose']={n:[list(r) for r in rig.pose.bones[n].matrix] for n in c['fixed_parent_pose']}
scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath,compress=True);data['body_sha256']=sha(bpy.data.filepath)
(ROOT/'targets.json').write_text(json.dumps(data,indent=2));print('## Exact approved entry basis retained',data['body_sha256'],flush=True)
