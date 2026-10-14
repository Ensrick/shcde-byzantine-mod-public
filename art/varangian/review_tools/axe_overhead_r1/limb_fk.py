"""Bounded FK fitting using NumPy; no unbounded bone-matrix writes."""
import json,math
from pathlib import Path
import numpy as np
data={}
def euler(v):
 x,y,z=v;cx,sx=np.cos(x),np.sin(x);cy,sy=np.cos(y),np.sin(y);cz,sz=np.cos(z),np.sin(z)
 return np.array([[cz*cy,cz*sy*sx-sz*cx,cz*sy*cx+sz*sx],[sz*cy,sz*sy*sx+cz*cx,sz*sy*cx-cz*sx],[-sy,cy*sx,cy*cx]])
def rigid(r):
 m=np.eye(4);m[:3,:3]=r;return m
def logrot(r):
 angle=np.arccos(np.clip((np.trace(r)-1)/2,-1,1));v=np.array([r[2,1]-r[1,2],r[0,2]-r[2,0],r[1,0]-r[0,1]])
 return v*.5 if angle<1e-5 else v*angle/(2*np.sin(angle))
class Limb:
 def __init__(self,key):
  self.key=key;d=data['native'][key];self.setup=d['setup'];self.raw=d['bones'];self.rest={n:np.array(v['rest']) for n,v in self.raw.items()}
  self.static={n:np.array(m) for n,m in d['parent_pose'].items()}
  self.keys=['Proximal','Hinge']+(['Twist'] if key.startswith('arm') else [])+['End']
  self.indices={};self.lo=[];self.hi=[]
  for k in self.keys:
   low,high=self.setup['limits_deg'][k];self.indices[k]=[]
   for axis,(a,b) in enumerate(zip(low,high)):
    if a!=b:self.indices[k].append((axis,len(self.lo)));self.lo.append(math.radians(a));self.hi.append(math.radians(b))
  self.lo=np.array(self.lo);self.hi=np.array(self.hi);self.size=len(self.lo)
  self.local={}
  for n,v in self.raw.items():
   p=v['parent'];pr=self.rest[p] if p in self.rest else np.array(data['original_rest'][p])
   self.local[n]=np.linalg.inv(pr)@self.rest[n]
 def fk(self,v):
  result=dict(self.static);names=self.setup['controls'];rotation={}
  for k,inds in self.indices.items():
   xyz=np.zeros(3)
   for axis,i in inds:xyz[axis]=v[i]
   rotation[names[k]]=rigid(euler(xyz))
  def get(n):
   if n in result:return result[n]
   if n==self.setup['originals'][2]:result[n]=get(names['EndDriver']);return result[n]
   p=self.raw[n]['parent'];result[n]=get(p)@self.local[n]@rotation.get(n,np.eye(4));return result[n]
  for n in self.raw:get(n)
  return result
 def values(self,v):
  values={k:[0.,0.,0.] for k in self.keys}
  for k,inds in self.indices.items():
   for axis,i in inds:values[k][axis]=math.degrees(v[i])
  return dict(proximal=values['Proximal'],flex=self.setup['rest_flex_deg']+values['Hinge'][0],
   twist=values.get('Twist',[0,0,0])[1],end=values['End'])
def fit(fun,start,lo,hi,iterations=180):
 x=np.clip(start,lo+1e-7,hi-1e-7);lam=.01;eps=1e-5
 for it in range(iterations):
  r=fun(x);cost=r@r;columns=[]
  for j in range(len(x)):
   y=x.copy();y[j]+=eps;columns.append((fun(y)-r)/eps)
  jac=np.array(columns).T;gradient=jac.T@r
  if np.max(abs(gradient))<1e-7:break
  h=jac.T@jac
  step=np.linalg.solve(h+np.diag(np.maximum(np.diag(h),1))*lam,-gradient)
  y=np.clip(x+step,lo+1e-7,hi-1e-7);new=fun(y);newcost=new@new
  if newcost<cost:
   if np.linalg.norm(y-x)<1e-8:x=y;break
   x=y;lam=max(1e-6,lam*.5)
  else:lam=min(1e8,lam*5)
 return x,float(fun(x)@fun(x))
