"""R152M: bounded millimeter clearance from the existing sleeve surface."""
from pathlib import Path
exec(compile((Path(__file__).resolve().parent/'body_sling_l.py').read_text(),str(Path(__file__).resolve().parent/'body_sling_l.py'),'exec'))
_shaped_fit=fit
def fit(bottom,axis,rot,off,objects,world,shapes):
 p,f,rp,rf,info=_shaped_fit(bottom,axis,rot,off,objects,world,shapes);body,tri=world(objects['BR_R89_Display_Warrior_Part_Upper']);tree=BVHTree.FromPolygons(body,tri,all_triangles=True);maximum=0.
 for i in range(6,len(p)-6):
  near,n,j,d=tree.find_nearest(Vector(p[i]));near=np.array(near);n=np.array(n);signed=float((p[i]-near)@n)
  if d<.020 and signed<.0045:
   moved=near+n*.005;maximum=max(maximum,float(np.linalg.norm(moved-p[i])));p[i]=moved
 info['max_local_sleeve_clearance_push_m']=maximum;return p,f,rp,rf,info
