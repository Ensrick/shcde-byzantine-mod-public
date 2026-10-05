"""Separate shortened-cut path using approved overhead grasp, not R11."""
from pathlib import Path
p=Path(__file__).with_name('author.py')
exec(compile(p.read_text().split('rows=[]\nfor phase')[0],str(p),'exec'))
method=Path(__file__).with_name('author.py').read_text().split('def solve18(')[1].split('\nentry=')[0];method='def solve18('+method
method=method.replace('4000*(hands[\'r\'][0]-goal)','1500*(hands[\'r\'][0]-goal)').replace('5000*(Q[:,2]-axis)','12000*(Q[:,2]-axis)').replace('3500*s5((PHASE-.25)/.75)','1000*s5((PHASE-.25)/.75)').replace('max(0,.045-distanceF)','max(0,.075-distanceF)')
method=method.replace('*.02+forward*.17-up*.13','*.14+forward*.19-up*.08').replace('1000*s5((PHASE-.25)/.75)','5000').replace('80000*np.maximum(0,.015-distance)','140000*np.maximum(0,.020-distance)')
exec(compile(method,str(p),'exec'))
# Sample triangle interiors as well as garment vertices for convex clearance.
indexLookup={int(old):i for i,old in enumerate(guideIds)}
triangleGuide=np.array([[indexLookup[int(j)] for j in tri] for s in 'lr' for tri in regions[s]['upper_arm']])
vertex_skin_guide=skin_guide
def skin_guide(hands):
 points=vertex_skin_guide(hands);tri=points[triangleGuide]
 return np.vstack((points,tri.mean(axis=1),(tri[:,0]+tri[:,1])/2,(tri[:,1]+tri[:,2])/2,(tri[:,0]+tri[:,2])/2))
gripShift=originalSockets['l'][2]-(weaponLocal[:,2].min()+.045)
originalSockets['l'][2]-=gripShift;originalSockets['r'][2]-=gripShift;sockets['l']=originalSockets['l'].copy()
records=[];seed=v.copy()
for phase in (0,20,40,60,80,100):
 u=phase/100;PHASE=u;body_at(.35*s5((u-.15)/.85));sockets['r'][2]=originalSockets['r'][2]-.04*s5(u/.4)
 chest=rig.pose.bones['spine_03'].matrix;delta=chest.to_quaternion()@sourceChest.to_quaternion().inverted()
 axis=delta@(Quaternion(pitchAxis,math.radians(120*u))@axis0)
 offset=Vector((.03*u,-.11-.14*u,-.1-.5*u))
 goal=bindings.forward_height(rig.matrix_world@chest.translation)+delta@(Vector(entryRight)-anchor0+offset)
 x,W,c=solve18(np.array(goal),np.array(axis),seed);obs={}
 try:obs=observe(W);guard.structural();equipped_observation(obs);status='PASS'
 except MotionRejected as e:status=str(e)
 row=dict(phase=phase,status=status,axis_error_deg=math.degrees(W.col[2].to_3d().normalized().angle(axis)),values=x.tolist(),weapon_world=[list(r) for r in W],observation=obs,cost=c)
 records.append(row);seed=x.copy();(OUT/'probe.json').write_text(json.dumps(records,indent=2))
 print('## overhead shortened',phase,status,'axis',round(row['axis_error_deg'],2),flush=True)


