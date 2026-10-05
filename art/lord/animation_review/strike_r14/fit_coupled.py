"""Jointly fit the shared rigid weapon pivot and both native complete arm chains."""
from pathlib import Path
import json,re,numpy as np,math
ROOT=Path(__file__).resolve().parent;data=json.loads((ROOT/'targets.json').read_text());result=[]
data['frames']=[r for r in data['frames'] if r['frame']<=44]
prior=json.loads((ROOT.parent/'overhead_r13/raised/fit.json').read_text());META=json.loads((ROOT.parents[1]/'model_edits/r5/manifest.json').read_text());floor=META['floor_z_m'];neck=META['neck_anchor_z_m'];dh=META['height_delta_m'];factor=1+dh/(neck-floor)
base=(ROOT.parent/'arm_foundation_r7/fit.py').read_text().split('\ndef residual(')[0].replace("HERE=Path(__file__).resolve().parent;data=json.loads((HERE/'calibration.json').read_text())","data=cal")
def inverse(p):
 p=np.array(p,float)
 if p[2]>neck+dh:p[2]-=dh
 elif p[2]>floor:p[2]=(p[2]+floor*(factor-1))/factor
 return p
def widthpre(p,d):
 v=np.array(d,float)
 if floor<p[2]<neck+dh:v[2]/=factor
 return v/np.linalg.norm(v)
previous=None;failures=[]
for row in data['frames']:
 f=row['frame'];ns={};lo=[];hi=[];seed=[];body={}
 for s in 'lr':
  code=base if s=='l' else re.sub(r'\b(upperarm|lowerarm|hand)_l\b',lambda m:m[1]+'_r',base);n={'cal':row['arms'][s]};exec(compile(code,str(__file__),'exec'),n);ns[s]=n;neutral=n['setup']['neutral_flex_deg']
  lo.extend(np.radians([-175,-175,-175,5-neutral,-90,-12,-10]));hi.extend(np.radians([175,175,175,150-neutral,90,12,10]))
  c=prior[s]['controls'];seed.extend(np.radians([*c['shoulder'],c['flex']-neutral,c['forearm'],c['wrist'][0],c['wrist'][2]]));body[s]={k:np.array(v) for k,v in row['arms'][s]['body_frame'].items()}
 lo=np.r_[lo,[-.18,-.22,-.18]];hi=np.r_[hi,[.18,.22,.28]];seed=np.r_[seed,[0,0,0]];start=seed if previous is None else previous.copy()
 def residual(x):
  parts=[];offset=x[14:];parts.extend(4*offset);parts.extend(.30*(x-start))
  for i,s in enumerate('lr'):
   n=ns[s];c=row['arms'][s];m=n['measurements'](x[i*7:i*7+7]);p=np.array(c['desired_palm_world'])+offset
   target=inverse(p);width=widthpre(p,c['desired_channel_world']);S,E=m['S'],m['E'];U=n['unit'](E-S);F=n['unit'](m['W']-E);b=body[s];out=(E-S)@b['out'];front=(E-S)@b['forward'];elevation=np.arccos(np.clip(U@(-b['up']),-1,1));bend=np.arccos(np.clip(m['D']@F,-1,1))
   parts.extend(2000*(m['palm']-target));parts.extend(100*(m['width']-width));parts.extend([1000*max(0,bend-np.radians(7)),150*max(0,elevation-np.radians(155)),
    300*max(0,-.250-out),300*max(0,out-.33),300*max(0,.100-front) if out<0 else 0,300*max(0,-.07-front),300*max(0,front-.35)])
  return np.array(parts)
 def fit(x,iterations=180):
  x=np.clip(x,lo+1e-7,hi-1e-7);lam=.01;eps=1e-5
  for _ in range(iterations):
   r=residual(x);cost=r@r;J=np.column_stack([(residual(x+np.eye(17)[i]*eps)-r)/eps for i in range(17)]);g=J.T@r
   if np.max(abs(g))<1e-7:break
   h=J.T@J;step=np.linalg.solve(h+np.diag(np.maximum(np.diag(h),1))*lam,-g);y=np.clip(x+step,lo+1e-7,hi-1e-7);nr=residual(y)
   if nr@nr<cost:
    if np.linalg.norm(y-x)<1e-8:x=y;break
    x=y;lam=max(1e-6,lam*.5)
   else:lam=min(1e8,lam*5)
  return x,float(residual(x)@residual(x))
 x=seed.copy() if f<=8 else fit(start)[0];new={'frame':f,'arms':{},'pivot_offset_world_m':x[14:].tolist()};maxq=0
 for i,s in enumerate('lr'):
  n=ns[s];c=row['arms'][s];m=n['measurements'](x[i*7:i*7+7]);p=np.array(c['desired_palm_world'])+x[14:];w=widthpre(p,c['desired_channel_world']);q=(float(np.linalg.norm(m['palm']-inverse(p))),float(np.degrees(np.arccos(np.clip(m['width']@w,-1,1)))),float(np.degrees(np.arccos(np.clip(m['D']@n['unit'](m['W']-m['E']),-1,1)))))
  a=np.degrees(x[i*7:i*7+7]);new['arms'][s]={'controls':{'shoulder':a[:3].tolist(),'flex':float(a[3]+n['setup']['neutral_flex_deg']),'forearm':float(a[4]),'wrist':[float(a[5]),0,float(a[6])]},'position_error_m':q[0],'channel_error_deg':q[1],'actual_wrist_deg':q[2]}
  maxq=max(maxq,q[0]/.002,q[1]/5,q[2]/8)
  c['desired_palm_world']=p.tolist();c['target_palm_rig_preheight']=inverse(p).tolist();c['target_shaft_rig_preheight']=w.tolist()
 W=np.array(row['weapon_world_matrix']);W[:3,3]+=x[14:];row['weapon_world_matrix']=W.tolist();result.append(new);previous=x.copy()
 if f%10==0:print('frame',f,'pivot correction',np.round(x[14:]*1000,1).tolist(),'quality',round(maxq,3),flush=True)
 if maxq>1:failures.append({'frame':f,'quality':maxq});break
(ROOT/'coupled_fit_probe.json').write_text(json.dumps({'frames':result,'failures':failures},indent=2));assert not failures,failures
(ROOT/'fit.json').write_text(json.dumps({'frames':result},indent=2));(ROOT/'targets_fitted.json').write_text(json.dumps(data,indent=2));print('complete downstroke and follow-through fit',len(result),flush=True)
