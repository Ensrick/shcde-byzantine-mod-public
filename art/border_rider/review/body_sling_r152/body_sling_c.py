"""R152C: radial outer envelope avoids tilted face-normal layer shortcuts."""
from pathlib import Path
exec(compile((Path(__file__).resolve().parent/'body_sling_b.py').read_text(),str(Path(__file__).resolve().parent/'body_sling_b.py'),'exec'))
def torso_trees(objects,world,rot,off):
 trees=[]
 for name in BODY_NAMES:
  points,tris=world(objects[name]);points=(points-off)@rot;mid=points[tris].mean(1)
  mask=(mid[:,2]>1.50)&(mid[:,2]<2.22)
  if name.endswith('Upper'):mask&=(abs(mid[:,0])<.44)
  trees.append(BVHTree.FromPolygons(points,tris[mask],all_triangles=True))
 return trees
def surface_point(theta,z,trees):
 angle=math.radians(theta);direction=np.array([math.sin(angle),-math.cos(angle),0]);center=np.array([0.,-.20,z]);origin=center+direction*1.;hits=[]
 for tree in trees:
  p,n,i,d=tree.ray_cast(Vector(origin),Vector(-direction),1.15)
  if p is not None and float((np.array(p)-center)@direction)>0:hits.append((float((np.array(p)-center)@direction),np.array(p)))
 if hits:_,p=max(hits,key=lambda q:q[0])
 else:
  near=[];target=center+direction*.26
  for tree in trees:
   p,n,i,d=tree.find_nearest(Vector(target))
   if p is not None:near.append((d,np.array(p)))
  _,p=min(near,key=lambda q:q[0]);direction=p-np.array([0.,-.20,p[2]]);direction[2]=0;direction/=np.linalg.norm(direction)
 return p+direction*.014,direction,p
