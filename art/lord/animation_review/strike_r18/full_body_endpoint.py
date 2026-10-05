"""Validate the forward cut with torso follow-through and full backward step."""
from pathlib import Path
p=Path(__file__).with_name('fixed_girdle.py');exec(compile(p.read_text(),str(p),'exec'))
records=[];PHASE=1.;sockets['r'][2]=originalSockets['r'][2]-.04
for body in (1.,.8,.65):
 body_at(body);shoulder_pose(1.);desired=target_for_landmark(ending);seed=np.array(ending['values'][:17])
 x,W,c=armSolve(np.array(desired@Vector(sockets['r'])),np.array(desired.col[2].to_3d()),seed);obs={}
 try:obs=observe(W);guard.structural();equipped_observation(obs);status='PASS'
 except MotionRejected as e:status=str(e)
 row=dict(body_phase=body,phase=100,status=status,values=x.tolist(),weapon_world=[list(r) for r in W],clavicle_basis={s:[list(r) for r in rig.pose.bones['clavicle_'+s].matrix_basis] for s in 'lr'},chest_matrix=[list(r) for r in rig.pose.bones['spine_03'].matrix],observation=obs,cost=c)
 records.append(row);(OUT/'probe.json').write_text(json.dumps(records,indent=2));print('## full body endpoint',body,status,'incline',round(math.degrees(math.asin(W[2][2])),2),flush=True)
 if status=='PASS':break
assert sha(sourcePath)==SOURCE
