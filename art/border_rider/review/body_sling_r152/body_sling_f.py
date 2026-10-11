"""R152F: underarm body wrap and garment-clearing lower tether."""
from pathlib import Path
code=(Path(__file__).resolve().parent/'body_sling_e.py').read_text()
assert code.count('np.arange(1.73,2.101,.01)')==1
code=code.replace('np.arange(1.73,2.101,.01)','np.arange(1.50,2.101,.01)')
code=code.replace("assert len(points)>3,(z,len(points));profiles.append(hull2(points))", "profiles.append(hull2(points) if len(points)>3 else np.empty((0,2)))")
exec(compile(code,str(Path(__file__).resolve().parent/'body_sling_e.py'),'exec'))
BODY_KNOTS=np.array([[-145,2.015],[-110,2.035],[-75,2.015],[-35,1.935],[0,1.85],[40,1.75],[80,1.70],[120,1.69],[165,1.68],[195,1.68]],float)
COLLAR_HEIGHTS=(1.50,2.17)
def radius(poly,direction):
 if len(poly)<3:return 0.
 origin=np.array([0.,-.20]);a=poly-origin;b=np.roll(poly,-1,axis=0)-origin;edge=b-a;den=direction[0]*edge[:,1]-direction[1]*edge[:,0];cross=a[:,0]*edge[:,1]-a[:,1]*edge[:,0];r=np.divide(cross,den,out=np.full(len(a),-1.),where=abs(den)>1e-10);u=np.divide(a[:,0]*direction[1]-a[:,1]*direction[0],den,out=np.full(len(a),-1.),where=abs(den)>1e-10);valid=(r>0)&(u>=-1e-6)&(u<=1+1e-6)
 # An open cape hem has no obstruction on some rays below the torso. Only
 # free tether portions may use this absence; body wrap regions require size.
 return float(max(r[valid])) if np.any(valid) else 0.
def fit_edges(vertices,rot,off,trees,sections):
 result=vertices.copy()
 for section in range(len(vertices)//4):
  if section in (0,len(vertices)//4-1):continue
  for corner,b in enumerate((-1,1,1,-1)):
   index=section*4+corner;local=rot.T@(result[index]-off);radial=local-np.array([0.,-.20,local[2]]);theta=math.degrees(math.atan2(radial[0],-radial[1]));z=float(local[2])
   if z<trees['levels'][0] or z>trees['levels'][-1]:continue
   point,n,surface=surface_point(theta,z,trees);bound=point+n*(.006+b*.002)
   if 8<=section<8+sections:assert np.linalg.norm(bound-np.array([0.,-.20,z]))>.08,'Empty body wrap region'
   if 8<=section<8+sections or np.linalg.norm(radial)<np.linalg.norm(bound-np.array([0.,-.20,z])):result[index]=rot@bound+off
 return result
