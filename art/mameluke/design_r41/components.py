"""Find original disconnected sabre parts for a stable 3D hilt-only region."""
import bpy,json
from pathlib import Path
H=Path(__file__).resolve().parent;m=json.loads((H.parent/'design_r40/manifest.json').read_text())
bpy.ops.wm.open_mainfile(filepath=m['candidate'])
ob=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10'];me=ob.data
adj=[set() for v in me.vertices]
for e in me.edges:
 a,b=e.vertices;adj[a].add(b);adj[b].add(a)
seen=set();parts=[]
for i in range(len(adj)):
 if i in seen:continue
 stack=[i];seen.add(i);vs=[]
 while stack:
  v=stack.pop();vs.append(v)
  for j in adj[v]:
   if j not in seen:seen.add(j);stack.append(j)
 parts.append({'vertices':len(vs),'min':[min(me.vertices[v].co[k] for v in vs) for k in range(3)],'max':[max(me.vertices[v].co[k] for v in vs) for k in range(3)]})
(H/'sabre_components.json').write_text(json.dumps(parts,indent=2))
print('## native sabre connected parts',json.dumps(parts),flush=True)
