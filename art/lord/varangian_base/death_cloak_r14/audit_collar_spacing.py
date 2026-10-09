"""Read-only small-scale rest geometry versus actual self-collision distance."""
import bpy,json,hashlib,numpy as np
from pathlib import Path
from mathutils.kdtree import KDTree
folder=Path(bpy.data.filepath).parent;ob=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in ob.modifiers if m.type=='CLOTH')
q=np.array([tuple(v.co) for v in ob.data.shape_keys.key_blocks['Fixed connected fabric rest'].data]);distance=cl.collision_settings.self_distance_min
tree=KDTree(len(q))
for i,p in enumerate(q):tree.insert(p,i)
tree.balance();edges={tuple(sorted(e.vertices)) for e in ob.data.edges};pairs=[]
for i,p in enumerate(q[:1491]):
 for _,j,d in tree.find_range(p,distance):
  if i<j:pairs.append(dict(vertices=[i,j],distance_m=float(d),direct_edge=tuple(sorted([i,j])) in edges))
aliases=[dict(vertices=[i,j],distance_m=float(np.linalg.norm(q[i]-q[j])),direct_edge=tuple(sorted([i,j])) in edges) for i,j in [(0,735),(0,1470),(735,1470)]]
result=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),self_distance_min_m=distance,pairs_within_self_distance=pairs,former_aliases=aliases,
 scope='Actual fitted-rest coordinates, nearby shoulder/collar pairs and direct edge adjacency. Proximity alone does not prove a solver error; no weld or geometry edits.')
(folder/'collar_spacing_audit.json').write_text(json.dumps(result,indent=2))
print('## Collar spacing',len(pairs),'nonedges',sum(not p['direct_edge'] for p in pairs),'aliases',aliases,flush=True)
