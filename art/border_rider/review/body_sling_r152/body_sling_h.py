"""R152H: over-shoulder rifle sling, then chest/underarm torso wrap."""
from pathlib import Path
exec(compile((Path(__file__).resolve().parent/'body_sling_g.py').read_text(),str(Path(__file__).resolve().parent/'body_sling_g.py'),'exec'))
BODY_KNOTS=np.array([[-25,1.935],[0,1.85],[40,1.75],[80,1.70],[120,1.69],[165,1.68],[195,1.68]],float)
def top_tree(objects,world,rot,off):
 points=[];faces=[]
 for name in BODY_NAMES:
  p,t=world(objects[name]);p=(p-off)@rot
  if name.endswith('Upper'):t=t[torso_mask(objects,t)]
  middle=p[t].mean(1);t=t[(middle[:,2]<2.13)&(middle[:,2]>1.83)]
  faces.extend(tuple(int(i)+len(points) for i in face) for face in t);points.extend(p)
 return BVHTree.FromPolygons(points,faces,all_triangles=True)
def top_point(x,y,tree):
 point,n,i,d=tree.ray_cast(Vector((x,y,2.30)),Vector((0,0,-1)),.55)
 if point is None:
  point,n,i,d=tree.find_nearest(Vector((x,y,2.045)));assert d<.08,('Absent shoulder surface',x,y,d)
 return np.array(point)+np.array([0,0,.018]),np.array([0,0,1])
def fit(bottom,axis,rot,off,objects,world,shapes):
 envelope=torso_trees(objects,world,rot,off);top=top_tree(objects,world,rot,off);points=[];normals=[]
 for y in np.linspace(-.035,-.39,25):
  x=-.15+.025*((-.035-y)/.355);p,n=top_point(x,y,top);points.append(p);normals.append(n)
 for theta in np.linspace(-25,195,121):
  z=float(np.interp(theta,BODY_KNOTS[:,0],BODY_KNOTS[:,1]));p,n,s=surface_point(theta,z,envelope);points.append(p+n*.004);normals.append(n)
 points=np.array(points)@rot.T+off;normals=np.array(normals)@rot.T;centers=[bottom+axis*((z-bottom[2])/axis[2]) for z in COLLAR_HEIGHTS];high,low=centers[1].copy(),centers[0].copy()
 for end,body in ((high,points[0]),(low,points[-1])):
  d=body-end;d-=axis*(d@axis);d/=np.linalg.norm(d);end+=d*.027
 shift=rot@np.array([0,.03,0]);upper=[];lower=[]
 for q in np.linspace(0,1,9):upper.append(high*(1-q)+points[0]*q+shift*math.sin(math.pi*q));lower.append(points[-1]*(1-q)+low*q+shift*math.sin(math.pi*q))
 centerline=np.concatenate([np.array(upper)[:-1],points,np.array(lower)[1:]]);normal=np.concatenate([np.repeat(normals[0][None,:],8,axis=0),normals,np.repeat(normals[-1][None,:],8,axis=0)]);vertices,faces=ribbon(centerline,normal,width=.030)
 for section in range(1,len(centerline)-1):
  for corner,b in enumerate((-1,1,1,-1)):
   i=section*4+corner;local=rot.T@(vertices[i]-off)
   if 8<=section<33:
    p,n=top_point(float(local[0]),float(local[1]),top);vertices[i]=rot@(p+n*b*.002)+off
   else:
    z=float(local[2]);radial=local-np.array([0.,-.20,z]);theta=math.degrees(math.atan2(radial[0],-radial[1]))
    if z<envelope['levels'][0] or z>envelope['levels'][-1]:continue
    p,n,s=surface_point(theta,z,envelope);bound=p+n*(.004+b*.002)
    if 33<=section<154:assert np.linalg.norm(bound-np.array([0.,-.20,z]))>.08
    if 33<=section<154 or np.linalg.norm(radial)<np.linalg.norm(bound-np.array([0.,-.20,z])):vertices[i]=rot@bound+off
 rings=[];ringfaces=[]
 for center in centers:
  p,f=shapes.ring(center,axis);offset=len(rings)*len(p);rings.append(p);ringfaces.extend(tuple(int(k)+offset for k in face) for face in f)
 return vertices,faces,np.concatenate(rings),ringfaces,{'upper_latch':high.tolist(),'lower_latch':low.tolist(),'body_points':points.tolist(),'centerline':centerline.tolist(),'torso_wrap_sections':146,'fit':'Semantic torso envelope plus actual shoulder-top rays, no arm or finger edits'}
