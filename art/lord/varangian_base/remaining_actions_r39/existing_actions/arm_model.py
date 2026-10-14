"""Pure-NumPy mirror of existing sealed R26/R28 chain; never new limits."""
from pathlib import Path
import json,math
import numpy as np

def euler(v):
 x,y,z=v;cx,sx=np.cos(x),np.sin(x);cy,sy=np.cos(y),np.sin(y);cz,sz=np.cos(z),np.sin(z)
 return np.array([[cz*cy,cz*sy*sx-sz*cx,cz*sy*cx+sz*sx],[sz*cy,sz*sy*sx+cz*cx,sz*sy*cx-cz*sx],[-sy,cy*sx,cy*cx]])

def fit(fun,start,lo,hi,iterations=180):
 x=np.clip(start,lo+1e-7,hi-1e-7);lam=.01;eps=1e-5
 for _ in range(iterations):
  r=fun(x);cost=float(r@r);columns=[]
  for j in range(len(x)):
   y=x.copy();y[j]+=eps;columns.append((fun(y)-r)/eps)
  jac=np.array(columns).T;gradient=jac.T@r
  if np.max(abs(gradient))<1e-7:break
  h=jac.T@jac;step=np.linalg.solve(h+np.diag(np.maximum(np.diag(h),1))*lam,-gradient)
  y=np.clip(x+step,lo+1e-7,hi-1e-7);new=fun(y);newcost=float(new@new)
  if newcost<cost:
   if np.linalg.norm(y-x)<1e-8:x=y;break
   x=y;lam=max(1e-6,lam*.5)
  else:lam=min(1e8,lam*5)
 return x,float(fun(x)@fun(x))

class ArmModel:
 def __init__(self,inventory,reset,r28):
  self.rig=next(r for r in inventory['rigs'] if r['name']=='Lord_R26_Original_Quaternius_Arm_Rig')
  self.body=next(r for r in inventory['rigs'] if r['name']=='Shared_Humanoid_CC0_Rig')
  self.rest={b['name']:np.array(b['matrix_local']) for b in self.rig['bones']}
  self.parents={b['name']:b['parent'] for b in self.rig['bones']}
  self.basis={b['name']:np.array(b['matrix_basis']) for b in self.rig['pose_bones']}
  self.native={b['name']:np.array(b['matrix']) for b in self.rig['pose_bones']}
  current={b['name']:b for b in self.rig['pose_bones']};self.controls=[];self.lo=[];self.hi=[];self.start=[]
  for side,d in reset['bind']['setup'].items():
   for role,name in d['controls'].items():
    for axis,(a,b) in enumerate(zip(*d['limits'][role])):
     if a!=b:
      self.controls.append((name,axis));self.lo.append(math.radians(a));self.hi.append(math.radians(b));self.start.append(current[name]['rotation_euler'][axis])
  for name,p in r28['arm_fit']['clavicle_profile'].items():
   self.controls.append((name,1));self.lo.append(p['min_y']);self.hi.append(p['max_y']);self.start.append(current[name]['rotation_euler'][1])
  self.lo=np.array(self.lo);self.hi=np.array(self.hi);self.start=np.array(self.start)
  self.local={n:self.rest[n] if p is None else np.linalg.inv(self.rest[p])@self.rest[n] for n,p in self.parents.items()}
  self.palms={s:np.array(r28['arm_fit']['palms'][s]) for s in ('l','r')}
  self.armworld=np.array(self.rig['matrix_world']);bodyworld=np.array(self.body['matrix_world'])
  bodychest=next(b for b in self.body['pose_bones'] if b['name']=='spine_03')
  self.chestworld=bodyworld@np.array(bodychest['matrix']);self.attachment=np.linalg.inv(self.chestworld)@self.armworld
  predicted=self.fk(self.start)
  self.native_calibration_errors={n:float(np.abs(predicted[n]-self.native[n]).max()) for n in self.native}
  self.native_calibration_error=max(self.native_calibration_errors.values())
  # Forward recursion accumulates Blender float32 error at leaf finger matrices.
  # Validate the actual guide endpoints under the existing R26 binding criterion,
  # retaining the complete matrix discrepancy as a disclosed diagnostic.
  self.palm_calibration_mm={s:float(np.linalg.norm((self.armworld@predicted['hand_'+s]@self.palms[s])[:3,3]-(self.armworld@self.native['hand_'+s]@self.palms[s])[:3,3])*1000) for s in ('l','r')}
  assert max(self.palm_calibration_mm.values())<.02,('FK/native palm calibration failed',self.palm_calibration_mm)
 def fk(self,v,full=True):
  rotations={n:np.zeros(3) for n,a in self.controls}
  for x,(n,a) in zip(v,self.controls):rotations[n][a]=x
  cache={}
  def get(n):
   if n in cache:return cache[n]
   p=self.parents[n];basis=self.basis[n]
   if n in rotations:basis=np.eye(4);basis[:3,:3]=euler(rotations[n])
   cache[n]=(self.local[n] if p is None else get(p)@self.local[n])@basis
   return cache[n]
  for n in (self.parents if full else ('hand_l','hand_r')):get(n)
  return cache
 def cups(self,v,world):
  f=self.fk(v,False);return {s:world@f['hand_'+s]@self.palms[s] for s in ('l','r')}
 def solve(self,world,targets,start=None,iterations=120):
  start=self.start if start is None else start
  def residual(v):
   cups=self.cups(v,world);rows=[]
   for s in ('l','r'):
    a=cups[s];g=targets[s];aa=a[:3,2]/np.linalg.norm(a[:3,2]);gg=g[:3,2]/np.linalg.norm(g[:3,2])
    rows.extend([3000*(a[:3,3]-g[:3,3]),300*(aa-gg)])
   return np.concatenate(rows+[.01*(v-start)])
  v,cost=fit(residual,start,self.lo,self.hi,iterations);actual=self.cups(v,world);errors={}
  for s in ('l','r'):
   a=actual[s];g=targets[s];aa=a[:3,2]/np.linalg.norm(a[:3,2]);gg=g[:3,2]/np.linalg.norm(g[:3,2])
   errors[s]=dict(position_mm=float(np.linalg.norm(a[:3,3]-g[:3,3])*1000),axis_deg=float(np.degrees(np.arccos(np.clip(aa@gg,-1,1)))))
  return v,cost,errors
 def solve_coupled(self,world,right_position,shaft_axis,spacing_goal,start=None,iterations=160):
  """Both whole chains share a cylindrical haft; original neutral fists stay intact.

  Exact old absolute targets are only guides. The hard delivered grip still
  needs native reopening/actual geometry and mesh contact checks.
  """
  carry=self.cups(self.start,self.armworld);spacing=float(np.linalg.norm(carry['r'][:3,3]-carry['l'][:3,3]))
  start=np.r_[self.start,spacing] if start is None else start
  low=np.r_[self.lo,.095];high=np.r_[self.hi,.40];axis=shaft_axis/np.linalg.norm(shaft_axis)
  def residual(v):
   cups=self.cups(v[:-1],world);r=cups['r'];l=cups['l'];rz=r[:3,2]/np.linalg.norm(r[:3,2]);lz=l[:3,2]/np.linalg.norm(l[:3,2]);position=r[:3,3]
   return np.r_[50000*(l[:3,3]-(position-rz*v[-1])),5000*(lz-rz),800*(position-right_position),180*(rz-axis),40*(v[-1]-spacing_goal),.1*(v-start)]
  v,cost=fit(residual,start,low,high,iterations);cups=self.cups(v[:-1],world);r,l=cups['r'],cups['l'];rz=r[:3,2]/np.linalg.norm(r[:3,2]);lz=l[:3,2]/np.linalg.norm(l[:3,2])
  errors=dict(left_haft_mm=float(np.linalg.norm(l[:3,3]-(r[:3,3]-rz*v[-1]))*1000),left_axis_deg=float(np.degrees(np.arccos(np.clip(lz@rz,-1,1)))),reference_right_mm=float(np.linalg.norm(r[:3,3]-right_position)*1000),reference_axis_deg=float(np.degrees(np.arccos(np.clip(rz@axis,-1,1)))),spacing_m=float(v[-1]),spacing_reference_m=float(spacing_goal))
  return v,cost,errors
