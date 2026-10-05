"""Original fixed grasp, reflective bounded full-chain solver; diagnostic path."""
from pathlib import Path
p=Path(__file__).with_name('overhead_shortened.py')
exec(compile(p.read_text().split('gripShift=')[0],str(p),'exec'))
sys.path.insert(0,'D:/CodexArtDeps/scipy-1.15.3')
from scipy.optimize import least_squares

def mapped(p):
 a=np.array(p,dtype=float).copy();a[2]+=bindings.DELTA*np.clip((a[2]-bindings.FLOOR)/(bindings.NECK-bindings.FLOOR),0,1);return a

def bounded_fit(fun,seed,low,high,iterations=140):
 def jac(x):
  return np.column_stack([(fun(x+np.eye(len(x))[i]*.0002)-fun(x-np.eye(len(x))[i]*.0002))/.0004 for i in range(len(x))])
 r=least_squares(fun,np.clip(seed,low+1e-8,high-1e-8),bounds=(low,high),jac=jac,method='trf',x_scale='jac',max_nfev=250,ftol=1e-8,xtol=1e-9,gtol=1e-8)
 return r.x,float(r.fun@r.fun)

gripShift=originalSockets['l'][2]-(weaponLocal[:,2].min()+.045)
originalSockets['l'][2]-=gripShift;originalSockets['r'][2]-=gripShift;sockets['l']=originalSockets['l'].copy()
records=[];seed=v.copy()
for phase in (0,20,40,60,80,100):
 u=phase/100;PHASE=u;body_at(s5((u-.15)/.85));sockets['r'][2]=originalSockets['r'][2]-.04*s5(u/.4)
 chest=rig.pose.bones['spine_03'].matrix;delta=chest.to_quaternion()@sourceChest.to_quaternion().inverted()
 axis=delta@(Quaternion(pitchAxis,math.radians(105*u))@axis0)
 offset=Vector((.03*u,-.11-.05*u,-.1-.30*u));goal=bindings.forward_height(rig.matrix_world@chest.translation)+delta@(Vector(entryRight)-anchor0+offset)
 x,W,c=solve18(np.array(goal),np.array(axis),seed);obs={}
 try:obs=observe(W);guard.structural();equipped_observation(obs);status='PASS'
 except MotionRejected as e:status=str(e)
 row=dict(phase=phase,status=status,axis_error_deg=math.degrees(W.col[2].to_3d().normalized().angle(axis)),values=x.tolist(),weapon_world=[list(r) for r in W],observation=obs,cost=c)
 records.append(row);seed=x.copy();(OUT/'probe.json').write_text(json.dumps(records,indent=2))
 print('## reflective',phase,status,'axis',round(row['axis_error_deg'],2),flush=True)
