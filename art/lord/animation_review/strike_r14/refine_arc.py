"""Continuous monotone Hermite arc targets; keep source-authored body layer separate."""
from pathlib import Path
import json,numpy as np,math
ROOT=Path(__file__).resolve().parent;data=json.loads((ROOT/'targets.json').read_text());META=json.loads((ROOT.parents[1]/'model_edits/r5/manifest.json').read_text())
floor=META['floor_z_m'];neck=META['neck_anchor_z_m'];dh=META['height_delta_m'];factor=1+dh/(neck-floor)
def inverse(p):
 p=np.array(p,float)
 if p[2]>neck+dh:p[2]-=dh
 elif p[2]>floor:p[2]=(p[2]+floor*(factor-1))/factor
 return p
def direction(p,d):
 v=np.array(d,float)
 if floor<p[2]<neck+dh:v[2]/=factor
 return v/np.linalg.norm(v)
def hermite(f,keys):
 t=np.array([k[0] for k in keys]);v=np.array([k[1] for k in keys],float);d=np.diff(v,axis=0)/np.diff(t).reshape((-1,)+(1,)*(v.ndim-1));m=np.zeros_like(v)
 for i in range(1,len(t)-1):
  a,b=d[i-1],d[i];same=a*b>0;w1=2*(t[i+1]-t[i])+(t[i]-t[i-1]);w2=(t[i+1]-t[i])+2*(t[i]-t[i-1])
  m[i]=np.where(same,(w1+w2)/(w1/np.where(a==0,1,a)+w2/np.where(b==0,1,b)),0)
 if f<=t[0]:return v[0]
 if f>=t[-1]:return v[-1]
 i=np.searchsorted(t,f,side='right')-1;h=t[i+1]-t[i];u=(f-t[i])/h
 return (2*u**3-3*u**2+1)*v[i]+(u**3-2*u**2+u)*h*m[i]+(-2*u**3+3*u**2)*v[i+1]+(u**3-u**2)*h*m[i+1]
old=np.array(data['frames'][0]['weapon_world_matrix']);pivot=(old@np.array([0,0,.70,1]))[:3];points={s:np.array(c['desired_palm_world']) for s,c in data['frames'][0]['arms'].items()};widths={s:np.array(c['desired_channel_world']) for s,c in data['frames'][0]['arms'].items()}
for row in data['frames']:
 f=row['frame'];a=math.radians(float(hermite(f,[(0,0),(8,0),(19,80),(34,183),(43,192),(75,94),(84,94)])))
 p=hermite(f,[(0,pivot),(8,pivot),(19,(.18,-.40,1.35)),(34,(.24,-.18,1.13)),(43,(.24,-.16,1.10)),(75,(.18,.01,1.16)),(84,(.18,.01,1.16))])
 R=np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]]);W=old.copy();W[:3,:3]=R@old[:3,:3];W[:3,3]=p-W[:3,:3]@np.array([0,0,.70]);delta=W@np.linalg.inv(old)
 row['weapon_world_matrix']=W.tolist()
 for s,c in row['arms'].items():
  target=(delta@np.r_[points[s],1])[:3];width=R@widths[s];c['desired_palm_world']=target.tolist();c['desired_channel_world']=(width/np.linalg.norm(width)).tolist();c['target_palm_rig_preheight']=inverse(target).tolist();c['target_shaft_rig_preheight']=direction(target,width).tolist()
data['arc_interpolation']='Monotone Hermite shared slopes through the high arc; no intermediate stop at f19'
(ROOT/'targets.json').write_text(json.dumps(data,indent=2));print('arc continuity refined; original entry retained')
