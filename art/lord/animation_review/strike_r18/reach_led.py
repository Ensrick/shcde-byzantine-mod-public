"""Reach-led full-chain probe, unchanged native/fist/contact guard."""
from pathlib import Path
p=Path(__file__).with_name('neutral_grasp.py')
exec(compile(p.read_text().split('records=[]\nfor phase')[0],str(p),'exec'))
# Same protected source and fixed grasp; different attainable target path.
source=Path(__file__).with_name('author.py').read_text()
method=source.split('def solve18(')[1].split('\nentry=')[0]
method='def solve18('+method
method=method.replace('4000*(hands[\'r\'][0]-goal)','900*(hands[\'r\'][0]-goal)').replace('5000*(Q[:,2]-axis)','16000*(Q[:,2]-axis)')
method=method.replace('3500*s5((PHASE-.25)/.75)','800*s5((PHASE-.25)/.75)').replace('max(0,.045-distanceF)','max(0,.082-distanceF)')
exec(compile(method,str(p),'exec'))
records=[]
for phase in (0,20,40,60,80,100):
 u=phase/100;PHASE=u;body_at(.40*s5((u-.15)/.85))
 sockets['r'][2]=originalSockets['r'][2]-.06*s5(u/.4)
 chest=rig.pose.bones['spine_03'].matrix;delta=chest.to_quaternion()@sourceChest.to_quaternion().inverted()
 axis=Quaternion(pitchAxis,math.radians(140*u))@axis0
 target0=Vector((.06,-.46,1.72));offset=Vector((.05*u,-.04*u,-.49*u))
 goal=bindings.forward_height(rig.matrix_world@chest.translation)+delta@(target0-anchor0+offset)
 x,W,c=solve18(np.array(goal),np.array(axis),seed)
 obs={}
 try:obs=observe(W);guard.structural();equipped_observation(obs);status='PASS'
 except MotionRejected as e:status=str(e)
 row=dict(phase=phase,status=status,axis_error_deg=math.degrees(W.col[2].to_3d().normalized().angle(axis)),values=x.tolist(),weapon_world=[list(r) for r in W],observation=obs,cost=c)
 records.append(row);seed=x.copy()
 (OUT/'probe.json').write_text(json.dumps(dict(reference='R11 fixed carry grasp/R13 native guard',grasp_reference={s:q.tolist() for s,q in references.items()},records=records),indent=2))
 print('## reach-led',phase,status,'axis',round(row['axis_error_deg'],2),flush=True)
