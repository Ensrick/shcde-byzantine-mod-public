"""Identify the actual R6 rear attachment row and native tail mesh islands."""
import json
import sys
from pathlib import Path
import bpy
import numpy as np

source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source))
horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
rear=bpy.data.objects['Crusader R6 | rump-fitted rear cloth']
for o in (horse,rear):
    o.hide_viewport=False
    o.hide_set(False)
bpy.context.view_layer.update()
points=np.array([list(horse.matrix_world@v.co) for v in horse.data.vertices])
adj=[set() for _ in points]
for e in horse.data.edges:
    a,b=e.vertices
    adj[a].add(b)
    adj[b].add(a)
seen=set()
parts=[]
groups={g.index:g.name for g in horse.vertex_groups}
for i in range(len(points)):
    if i in seen:
        continue
    todo=[i]
    seen.add(i)
    ids=[]
    while todo:
        j=todo.pop()
        ids.append(j)
        for k in adj[j]:
            if k not in seen:
                seen.add(k)
                todo.append(k)
    p=points[ids]
    w={}
    for j in ids:
        for g in horse.data.vertices[j].groups:
            w[groups[g.group]]=w.get(groups[g.group],0)+g.weight
    parts.append({'vertices':len(ids),'minimum':p.min(0).tolist(),'maximum':p.max(0).tolist(),
                  'dominant_weights':sorted(w.items(),key=lambda a:-a[1])[:5]})
row=list(range(48*57,49*57))
assert all(i in set(j for f in rear.data.polygons for j in f.vertices) for i in row)
result={'rear_attach_indices':row,'rear_attach_world':[list(rear.matrix_world@rear.data.vertices[i].co) for i in row],
        'horse_islands':parts}
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,indent=2))
print(json.dumps(result),flush=True)
