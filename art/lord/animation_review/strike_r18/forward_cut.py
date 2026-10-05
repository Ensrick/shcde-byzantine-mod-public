"""Fit an actual forward cutting endpoint, not merely head-height travel."""
from pathlib import Path
setup=Path(__file__).with_name('shoulder_girdle.py')
exec(compile(setup.read_text().split('\nrecords=[];seed=')[0],str(setup),'exec'))
method=Path(__file__).with_name('author.py').read_text().split('def solve18(')[1].split('\nentry=')[0];method='def solve18('+method
method=method.replace('5000*(Q[:,2]-axis)','45000*(Q[:,2]-axis)').replace('4000*(hands[\'r\'][0]-goal)','3000*(hands[\'r\'][0]-goal)').replace('15000*max(0,abs(roll)','120000*max(0,abs(roll)').replace('3500*s5((PHASE-.25)/.75)','400*s5((PHASE-.25)/.75)')
exec(compile(method,str(Path(__file__)),'exec'));armSolve=solve18
def bounded_fit(fun,seed,low,high,iterations=140):
 def jac(x):return np.column_stack([(fun(x+np.eye(len(x))[i]*.0002)-fun(x-np.eye(len(x))[i]*.0002))/.0004 for i in range(len(x))])
 r=least_squares(fun,np.clip(seed,low+1e-8,high-1e-8),bounds=(low,high),jac=jac,method='trf',x_scale='jac',max_nfev=80,ftol=1e-7,xtol=1e-8,gtol=1e-7)
 return r.x,float(r.fun@r.fun)
coarse=json.loads(Path('D:/CodexArtBackups/lord-attack-r18/girdle_repair/probe.json').read_text());records=[];PHASE=1.;sockets['r'][2]=originalSockets['r'][2]-.04
for body in (.35,.65,.0,1.):
 for incline in (35,20):
  body_at(body);axis=np.array((0,-math.cos(math.radians(incline)),math.sin(math.radians(incline))))
  goal=np.array((.0,-.55,1.35));seed=np.array(coarse[-1]['values'])
  x,W,c=solve_girdle(goal,axis,seed);obs={}
  try:obs=observe(W);guard.structural();equipped_observation(obs);status='PASS'
  except MotionRejected as e:status=str(e)
  error=math.degrees(W.col[2].to_3d().normalized().angle(Vector(axis)))
  row=dict(body_phase=body,incline=incline,axis_error_deg=error,status=status,values=x.tolist(),weapon_world=[list(r) for r in W],observation=obs,cost=c)
  records.append(row);(OUT/'probe.json').write_text(json.dumps(records,indent=2));print('## forward cut',body,incline,status,'axis error',round(error,2),flush=True)
  if status=='PASS' and error<12:break
 if records[-1]['status']=='PASS' and records[-1]['axis_error_deg']<12:break
assert sha(sourcePath)==SOURCE
