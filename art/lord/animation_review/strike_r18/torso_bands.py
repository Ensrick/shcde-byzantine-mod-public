"""Conservative closed torso-band prisms; diagnostics only until validated.

Each prism contains the XY convex hull of every clipped armor triangle in its
height band, extruded over the entire band. No raw mesh holes or empty BVHs.
"""
import numpy as np
from mathutils.bvhtree import BVHTree

def clipped(poly,z,bound,greater):
 out=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  da=float(a@z-bound);db=float(b@z-bound);ina=da>=-1e-9 if greater else da<=1e-9;inb=db>=-1e-9 if greater else db<=1e-9
  if ina:out.append(a)
  if ina!=inb:out.append(a+(b-a)*da/(da-db))
 return out

def convex2(points):
 points=sorted(set(map(tuple,points)))
 def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
 low=[];high=[]
 for collection,sequence in ((low,points),(high,points[::-1])):
  for p in sequence:
   while len(collection)>=2 and cross(collection[-2],collection[-1],p)<=1e-12:collection.pop()
   collection.append(p)
 return np.array(low[:-1]+high[:-1])

def build(tv,tt,up,bands=12):
 z=np.array(up,dtype=float);z/=np.linalg.norm(z)
 x=np.cross([0,1,0],z);x/=np.linalg.norm(x);y=np.cross(z,x);basis=np.column_stack((x,y,z));local=tv@basis;h=local[:,2]
 limits=np.linspace(h.min()-.0001,h.max()+.0001,bands+1);result=[];covered=set()
 for loz,hiz in zip(limits[:-1],limits[1:]):
  ids=np.where((h[tt].max(axis=1)>=loz)&(h[tt].min(axis=1)<=hiz))[0];points=[]
  for i in ids:
   poly=clipped([local[j] for j in tt[i]],np.array((0,0,1)),loz,True)
   poly=clipped(poly,np.array((0,0,1)),hiz,False) if poly else []
   points.extend(poly);covered.add(int(i))
  points=np.array(points);shape=convex2(points[:,:2]);count=len(shape);assert count>=3
  vertices=np.vstack([np.column_stack((shape,np.full(count,loz))),np.column_stack((shape,np.full(count,hiz)))])@basis.T
  faces=[list(range(count-1,-1,-1)),list(range(count,2*count))]+[[i,(i+1)%count,(i+1)%count+count,i+count] for i in range(count)]
  normals=[];offsets=[]
  for face in faces:
   a,b,c=vertices[face[:3]];n=np.cross(b-a,c-a);n/=np.linalg.norm(n);normals.append(n);offsets.append(float(n@a))
  normals=np.array(normals);offsets=np.array(offsets)
  assert np.max((points@basis.T)@normals.T-offsets)<1e-7,'Prism misses clipped triangle'
  tree=BVHTree.FromPolygons(vertices.tolist(),faces)
  result.append((tree,normals,offsets))
 assert len(covered)==len(tt) and len(result)==bands
 return result
