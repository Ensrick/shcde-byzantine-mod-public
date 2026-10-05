"""Private timing experiment: retain body poses, delay the dip until descent.

This is not an accepted action or a new anatomy profile. Original curves,
geometry, materials and fists stay intact; only a new body action is sampled.
"""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent
data=json.loads((ROOT/'targets_forward.json').read_text())
assert sha(bpy.data.filepath)==data['body_sha256']
source=rig.animation_data.action;source.use_fake_user=True
names=data['allowed_body_joints'];samples=[]
cape=bpy.data.objects['Lord_R43_Settled_Cape'];cape_source=cape.animation_data.action
for f in range(45):
 t=max(0,min(1,(f-18)/26));t=t*t*(3-2*t)
 donor_f=f if f<=8 else 8+36*t
 scene.frame_set(int(donor_f),subframe=donor_f-int(donor_f));bpy.context.view_layer.update()
 bases={n:rig.pose.bones[n].matrix_basis.copy() for n in names};capeW=cape.matrix_world.copy()
 # Shoulder reach begins during the weapon's overhead clearance. Delaying
 # both the shoulders and the dip leaves the far arm behind the weapon path.
 scene.frame_set(f);bpy.context.view_layer.update()
 for s in 'lr':bases['clavicle_'+s]=rig.pose.bones['clavicle_'+s].matrix_basis.copy()
 samples.append((donor_f,bases,capeW))
draft=source.copy();draft.name='Lord_R15_Early_Shoulder_Delayed_Dip_Body';ac.play(rig,draft)
for fc in list(ac.channelbag(draft).fcurves):
 if any(fc.data_path.startswith(f'pose.bones["{n}"]') for n in names):ac.channelbag(draft).fcurves.remove(fc)
cape_source.use_fake_user=True;ac.play(cape,cape_source.copy())
for f,(donor_f,bases,capeW) in enumerate(samples):
 scene.frame_set(f)
 for n,M in bases.items():
  pb=rig.pose.bones[n];pb.matrix_basis=M
 bpy.context.view_layer.update()
 # Turn the upper body before the deeper forward bend. This is an isolated
 # artist-directed timing hypothesis, not a medically calibrated ROM claim.
 early=max(0,min(1,(f-8)/26));early=early*early*(3-2*early)
 late=max(0,min(1,(donor_f-8)/26));late=late*late*(3-2*late)
 pb=rig.pose.bones['spine_01'];M=pb.matrix.copy()
 turn=Quaternion((0,0,1),math.radians(25*(early-late)))
 if f>8:pb.matrix=Matrix.Translation(M.translation)@turn.to_matrix().to_4x4()@Matrix.Translation(-M.translation)@M
 bpy.context.view_layer.update()
 for n in names:
  pb=rig.pose.bones[n]
  for prop in ['location','rotation_quaternion','scale']:pb.keyframe_insert(prop,frame=f)
 # Carry the frozen cape with the additional early chest turn. Cloth rebaking
 # is still pending; this does not claim simulated fabric.
 anchor=bindings.forward_height(rig.matrix_world@rig.pose.bones['spine_03'].head)
 cape.matrix_world=Matrix.Translation(anchor)@turn.to_matrix().to_4x4()@Matrix.Translation(-anchor)@capeW
 for prop in ['location','rotation_quaternion','scale']:cape.keyframe_insert(prop,frame=f)
 bpy.context.view_layer.update();row=data['frames'][f];row['body_sample_frame']=donor_f
 left=(rig.pose.bones['upperarm_l'].head-rig.pose.bones['upperarm_r'].head).normalized()
 up=(rig.pose.bones['Head'].head-rig.pose.bones['pelvis'].head).normalized();forward=left.cross(up).normalized()
 for s,c in row['arms'].items():
  c['fixed_parent_pose']={n:[list(r) for r in rig.pose.bones[n].matrix] for n in c['fixed_parent_pose']}
  c['body_frame']={'out':list(left if s=='l' else -left),'up':list(up),'forward':list(forward)}
for owner in [rig,cape]:
 for fc in ac.channelbag(owner.animation_data.action).fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
scene.frame_set(0);bpy.context.view_layer.update()
out=ROOT/'Lord_R15_Early_Shoulder_Body.blend';bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
data['body_sha256']=sha(out);data['body_calibration']='Private delayed body dip; fresh saved playback must precede fitting'
(ROOT/'targets_early_shoulder.json').write_text(json.dumps(data,indent=2))
print('## Delayed body saved',data['body_sha256'],flush=True)
