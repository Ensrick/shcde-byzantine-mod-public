"""Two shaft collars and a continuous leather ribbon over the captured torso.

The torso wrap is surface-fitted to the original visible upper outfit and cape.
It is an explicit keyed fit, not a cloth-physics claim or a change to the actor.
"""
import math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

BODY_NAMES=('BR_R89_Display_Warrior_Part_Upper','BR_R89_Loop_Fitted_Cloth')
COLLAR_HEIGHTS=(1.36,2.17)
BODY_KNOTS=np.array([[-145,2.075],[-110,2.09],[-75,2.065],[-35,1.99],[0,1.90],[40,1.80],[80,1.72],[120,1.70],[165,1.69],[195,1.68]],float)

def torso_trees(objects,world,rot,off):
 trees=[]
 for name in BODY_NAMES:
  points,tris=world(objects[name]);points=(points-off)@rot
  # Original upper mesh also contains sleeves. Restrict this projection to the
  # torso/shoulder envelope so a raised bow arm cannot steal the wrap.
  mid=points[tris].mean(1);mask=(abs(mid[:,0])<.315)&(mid[:,2]>1.56)&(mid[:,2]<2.19)
  trees.append(BVHTree.FromPolygons(points,tris[mask],all_triangles=True))
 return trees

def surface_point(theta,z,trees):
 angle=math.radians(theta);direction=np.array([math.sin(angle),-math.cos(angle),0]);center=np.array([0.,-.20,z]);origin=center+direction*.90;hits=[]
 for tree in trees:
  p,n,i,d=tree.ray_cast(Vector(origin),Vector(-direction),1.05)
  if p is not None and float((np.array(p)-center)@direction)>0:
   hits.append((float((np.array(p)-center)@direction),np.array(p),np.array(n)))
 if hits:
  _,p,n=max(hits,key=lambda q:q[0])
 else:
  target=center+direction*.245;near=[]
  for tree in trees:
   p,n,i,d=tree.find_nearest(Vector(target))
   if p is not None:near.append((d,np.array(p),np.array(n)))
  _,p,n=min(near,key=lambda q:q[0])
 if n@direction<0:n=-n
 n/=np.linalg.norm(n)
 return p+n*.010,n,p

def ribbon(points,normals,width=.036,thickness=.004):
 points=np.array(points);normals=np.array(normals);vertices=[];faces=[]
 for i,p in enumerate(points):
  tangent=points[min(i+1,len(points)-1)]-points[max(0,i-1)];tangent/=np.linalg.norm(tangent)
  side=np.cross(tangent,normals[i])
  if np.linalg.norm(side)<1e-8:side=np.cross(tangent,[0,1,0])
  side/=np.linalg.norm(side);normal=np.cross(side,tangent);normal/=np.linalg.norm(normal)
  for a,b in ((-1,-1),(-1,1),(1,1),(1,-1)):vertices.append(p+side*a*width/2+normal*b*thickness/2)
 for i in range(len(points)-1):
  for j in range(4):faces.append((i*4+j,(i+1)*4+j,(i+1)*4+(j+1)%4,i*4+(j+1)%4))
 faces.extend(((3,2,1,0),tuple((len(points)-1)*4+j for j in range(4))))
 return np.array(vertices),faces

def fit(bottom,axis,rot,off,objects,world,shapes):
 trees=torso_trees(objects,world,rot,off);localpoints=[];localnormals=[];surfaces=[]
 for theta in np.linspace(BODY_KNOTS[0,0],BODY_KNOTS[-1,0],73):
  z=float(np.interp(theta,BODY_KNOTS[:,0],BODY_KNOTS[:,1]));p,n,s=surface_point(theta,z,trees);localpoints.append(p);localnormals.append(n);surfaces.append(s)
 points=np.array(localpoints)@rot.T+off;normals=np.array(localnormals)@rot.T
 centers=[bottom+axis*((z-bottom[2])/axis[2]) for z in COLLAR_HEIGHTS]
 # Ends run from actual collars to the body ribbon. The lower run is behind
 # the back, not a shortcut through the chest. Six points keep topology fixed.
 high,low=centers[1].copy(),centers[0].copy()
 for end,body in ((high,points[0]),(low,points[-1])):
  direction=body-end;direction-=axis*(direction@axis);direction/=np.linalg.norm(direction);end+=direction*.027
 shift=rot@np.array([0,.030,0]);upper=[];lower=[]
 for t in np.linspace(0,1,9):
  upper.append(high*(1-t)+points[0]*t+shift*math.sin(math.pi*t))
  lower.append(points[-1]*(1-t)+low*t+shift*math.sin(math.pi*t))
 centerline=np.concatenate([np.array(upper)[:-1],points,np.array(lower)[1:]])
 normal=np.concatenate([np.repeat(normals[0][None,:],8,axis=0),normals,np.repeat(normals[-1][None,:],8,axis=0)])
 vertices,faces=ribbon(centerline,normal);rings=[];ringfaces=[]
 for center in centers:
  p,f=shapes.ring(center,axis);offset=len(rings)*len(p);rings.append(p);ringfaces.extend(tuple(k+offset for k in face) for face in f)
 return vertices,faces,np.concatenate(rings),ringfaces,{'upper_latch':high.tolist(),'lower_latch':low.tolist(),'body_points':points.tolist(),'body_surfaces':(np.array(surfaces)@rot.T+off).tolist(),'centerline':centerline.tolist(),'torso_wrap_sections':73,'cloth_offset_m':.010}
