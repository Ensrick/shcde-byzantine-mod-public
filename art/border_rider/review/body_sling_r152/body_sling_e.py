"""R152E: continuous convex garment envelope, instead of jumping face hits."""
from pathlib import Path
exec(compile((Path(__file__).resolve().parent/'body_sling_d.py').read_text(),str(Path(__file__).resolve().parent/'body_sling_d.py'),'exec'))
def hull2(points):
 points=sorted(set(tuple(p) for p in np.round(points,7)))
 def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
 lo=[];hi=[]
 for p in points:
  while len(lo)>1 and cross(lo[-2],lo[-1],p)<=0:lo.pop()
  lo.append(p)
 for p in reversed(points):
  while len(hi)>1 and cross(hi[-2],hi[-1],p)<=0:hi.pop()
  hi.append(p)
 return np.array(lo[:-1]+hi[:-1])
def torso_trees(objects,world,rot,off):
 sections=[]
 for name in BODY_NAMES:
  p,t=world(objects[name]);p=(p-off)@rot;tri=p[t];middle=tri.mean(1)
  if name.endswith('Upper'):
   tri=tri[(abs(middle[:,0])<.38)&(middle[:,1]>-.52)&(middle[:,1]<.18)]
  sections.append(tri)
 triangles=np.concatenate(sections);a=triangles.reshape(-1,3);b=triangles[:,[1,2,0]].reshape(-1,3);den=b[:,2]-a[:,2];profiles=[];levels=np.arange(1.73,2.101,.01)
 for z in levels:
  t=np.divide(z-a[:,2],den,out=np.full(len(a),2.),where=abs(den)>1e-9);mask=(t>=0)&(t<=1);points=a[mask,:2]+(b-a)[mask,:2]*t[mask,None];assert len(points)>3,(z,len(points));profiles.append(hull2(points))
 return {'profiles':profiles,'levels':levels}
def radius(poly,direction):
 origin=np.array([0.,-.20]);a=poly-origin;b=np.roll(poly,-1,axis=0)-origin;edge=b-a;den=direction[0]*edge[:,1]-direction[1]*edge[:,0];cross=a[:,0]*edge[:,1]-a[:,1]*edge[:,0];r=np.divide(cross,den,out=np.full(len(a),-1.),where=abs(den)>1e-10);u=np.divide(a[:,0]*direction[1]-a[:,1]*direction[0],den,out=np.full(len(a),-1.),where=abs(den)>1e-10);valid=(r>0)&(u>=-1e-6)&(u<=1+1e-6);assert np.any(valid),'Missing hull radial intersection';return float(max(r[valid]))
def surface_point(theta,z,trees):
 angle=math.radians(theta);direction=np.array([math.sin(angle),-math.cos(angle),0]);levels=trees['levels'];i=int(np.clip(np.searchsorted(levels,z)-1,0,len(levels)-2));r=max(radius(trees['profiles'][i],direction[:2]),radius(trees['profiles'][i+1],direction[:2]));surface=np.array([0.,-.20,z])+direction*r
 return surface+direction*.012,direction,surface
