"""Fit the fixed mace layout using only calibrated, bounded native FK controls.

NumPy LM implementation adapted from the local Varangian controls diagnostic.
All output must still pass Blender's actual evaluated profile and skin review.
"""
import json,math
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;data=json.loads((HERE/'calibration.json').read_text())
setup=data['setup'];names=setup['names'];raw=data['bones']
rest={n:np.array(b['rest']) for n,b in raw.items()}
original_rest={n:np.array(m) for n,m in setup['original_rest'].items()}
fixed={n:np.array(M) for n,M in data['fixed_parent_pose'].items()}
local={n:np.linalg.inv(rest.get(d['parent'],original_rest.get(d['parent'])))@rest[n] for n,d in raw.items()}
indices={'Shoulder':[(0,0),(1,1),(2,2)],'Elbow':[(0,3)],'Forearm':[(1,4)],'Wrist':[(0,5),(2,6)]}
lo=np.radians([-25,-25,-25,5-setup['neutral_flex_deg'],-35,-12,-10])
hi=np.radians([40,25,15,120-setup['neutral_flex_deg'],35,12,10])
def euler(v):
 x,y,z=v;cx,sx=np.cos(x),np.sin(x);cy,sy=np.cos(y),np.sin(y);cz,sz=np.cos(z),np.sin(z)
 return np.array([[cz*cy,cz*sy*sx-sz*cx,cz*sy*cx+sz*sx],
 [sz*cy,sz*sy*sx+cz*cx,sz*sy*cx-cz*sx],[-sy,cy*sx,cy*cx]])
def fk(v):
 result=dict(fixed);rotations={}
 for key,inds in indices.items():
  xyz=np.zeros(3)
  for axis,i in inds:xyz[axis]=v[i]
  M=np.eye(4);M[:3,:3]=euler(xyz);rotations[names[key]]=M
 def get(n):
  if n in result:return result[n]
  drivers={'upperarm_l':names['UpperDriver'],'lowerarm_l':names['LowerDriver'],'hand_l':names['HandDriver'],names['TwistSkin']:names['TwistDriver']}
  if n in drivers:result[n]=get(drivers[n]);return result[n]
  basis=rotations.get(n,np.array(raw[n]['basis']))
  result[n]=get(raw[n]['parent'])@local[n]@basis;return result[n]
 for n in raw:get(n)
 return result
def unit(v):return v/np.linalg.norm(v)
target=np.array(data['target_palm_rig_preheight']);shaft=unit(np.array(data['target_shaft_rig_preheight']))
p=np.r_[data['palm_hand_local_m'],1];d=np.array(data['palm_axes']['long_hand_local']);w=np.array(data['palm_axes']['width_hand_local'])
def measurements(v):
 M=fk(v);S=M['upperarm_l'][:3,3];E=M['lowerarm_l'][:3,3];W=M['hand_l'][:3,3]
 hand=M['hand_l'];palm=(hand@p)[:3];D=unit(hand[:3,:3]@d);width=unit(hand[:3,:3]@w);N=unit(np.cross(D,width))
 return dict(M=M,S=S,E=E,W=W,palm=palm,D=D,width=width,normal=N)
def residual(v):
 m=measurements(v);S,E=m['S'],m['E'];down=S[2]-E[2];out=E[0]-S[0];forward=S[1]-E[1]
 # Body position penalties are numerical search guides. Blender remeasures
 # the final controls in the actual posed torso frame and can reject them.
 penalties=[max(0,.135-down),max(0,.028-out),max(0,out-.145),max(0,-.025-forward),max(0,forward-.155)]
 wristbend=np.arccos(np.clip(m['D']@unit(m['W']-m['E']),-1,1))
 return np.r_[250*(m['palm']-target),12*(m['width']-shaft),
  3*max(0,m['normal'][2]+.40),150*np.array(penalties),
  100*max(0,wristbend-np.radians(7)),
  2*(E-(S+np.array([.08,-.10,-.19]))),.10*v[:3],.1*v[4],.3*v[5:]]
def fit(start,iterations=200):
 x=np.clip(start,lo+1e-7,hi-1e-7);lam=.01;eps=1e-5
 for _ in range(iterations):
  r=residual(x);cost=r@r;J=np.column_stack([(residual(x+np.eye(7)[i]*eps)-r)/eps for i in range(7)])
  gradient=J.T@r
  if np.max(abs(gradient))<1e-7:break
  h=J.T@J;step=np.linalg.solve(h+np.diag(np.maximum(np.diag(h),1))*lam,-gradient)
  y=np.clip(x+step,lo+1e-7,hi-1e-7);nr=residual(y)
  if nr@nr<cost:
   if np.linalg.norm(y-x)<1e-8:x=y;break
   x=y;lam=max(1e-6,lam*.5)
  else:lam=min(1e8,lam*5)
 return x,float(residual(x)@residual(x))
best=None;rng=np.random.default_rng(7184)
for attempt in range(12):
 start=np.radians([15,0,-15,70-setup['neutral_flex_deg'],20,0,0]) if attempt==0 else rng.uniform(lo*.6,hi*.6)
 x,cost=fit(start)
 if best is None or cost<best[1]:best=x,cost
 print('fit',attempt,round(cost,6),flush=True)
x,cost=best;m=measurements(x)
angles=np.degrees(x);controls={'shoulder':angles[:3].tolist(),'flex':float(angles[3]+setup['neutral_flex_deg']),
 'forearm':float(angles[4]),'wrist':[float(angles[5]),0,float(angles[6])]}
pos=float(np.linalg.norm(m['palm']-target));axis=float(np.degrees(np.arccos(np.clip(m['width']@shaft,-1,1))))
result={'controls':controls,'position_error_m':pos,'shaft_width_angle_deg':axis,'palm_normal_rig':m['normal'].tolist(),
 'elbow_rig_m':m['E'].tolist(),'shoulder_rig_m':m['S'].tolist(),'cost':cost,
 'expected_matrices':{n:M.tolist() for n,M in m['M'].items()},'status':'requires independent Blender evaluation and visual review'}
(HERE/'fit.json').write_text(json.dumps(result,indent=2))
print('## Bounded native FK fit',json.dumps({k:v for k,v in result.items() if k!='expected_matrices'}),flush=True)
if pos>.001 or axis>5 or m['normal'][2]>-.40:raise SystemExit('Mace target not convincingly reached within declared limits; do not install this fit')
