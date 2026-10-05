"""Absolute recorded shoulder poses; no accumulating trial adjustments."""
from pathlib import Path
p=Path(__file__).with_name('diagonal_clear_cut.py')
exec(compile(p.read_text().split('\nref=')[0],str(p),'exec'))
# Freeze actual authored shoulder-girdle bases. Fit the native arm chains only.
# In the earlier probe, successive girdle increments used the prior fitted
# parent. Recording absolute bases avoids that history dependence in playback.
current=armCurrent;lo=lo[:17];hi=hi[:17]
landmarks=json.loads(Path('D:/CodexArtBackups/lord-attack-r18/girdle_repair/probe.json').read_text())[:2]
endPath=Path('D:/CodexArtBackups/lord-attack-r18/diagonal_recorded/probe.json')
ending=json.loads(endPath.read_text())[-1];assert ending['status']=='PASS'
for row in landmarks:
 u=row['phase']/100;body_at(s5((u-.15)/.85))
 for s in 'lr':rig.pose.bones['clavicle_'+s].matrix=Matrix(row['girdle_matrices'][s])
 bpy.context.view_layer.update()
 row['clavicle_basis']={s:[list(r) for r in rig.pose.bones['clavicle_'+s].matrix_basis] for s in 'lr'}
 row['chest_matrix']=[list(r) for r in rig.pose.bones['spine_03'].matrix]
 row['body_phase']=s5((u-.15)/.85)
body_at(ending['body_phase']);ending['chest_matrix']=[list(r) for r in rig.pose.bones['spine_03'].matrix];ending['phase']=100
landmarks.append(ending)
def shoulder_pose(u):
 a,b=landmarks[:2] if u<=.5 else landmarks[1:];t=(u-a['phase']/100)/.5
 for s in 'lr':
  A=Matrix(a['clavicle_basis'][s]);B=Matrix(b['clavicle_basis'][s]);rig.pose.bones['clavicle_'+s].matrix_basis=Matrix.LocRotScale(A.translation.lerp(B.translation,t),A.to_quaternion().slerp(B.to_quaternion(),t),A.to_scale().lerp(B.to_scale(),t))
 bpy.context.view_layer.update()
def target_for_landmark(row):
 oldChest=Matrix(row['chest_matrix']);newChest=rig.pose.bones['spine_03'].matrix
 # Transform the actual attained cut with the full torso follow-through.
 A=oldChest.to_quaternion();B=newChest.to_quaternion();delta=B@A.inverted()
 oldCenter=bindings.forward_height(rig.matrix_world@oldChest.translation);newCenter=bindings.forward_height(rig.matrix_world@newChest.translation)
 return Matrix.Translation(newCenter)@delta.to_matrix().to_4x4()@Matrix.Translation(-oldCenter)@Matrix(row['weapon_world'])
