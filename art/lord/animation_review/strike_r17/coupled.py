"""Small bounded two-arm native FK fitter, preserving asymmetric grasp."""
import math
import numpy as np

def rotation(v):
 x,y,z=v;cx,sx=math.cos(x),math.sin(x);cy,sy=math.cos(y),math.sin(y);cz,sz=math.cos(z),math.sin(z)
 return np.array([[cz*cy,cz*sy*sx-sz*cx,cz*sy*cx+sz*sx],[sz*cy,sz*sy*sx+cz*cx,sz*sy*cx-cz*sx],[-sy,cy*sx,cy*cx]])

class Arm:
 def __init__(self,rig,setup):
  self.rig=rig;self.names=setup['names'];self.order=['Shoulder','UpperDriver','Elbow','LowerDriver','Forearm','Wrist','HandDriver']
  self.params=[('Shoulder',i) for i in range(3)]+[('Elbow',0),('Forearm',1),('Wrist',0),('Wrist',2)]
  self.nodes={};self.lo=[];self.hi=[];self.base=[]
  for key in self.order:
   p=rig.pose.bones[self.names[key]];par=p.parent
   self.nodes[key]={'local':np.array(par.bone.matrix_local.inverted()@p.bone.matrix_local),
                    'fixed':np.array(p.matrix_basis),'parent':par.name,'location':np.array(p.location),'scale':np.array(p.scale),'angles':np.array(p.rotation_euler)}
  for key,i in self.params:
   p=rig.pose.bones[self.names[key]];c=next(c for c in p.constraints if c.type=='LIMIT_ROTATION');a='xyz'[i]
   lo=getattr(c,'min_'+a);hi=getattr(c,'max_'+a)
   if key=='Elbow':lo=max(lo,math.radians(10-setup['neutral_flex_deg']));hi=min(hi,math.radians(140-setup['neutral_flex_deg']))
   self.lo.append(lo);self.hi.append(hi);self.base.append(p.rotation_euler[i])
  self.lo=np.array(self.lo);self.hi=np.array(self.hi);self.base=np.array(self.base)
  twist=rig.pose.bones[self.names['TwistDriver']]
  self.twist_local=np.array(twist.parent.bone.matrix_local.inverted()@twist.bone.matrix_local)
  self.twist_basis=np.array(twist.matrix_basis)
  self.refresh()
 def refresh(self):self.parent=np.array(self.rig.pose.bones[self.nodes['Shoulder']['parent']].matrix)
 def fk(self,v):
  matrices={};angles={k:d['angles'].copy() for k,d in self.nodes.items()}
  for (key,i),a in zip(self.params,v):angles[key][i]=a
  for key in self.order:
   d=self.nodes[key];basis=d['fixed'].copy()
   if key in ('Shoulder','Elbow','Forearm','Wrist'):
    basis=np.eye(4);basis[:3,:3]=rotation(angles[key])@np.diag(d['scale']);basis[:3,3]=d['location']
   par=self.parent if key=='Shoulder' else matrices[self.order[self.order.index(key)-1]]
   # Wrist is a direct child of Forearm, HandDriver a direct child of Wrist.
   matrices[key]=par@d['local']@basis
  matrices['TwistDriver']=matrices['Forearm']@self.twist_local@self.twist_basis
  return matrices
 def apply(self,v):
  for (key,i),a in zip(self.params,v):self.rig.pose.bones[self.names[key]].rotation_euler[i]=float(a)

def fit(residual,seed,lo,hi,iterations=75):
 # Large grasp/clearance penalties have a stiff Jacobian. The old diagonal
 # damping overwhelmed the weak motion targets in the constraint nullspace.
 v=np.clip(seed,lo,hi);r=residual(v);cost=float(r@r);lam=1e-7
 for _ in range(iterations):
  J=np.column_stack([(residual(v+np.eye(len(v))[i]*1e-4)-r)/1e-4 for i in range(len(v))]);H=J.T@J
  step=np.linalg.solve(H+np.diag(np.maximum(np.diag(H),1))*lam,-J.T@r)
  trial=np.clip(v+step,lo,hi);rr=residual(trial);c=float(rr@rr)
  if c<cost:
   improvement=cost-c;oldCost=cost;delta=np.linalg.norm(trial-v);v,r,cost=trial,rr,c;lam=max(1e-7,lam*.4)
   if delta<1e-7:break
   if improvement<max(1e-8,oldCost*1e-7) and lam<=1e-7:break
  else:lam=min(1e8,lam*5)
 return v,cost

def fit_projected(residual,seed,lo,hi,iterations=100):
 """Fit on the paired-palm and shaft-channel constraint manifold.

 First three and last residual components are palm closure and source shaft
 channel cosine, scaled by 640000. Actual nonlinear
 closure and native bounds still require the caller's complete equipped guard.
 This is a trial solver, not a proven automatic animation system.
 """
 def constraint(r):return np.r_[r[:3],r[-1]]/640000
 def project(x):
  for _ in range(12):
   rr=residual(x);C=constraint(rr)
   if np.linalg.norm(C)<1e-6:return x,rr
   A=np.column_stack([(constraint(residual(x+np.eye(len(x))[i]*1e-5))-C)/1e-5 for i in range(len(x))])
   free=np.ones(len(x),dtype=bool)
   for _ in range(len(x)):
    if free.sum()<4:return None,None
    correction=np.zeros(len(x));correction[free]=np.linalg.lstsq(A[:,free],-C,rcond=1e-8)[0]
    blocked=((x<=lo+1e-8)&(correction<0))|((x>=hi-1e-8)&(correction>0))
    if not np.any(blocked&free):break
    free[blocked]=False
   x=np.clip(x+correction,lo,hi)
  return None,None
 v=np.clip(seed,lo,hi);r=residual(v);cost=float(r@r)
 for _ in range(iterations):
  J=np.column_stack([(residual(v+np.eye(len(v))[i]*1e-5)-r)/1e-5 for i in range(len(v))])
  A=np.vstack([J[:3],J[-1]])/640000;C=constraint(r)
  U,S,Vt=np.linalg.svd(A,full_matrices=True)
  if S[-1]<1e-8:raise ValueError('Paired-palm closure Jacobian loses rank')
  particular=Vt[:4].T@((-U.T@C)/S)
  N=Vt[4:].T;B=J[3:-1]@N;target=r[3:-1]+J[3:-1]@particular
  H=B.T@B
  free=np.linalg.solve(H+np.eye(H.shape[0])*max(1e-3,float(np.trace(H))*1e-10),-B.T@target)
  step=particular+N@free;step*=min(1,math.radians(12)/max(np.max(np.abs(step)),1e-12))
  accepted=False
  for alpha in (1,.5,.25,.125,.0625,.03125,.015625):
   trial,rr=project(np.clip(v+alpha*step,lo,hi))
   if trial is None:continue
   newcost=float(rr@rr)
   if newcost<cost:
    delta=np.linalg.norm(trial-v);v,r,cost=trial,rr,newcost;accepted=True;break
  if not accepted or delta<1e-7:break
 return v,cost
