"""Fit dense coherent complete-arm controls to the two-handed strike targets."""
from pathlib import Path
import json,re,numpy as np
ROOT=Path(__file__).resolve().parent;data=json.loads((ROOT/'targets.json').read_text());result=[]
prior=json.loads((ROOT.parent/'overhead_r13/raised/fit.json').read_text())
base=(ROOT.parent/'arm_foundation_r7/fit.py').read_text().split('\ndef residual(')[0]
base=base.replace("HERE=Path(__file__).resolve().parent;data=json.loads((HERE/'calibration.json').read_text())","data=cal")
solver=(ROOT.parent/'arm_foundation_r7/fit.py').read_text().split('\ndef fit(')[1].split('\nbest=None;')[0]
previous={};failed=[]
for frame in data['frames']:
 f=frame['frame'];row={'frame':f,'arms':{}}
 for side in 'lr':
  code=base
  if side=='r':code=re.sub(r'\b(upperarm|lowerarm|hand)_l\b',lambda m:m[1]+'_r',code)
  ns={'cal':frame['arms'][side]};exec(compile(code,str(__file__),'exec'),ns);neutral=ns['setup']['neutral_flex_deg']
  ns['lo']=np.radians([-140,-120,-110,5-neutral,-90,-12,-10]);ns['hi']=np.radians([140,120,110,150-neutral,90,12,10])
  p=prior[side]['controls'];start=previous.get(side,np.radians([*p['shoulder'],p['flex']-neutral,p['forearm'],p['wrist'][0],p['wrist'][2]]))
  body=frame['arms'][side]['body_frame'];out=np.array(body['out']);up=np.array(body['up']);forward=np.array(body['forward'])
  def residual(v,ns=ns,start=start):
   m=ns['measurements'](v);S,E=m['S'],m['E'];U=ns['unit'](E-S);F=ns['unit'](m['W']-E);outside=(E-S)@out;front=(E-S)@forward
   bend=np.arccos(np.clip(m['D']@F,-1,1));elevation=np.arccos(np.clip(U@(-up),-1,1))
   return np.r_[400*(m['palm']-ns['target']),18*(m['width']-ns['shaft']),
    250*max(0,bend-np.radians(7)),150*max(0,elevation-np.radians(155)),
    300*max(0,-.250-outside),300*max(0,outside-.33),300*max(0,.100-front) if outside<0 else 0,
    300*max(0,-.07-front),300*max(0,front-.35),.25*(v-start),.015*v[:3],.03*v[5:]]
  ns['residual']=residual;exec(compile('def fit('+solver,str(__file__),'exec'),ns)
  if f<=8:x=start;cost=float(residual(x)@residual(x))
  else:x,cost=ns['fit'](start,220)
  def quality(x):
   m=ns['measurements'](x);return (float(np.linalg.norm(m['palm']-ns['target'])),float(np.degrees(np.arccos(np.clip(m['width']@ns['shaft'],-1,1)))),float(np.degrees(np.arccos(np.clip(m['D']@ns['unit'](m['W']-m['E']),-1,1)))))
  q=quality(x)
  if max(q[0]/.002,q[1]/5,q[2]/8)>1:
   rng=np.random.default_rng(14000+f*2+(side=='r'))
   for attempt in range(4):
    nx,nc=ns['fit'](np.clip(start+rng.normal(0,.25,7),ns['lo'],ns['hi']),250)
    if nc<cost:x,cost=nx,nc;q=quality(x)
  previous[side]=x.copy();m=ns['measurements'](x);a=np.degrees(x)
  row['arms'][side]={'controls':{'shoulder':a[:3].tolist(),'flex':float(a[3]+neutral),'forearm':float(a[4]),'wrist':[float(a[5]),0,float(a[6])]},
   'position_error_m':q[0],'channel_error_deg':q[1],'actual_wrist_deg':q[2],'cost':cost,'expected_matrices':{n:M.tolist() for n,M in m['M'].items()}}
  if max(q[0]/.002,q[1]/5,q[2]/8)>1:
   failed.append({'frame':f,'side':side,'quality':q})
   (ROOT/'fit_probe.json').write_text(json.dumps({'frames':result+[row],'failures':failed},indent=2))
   raise SystemExit('First unreachable grip; inspect complete chain before continuing: '+str(failed))
 result.append(row)
 if f%5==0:(ROOT/'fit_progress.json').write_text(json.dumps({'frames':result},indent=2))
 if f%10==0 or f==84:print('frame',f,{s:[round(row['arms'][s][k],4) for k in ['position_error_m','channel_error_deg','actual_wrist_deg']] for s in 'lr'},flush=True)
(ROOT/'fit_probe.json').write_text(json.dumps({'frames':result,'failures':failed},indent=2))
assert not failed,('Unreached physical grip targets; do not build',failed)
(ROOT/'fit.json').write_text(json.dumps({'frames':result},indent=2))
print('complete arm fit',len(result),flush=True)
