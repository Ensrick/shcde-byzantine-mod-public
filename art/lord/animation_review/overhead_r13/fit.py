"""Fit both complete native arm chains to an explicit overhead weapon layout."""
from pathlib import Path
import json,re,sys,numpy as np
ROOT=Path(__file__).resolve().parent;HERE=ROOT/sys.argv[1];data=json.loads((HERE/'channel_calibration.json').read_text());result={}
base=(ROOT.parent/'arm_foundation_r7/fit.py').read_text().split('\ndef residual(')[0]
base=base.replace("HERE=Path(__file__).resolve().parent;data=json.loads((HERE/'calibration.json').read_text())","data=cal")
solver=(ROOT.parent/'arm_foundation_r7/fit.py').read_text().split('\ndef fit(')[1].split('\nbest=None;')[0]
for side in 'lr':
 code=base
 if side=='r':code=re.sub(r'\b(upperarm|lowerarm|hand)_l\b',lambda m:m[1]+'_r',code)
 ns={'cal':data['arms'][side]};exec(compile(code,str(__file__),'exec'),ns)
 setup=ns['setup'];neutral=setup['neutral_flex_deg']
 ns['lo']=np.radians([-140,-120,-110,5-neutral,-90,-12,-10]);ns['hi']=np.radians([140,120,110,150-neutral,90,12,10])
 frame=data['arms'][side]['body_frame'];out=np.array(frame['out']);up=np.array(frame['up']);forward=np.array(frame['forward'])
 # This preparation intentionally raises the elbows; an idle's low-elbow
 # constraints would prevent it. Keep the elbow's calibrated positive hinge,
 # no joint translation/scale, and the original small actual wrist bend.
 def residual(v,ns=ns,out=out,up=up,forward=forward,side=side):
  m=ns['measurements'](v);S,E=m['S'],m['E'];U=ns['unit'](E-S);F=ns['unit'](m['W']-E)
  elevation=np.arccos(np.clip(U@(-up),-1,1));outward=(E-S)@out;fwd=(E-S)@forward
  bend=np.arccos(np.clip(m['D']@F,-1,1));guide=S+out*.12+forward*.12+up*.17
  return np.r_[300*(m['palm']-ns['target']),14*(m['width']-ns['shaft']),
   250*max(0,bend-np.radians(7)),150*max(0,np.radians(85)-elevation),150*max(0,elevation-np.radians(155)),
   300*max(0,-.065-outward),300*max(0,outward-.31),300*max(0,.075-fwd) if outward<0 else 0,300*max(0,-.06-fwd),300*max(0,fwd-.32),
   4*(E-guide),.05*v[:3],.02*v[4],.1*v[5:]]
 ns['residual']=residual;exec(compile('def fit('+solver,str(__file__),'exec'),ns)
 rng=np.random.default_rng(1313+(side=='r'));best=None
 for i in range(24):
  start=rng.uniform(ns['lo']*.80,ns['hi']*.80);x,cost=ns['fit'](start,250)
  if best is None or cost<best[1]:best=x,cost
 x,cost=best;m=ns['measurements'](x);a=np.degrees(x)
 result[side]={'controls':{'shoulder':a[:3].tolist(),'flex':float(a[3]+neutral),'forearm':float(a[4]),'wrist':[float(a[5]),0,float(a[6])]},
  'position_error_m':float(np.linalg.norm(m['palm']-ns['target'])),'shaft_width_angle_deg':float(np.degrees(np.arccos(np.clip(m['width']@ns['shaft'],-1,1)))),
  'wrist_bend_deg':float(np.degrees(np.arccos(np.clip(m['D']@ns['unit'](m['W']-m['E']),-1,1)))),
  'elbow_rig_m':m['E'].tolist(),'cost':cost,'expected_matrices':{n:M.tolist() for n,M in m['M'].items()}}
 print('## Overhead native fit',side,json.dumps({k:v for k,v in result[side].items() if k!='expected_matrices'}),flush=True)
(HERE/'fit_probe.json').write_text(json.dumps(result,indent=2))
assert all(r['position_error_m']<.002 and r['shaft_width_angle_deg']<5 and r['wrist_bend_deg']<8 for r in result.values()),'No valid complete-arm overhead fit; do not build'
(HERE/'fit.json').write_text(json.dumps(result,indent=2))
