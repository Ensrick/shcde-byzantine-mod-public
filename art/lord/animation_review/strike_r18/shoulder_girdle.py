"""Coupled bounded shoulder-girdle + original native two-arm fitting.

Artist trial bounds, not medical certification. No rest/fist/limit changes.
Final observations remain actual evaluated equipped geometry and R16 guard.
"""
from pathlib import Path
setup=Path(__file__).with_name('reflective.py')
exec(compile(setup.read_text().split('\ngripShift=')[0],str(setup),'exec'))
armCurrent=current;armSolve=solve18
lo=np.r_[lo,np.radians([-8,0,-25,-8,0,-25])];hi=np.r_[hi,np.radians([7,10,25,7,10,25])]
baseParents={};girdleMatrices={}

def rotation_axis(axis,angle):
 a=np.array(axis,dtype=float);a/=np.linalg.norm(a);x,y,z=a;K=np.array([[0,-z,y],[z,0,-x],[-y,x,0]]);return np.eye(3)+math.sin(angle)*K+(1-math.cos(angle))*(K@K)

def current(v):
 for i,s in enumerate('lr'):
  C=baseParents[s].copy();sgn=1 if s=='l' else -1;retract,elevate,posterior=v[17+3*i:20+3*i]
  q=rotation_axis(girdleUp,-sgn*retract)@rotation_axis(girdleForward,sgn*elevate)@rotation_axis(C[:3,1],posterior)
  C[:3,:3]=q@C[:3,:3];models[s].parent=C;girdleMatrices[s]=C
  name=models[s].nodes['Shoulder']['parent']
  if name in staticSkin:staticSkin[name]=C
 return armCurrent(v[:17])

def solve_girdle(goal,axis,previous):
 global baseParents,girdleUp,girdleForward
 for s,m in models.items():
  m.refresh();baseParents[s]=m.parent.copy();assert m.nodes['Shoulder']['parent']=='clavicle_'+s
 out=(rig.pose.bones['upperarm_l'].head-rig.pose.bones['upperarm_r'].head).normalized();girdleUp=np.array((rig.pose.bones['Head'].head-rig.pose.bones['pelvis'].head).normalized());girdleForward=np.cross(np.array(out),girdleUp)
 x,W,c=armSolve(goal,axis,previous)
 current(x)
 for s in 'lr':rig.pose.bones['clavicle_'+s].matrix=Matrix(girdleMatrices[s].tolist())
 for i,s in enumerate('lr'):models[s].apply(x[7*i:7*i+7])
 bpy.context.view_layer.update()
 for s in 'lr':
  expected=models[s].fk(x[7*('lr'.index(s)):7*('lr'.index(s))+7])['HandDriver'];actual=np.array(rig.pose.bones['hand_'+s].matrix)
  assert np.max(np.abs(expected-actual))<2e-5,('Girdle FK mismatch',s,float(np.max(np.abs(expected-actual))))
 predicted=skin_guide(current(x)[0]);actual=gk.world_mesh(skin)[0][guideIds]
 assert np.max(np.linalg.norm(predicted-actual,axis=1))<.0001,'Girdle skin prediction mismatch'
 return x,W,c

gripShift=originalSockets['l'][2]-(weaponLocal[:,2].min()+.045)
originalSockets['l'][2]-=gripShift;originalSockets['r'][2]-=gripShift;sockets['l']=originalSockets['l'].copy()
records=[];seed=np.r_[v,np.zeros(6)]
for phase in (0,50,100):
 u=phase/100;PHASE=u;body_at(s5((u-.15)/.85));sockets['r'][2]=originalSockets['r'][2]-.04*s5(u/.4)
 chest=rig.pose.bones['spine_03'].matrix;delta=chest.to_quaternion()@sourceChest.to_quaternion().inverted()
 axis=delta@(Quaternion(pitchAxis,math.radians(105*u))@axis0)
 offset=Vector((.03*u,-.11-.05*u,-.1-.30*u));goal=bindings.forward_height(rig.matrix_world@chest.translation)+delta@(Vector(entryRight)-anchor0+offset)
 x,W,c=solve_girdle(np.array(goal),np.array(axis),seed);obs={}
 try:obs=observe(W);guard.structural();equipped_observation(obs);status='PASS'
 except MotionRejected as e:status=str(e)
 row=dict(phase=phase,status=status,axis_error_deg=math.degrees(W.col[2].to_3d().normalized().angle(axis)),values=x.tolist(),weapon_world=[list(r) for r in W],girdle_matrices={s:C.tolist() for s,C in girdleMatrices.items()},observation=obs,cost=c)
 records.append(row);seed=x.copy();(OUT/'probe.json').write_text(json.dumps(records,indent=2))
 print('## shoulder-girdle',phase,status,'axis',round(row['axis_error_deg'],2),'girdle',np.degrees(x[17:]).round(1).tolist(),flush=True)

