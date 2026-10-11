"""R152J: fitted shoulder offsets follow the actual exterior normal at edges."""
from pathlib import Path
exec(compile((Path(__file__).resolve().parent/'body_sling_i.py').read_text(),str(Path(__file__).resolve().parent/'body_sling_i.py'),'exec'))
def top_point(x,y,tree):
 point,n,i,d=tree.ray_cast(Vector((x,y,2.30)),Vector((0,0,-1)),.55)
 if point is None:
  point,n,i,d=tree.find_nearest(Vector((x,y,2.045)));assert d<.08,('Absent shoulder',x,y,d)
 point=np.array(point);n=np.array(n)
 if n@(point-np.array([0,-.20,1.85]))<0:n=-n
 n/=np.linalg.norm(n);return point+n*.023,n
