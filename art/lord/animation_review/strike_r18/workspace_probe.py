"""Test physically reachable impact directions, not unsupported joint targets."""
from pathlib import Path
p=Path(__file__).with_name('author.py')
exec(compile(p.read_text().split('rows=[]\nfor phase')[0],str(p),'exec'))
body_at(1);sockets['r'][2]=originalSockets['r'][2]-.11
left=(rig.pose.bones['upperarm_l'].head-rig.pose.bones['upperarm_r'].head).normalized()
up=(rig.pose.bones['Head'].head-rig.pose.bones['pelvis'].head).normalized();forward=left.cross(up).normalized()
center=bindings.forward_height(rig.matrix_world@((rig.pose.bones['upperarm_l'].head+rig.pose.bones['upperarm_r'].head)/2))
goal=np.array(center+forward*.30-up*.18)
seed=v.copy();results=[]
for yaw in (-70,-35,0,35,70):
 for incline in (15,-20,-45):
  horizontal=Quaternion(up,math.radians(yaw))@forward
  axis=horizontal*math.cos(math.radians(incline))+up*math.sin(math.radians(incline))
  x,W,c=solve18(goal,np.array(axis),seed)
  try:obs=observe(W);guard.structural();equipped_observation(obs);status='PASS'
  except MotionRejected as e:status=str(e);obs=locals().get('obs',{})
  err=math.degrees(W.col[2].to_3d().normalized().angle(axis))
  row=dict(yaw=yaw,incline=incline,status=status,axis_error_deg=err,values=x.tolist(),weapon_world=[list(r) for r in W],observation=obs,cost=c,goal=goal.tolist())
  results.append(row);(OUT/'workspace.json').write_text(json.dumps(results,indent=2))
  print('## workspace',yaw,incline,status,'axis error',round(err,2),flush=True)
  if status=='PASS' and err<15:seed=x.copy()
