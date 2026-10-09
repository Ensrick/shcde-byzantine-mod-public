"""Early saved-candidate topology gate, without resampling motion."""
import bpy,json
from pathlib import Path
from collections import defaultdict
ob=bpy.data.objects['Lord_R11_Continuous_Cloak'];edges=defaultdict(list)
for p in ob.data.polygons:
 f=list(p.vertices)
 for i,a in enumerate(f):
  b=f[(i+1)%len(f)];edges[tuple(sorted((a,b)))].append((a,b))
bad=[list(e) for e,u in edges.items() if len(u)==2 and u[0]==u[1]]
result=dict(inconsistent=bad,nonmanifold=[list(e) for e,u in edges.items() if len(u)>2])
(Path(bpy.data.filepath).parent/'early_topology.json').write_text(json.dumps(result,indent=2))
print('## Early topology',json.dumps(result),flush=True)
