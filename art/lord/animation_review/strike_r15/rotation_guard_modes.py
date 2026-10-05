"""Reproduce the shoulder constraint's exact pose error under two modes."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;sys.path.insert(0,str(ROOT.parent/'fists_r8/aligned'));sys.path.insert(0,str(ROOT))
import right_controls as rc,controls
data=json.loads((ROOT/'targets_shoulder.json').read_text());failure=json.loads((ROOT/'analytic_calibration_failure.json').read_text());assert failure['side']=='r'
scene.frame_set(44);bpy.context.view_layer.update();setup=data['frames'][-1]['arms']['r']['setup'];controls.configure(rc,rig,setup,apply=True,attack_wrist=True)
pb=rig.pose.bones[setup['names']['Shoulder']];c=pb.constraints[rc.ROT];desired=Matrix(failure['desired_shoulder_matrix'])
for axis in 'xyz':setattr(c,'min_'+axis,-math.pi);setattr(c,'max_'+axis,math.pi)
basis=pb.bone.convert_local_to_pose(desired,pb.bone.matrix_local,parent_matrix=pb.parent.matrix,parent_matrix_local=pb.parent.bone.matrix_local,invert=True);pb.rotation_euler=basis.to_quaternion().to_euler('XYZ')
rig.pose.bones[setup['names']['Elbow']].rotation_euler=(math.radians(failure['flex_target']-setup['neutral_flex_deg']),0,0)
samples=[]
for label,legacy,muted in [('modern',False,False),('legacy',True,False),('muted',False,True)]:
 c.use_legacy_behavior=legacy;c.mute=muted;bpy.context.view_layer.update()
 samples.append({'mode':label,'shoulder_matrix_error':max(abs(pb.matrix[i][j]-desired[i][j]) for i in range(4) for j in range(4)),'elbow_error_mm':(rig.pose.bones['lowerarm_r'].head-Vector(failure['expected_elbow'])).length*1000})
(ROOT/'rotation_guard_modes.json').write_text(json.dumps({'body_sha256':sha(bpy.data.filepath),'samples':samples,'scope':'temporary diagnosis only; no source rig or candidate saved'},indent=2));print('## Rotation guard modes',json.dumps(samples),flush=True)
