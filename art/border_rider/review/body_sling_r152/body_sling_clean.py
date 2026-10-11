"""Coherent ribbon from the fitted centerline; never project corners separately."""
from pathlib import Path
exec(compile((Path(__file__).resolve().parent/'body_sling_shoulder.py').read_text(),str(Path(__file__).resolve().parent/'body_sling_shoulder.py'),'exec'))
_seed=fit
def fit(bottom,axis,rot,off,objects,world,shapes):
 p,f,rp,rf,info=_seed(bottom,axis,rot,off,objects,world,shapes)
 raw=np.array(info['centerline']);count=(len(raw)-1)*4+1;centers=[];normals=[];hull=_last_envelope['top']
 for i in range(count):
  at=min(len(raw)-2,i//4);q=i/4-at;c=raw[at]*(1-q)+raw[at+1]*q;local=rot.T@(c-off);near,n,j,d=hull.find_nearest(Vector(local));near=np.array(near);n=np.array(n)
  if n@(near-np.array([0,-.20,1.85]))<0:n=-n
  # Only the actual body wrap is fitted; preserve both free attachment spans.
  if 32<=i<=612 and (local-near)@n<.020:local=near+n*.020
  centers.append(rot@local+off);normals.append(rot@n)
 centers=np.array(centers);normals=np.array(normals);points=[];faces=[];previous=np.array([1.,0,0])
 for i,c in enumerate(centers):
  tangent=None
  for distance in (1,2,4,8,16):
   v=centers[min(i+distance,count-1)]-centers[max(0,i-distance)]
   if np.linalg.norm(v)>1e-8:tangent=v/np.linalg.norm(v);break
  assert tangent is not None,'Collapsed path has no safe ribbon frame'
  width=np.cross(tangent,normals[i])
  if np.linalg.norm(width)<1e-5:width=previous-tangent*(previous@tangent)
  assert np.linalg.norm(width)>1e-8,'Absent safe strap width'
  width/=np.linalg.norm(width)
  if width@previous<0:width=-width
  previous=width;n=np.cross(width,tangent);n/=np.linalg.norm(n)
  for w,h in ((-1,-1),(1,-1),(1,0),(1,1),(-1,1),(-1,0)):points.append(c+width*w*.0125+n*h*.0015)
 for i in range(count-1):
  for j in range(6):faces.append((i*6+j,(i+1)*6+j,(i+1)*6+(j+1)%6,i*6+(j+1)%6))
 faces.extend((tuple(reversed(range(6))),tuple((count-1)*6+j for j in range(6))))
 result=np.array(points);assert np.all(np.isfinite(result))
 info.update({'coherent_centerline_band':True,'width_m':.025,'thickness_m':.003,'surface_center_clearance_m':.020})
 return result,faces,rp,rf,info
