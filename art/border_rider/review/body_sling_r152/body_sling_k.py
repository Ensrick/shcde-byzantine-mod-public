"""R152K: split the band across its width and bridge sharp garment corners."""
from pathlib import Path
exec(compile((Path(__file__).resolve().parent/'body_sling_j.py').read_text(),str(Path(__file__).resolve().parent/'body_sling_j.py'),'exec'))
_base_fit=fit
def fit(bottom,axis,rot,off,objects,world,shapes):
 p,f,rp,rf,info=_base_fit(bottom,axis,rot,off,objects,world,shapes);rows=p.reshape(-1,4,3);points=[];faces=[];hull=_last_envelope['top']
 for section,row in enumerate(rows):
  expanded=[row[0],row[1],(row[1]+row[2])/2,row[2],row[3],(row[3]+row[0])/2]
  for j,point in enumerate(expanded):
   point=point.copy()
   if section not in (0,len(rows)-1):
    local=rot.T@(point-off);near,n,i,d=hull.find_nearest(Vector(local));n=np.array(n);near=np.array(near)
    if n@(near-np.array([0,-.20,1.85]))<0:n=-n
    if (local-near)@n<.020:point=rot@(near+n*.023)+off
   points.append(point)
 for section in range(len(rows)-1):
  for j in range(6):faces.append((section*6+j,(section+1)*6+j,(section+1)*6+(j+1)%6,section*6+(j+1)%6))
 faces.extend((tuple(reversed(range(6))),tuple((len(rows)-1)*6+j for j in range(6))))
 info['cross_section_vertices']=6;return np.array(points),faces,rp,rf,info
