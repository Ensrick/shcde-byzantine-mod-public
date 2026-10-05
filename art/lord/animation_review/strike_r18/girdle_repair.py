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
# Project the actual attained downstroke rather than demand a lower impossible
# shaft angle. Final head travel and multiview motion remain the action test.
ref=json.loads(Path('D:/CodexArtBackups/lord-attack-r18/shoulder_girdle/probe.json').read_text())
method=Path(__file__).with_name('author.py').read_text().split('def solve18(')[1].split('\nentry=')[0];method='def solve18('+method
method=method.replace('15000*max(0,abs(roll)','120000*max(0,abs(roll)').replace('3500*s5((PHASE-.25)/.75)','800*s5((PHASE-.25)/.75)')
exec(compile(method,str(Path(__file__)),'exec'));armSolve=solve18
for row in ref:
 u=row['phase']/100;PHASE=u;body_at(s5((u-.15)/.85));sockets['r'][2]=originalSockets['r'][2]-.04*s5(u/.4)
 W0=Matrix(row['weapon_world']);axis=W0.col[2].to_3d().normalized();goal=W0@Vector(sockets['r'])
 x,W,c=solve_girdle(np.array(goal),np.array(axis),np.array(row['values']));obs={}
 try:obs=observe(W);guard.structural();equipped_observation(obs);status='PASS'
 except MotionRejected as e:status=str(e)
 r=dict(phase=row['phase'],status=status,axis_error_deg=math.degrees(W.col[2].to_3d().normalized().angle(axis)),values=x.tolist(),weapon_world=[list(v) for v in W],girdle_matrices={s:C.tolist() for s,C in girdleMatrices.items()},observation=obs,cost=c)
 records.append(r);(OUT/'probe.json').write_text(json.dumps(records,indent=2));print('## attained downstroke repair',r['phase'],status,'roll',round(obs['l']['grip_roll_delta_deg'],2) if obs else None,flush=True)
