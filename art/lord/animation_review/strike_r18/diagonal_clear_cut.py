"""Adapt the cutting plane to an attainable diagonal, retaining all safeguards."""
from pathlib import Path
setup=Path(__file__).with_name('surface_clear_cut.py')
exec(compile(setup.read_text().split('\ncoarse=')[0],str(setup),'exec'))
method=method.replace('30000*(Q[:,2]-axis)','50000*(Q[:,2]-axis)').replace('10000*(hands[\'r\'][0]-goal)','2500*(hands[\'r\'][0]-goal)')
exec(compile(method,str(Path(__file__)),'exec'));armSolve=solve18
ref=json.loads(Path('D:/CodexArtBackups/lord-attack-r18/surface_clear_cut/probe.json').read_text())[-1];records=[];PHASE=1.;sockets['r'][2]=originalSockets['r'][2]-.04
for yaw in (-35,-60,35):
 seed=np.array(ref['values']);body_at(.35)
 for incline in (40,25,10):
  axis=np.array((math.sin(math.radians(yaw))*math.cos(math.radians(incline)),-math.cos(math.radians(yaw))*math.cos(math.radians(incline)),math.sin(math.radians(incline))))
  goal=np.array((-.12,-.60,1.25));x,W,c=solve_girdle(goal,axis,seed);obs={}
  try:obs=observe(W);guard.structural();equipped_observation(obs);status='PASS'
  except MotionRejected as e:status=str(e)
  angle=math.degrees(math.asin(W[2][2]));error=math.degrees(W.col[2].to_3d().normalized().angle(Vector(axis)))
  row=dict(body_phase=.35,protraction=28,yaw=yaw,incline=incline,attained_incline=angle,axis_error_deg=error,status=status,values=x.tolist(),weapon_world=[list(r) for r in W],clavicle_basis={s:[list(r) for r in rig.pose.bones['clavicle_'+s].matrix_basis] for s in 'lr'},observation=obs,cost=c)
  records.append(row);(OUT/'probe.json').write_text(json.dumps(records,indent=2));print('## diagonal clear cut',yaw,incline,status,'incline',round(angle,2),'error',round(error,2),flush=True)
  seed=x.copy()
  if status=='PASS' and angle<40:break
 if records[-1]['status']=='PASS' and records[-1]['attained_incline']<40:break
assert sha(sourcePath)==SOURCE
