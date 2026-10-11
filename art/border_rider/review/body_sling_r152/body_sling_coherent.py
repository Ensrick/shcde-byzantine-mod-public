"""Keep a coherent rectangular band instead of projecting its corners separately."""
from pathlib import Path
exec(compile((Path(__file__).resolve().parent/'body_sling_shoulder.py').read_text(),str(Path(__file__).resolve().parent/'body_sling_shoulder.py'),'exec'))
_fit_seed=fit
def fit(bottom,axis,rot,off,objects,world,shapes):
 p,f,rp,rf,info=_fit_seed(bottom,axis,rot,off,objects,world,shapes)
 centers=p.reshape(-1,6,3).mean(1);local=(centers-off)@rot;hull=_last_envelope['top'];normals=[]
 for i,c in enumerate(local):
  near,n,j,d=hull.find_nearest(Vector(c));near=np.array(near);n=np.array(n)
  if n@(near-np.array([0,-.20,1.85]))<0:n=-n
  if 0<i<len(local)-1 and (c-near)@n<.039:local[i]=near+n*.040
  normals.append(n)
 centers=local@rot.T+off;normals=np.array(normals)@rot.T;out=[];faces=[]
 for i,c in enumerate(centers):
  tangent=centers[min(i+1,len(centers)-1)]-centers[max(0,i-1)];tangent/=np.linalg.norm(tangent)
  n=normals[i];width=np.cross(tangent,n);width/=np.linalg.norm(width);n=np.cross(width,tangent);n/=np.linalg.norm(n)
  # Top surface, two sides, bottom; the middle points split the broad faces.
  for w,h in ((-1,-1),(1,-1),(1,0),(1,1),(-1,1),(-1,0)):out.append(c+width*w*.015+n*h*.002)
 for i in range(len(centers)-1):
  for j in range(6):faces.append((i*6+j,(i+1)*6+j,(i+1)*6+(j+1)%6,i*6+(j+1)%6))
 faces.extend((tuple(reversed(range(6))),tuple((len(centers)-1)*6+j for j in range(6))))
 info.update({'coherent_band':True,'envelope_center_clearance_m':.040});return np.array(out),faces,rp,rf,info
