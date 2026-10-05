"""Fit natural arm chains and mutual grip; let the hands determine the rigid mace."""
from pathlib import Path
F=Path(__file__).resolve();ROOT=F.parent
exec(compile((ROOT/'fit_coupled.py').read_text().split('previous=None;failures=[]')[0],str(ROOT/'fit_coupled.py'),'exec'))
data=json.loads((ROOT/'targets_shoulder.json').read_text())
carry=json.loads((ROOT.parent/'carry_r9/translation/fit.json').read_text())
sourceW=np.array(data['frames'][0]['weapon_world_matrix'])
socket={s:(np.linalg.inv(sourceW)@np.r_[data['frames'][0]['arms'][s]['desired_palm_world'],1])[:3] for s in 'lr'}
sourceaxis=sourceW[:3,:3]@(socket['r']-socket['l']);sourceaxis/=np.linalg.norm(sourceaxis)
length=np.linalg.norm(socket['r']-socket['l']);sign={s:np.sign(np.array(data['frames'][0]['arms'][s]['desired_channel_world'])@sourceaxis) for s in 'lr'}

src=json.loads((ROOT.parents[2]/'reference_workflow/renderer/output/kaykit_twohand_chop/joints.json').read_text())['samples']
def body_clearance(m,row):
 proxy=row['torso_proxy'];axes=np.array(proxy['axes']);center=np.array(proxy['center']);radii=np.array(proxy['radii']);values=[]
 # Attached upper-arm skin needs its own measured shoulder/outfit treatment.
 # Do not force it outside the torso's entire bounding box.
 for A,B,r,ts in [(m['E'],m['W'],.040,np.linspace(0,1,11))]:
  points=np.array([forward(A*(1-t)+B*t) for t in ts]);local=(points-center)@axes
  values.extend(np.max(np.abs(local)/(radii+r),axis=1).tolist())
 return np.array(values)
donor_start=min(src,key=lambda r:abs(r['source_frame']-19.6));donor_finish=min(src,key=lambda r:abs(r['source_frame']-26.95))
mirror=np.diag([-1.,1.,1.])
def frame_basis(record):
 points={k:mirror@np.array(v['head_world']) for k,v in record['bones'].items()}
 out=points['upperarm.r']-points['upperarm.l'];out/=np.linalg.norm(out)
 up=points['head']-points['hips'];up/=np.linalg.norm(up)
 front=np.cross(out,up);front/=np.linalg.norm(front);up=np.cross(front,out);up/=np.linalg.norm(up)
 return np.column_stack([out,front,up])
donor0=frame_basis(donor_start);donor1=frame_basis(donor_finish)
initial={}
for s in 'lr':
 c=data['frames'][0]['arms'][s];n={'cal':c};code=base if s=='l' else re.sub(r'\b(upperarm|lowerarm|hand)_l\b',lambda m:m[1]+'_r',base);exec(compile(code,str(F),'exec'),n)
 r=prior[s]['controls'];v=np.radians([*r['shoulder'],r['flex']-n['setup']['neutral_flex_deg'],r['forearm'],r['wrist'][0],r['wrist'][2]])
 m=n['measurements'](v);body={k:np.array(v) for k,v in data['frames'][0]['arms']['l']['body_frame'].items()};target0=np.column_stack([body['out'],body['forward'],body['up']])
 initial[s]={'U':n['unit'](m['E']-m['S']),'F':n['unit'](m['W']-m['E']),'width':m['width'],'body':target0}
last=data['frames'][-1];W0=np.array(data['frames'][0]['weapon_world_matrix']);angle=np.radians(230);turn=np.array([[1,0,0],[0,np.cos(angle),-np.sin(angle)],[0,np.sin(angle),np.cos(angle)]])
newW=W0.copy();newW[:3,:3]=turn@W0[:3,:3];newW[:3,3]=np.array([.08,-.30,1.26])-newW[:3,:3]@np.array([0,0,.70]);delta=newW@np.linalg.inv(W0)
last['weapon_world_matrix']=newW.tolist()
for side in 'lr':last['arms'][side]['desired_palm_world']=(delta@np.r_[data['frames'][0]['arms'][side]['desired_palm_world'],1])[:3].tolist()

previous=None;result=[]
for row in [data['frames'][0],data['frames'][-1]]:
 f=row['frame'];ns={};lo=[];hi=[];seed=[];finish=[]
 for s in 'lr':
  code=base if s=='l' else re.sub(r'\b(upperarm|lowerarm|hand)_l\b',lambda m:m[1]+'_r',base)
  n={'cal':row['arms'][s]};exec(compile(code,str(F),'exec'),n);ns[s]=n;neutral=n['setup']['neutral_flex_deg']
  lo.extend(np.radians([-90,-120,-120,10-neutral,-90,-40,-15]));hi.extend(np.radians([150,120,120,140-neutral,90,40,15]))
  for destination,record in [(seed,prior[s]),(finish,carry[s])]:
   c=record['controls'];destination.extend(np.radians([*c['shoulder'],c['flex']-neutral,c['forearm'],c['wrist'][0],c['wrist'][2]]))
 lo=np.array(lo);hi=np.array(hi);seed=np.array(seed);finish=np.array(finish)
 phase=min(1,max(0,(f-8)/30));poseprior=seed*(1-phase)+finish*phase;start=seed if previous is None else previous
 def measure(x):
  m={s:ns[s]['measurements'](x[i*7:i*7+7]) for i,s in enumerate('lr')}
  p={s:forward(m[s]['palm']) for s in 'lr'};vector=p['r']-p['l'];distance=np.linalg.norm(vector)
  return m,p,vector/distance,distance
 ref={}
 targetbody={k:np.array(v) for k,v in row['arms']['l']['body_frame'].items()};target1=np.column_stack([targetbody['out'],targetbody['forward'],targetbody['up']])
 for side in 'lr':
  ref[side]={}
  for key,name in [('U','upperarm'),('F','lowerarm'),('width','hand')]:
   source_side='r' if side=='l' else 'l'
   r0=mirror@np.array(donor_start['bones'][name+'.'+source_side]['matrix_world'])[:3,:3];r1=mirror@np.array(donor_finish['bones'][name+'.'+source_side]['matrix_world'])[:3,:3]
   if key in ['U','F']:
    first='upperarm' if key=='U' else 'lowerarm';second='lowerarm' if key=='U' else 'wrist'
    vector=mirror@(np.array(donor_finish['bones'][second+'.'+source_side]['head_world'])-np.array(donor_finish['bones'][first+'.'+source_side]['head_world']))
    direction=target1@donor1.T@vector
   else:
    delta=donor1.T@r1@r0.T@donor0;direction=target1@delta@initial[side]['body'].T@initial[side][key]
   direction/=np.linalg.norm(direction);ref[side][key]=direction
 def residual(x):
  m,p,axis,distance=measure(x);parts=[5000*(distance-length)];parts.extend(1*(x-start))
  intended=np.array(row['weapon_world_matrix'])[:3,2];intended/=np.linalg.norm(intended);parts.extend(150*phase*(axis-intended))
  desired=sum(np.array(row['arms'][side]['desired_palm_world']) for side in 'lr')*.5
  parts.extend(150*phase*((p['l']+p['r'])*.5-desired))
  for side in 'lr':
   c=row['arms'][side];part=m[side];n=ns[side];U=n['unit'](part['E']-part['S']);Fv=n['unit'](part['W']-part['E']);bend=np.arccos(np.clip(part['D']@Fv,-1,1))
   parts.extend(60*phase*(U-ref[side]['U']));parts.extend(60*phase*(Fv-ref[side]['F']))
   parts.extend(800*(part['width']-widthpre(p[side],axis*sign[side])))
   body={k:np.array(v) for k,v in c['body_frame'].items()};out=(part['E']-part['S'])@body['out'];front=(part['E']-part['S'])@body['forward'];elevation=np.arccos(np.clip(U@(-body['up']),-1,1))
   parts.extend([2000*max(0,elevation-np.radians(155)),2000*max(0,-.250-out),2000*max(0,out-.33),2000*max(0,-.07-front),2000*max(0,front-.35),2000*max(0,.07-front) if out<0 else 0])
   parts.extend(600*phase*np.maximum(0,1.02-body_clearance(part,row)));parts.append(1500*max(0,bend-np.radians(38)))
  return np.array(parts)
 def fit(x):
  x=np.clip(x,lo+1e-7,hi-1e-7);lam=.01
  for iteration in range(180):
   r=residual(x);cost=r@r;J=np.column_stack([(residual(x+np.eye(14)[i]*1e-5)-r)/1e-5 for i in range(14)])
   H=J.T@J;step=np.linalg.solve(H+np.diag(np.maximum(np.diag(H),1))*lam,-J.T@r);y=np.clip(x+step,lo+1e-7,hi-1e-7);new=residual(y)
   if new@new<cost:
    if np.linalg.norm(y-x)<1e-8:x=y;break
    x=y;lam=max(1e-6,lam*.5)
   else:lam=min(1e8,lam*5)
  return x,float(residual(x)@residual(x))
 if f<=8:x=seed.copy()
 else:
  x,cost=fit(start)
  rng=np.random.default_rng(1616)
  for proposed in [poseprior,seed,finish]+[rng.uniform(lo*.7,hi*.7) for i in range(6)]:
   alt,altcost=fit(proposed)
   if altcost<cost:x,cost=alt,altcost
  if f in [19,28,36,44]:
   alternative,alternative_cost=fit(poseprior)
   if alternative_cost<cost:x=alternative
 previous=x.copy();m,p,axis,distance=measure(x)
 # Minimal rigid registration of original palm sockets to actual hand points.
 v=np.cross(sourceaxis,axis);dot=float(np.clip(sourceaxis@axis,-1,1));K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]])
 assert dot>-.98,'Mace axis reversal; reject disconnected solution'
 R=np.eye(3)+K+K@K/(1+dot);W=sourceW.copy();W[:3,:3]=R@sourceW[:3,:3]
 W[:3,3]=(p['l']+p['r'])*.5-W[:3,:3]@((socket['l']+socket['r'])*.5)
 if f<=8:W=sourceW.copy()
 row['weapon_world_matrix']=W.tolist();new={'frame':f,'arms':{},'hand_driven_mace':True}
 for i,s in enumerate('lr'):
  a=np.degrees(x[i*7:i*7+7]);c=row['arms'][s];nominal=(W@np.r_[socket[s],1])[:3]
  channel=sign[s]*axis;c['desired_palm_world']=nominal.tolist();c['desired_channel_world']=channel.tolist();c['target_palm_rig_preheight']=inverse(nominal).tolist();c['target_shaft_rig_preheight']=widthpre(nominal,channel).tolist()
  new['arms'][s]={'controls':{'shoulder':a[:3].tolist(),'flex':float(a[3]+ns[s]['setup']['neutral_flex_deg']),'forearm':float(a[4]),'wrist':[float(a[5]),0,float(a[6])]},'position_error_m':float(np.linalg.norm(p[s]-nominal)),'channel_error_deg':float(np.degrees(np.arccos(np.clip(m[s]['width']@widthpre(p[s],channel),-1,1)))),'minimum_torso_proxy_clearance_ratio':float(body_clearance(m[s],row).min())}
 result.append(new)
 if f%5==0:print('frame',f,'grip separation error mm',round(1000*abs(distance-length),3),'clearance',[round(new['arms'][s]['minimum_torso_proxy_clearance_ratio'],3) for s in 'lr'],flush=True)
(ROOT/'whole_arm_probe.json').write_text(json.dumps({'frames':result},indent=2))
assert max(a['position_error_m'] for row in result for a in row['arms'].values())<.004,'Rigid two-palm mount cannot close'
(ROOT/'endpoint_fit.json').write_text(json.dumps({'frames':result},indent=2));(ROOT/'endpoint_targets.json').write_text(json.dumps(data,indent=2))
print('Complete arm-driven downstroke fit',len(result),flush=True)
