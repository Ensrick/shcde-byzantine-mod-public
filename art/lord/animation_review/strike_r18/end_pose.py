"""Find a feasible whole-pose endpoint before pursuing a full path."""
from pathlib import Path
p=Path(__file__).with_name('author.py')
exec(compile(p.read_text().split('rows=[]\nfor phase')[0],str(p),'exec'))
body_at(1);sockets['r'][2]=originalSockets['r'][2]-.11
chest=rig.pose.bones['spine_03'].matrix
delta=chest.to_quaternion()@sourceChest.to_quaternion().inverted()
axis=delta@(Quaternion(pitchAxis,math.radians(140))@axis0)
center=bindings.forward_height(rig.matrix_world@chest.translation)
goal=np.array(center+chest.to_quaternion()@relative0+delta@Vector((.1,-.12,-.4)))
rng=np.random.default_rng(1804);rows=[]
for i in range(16):
 seed=v.copy() if i==0 else np.clip(v+rng.normal(0,math.radians(40),len(v)),lo,hi)
 x,W,c=solve18(goal,np.array(axis),seed)
 try:obs=observe(W);guard.structural();equipped_observation(obs);status='PASS'
 except MotionRejected as e:status=str(e);obs=locals().get('obs',{})
 err=math.degrees(W.col[2].to_3d().normalized().angle(axis))
 row=dict(attempt=i,status=status,axis_error_deg=err,values=x.tolist(),weapon_world=[list(r) for r in W],observation=obs,cost=c)
 rows.append(row);(OUT/'end_probe.json').write_text(json.dumps(rows,indent=2))
 print('## R18 endpoint',i,status,'axis error',round(err,2),flush=True)
 if status=='PASS' and err<15:break
