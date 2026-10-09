"""Mesh-derived border data for 3D shaders; original painted symbols stay untouched."""
import json,hashlib,argparse
from pathlib import Path
from collections import defaultdict
import numpy as np
from PIL import Image
H=Path(__file__).resolve().parent;R=H.parents[2]
ap=argparse.ArgumentParser();ap.add_argument('boundary',type=Path);a=ap.parse_args()
j=json.loads(a.boundary.read_text());adj=defaultdict(list)
for x,y in j['edges']:adj[x].append(y);adj[y].append(x)
assert all(len(v)==2 for v in adj.values())
unused=set(adj);loops=[]
while unused:
 start=next(iter(unused));cur=start;prev=None;loop=[]
 while cur not in loop:
  loop.append(cur);unused.discard(cur);nxt=next(v for v in adj[cur] if v!=prev);prev,cur=cur,nxt
 assert cur==start
 co=np.array([[j['points'][i][0],j['points'][i][2]] for i in loop]);area=abs(np.sum(co[:,0]*np.roll(co[:,1],-1)-co[:,1]*np.roll(co[:,0],-1)))/2
 loops.append((area,co))
area,co=max(loops,key=lambda x:x[0]);assert area>.1
w,h=1024,2048
x=(np.arange(w,dtype=np.float32)+.5)/w*.521019608-.260509759
z=(1-(np.arange(h,dtype=np.float32)+.5)/h)*1.163746745-.815146685
xx,zz=np.meshgrid(x,z);distance=np.full((h,w),100,dtype=np.float32);inside=np.zeros((h,w),dtype=bool)
for p,q in zip(co,np.roll(co,-1,axis=0)):
 dx,dz=q-p;t=np.clip(((xx-p[0])*dx+(zz-p[1])*dz)/(dx*dx+dz*dz),0,1)
 distance=np.minimum(distance,np.sqrt((xx-p[0]-t*dx)**2+(zz-p[1]-t*dz)**2))
 if abs(dz)>1e-12:inside^=((p[1]>zz)!=(q[1]>zz))&(xx<(q[0]-p[0])*(zz-p[1])/dz+p[0])
# Fixed physical inset/width, not a stretched outline from a donor shield.
aa=.0008;border=np.clip((distance-.010)/aa,0,1)*np.clip((.030-distance)/aa,0,1)*inside
out=H/'data';out.mkdir(exist_ok=True);receipts=[]
for key in ['flower_border','crescent_star']:
 src=R/'art/vanguard/appearance_r125/artwork'/(key+'.png');im=np.array(Image.open(src).convert('RGBA'));assert im.shape==(h,w,4)
 unseen=im[:,:,3]>0;components=[]
 for y,k in zip(*np.nonzero(unseen)):
  if not unseen[y,k]:continue
  todo=[(int(y),int(k))];unseen[y,k]=False;points=[]
  while todo:
   yy,xx0=todo.pop();points.append((yy,xx0))
   for ny,nx in [(yy-1,xx0),(yy+1,xx0),(yy,xx0-1),(yy,xx0+1)]:
    if 0<=ny<h and 0<=nx<w and unseen[ny,nx]:unseen[ny,nx]=False;todo.append((ny,nx))
  components.append(points)
 # Border is the sole component spanning nearly the full source height.
 borders=[p for p in components if max(y for y,x in p)-min(y for y,x in p)>h*.85];assert len(borders)==1
 center=np.zeros((h,w),dtype=np.uint8)
 for p in components:
  if p is borders[0]:continue
  yy,xx0=zip(*p);center[np.array(yy),np.array(xx0)]=255
 assert center.sum()>10000000
 data=np.zeros((h,w,4),dtype=np.uint8);data[:,:,0]=center;data[:,:,1]=np.rint(border*255).astype(np.uint8);data[:,:,3]=255
 target=out/(key+'_geometry_fields.png');Image.fromarray(data).save(target)
 receipts.append(dict(key=key,source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),data_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),original_symbol_pixels=int((center>0).sum()),removed_border_pixels=len(borders[0])))
(H/'data_receipt.json').write_text(json.dumps(dict(boundary_edges=len(co),boundary_area_m2=area,border_outer_inset_m=.010,border_inner_inset_m=.030,patterns=receipts),indent=2)+'\n')
print('R132 geometry fields; original symbol pixels retained, original border separated')
