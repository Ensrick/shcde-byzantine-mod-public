"""QHull of actual helmet proxy extrema, no scene changes or jitter."""
import sys,json,hashlib,numpy as np
from pathlib import Path
folder=Path(sys.argv[1]);sys.path.insert(0,str(folder.parent/'private_analysis_deps'))
from scipy.spatial import ConvexHull
d=np.load(folder/'source_cloud.npz'); h=ConvexHull(d['points']); indices=h.vertices
v=d['points'][indices]; mapping={int(j):i for i,j in enumerate(indices)}
faces=np.array([[mapping[int(j)] for j in face] for face in h.simplices],dtype=np.int32)
a,b,c=v[faces[:,0]],v[faces[:,1]],v[faces[:,2]]; normals=np.cross(b-a,c-a)
flip=np.einsum('ij,ij->i',v.mean(0)-a,normals)>0;faces[flip]=faces[flip][:,[0,2,1]]
a,b,c=v[faces[:,0]],v[faces[:,1]],v[faces[:,2]];normals=np.cross(b-a,c-a);normals/=np.linalg.norm(normals,axis=1)[:,None]
planes=np.column_stack([normals,-np.einsum('ij,ij->i',normals,a)])
edges=np.sort(np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]),axis=1)
_,counts=np.unique(edges,axis=0,return_counts=True);assert np.all(counts==2)
residual=float((d['points']@planes[:,:3].T+planes[:,3]).max());assert residual<2e-6
np.savez_compressed(folder/'core_geometry.npz',vertices=v,faces=faces,planes=planes)
(folder/'core_build.json').write_text(json.dumps(dict(vertices=len(v),faces=len(faces),closed_manifold=True,
 maximum_source_point_residual_local=residual,geometry_sha256=hashlib.sha256((folder/'core_geometry.npz').read_bytes()).hexdigest(),
 scope='Convex fill of existing helmet proxy; no expansion of its extrema. Target clearance and initial visible shell remain separate gates.'),indent=2))
print('Helmet-only convex core:',len(v),'vertices',len(faces),'faces')
