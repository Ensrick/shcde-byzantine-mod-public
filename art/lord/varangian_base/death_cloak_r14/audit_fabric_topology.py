"""Actual fitted-rest degeneracies and coincident nonshared cloth vertices."""
import bpy,json,hashlib,numpy as np
from pathlib import Path
from collections import defaultdict
folder=Path(bpy.data.filepath).parent;ob=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];rest=ob.data.shape_keys.key_blocks['Fixed connected fabric rest']
q=np.array([tuple(v.co) for v in rest.data]);bins=defaultdict(list)
for i,p in enumerate(q):bins[tuple(np.rint(p/1e-6).astype(int))].append(i)
duplicates=[v for v in bins.values() if len(v)>1]
zero_edges=[list(e.vertices) for e in ob.data.edges if np.linalg.norm(q[e.vertices[0]]-q[e.vertices[1]])<1e-8]
zero_faces=[]
for face in ob.data.polygons:
 v=q[list(face.vertices)];area=sum(np.linalg.norm(np.cross(v[j]-v[0],v[j+1]-v[0]))/2 for j in range(1,len(v)-1))
 if area<1e-10:zero_faces.append(dict(index=face.index,vertices=list(face.vertices),area=float(area)))
result=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),vertices=len(q),faces=len(ob.data.polygons),coincident_groups_1micrometre_bins=duplicates,zero_length_edges=zero_edges,zero_area_faces=zero_faces,
 scope='Actual fixed cloth rest, approximate1micrometre coordinate grouping, exact negligible edges/faces. Not a full manifold/self-contact audit; coincident unshared points require deliberate physical seam handling.')
(folder/'fabric_topology_audit.json').write_text(json.dumps(result,indent=2));print('## Fabric topology',duplicates,'zero edges',zero_edges,'zero faces',zero_faces,flush=True)
