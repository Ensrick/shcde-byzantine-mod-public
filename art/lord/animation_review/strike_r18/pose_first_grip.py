"""Grip-baseline feasibility diagnostic. Never keys or saves an action.

Fit a natural full-chain low finish before choosing a fixed new-action grasp.
Original grasp-roll is still reported; this does not certify a complete pose.
"""
from pathlib import Path
setup=Path(__file__).with_name('author.py')
exec(compile(setup.read_text().split('rows=[]\nfor phase')[0],str(setup),'exec'))
method=Path(__file__).with_name('author.py').read_text().split('def solve18(')[1].split('\nentry=')[0];method='def solve18('+method
method=method.replace('15000*max(0,abs(roll)-math.radians(25))','0*roll').replace("4000*(hands['r'][0]-goal)","5000*(hands['r'][0]-goal)").replace('5000*(Q[:,2]-axis)','20000*(Q[:,2]-axis)')
method=method.replace('*.02+forward*.17-up*.13','*.12+forward*.17-up*.09').replace('3500*s5((PHASE-.25)/.75)','1800').replace('max(0,.045-distanceF)','max(0,.07-distanceF)')
exec(compile(method,str(setup),'exec'))
gripShift=originalSockets['l'][2]-(weaponLocal[:,2].min()+.045)
originalSockets['l'][2]-=gripShift;originalSockets['r'][2]-=gripShift;sockets['l']=originalSockets['l'].copy();sockets['r'][2]=originalSockets['r'][2]-.04
body_at(1);PHASE=1.
left=(rig.pose.bones['upperarm_l'].head-rig.pose.bones['upperarm_r'].head).normalized();up=(rig.pose.bones['Head'].head-rig.pose.bones['pelvis'].head).normalized();forward=left.cross(up).normalized()
center=bindings.forward_height(rig.matrix_world@((rig.pose.bones['upperarm_l'].head+rig.pose.bones['upperarm_r'].head)/2))
goal=np.array(center+forward*.42-up*.10);horizontal=forward.copy();horizontal.z=0;horizontal.normalize();axis=horizontal*math.cos(math.radians(-15))+Vector((0,0,1))*math.sin(math.radians(-15))
rows=[];rng=np.random.default_rng(1823)
for trial in range(4):
 seed=v.copy() if trial==0 else np.clip(v+rng.normal(0,math.radians(50),len(v)),lo,hi)
 x,W,c=solve18(goal,np.array(axis),seed);obs={}
 try:obs=observe(W);guard.structural();equipped_observation(obs);status='FULL ORIGINAL-GRASP PASS'
 except MotionRejected as e:status=str(e)
 hands,Q,pos=current(x)
 row=dict(attempt=trial,status=status,values=x.tolist(),weapon_world=[list(r) for r in W],observation=obs,cost=c,axis_error_deg=math.degrees(W.col[2].to_3d().normalized().angle(axis)),measured_grasp_reference={s:(Q.T@hands[s][1]).tolist() for s in 'lr'},scope='diagnostic fit without grasp-roll objective; no guard bypass, keys or saved action')
 rows.append(row);(OUT/'endpoint.json').write_text(json.dumps(rows,indent=2));print('## pose-first',trial,status,'axis',round(row['axis_error_deg'],2),flush=True)
