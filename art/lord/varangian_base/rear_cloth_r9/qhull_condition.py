"""Pure isolated SciPy/Qhull boundary; no Blender or body modifications."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,sys.argv[-3])
import numpy as np,scipy
from scipy.spatial import ConvexHull
src=Path(sys.argv[-2]);out=Path(sys.argv[-1]);assert not out.exists()
points=np.load(src)['integer_grid'];hull=ConvexHull(points.astype(float))
ids=hull.vertices;remap={int(i):j for j,i in enumerate(ids)}
vertices=points[ids].astype(float);triangles=np.array([[remap[int(i)] for i in face] for face in hull.simplices],dtype=np.int32)
center=vertices.mean(0)
for face in triangles:
    a,b,c=vertices[face]
    if np.dot(np.cross(b-a,c-a),(a+b+c)/3-center)<0:face[1],face[2]=face[2],face[1]
cross=np.cross(vertices[triangles[:,1]]-vertices[triangles[:,0]],vertices[triangles[:,2]]-vertices[triangles[:,0]])
assert (np.linalg.norm(cross,axis=1)>.1).all()
np.savez_compressed(out,vertices=vertices,triangles=triangles)
binary=next((Path(scipy.__file__).parent/'spatial').glob('_qhull*.pyd'))
out.with_suffix('.json').write_text(json.dumps(dict(scipy=scipy.__version__,numpy=np.__version__,qhull_binary=str(binary),qhull_binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),input_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),vertices=len(vertices),triangles=len(triangles),options='default triangulation; no random joggle'),indent=2))
