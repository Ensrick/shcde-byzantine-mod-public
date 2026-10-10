"""Check new input connectivity and inherited seam before completing physics."""
from pathlib import Path
from collections import defaultdict
import numpy as np,json,sys,hashlib
folder=Path(sys.argv[-1]);path=folder/'refined_physical_input.npz';data=np.load(path,allow_pickle=True)
faces=data['faces'].tolist();edges=defaultdict(list);neighbors=[set() for _ in data['rest']]
for face in faces:
 for a,b in zip(face,face[1:]+face[:1]):edges[tuple(sorted((a,b)))].append((a,b));neighbors[a].add(b);neighbors[b].add(a)
nonmanifold=[list(e) for e,v in edges.items() if len(v)>2];orientation=[list(e) for e,v in edges.items() if len(v)==2 and v[0]==v[1]]
source=np.load(folder.parent/'sewn_v1/sewn_display.npz');nc=int(source['mantle_vertex_count'])
unsewn=[list(e) for route in [source['hem'].tolist(),list(range(nc,nc+33))] for e in [tuple(sorted((a,b))) for a,b in zip(route,route[1:])] if len(edges[e])!=2]
connected={0};todo=[0]
while todo:
 for j in neighbors[todo.pop()]:
  if j not in connected:connected.add(j);todo.append(j)
original_bridge={tuple(sorted(f)) for f in source['bridge'].tolist()};new_faces={tuple(sorted(f)) for f in faces}
assert not nonmanifold and not orientation and not unsewn and len(connected)==2754 and original_bridge.issubset(new_faces)
record=dict(physical_input_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),vertices=2754,
 one_connected_component=True,original65_seam_faces_present=True,unsewn_edges=unsewn,nonmanifold_edges=nonmanifold,orientation_errors=orientation,pass_structure_input=True,
 scope='Exact refined input edge graph and source65 seam triangles. No physical motion/area/naturalness claim; full saved649-time seam-area gate remains mandatory.')
(folder/'refined_initial_structure.json').write_text(json.dumps(record,indent=2));print('Refined initial connected mesh/seams PASS')
