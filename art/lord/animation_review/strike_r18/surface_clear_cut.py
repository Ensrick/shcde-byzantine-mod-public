"""Surface-guided forward cut; original actual equipped rejection unchanged."""
from pathlib import Path
setup=Path(__file__).with_name('forward_cut_guarded.py')
exec(compile(setup.read_text().split('\ncoarse=')[0],str(setup),'exec'))
indexLookup={int(old):i for i,old in enumerate(guideIds)}
triangleGuide=np.array([[indexLookup[int(j)] for j in tri] for s in 'lr' for tri in regions[s]['upper_arm']])
def surface_guide(hands):
 points=skin_guide(hands);tri=points[triangleGuide]
 return np.vstack((points,tri.mean(axis=1),(tri[:,0]+tri[:,1])/2,(tri[:,1]+tri[:,2])/2,(tri[:,0]+tri[:,2])/2))
method=method.replace('cloth=skin_guide(hands)','cloth=surface_guide(hands)').replace('80000*np.maximum(0,.015-distance)','450000*np.maximum(0,.025-distance)')
exec(compile(method,str(Path(__file__)),'exec'));armSolve=solve18
coarse=json.loads(Path('D:/CodexArtBackups/lord-attack-r18/girdle_repair/probe.json').read_text());previous=json.loads(Path('D:/CodexArtBackups/lord-attack-r18/forward_cut_guarded/probe.json').read_text());records=[];PHASE=1.;sockets['r'][2]=originalSockets['r'][2]-.04
for body in (.35,.65,1.,0.):
 cases=[r for r in previous if r['body_phase']==body and r['seed']=='peak']
 seed=np.array(cases[0]['values'] if cases else coarse[1]['values'])
 for incline in (35,45):
  body_at(body);axis=np.array((0,-math.cos(math.radians(incline)),math.sin(math.radians(incline))))
  goal=np.array((0,-.60,1.35));x,W,c=solve_girdle(goal,axis,seed);obs={}
  try:obs=observe(W);guard.structural();equipped_observation(obs);status='PASS'
  except MotionRejected as e:status=str(e)
  error=math.degrees(W.col[2].to_3d().normalized().angle(Vector(axis)))
  row=dict(body_phase=body,incline=incline,axis_error_deg=error,status=status,values=x.tolist(),weapon_world=[list(r) for r in W],observation=obs,cost=c)
  records.append(row);(OUT/'probe.json').write_text(json.dumps(records,indent=2));print('## surface clear cut',body,incline,status,'axis error',round(error,2),flush=True)
  if status=='PASS' and error<15:break
  seed=x.copy()
 if records[-1]['status']=='PASS' and records[-1]['axis_error_deg']<15:break
assert sha(sourcePath)==SOURCE
