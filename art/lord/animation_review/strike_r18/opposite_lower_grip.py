"""Separate shortened-cut path using approved overhead grasp, not R11."""
from pathlib import Path
p=Path(__file__).with_name('author.py')
exec(compile(p.read_text().split('rows=[]\nfor phase')[0],str(p),'exec'))
method=Path(__file__).with_name('author.py').read_text().split('def solve18(')[1].split('\nentry=')[0];method='def solve18('+method
method=method.replace('4000*(hands[\'r\'][0]-goal)','1500*(hands[\'r\'][0]-goal)').replace('5000*(Q[:,2]-axis)','12000*(Q[:,2]-axis)').replace('3500*s5((PHASE-.25)/.75)','1000*s5((PHASE-.25)/.75)').replace('max(0,.045-distanceF)','max(0,.075-distanceF)')
method=method.replace('15000*max(0,abs(roll)','80000*max(0,abs(roll)')
exec(compile(method,str(p),'exec'))
gripShift=originalSockets['l'][2]-(weaponLocal[:,2].min()+.045)
originalSockets['l'][2]-=gripShift;originalSockets['r'][2]-=gripShift;sockets['l']=originalSockets['l'].copy()
# Separate action grip: choose one fixed lower-hand orientation before fitting.
# R16 native limits and original digit transforms remain the same authority.
leftReferenceDelta=Quaternion(Vector(sourceR[:,2]),math.radians(-70)).to_matrix()
sourceHands['l']=(sourceHands['l'][0],np.array(leftReferenceDelta)@sourceHands['l'][1],sourceHands['l'][2])
records=[];seed=v.copy()
for phase in (0,40,100):
 u=phase/100;PHASE=u;body_at(1.0*s5((u-.15)/.85));sockets['r'][2]=originalSockets['r'][2]-.04*s5(u/.4)
 chest=rig.pose.bones['spine_03'].matrix;delta=chest.to_quaternion()@sourceChest.to_quaternion().inverted()
 axis=delta@(Quaternion(pitchAxis,math.radians(120*u))@axis0)
 offset=Vector((.03*u,-.11-.14*u,-.1-.5*u))
 goal=bindings.forward_height(rig.matrix_world@chest.translation)+delta@(Vector(entryRight)-anchor0+offset)
 x,W,c=solve18(np.array(goal),np.array(axis),seed);obs={}
 try:obs=observe(W);guard.structural();equipped_observation(obs);status='PASS'
 except MotionRejected as e:status=str(e)
 row=dict(phase=phase,status=status,axis_error_deg=math.degrees(W.col[2].to_3d().normalized().angle(axis)),values=x.tolist(),weapon_world=[list(r) for r in W],observation=obs,cost=c)
 records.append(row);seed=x.copy();(OUT/'probe.json').write_text(json.dumps(records,indent=2))
 print('## overhead shortened',phase,status,'axis',round(row['axis_error_deg'],2),flush=True)



