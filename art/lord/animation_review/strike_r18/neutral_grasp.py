"""New action's fixed grasp from earlier carry, never reset per frame.

R13 remains immutable model/native-constraint authority. R11 supplies only a
separate grasp reference, not a claim its complete equipped pose is safe.
"""
from pathlib import Path
p=Path(__file__).with_name('author.py')
exec(compile(p.read_text().split('rows=[]\nfor phase')[0],str(p),'exec'))
N=P.parent/'combat_r11/ready58a'
data=json.loads((N/'channel_calibration.json').read_text());fits=json.loads((N/'fit.json').read_text())
refW=Matrix(data['weapon_world_matrix']);refQ=np.array(refW.to_3x3());refQ/=np.linalg.norm(refQ,axis=0)
originalGrasp={s:sourceHands[s][1].copy() for s in 'lr'}
references={}
for s in 'lr':
 hand=physical(np.array(fits[s]['expected_matrices']['hand_'+s]),s)[1]
 references[s]=refQ.T@hand
 sourceHands[s]=(sourceHands[s][0],sourceR@references[s],sourceHands[s][2])
angles=[]
for s in 'lr':
 f=fits[s]['controls'];angles.extend(np.radians(f['shoulder']+[f['flex']-cal[s]['setup']['neutral_flex_deg'],f['forearm'],f['wrist'][0],f['wrist'][2]]))
seed=np.r_[angles,0.,0.,0.]
axis0=Vector(refQ[:,2]);pitchAxis=axis0.cross(Vector((0,0,1))).normalized()
print('## mace local axial bounds',weaponLocal[:,2].min(),weaponLocal[:,2].max(),'source sockets',originalSockets['l'].tolist(),originalSockets['r'].tolist(),flush=True)
# Hold near the butt instead of leaving a long handle below both palms.
gripShift=max(0,originalSockets['l'][2]-(weaponLocal[:,2].min()+.045))
originalSockets['l'][2]-=gripShift;originalSockets['r'][2]-=gripShift
sockets['l']=originalSockets['l'].copy()
fixedGirdle={s:rig.pose.bones['clavicle_'+s].matrix_basis.copy() for s in 'lr'}
def protract(degrees):
 # Keep the same shoulder-girdle pose in its actual parent frame. Rebuilding
 # it about a head/pelvis world axis introduces unrelated shoulder motion.
 for s,M in fixedGirdle.items():rig.pose.bones['clavicle_'+s].matrix_basis=M
 bpy.context.view_layer.update()
records=[]
for phase in range(0,101,5):
 u=phase/100;PHASE=u
 # Whole-body source adaptation still supplies drive, step and recovery.
 body_at(s5((u-.15)/.85));sockets['r'][2]=originalSockets['r'][2]-.06*s5(u/.4)
 chest=rig.pose.bones['spine_03'].matrix;delta=chest.to_quaternion()@sourceChest.to_quaternion().inverted()
 forward=np.array((rig.pose.bones['upperarm_l'].head-rig.pose.bones['upperarm_r'].head).normalized().cross((rig.pose.bones['Head'].head-rig.pose.bones['pelvis'].head).normalized()))
 center=bindings.forward_height(rig.matrix_world@((rig.pose.bones['upperarm_l'].head+rig.pose.bones['upperarm_r'].head)/2))
 # Rebuild an overhead-to-forward cut from a fixed carry-grasp orientation.
 relativeAxis=Quaternion(pitchAxis,math.radians(140*u))@axis0
 # Keep the source carry weapon's vertical cutting plane. Torso motion supplies
 # the drive underneath it; adding the chest yaw to the blade changes the cut.
 axis=relativeAxis
 target0=Vector((.03,-.32,1.73));offset=Vector((.05*u,0,-.50*u))
 goal=bindings.forward_height(rig.matrix_world@chest.translation)+delta@(target0-anchor0+offset)
 x,W,c=solve18(np.array(goal),np.array(axis),seed)
 try:obs=observe(W);guard.structural();equipped_observation(obs);status='PASS'
 except MotionRejected as e:status=str(e);obs=locals().get('obs',{})
 row=dict(phase=phase,status=status,axis_error_deg=math.degrees(W.col[2].to_3d().normalized().angle(axis)),values=x.tolist(),weapon_world=[list(r) for r in W],observation=obs,cost=c)
 records.append(row);seed=x.copy()
 (OUT/'probe.json').write_text(json.dumps(dict(reference='R11 fixed grasp for new action; R13 native seal unchanged',grasp_reference={s:q.tolist() for s,q in references.items()},records=records),indent=2))
 print('## neutral-grasp',phase,status,'axis error',round(row['axis_error_deg'],2),flush=True)
