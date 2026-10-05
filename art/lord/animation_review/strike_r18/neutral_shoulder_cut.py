"""Return the reaching shoulder girdle toward source neutral during the cut."""
from pathlib import Path
setup=Path(__file__).with_name('surface_clear_cut.py')
exec(compile(setup.read_text().split('\ncoarse=')[0],str(setup),'exec'))
method=method.replace('30000*(Q[:,2]-axis)','65000*(Q[:,2]-axis)').replace('10000*(hands[\'r\'][0]-goal)','5000*(hands[\'r\'][0]-goal)')
exec(compile(method,str(Path(__file__)),'exec'));armSolve=solve18
coarse=json.loads(Path('D:/CodexArtBackups/lord-attack-r18/surface_clear_cut/probe.json').read_text());records=[];PHASE=1.;sockets['r'][2]=originalSockets['r'][2]-.04
for protraction in (0,12,28):
 for body in (.35,.65,1.):
  body_at(body);protract(protraction);incline=20;axis=np.array((0,-math.cos(math.radians(incline)),math.sin(math.radians(incline))))
  goal=np.array((0,-.65,1.3));seed=np.array(coarse[0]['values']);x,W,c=solve_girdle(goal,axis,seed);obs={}
  try:obs=observe(W);guard.structural();equipped_observation(obs);status='PASS'
  except MotionRejected as e:status=str(e)
  error=math.degrees(W.col[2].to_3d().normalized().angle(Vector(axis)));angle=math.degrees(math.asin(W[2][2]))
  row=dict(body_phase=body,protraction=protraction,incline=incline,attained_incline=angle,axis_error_deg=error,status=status,values=x.tolist(),weapon_world=[list(r) for r in W],observation=obs,cost=c)
  records.append(row);(OUT/'probe.json').write_text(json.dumps(records,indent=2));print('## neutral shoulder cut',protraction,body,status,'axis error',round(error,2),'incline',round(angle,2),flush=True)
  if status=='PASS' and angle<45:break
 if records[-1]['status']=='PASS' and records[-1]['attained_incline']<45:break
assert sha(sourcePath)==SOURCE
