"""R18: active-bound coupled native fitting; untouched R13 guard authority.

Production output lives on D because C is full. No source or game asset writes.
"""
from pathlib import Path
P=Path(__file__).parent
OLD=P.parent/'strike_r17'
text=(OLD/'author.py').read_text().split('for n in skinFields:staticSkin[n]=np.array(rig.pose.bones[n].matrix)\npredicted=')[0]
saved_file=__file__;__file__=str(OLD/'author.py')
exec(compile(text,str(OLD/'author.py'),'exec'))
__file__=saved_file
MODE=sys.argv[-1];OUT=Path('D:/CodexArtBackups/lord-attack-r18')/MODE;OUT.mkdir(parents=True,exist_ok=True)

def bounded_fit(fun,seed,low,high,iterations=140):
 v=np.clip(seed,low,high);r=fun(v);cost=float(r@r);lam=.001
 for it in range(iterations):
  J=np.column_stack([(fun(v+np.eye(len(v))[i]*.001)-fun(v-np.eye(len(v))[i]*.001))/.002 for i in range(len(v))])
  gradient=J.T@r
  free=~(((v<=low+1e-7)&(gradient>0))|((v>=high-1e-7)&(gradient<0)))
  if not np.any(free):break
  step=np.zeros(len(v));A=J[:,free];H=A.T@A
  step[free]=np.linalg.solve(H+np.diag(np.maximum(np.diag(H),1))*lam,-A.T@r)
  step*=min(1,math.radians(10)/max(np.max(np.abs(step)),1e-12))
  accepted=False
  for alpha in (1,.5,.25,.125,.0625,.03125,.015625,.0078125):
   trial=np.clip(v+alpha*step,low,high);rr=fun(trial);c=float(rr@rr)
   if c<cost:
    change=np.linalg.norm(trial-v);v,r,cost=trial,rr,c;accepted=True;lam=max(1e-8,lam*.5);break
  if not accepted:
   lam*=10
   if lam>1e5:break
  elif change<1e-8:break
 return v,cost

nativeCurrent=current
def current(v):
 hands,Q,pos=nativeCurrent(v[:14])
 if len(v)>14:
  Q=Q@coupled.rotation([v[15] if len(v)>15 else 0,v[16] if len(v)>16 else 0,v[14]])
  pos=hands['r'][0]-Q@sockets['r']
 return hands,Q,pos
lo=np.r_[lo,np.radians([-25,-8,-8])];hi=np.r_[hi,np.radians([25,8,8])]
PHASE=1.
wv,_=gk.world_mesh(weapon);weaponLocal=np.array([list(sourceW.inverted()@Vector(p)) for p in wv])
weaponGuide=weaponLocal[np.linspace(0,len(weaponLocal)-1,min(350,len(weaponLocal)),dtype=int)]
def solve18(goal,axis,previous,step=None):
 for m in models.values():m.refresh()
 for n in skinFields:staticSkin[n]=np.array(rig.pose.bones[n].matrix)
 _,normals,offsets=hull(gk.world_mesh(torso)[0])
 out=np.array((rig.pose.bones['upperarm_l'].head-rig.pose.bones['upperarm_r'].head).normalized())
 up=np.array((rig.pose.bones['Head'].head-rig.pose.bones['pelvis'].head).normalized());forward=np.cross(out,up)
 def residual(v):
  hands,Q,pos=current(v);closure=hands['l'][0]-(pos+Q@sockets['l'])
  channels=[];limits=[]
  for s in 'lr':
   H=hands[s][2];p=np.array(cal[s]['palm_hand_local_m']);a=np.array(cal[s]['palm_axes']['width_hand_local']);point=H[:3,:3]@p+H[:3,3]
   width=mapped(point+H[:3,:3]@a*.005)-mapped(point-H[:3,:3]@a*.005);width/=np.linalg.norm(width)
   # A pole channel is undirected, exactly as the actual equipped guard.
   # Grasp-roll protection separately prevents reversing the hand.
   angle=math.acos(np.clip(abs(float(width@Q[:,2])),-1,1))
   channels.append(80000*max(0,angle-math.radians(channelLimits[s]-1)))
   M=hands[s][3];d=M['Elbow'][:3,3]-M['Shoulder'][:3,3]
   limits.append(200*max(0,-float(d@(out if s=='l' else -out))))
   elbowGuide=(out if s=='l' else -out)*.02+forward*.17-up*.13
   limits.extend(3500*s5((PHASE-.25)/.75)*(d-elbowGuide))
   # Guide the fitted glove and lower arm clear too; actual surfaces remain
   # authoritative. An upper-sleeve-only proxy misses a fist against armor.
   handDistance=float(np.max(normals@hands[s][0]-offsets))
   limits.append(80000*max(0,.075-handDistance))
   E=M['Elbow'][:3,3];W=M['HandDriver'][:3,3]
   for fraction in (.25,.5,.75):
    point=mapped(RW[:3,:3]@(E+(W-E)*fraction)+RW[:3,3])
    distanceF=float(np.max(normals@point-offsets))
    limits.append(40000*max(0,.045-distanceF))
  cloth=skin_guide(hands)
  distance=np.max(np.einsum('ij,kj->ik',cloth,normals,optimize=False)-offsets,axis=1)
  macePoints=weaponGuide@Q.T+pos
  maceDistance=np.max(np.einsum('ij,kj->ik',macePoints,normals,optimize=False)-offsets,axis=1)
  targetLeft=Q@sourceR.T@sourceHands['l'][1]
  relative=Matrix((targetLeft.T@hands['l'][1]).tolist()).to_quaternion()
  component=float(np.array(relative)[1:]@(targetLeft.T@Q[:,2]))
  roll=2*math.atan2(component,relative.w);roll=(roll+math.pi)%(2*math.pi)-math.pi
  return np.r_[640000*closure,4000*(hands['r'][0]-goal),5000*(Q[:,2]-axis),15000*max(0,abs(roll)-math.radians(25)),channels,80000*np.maximum(0,.015-distance),80000*np.maximum(0,.012-maceDistance),limits,50*v[14],100*v[15:],.5*(v-previous)]
 low,high=lo.copy(),hi.copy()
 if step is not None:low=np.maximum(low,previous-math.radians(step));high=np.minimum(high,previous+math.radians(step))
 v,c=bounded_fit(residual,previous,low,high)
 for i,s in enumerate('lr'):models[s].apply(v[7*i:7*i+7])
 bpy.context.view_layer.update();hands,Q,pos=current(v);W=Matrix(Q.tolist()).to_4x4();W.translation=Vector(pos)
 return v,W,c

entry=json.loads((OLD/'rejected_plane_timing_47.json').read_text())['entry']
v=np.r_[np.array(entry['values']),0.,0.,0.];protract(entry['degrees'])
for i,s in enumerate('lr'):models[s].apply(v[7*i:7*i+7])
bpy.context.view_layer.update()
entryW=Matrix(entry['weapon_world']);entryRight=current(v)[0]['r'][0].copy()
axis0=entryW.col[2].to_3d().normalized();pitchAxis=axis0.cross(Vector((0,0,1))).normalized()
prior=json.loads((OLD/'body_prior.json').read_text())
def s5(t):
 t=float(np.clip(t,0,1));return t*t*t*(10+t*(-15+6*t))
def body_at(t):
 f=8+36*t;i=min(int(f),43);u=f-i
 for n in prior['names']:
  A=Matrix(prior['rows'][i]['body'][n]);B=Matrix(prior['rows'][i+1]['body'][n])
  rig.pose.bones[n].matrix_basis=Matrix.LocRotScale(A.translation.lerp(B.translation,u),A.to_quaternion().slerp(B.to_quaternion(),u),A.to_scale().lerp(B.to_scale(),u))
 bpy.context.view_layer.update();protract(entry['degrees'])
anchor0=bindings.forward_height(rig.matrix_world@sourceChest.translation)
relative0=sourceChest.to_quaternion().inverted()@Vector(entryRight-np.array(anchor0))
originalSockets={s:v.copy() for s,v in sockets.items()}
rows=[]
for phase in range(0,101,5):
 angle=math.radians(190*phase/100);axis=Quaternion(pitchAxis,angle)@axis0
 # Human chop: pass overhead, then lower the hands ahead of the chest.
 u=phase/100
 PHASE=u
 if MODE!='probe':body_at(s5((u-.20)/.80))
 if MODE in ('slideprobe','rollprobe','bodyfollow','fronttargets','compliant','gripchannel'):sockets['r'][2]=originalSockets['r'][2]-.11*s5(u/.4)
 chest=rig.pose.bones['spine_03'].matrix
 if MODE in ('bodyfollow','fronttargets','compliant','gripchannel'):
  bodyDelta=chest.to_quaternion()@sourceChest.to_quaternion().inverted()
  axis=bodyDelta@(Quaternion(pitchAxis,math.radians(140*u))@axis0)
 center=bindings.forward_height(rig.matrix_world@chest.translation)
 goal=np.array(center+chest.to_quaternion()@relative0)+np.array([.025*u,-.12*u,-.40*u])
 if MODE in ('fronttargets','compliant','gripchannel'):goal=np.array(center+chest.to_quaternion()@relative0)+np.array([.10*u,.08*math.sin(math.pi*u)-.12*u,-.40*u])
 if MODE=='bodylocal':
  sockets['r'][2]=originalSockets['r'][2]-.11*s5(u/.4)
  bodyDelta=chest.to_quaternion()@sourceChest.to_quaternion().inverted()
  axis=bodyDelta@(Quaternion(pitchAxis,math.radians(140*u))@axis0)
  goal=np.array(center+chest.to_quaternion()@relative0+bodyDelta@Vector((.10*u,.08*math.sin(math.pi*u)-.12*u,-.40*u)))
 v,W,cost=solve18(goal,np.array(axis),v)
 try:
  obs=observe(W);guard.structural();equipped_observation(obs);status='PASS'
 except MotionRejected as e:status=str(e);obs=locals().get('obs',{})
 row=dict(phase=phase,values=v.tolist(),weapon_world=[list(x) for x in W],cost=cost,status=status,axis_error_deg=math.degrees(W.col[2].to_3d().normalized().angle(axis)),observation=obs)
 rows.append(row)
 print('## R18 phase',phase,status,'axis error',round(row['axis_error_deg'],2),'left palm mm',round(obs['l']['palm_error_mm'],2),'roll',round(obs['l']['grip_roll_delta_deg'],1),flush=True)
 (OUT/'probe.json').write_text(json.dumps(rows,indent=2))
 if 'single' in sys.argv:break
assert sha(sourcePath)==SOURCE
