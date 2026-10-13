"""Actual glove triangle-plane sections; no convex-body guesses."""
import numpy as np
def section(v,tri,w,d,station):
 t=(v-w)@d;points=[]
 for q in tri:
  tt=t[q]-station
  if tt.min()>0 or tt.max()<0:continue
  for i,j in zip(q,np.roll(q,-1)):
   x,y=t[i]-station,t[j]-station
   if x*y<0:points.append(v[i]+(v[j]-v[i])*(-x/(y-x)))
 return np.unique(np.round(points,7),axis=0)
def hull(points):
 p=sorted(set(map(tuple,points)))
 def cross(a,b,c):return np.cross(np.array(b)-a,np.array(c)-a)
 lo=[];hi=[]
 for q in p:
  while len(lo)>1 and cross(lo[-2],lo[-1],q)<=0:lo.pop()
  lo.append(q)
 for q in reversed(p):
  while len(hi)>1 and cross(hi[-2],hi[-1],q)<=0:hi.pop()
  hi.append(q)
 return np.array(lo[:-1]+hi[:-1])
if __name__=='__main__':
 from pathlib import Path
 import json
 H=Path(__file__).resolve().parent;z=np.load(H/'surface_inventory.npz');data=json.loads((H/'boundary_components.json').read_text(encoding='utf-8'));report=json.loads((H/'surface_inventory.json').read_text(encoding='utf-8'));w=np.array(report['axis']['wrist']);d=np.array(report['axis']['direction']);b=np.array(data['basis'])
 rows=[]
 for station in [0,.005,.010,.015,.020,.030]:
  p=section(z['hand_world'],z['hand_tri'],w,d,station);local=(p-w)@b;h=hull(local[:,1:]);center=(h.min(0)+h.max(0))/2
  rows.append({'station':station,'points':len(p),'bounds':[local.min(0).tolist(),local.max(0).tolist()],'center_radial':center.tolist(),'hull':h.tolist()})
 (H/'glove_sections.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
 print([{k:v for k,v in r.items() if k!='hull'} for r in rows])
