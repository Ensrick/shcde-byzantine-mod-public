"""Create a disposable whole-arm donor-motion probe; no fixed floating mace arc."""
from pathlib import Path
p=Path(__file__).resolve().parent
s=(p/'fit_arm_driven.py').read_text().replace("carry=json.loads", "data=json.loads((ROOT/'targets_shoulder.json').read_text())\ncarry=json.loads")
s=s.replace('-90,-20,-15','-90,-40,-15').replace('90,20,15','90,40,15')
s=s.replace("for row in data['frames']:","for row in [data['frames'][0],data['frames'][-1]]:")
header='''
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
 c=data['frames'][0]['arms'][s];n={'cal':c};code=base if s=='l' else re.sub(r'\\b(upperarm|lowerarm|hand)_l\\b',lambda m:m[1]+'_r',base);exec(compile(code,str(F),'exec'),n)
 r=prior[s]['controls'];v=np.radians([*r['shoulder'],r['flex']-n['setup']['neutral_flex_deg'],r['forearm'],r['wrist'][0],r['wrist'][2]])
 m=n['measurements'](v);body={k:np.array(v) for k,v in data['frames'][0]['arms']['l']['body_frame'].items()};target0=np.column_stack([body['out'],body['forward'],body['up']])
 initial[s]={'U':n['unit'](m['E']-m['S']),'F':n['unit'](m['W']-m['E']),'width':m['width'],'body':target0}
last=data['frames'][-1];W0=np.array(data['frames'][0]['weapon_world_matrix']);angle=np.radians(230);turn=np.array([[1,0,0],[0,np.cos(angle),-np.sin(angle)],[0,np.sin(angle),np.cos(angle)]])
newW=W0.copy();newW[:3,:3]=turn@W0[:3,:3];newW[:3,3]=np.array([.08,-.30,1.26])-newW[:3,:3]@np.array([0,0,.70]);delta=newW@np.linalg.inv(W0)
last['weapon_world_matrix']=newW.tolist()
for side in 'lr':last['arms'][side]['desired_palm_world']=(delta@np.r_[data['frames'][0]['arms'][side]['desired_palm_world'],1])[:3].tolist()
'''
s=s.replace('previous=None;result=[]',header+'\nprevious=None;result=[]')
begin=s.index(' def residual(x):');end=s.index(' def fit(x):',begin)
s=s[:begin]+''' ref={}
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
'''+s[end:]
s=s.replace('x,cost=fit(start)', 'x,cost=fit(start)\n  rng=np.random.default_rng(1616)\n  for proposed in [poseprior,seed,finish]+[rng.uniform(lo*.7,hi*.7) for i in range(6)]:\n   alt,altcost=fit(proposed)\n   if altcost<cost:x,cost=alt,altcost')
for name in ['fit.json','targets_fitted.json','fit_arm_driven_probe.json']:
 s=s.replace("ROOT/'"+name+"'", "ROOT/'"+{'fit.json':'endpoint_fit.json','targets_fitted.json':'endpoint_targets.json','fit_arm_driven_probe.json':'whole_arm_probe.json'}[name]+"'")
(p/'arm_reference_probe.py').write_text(s)
