"""Offline convex construction; requires isolated SciPy, never changes a scene."""
import sys, json, hashlib
from pathlib import Path
import numpy as np
folder=Path(sys.argv[1])
sys.path.insert(0,str(folder.parent/'private_analysis_deps'))
from scipy.spatial import ConvexHull
source=folder/'source_cloud.npz'
d=np.load(source)
h=ConvexHull(d['points'])
indices=h.vertices
vertices=d['points'][indices]
mapping={int(index):i for i,index in enumerate(indices)}
faces=np.array([[mapping[int(j)] for j in face] for face in h.simplices],dtype=np.int32)
center=vertices.mean(0)
a,b,c=vertices[faces[:,0]],vertices[faces[:,1]],vertices[faces[:,2]]
normals=np.cross(b-a,c-a)
flips=np.einsum('ij,ij->i',center-a,normals)>0
faces[flips]=faces[flips][:,[0,2,1]]
a,b,c=vertices[faces[:,0]],vertices[faces[:,1]],vertices[faces[:,2]]
normals=np.cross(b-a,c-a);normals/=np.linalg.norm(normals,axis=1)[:,None]
edges=np.sort(np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]),axis=1)
_,counts=np.unique(edges,axis=0,return_counts=True)
assert np.all(counts==2)
planes=np.column_stack([normals,-np.einsum('ij,ij->i',normals,a)])
max_error=-np.inf
points=d['cloud'].reshape(-1,3)
for start in range(0,len(points),4096):
    max_error=max(max_error,float((points[start:start+4096]@planes[:,:3].T+planes[:,3]).max()))
assert max_error<2e-6,max_error
np.savez_compressed(folder/'core_geometry.npz',vertices=vertices,faces=faces,planes=planes)
(folder/'core_build.json').write_text(json.dumps(dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
    samples=649,skin_points=len(points),vertices=len(vertices),faces=len(faces),
    maximum_skin_containment_error_local=max_error,closed_manifold=True,
    geometry_sha256=hashlib.sha256((folder/'core_geometry.npz').read_bytes()).hexdigest(),
    scope='QHull over all actual used head points; explicit index remap/outward faces; complete cloud containment check. Does not establish target clearance or native cloth performance.'),indent=2))
print('Head hull built:',len(vertices),'vertices;',max_error,'maximum skin residual')
